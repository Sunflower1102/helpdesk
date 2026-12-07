import os
import re
import uuid
from datetime import timedelta
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from sqlalchemy import and_, case, or_
from werkzeug.utils import secure_filename

from ..constants import ALLOWED_EXTENSIONS, PRIO, STATUSES
from ..extensions import db
from ..models import Attachment, Category, Department, Ticket, TicketComment, TicketLog, User, fmt_dt, now_dt
from ..services import calc_sla_due, check_and_escalate_sla, notify_users
from .auth import login_required

tickets_bp = Blueprint("tickets", __name__)
PER_PAGE = 10


def _is_manager_or_admin(user: User) -> bool:
    return user.role in ("manager", "admin")


def _is_it_member(user: User) -> bool:
    return user.role in ("it_support", "manager", "admin")


def _apply_scope(query, user: User):
    if user.role == "employee":
        return query.filter(Ticket.requester_id == user.id)
    if user.role == "it_support":
        return query.filter(
            or_(
                Ticket.assignee_id == user.id,
                and_(Ticket.assignee_id.is_(None), Ticket.status == "Mới tạo"),
            )
        )
    return query


def _can_view(user: User, ticket: Ticket) -> bool:
    if _is_manager_or_admin(user):
        return True
    if user.role == "employee":
        return ticket.requester_id == user.id
    return ticket.assignee_id == user.id or (ticket.assignee_id is None and ticket.status == "Mới tạo")


def allowed_actions(user: User, ticket: Ticket) -> set:
    """Ma trận chuyển trạng thái theo vai trò (Bảng 3.5) – MỘT nguồn quy tắc duy nhất.
    Trang chi tiết phiếu dùng hàm này để quyết định hiện nút nào; route /action dùng chính hàm này
    để chấp nhận hay từ chối thao tác, nên giao diện và máy chủ không thể lệch nhau."""
    st = ticket.status
    mgr = _is_manager_or_admin(user)
    is_req = ticket.requester_id == user.id
    is_asg = ticket.assignee_id == user.id
    acts = set()
    if mgr and st in ("Mới tạo", "Đang xử lý"):
        acts.add("assign")                  # Mới tạo: phân công · Đang xử lý: đổi người xử lý
    if user.role == "it_support" and st == "Mới tạo" and not ticket.assignee_id:
        acts.add("take")
    if st == "Đang xử lý" and (mgr or is_asg):
        acts.add("resolve")                 # bắt buộc ghi chú khắc phục
    if st == "Đã xử lý" and (mgr or is_req):
        acts |= {"close", "reopen"}         # xử lý lại bắt buộc ghi lý do
    if mgr and st != "Đã đóng":
        acts.add("priority")
    return acts


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _save_attachments(ticket: Ticket, files) -> tuple[int, list[str]]:
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    saved = 0
    errors = []
    for f in files:
        if not f or not f.filename:
            continue
        orig = f.filename.strip()
        if not _allowed_file(orig):
            errors.append(f"Tệp '{orig}' không thuộc định dạng được phép.")
            continue
        ext = orig.rsplit(".", 1)[1].lower()
        stored = f"{uuid.uuid4().hex}.{ext}"
        dest = os.path.join(upload_dir, stored)
        f.save(dest)
        size = os.path.getsize(dest)
        db.session.add(
            Attachment(
                ticket_id=ticket.id,
                uploader_id=g.user.id,
                original_name=secure_filename(orig) or f"attachment.{ext}",
                stored_name=stored,
                content_type=f.mimetype,
                file_size=size,
                created_at=now_dt(),
            )
        )
        saved += 1
    return saved, errors


@tickets_bp.route("/tickets")
@login_required()
def list_tickets():
    check_and_escalate_sla()

    q = request.args.get("q", "").strip()
    st = request.args.get("status", "").strip()
    pr = request.args.get("priority", "").strip()
    cat = request.args.get("category", "").strip()
    dept = request.args.get("department", "").strip()
    asg = request.args.get("assignee", "").strip()
    quick = request.args.get("quick", "all").strip()
    sort = request.args.get("sort", "default").strip()
    page = max(1, request.args.get("page", 1, type=int))

    base_query = _apply_scope(Ticket.query, g.user)
    cur = now_dt()

    counts = {
        "all": base_query.count(),
        "open": base_query.filter(Ticket.status != "Đã đóng").count(),
        "unassigned": base_query.filter(Ticket.assignee_id.is_(None), Ticket.status != "Đã đóng").count(),
        "urgent": base_query.filter(Ticket.priority.in_(["P1", "P2"]), Ticket.status != "Đã đóng").count(),
        "breached": base_query.filter(
            Ticket.status.in_(["Mới tạo", "Đang xử lý"]),
            Ticket.sla_due_at.isnot(None),
            Ticket.sla_due_at < cur,
        ).count(),
        "closed": base_query.filter(Ticket.status == "Đã đóng").count(),
    }

    query = base_query
    if quick == "open":
        query = query.filter(Ticket.status != "Đã đóng")
    elif quick == "unassigned":
        query = query.filter(Ticket.assignee_id.is_(None), Ticket.status != "Đã đóng")
    elif quick == "urgent":
        query = query.filter(Ticket.priority.in_(["P1", "P2"]), Ticket.status != "Đã đóng")
    elif quick == "breached":
        query = query.filter(
            Ticket.status.in_(["Mới tạo", "Đang xử lý"]),
            Ticket.sla_due_at.isnot(None),
            Ticket.sla_due_at < cur,
        )
    elif quick == "closed":
        query = query.filter(Ticket.status == "Đã đóng")

    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Ticket.title.ilike(like),
                Ticket.ticket_code.ilike(like),
                Ticket.description.ilike(like),
            )
        )
    if st:
        query = query.filter(Ticket.status == st)
    if pr:
        query = query.filter(Ticket.priority == pr)
    if cat:
        cat_obj = Category.query.filter_by(name=cat).first()
        query = query.filter(Ticket.category_id == (cat_obj.id if cat_obj else -1))
    if dept and _is_it_member(g.user):
        dept_obj = Department.query.filter_by(name=dept).first()
        query = query.filter(Ticket.department_id == (dept_obj.id if dept_obj else -1))
    if asg and _is_manager_or_admin(g.user):
        if asg == "none":
            query = query.filter(Ticket.assignee_id.is_(None))
        elif asg.isdigit():
            query = query.filter(Ticket.assignee_id == int(asg))

    if sort == "newest":
        query = query.order_by(Ticket.created_at.desc(), Ticket.id.desc())
    elif sort == "updated":
        query = query.order_by(Ticket.updated_at.desc(), Ticket.id.desc())
    elif sort == "priority":
        query = query.order_by(Ticket.priority.asc(), Ticket.created_at.desc())
    else:
        closed_last = case((Ticket.status == "Đã đóng", 1), else_=0)
        query = query.order_by(closed_last, Ticket.priority.asc(), Ticket.created_at.desc())

    pagination = query.paginate(page=page, per_page=PER_PAGE, error_out=False)
    staff = User.query.filter_by(role="it_support", is_active=True).order_by(User.full_name.asc()).all()

    filters = dict(
        q=q, status=st, priority=pr, category=cat,
        department=dept, assignee=asg, quick=quick, sort=sort,
    )
    return render_template(
        "ticket_list.html",
        rows=pagination.items,
        pagination=pagination,
        counts=counts,
        staff=staff,
        f=filters,
    )


@tickets_bp.route("/tickets/new", methods=["GET", "POST"])
@login_required()
def create_ticket():
    if request.method == "POST":
        f = request.form
        title = f.get("title", "").strip()
        desc = f.get("description", "").strip()
        cat_name = f.get("category", "")
        priority = f.get("priority", "")
        cat_obj = Category.query.filter_by(name=cat_name, is_active=True).first()

        if not title or not desc or not cat_obj or priority not in PRIO:
            flash("Vui lòng nhập đủ tiêu đề, danh mục, mức ưu tiên và mô tả lỗi.", "danger")
            return render_template("ticket_new.html", f=f)

        ts = now_dt()
        due = calc_sla_due(ts, priority)
        t = Ticket(
            title=title,
            category_id=cat_obj.id,
            department_id=g.user.department_id,
            description=desc,
            priority=priority,
            status="Mới tạo",
            requester_id=g.user.id,
            sla_due_at=due,
            sla_escalated=False,
            created_at=ts,
            updated_at=ts,
        )
        db.session.add(t)
        db.session.flush()
        t.ticket_code = f"IT-{t.id:04d}"

        db.session.add(
            TicketLog(
                ticket_id=t.id,
                user_id=g.user.id,
                action="Tạo phiếu",
                new_value="Mới tạo",
                created_at=ts,
            )
        )

        saved, errs = _save_attachments(t, request.files.getlist("attachments"))

        managers = User.query.filter(User.role.in_(["manager", "admin"]), User.is_active.is_(True)).all()
        notify_users(
            [m for m in managers if m.id != g.user.id],
            title=f"Phiếu mới {t.ticket_code} ({t.priority})",
            message=f"{g.user.full_name} ({g.user.department}) vừa tạo phiếu: {t.title}",
            ticket_id=t.id,
            level="danger" if t.priority == "P1" else ("warning" if t.priority == "P2" else "info"),
            broadcast_webhook=(t.priority in ("P1", "P2")),
        )

        db.session.commit()
        for err in errs:
            flash(err, "warning")
        extra = f" (kèm {saved} tệp đính kèm)" if saved else ""
        flash(f"Đã gửi phiếu {t.ticket_code}{extra}. Hạn SLA: {fmt_dt(t.sla_due_at)}.", "success")
        # ?new=1 để trang chi tiết phát hiệu ứng "gửi thành công" đúng một lần
        return redirect(url_for("tickets.detail", tid=t.id, new=1))
    return render_template("ticket_new.html", f={})


def _progress_steps(t: Ticket, logs) -> list[dict]:
    """Các bước của thanh tiến trình: nhãn, thời điểm đạt tới, trạng thái done/current/todo."""
    started = None
    for lg in reversed(logs):  # logs đang sắp xếp mới nhất trước
        if lg.new_value == "Đang xử lý":
            started = lg.created_at
            break
    reached = [t.created_at, started, t.resolved_at, t.closed_at]
    cur = STATUSES.index(t.status)
    labels = STATUSES
    icons = ["bi-inbox", "bi-tools", "bi-check2-circle", "bi-archive"]
    out = []
    for i, label in enumerate(labels):
        state = "done" if i < cur or (i == cur == len(labels) - 1) else ("current" if i == cur else "todo")
        out.append(dict(label=label, icon=icons[i], at=reached[i] if i <= cur else None, state=state))
    return out


@tickets_bp.route("/tickets/go")
@login_required()
def go():
    """Hộp lệnh Ctrl+K: gõ mã phiếu (IT-0012 hoặc 12) để mở thẳng trang chi tiết."""
    raw = request.args.get("code", "").strip()[:120]
    m = re.fullmatch(r"(?:IT-?)?\s*(\d{1,6})", raw, flags=re.IGNORECASE)
    if not m:  # không phải mã phiếu → tìm theo từ khóa
        return redirect(url_for("tickets.list_tickets", q=raw) if raw else url_for("tickets.list_tickets"))
    code = f"IT-{int(m.group(1)):04d}"
    t = Ticket.query.filter_by(ticket_code=code).first()
    if t and _can_view(g.user, t):
        return redirect(url_for("tickets.detail", tid=t.id))
    flash(f"Không tìm thấy phiếu {code} hoặc bạn không có quyền xem phiếu này.", "warning")
    return redirect(url_for("tickets.list_tickets", q=code))


# Kéo thẻ sang cột nào thì dùng thao tác nào (thứ tự = ưu tiên khi có nhiều lựa chọn)
BOARD_MOVES = {
    "Đang xử lý": ("take", "assign", "reopen"),
    "Đã xử lý": ("resolve",),
    "Đã đóng": ("close",),
}


def board_moves(user: User, ticket: Ticket) -> list[list[str]]:
    """Danh sách [cột đích, thao tác] mà người dùng được phép làm với phiếu – lấy từ allowed_actions."""
    acts = allowed_actions(user, ticket)
    out = []
    for target, names in BOARD_MOVES.items():
        if target == ticket.status:
            continue
        act = next((a for a in names if a in acts), None)
        if act:
            out.append([target, act])
    return out


@tickets_bp.route("/board")
@login_required(["it_support", "manager", "admin"])
def board():
    """Bảng Kanban: phiếu xếp theo cột trạng thái, kéo-thả để chuyển trạng thái.
    Việc kéo thả chỉ mở hộp thoại; thao tác thật vẫn gửi tới /action nên dùng chung ma trận quyền."""
    check_and_escalate_sla()
    base = _apply_scope(Ticket.query, g.user)
    recent = now_dt() - timedelta(days=7)
    cols = []
    for st in STATUSES:
        q = base.filter(Ticket.status == st)
        if st == "Đã đóng":
            q = q.filter(Ticket.closed_at >= recent).order_by(Ticket.closed_at.desc()).limit(20)
        else:
            q = q.order_by(Ticket.priority.asc(), Ticket.created_at.asc())
        items = q.all()
        cols.append(dict(status=st, items=[(t, board_moves(g.user, t)) for t in items]))
    staff = User.query.filter_by(role="it_support", is_active=True).order_by(User.full_name.asc()).all()
    return render_template("board.html", cols=cols, staff=staff)


@tickets_bp.route("/tickets/<int:tid>")
@login_required()
def detail(tid: int):
    t = db.session.get(Ticket, tid)
    if not t:
        abort(404)
    if not _can_view(g.user, t):
        abort(403)
    logs = TicketLog.query.filter_by(ticket_id=tid).order_by(TicketLog.id.desc()).all()
    comment_q = TicketComment.query.filter_by(ticket_id=tid)
    if not _is_it_member(g.user):
        comment_q = comment_q.filter_by(is_internal=False)
    comments = comment_q.order_by(TicketComment.id.asc()).all()
    attachments = Attachment.query.filter_by(ticket_id=tid).order_by(Attachment.id.desc()).all()
    staff = User.query.filter_by(role="it_support", is_active=True).order_by(User.full_name.asc()).all()
    return render_template(
        "ticket_detail.html",
        steps=_progress_steps(t, logs),
        t=t,
        logs=logs,
        comments=comments,
        attachments=attachments,
        staff=staff,
        acts=allowed_actions(g.user, t),
    )


@tickets_bp.route("/tickets/<int:tid>/comments", methods=["POST"])
@login_required()
def add_comment(tid: int):
    t = db.session.get(Ticket, tid)
    if not t:
        abort(404)
    if not _can_view(g.user, t):
        abort(403)

    body = request.form.get("body", "").strip()
    is_internal = bool(request.form.get("is_internal")) and _is_it_member(g.user)
    if not body:
        flash("Vui lòng nhập nội dung bình luận.", "danger")
        return redirect(url_for("tickets.detail", tid=tid))

    ts = now_dt()
    db.session.add(
        TicketComment(
            ticket_id=tid,
            user_id=g.user.id,
            body=body,
            is_internal=is_internal,
            created_at=ts,
        )
    )
    if _is_it_member(g.user) and not t.first_response_at:
        t.first_response_at = ts
    t.updated_at = ts

    if not is_internal:
        targets = []
        if t.requester_user and t.requester_user.id != g.user.id:
            targets.append(t.requester_user)
        if t.assignee_user and t.assignee_user.id != g.user.id:
            targets.append(t.assignee_user)
        notify_users(
            targets,
            title=f"Bình luận mới trên {t.ticket_code}",
            message=f"{g.user.full_name}: {body[:140]}",
            ticket_id=t.id,
            level="info",
        )

    db.session.commit()
    flash("Đã gửi ghi chú nội bộ." if is_internal else "Đã gửi bình luận.", "success")
    return redirect(url_for("tickets.detail", tid=tid) + "#comments")


@tickets_bp.route("/tickets/<int:tid>/attachments", methods=["POST"])
@login_required()
def upload_attachment(tid: int):
    t = db.session.get(Ticket, tid)
    if not t:
        abort(404)
    if not _can_view(g.user, t):
        abort(403)

    saved, errs = _save_attachments(t, request.files.getlist("attachments"))
    if saved:
        ts = now_dt()
        t.updated_at = ts
        db.session.add(
            TicketLog(
                ticket_id=tid,
                user_id=g.user.id,
                action="Đính kèm tệp",
                new_value=f"{saved} tệp mới",
                created_at=ts,
            )
        )
        db.session.commit()
        flash(f"Đã tải lên {saved} tệp đính kèm.", "success")
    elif not errs:
        flash("Vui lòng chọn ít nhất một tệp để tải lên.", "danger")
    for err in errs:
        flash(err, "warning")
    return redirect(url_for("tickets.detail", tid=tid) + "#attachments")


@tickets_bp.route("/tickets/<int:tid>/attachments/<int:aid>")
@login_required()
def download_attachment(tid: int, aid: int):
    t = db.session.get(Ticket, tid)
    if not t:
        abort(404)
    if not _can_view(g.user, t):
        abort(403)
    att = Attachment.query.filter_by(id=aid, ticket_id=tid).first()
    if not att:
        abort(404)
    as_download = request.args.get("download") == "1" or not att.is_image
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        att.stored_name,
        as_attachment=as_download,
        download_name=att.original_name,
    )


@tickets_bp.route("/tickets/<int:tid>/action", methods=["POST"])
@login_required()
def action(tid: int):
    u = g.user
    t = db.session.get(Ticket, tid)
    if not t:
        abort(404)
    if not _can_view(u, t):
        abort(403)

    act = request.form.get("action")
    note = request.form.get("note", "").strip()
    from_board = request.form.get("back") == "board"

    def back(**extra):
        # Thao tác gửi từ bảng Kanban thì quay về bảng, còn lại về trang chi tiết
        if from_board:
            return redirect(url_for("tickets.board"))
        return redirect(url_for("tickets.detail", tid=tid, **extra))

    # Kiểm tra quyền theo đúng ma trận mà giao diện đang dùng
    if act not in allowed_actions(u, t):
        flash("Thao tác này không hợp lệ với vai trò hoặc trạng thái hiện tại của phiếu.", "danger")
        return back()
    st = t.status
    ts = now_dt()

    def add_log(action_name, old_val=None, new_val=None, log_note=None):
        db.session.add(
            TicketLog(
                ticket_id=tid,
                user_id=u.id,
                action=action_name,
                old_value=old_val,
                new_value=new_val,
                note=log_note or None,
                created_at=ts,
            )
        )

    def transition(new_status, log_note=None):
        add_log("Chuyển trạng thái", st, new_status, log_note)
        t.status = new_status
        t.updated_at = ts

    ok = "Đã cập nhật phiếu."
    if act == "assign":
        try:
            aid = int(request.form.get("assignee_id") or 0)
        except ValueError:
            aid = 0
        assignee = User.query.filter_by(id=aid, role="it_support", is_active=True).first()
        if not assignee:
            flash("Vui lòng chọn kỹ thuật viên cần giao.", "danger")
            return back()
        if assignee.id == t.assignee_id:
            flash("Phiếu đang do kỹ thuật viên này xử lý, không có gì thay đổi.", "warning")
            return back()
        old_name = t.assignee or "Chưa giao"
        add_log("Phân công", old_name, assignee.full_name, note)
        t.assignee_id = assignee.id
        if not t.first_response_at:
            t.first_response_at = ts
        t.updated_at = ts
        if st == "Mới tạo":
            transition("Đang xử lý")
        notify_users(
            [assignee],
            title=f"Bạn được phân công phiếu {t.ticket_code} ({t.priority})",
            message=f"{t.title} — Hạn SLA: {fmt_dt(t.sla_due_at)}",
            ticket_id=t.id,
            level="info",
        )
        if t.requester_user and t.requester_user.id != u.id:
            notify_users(
                [t.requester_user],
                title=f"Phiếu {t.ticket_code} đã có kỹ thuật viên tiếp nhận",
                message=f"Kỹ thuật viên {assignee.full_name} đang xử lý yêu cầu của bạn.",
                ticket_id=t.id,
                level="info",
            )
        ok = f"Đã giao phiếu cho {assignee.full_name}."

    elif act == "take":
        add_log("Phân công", "Chưa giao", u.full_name, "Kỹ thuật viên tự nhận việc")
        t.assignee_id = u.id
        if not t.first_response_at:
            t.first_response_at = ts
        t.updated_at = ts
        transition("Đang xử lý")
        if t.requester_user:
            notify_users(
                [t.requester_user],
                title=f"Phiếu {t.ticket_code} đang được xử lý",
                message=f"Kỹ thuật viên {u.full_name} đã tiếp nhận phiếu của bạn.",
                ticket_id=t.id,
                level="info",
            )
        ok = "Bạn đã nhận phiếu này."

    elif act == "resolve":
        if not note:
            flash("Cần nhập ghi chú khắc phục trước khi chuyển sang Đã xử lý.", "danger")
            return back()
        t.resolution_note = note
        if not t.first_response_at:
            t.first_response_at = ts
        t.resolved_at = ts
        transition("Đã xử lý", note)
        if t.requester_user:
            notify_users(
                [t.requester_user],
                title=f"Phiếu {t.ticket_code} đã hoàn tất xử lý",
                message=f"Ghi chú khắc phục: {note}. Vui lòng xác nhận đóng phiếu và đánh giá mức độ hài lòng.",
                ticket_id=t.id,
                level="success",
            )
        ok = "Đã hoàn tất xử lý. Chờ người tạo phiếu xác nhận."

    elif act == "close":
        raw_score = request.form.get("csat_score", "").strip()
        # Chỉ người tạo phiếu được chấm CSAT (Quản lý IT đóng hộ thì không tính điểm hài lòng)
        if t.requester_id == u.id and raw_score.isdigit() and 1 <= int(raw_score) <= 5:
            t.csat_score = int(raw_score)
            t.csat_comment = note or None
        t.closed_at = ts
        transition("Đã đóng", note or "Đã xác nhận ổn")
        if t.assignee_user and t.assignee_user.id != u.id:
            score_txt = f" (Đánh giá: {t.csat_score}/5 ★)" if t.csat_score else ""
            notify_users(
                [t.assignee_user],
                title=f"Phiếu {t.ticket_code} đã được đóng{score_txt}",
                message=note or "Người tạo phiếu đã xác nhận hoàn tất.",
                ticket_id=t.id,
                level="success",
            )
        ok = "Đã đóng phiếu và ghi nhận đánh giá. Cảm ơn bạn!" if t.csat_score else "Đã đóng phiếu."

    elif act == "reopen":
        if not note:
            flash("Hãy cho biết lý do cần xử lý lại để kỹ thuật viên nắm rõ.", "danger")
            return back()
        t.resolved_at = None
        transition("Đang xử lý", note)
        targets = User.query.filter(User.role.in_(["manager", "admin"]), User.is_active.is_(True)).all()
        if t.assignee_user:
            targets.append(t.assignee_user)
        notify_users(
            [x for x in targets if x.id != u.id],
            title=f"Phiếu {t.ticket_code} được yêu cầu xử lý lại",
            message=f"Lý do: {note}",
            ticket_id=t.id,
            level="warning",
        )
        ok = "Đã chuyển phiếu về Đang xử lý."

    else:  # act == "priority"
        new_prio = request.form.get("priority")
        if new_prio not in PRIO:
            flash("Mức ưu tiên không hợp lệ.", "danger")
            return back()
        if new_prio == t.priority:
            flash("Mức ưu tiên không thay đổi.", "warning")
            return back()
        add_log("Điều chỉnh mức ưu tiên", t.priority, new_prio, note)
        t.priority = new_prio
        t.sla_due_at = calc_sla_due(t.created_at, new_prio)
        t.sla_escalated = False
        t.updated_at = ts
        ok = f"Đã đổi mức ưu tiên sang {new_prio} (Hạn SLA mới: {fmt_dt(t.sla_due_at)})."

    db.session.commit()
    flash(ok, "success")
    # ?closed=1 để trang chi tiết bắn pháo giấy đúng một lần khi phiếu được đóng
    return back(closed=1) if act == "close" else back()
