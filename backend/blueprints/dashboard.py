import csv
import io
from datetime import datetime, timedelta
from flask import Blueprint, Response, render_template, request

from ..constants import PRIO, STATUSES
from ..models import Category, Department, Ticket, User, fmt_dt, now_dt
from ..services import build_excel_report, build_pdf_report, check_and_escalate_sla, get_sla_info
from .auth import login_required

dashboard_bp = Blueprint("dashboard", __name__)

DAYS_LABELS = {
    "all": "Tất cả thời gian",
    "7": "7 ngày gần nhất",
    "14": "14 ngày gần nhất",
    "30": "30 ngày gần nhất",
}


def _filter_by_days(query, days: str):
    if days in ("7", "14", "30"):
        cutoff = (now_dt() - timedelta(days=int(days))).replace(hour=0, minute=0, second=0)
        return query.filter(Ticket.created_at >= cutoff)
    return query


def _compute_metrics(days: str):
    base_q = _filter_by_days(Ticket.query, days)
    all_tickets = base_q.order_by(Ticket.id.desc()).all()
    total = len(all_tickets)

    open_count = sum(1 for t in all_tickets if t.status != "Đã đóng")
    unassigned_count = sum(1 for t in all_tickets if t.assignee_id is None and t.status != "Đã đóng")
    resolved_or_closed = sum(1 for t in all_tickets if t.status in ("Đã xử lý", "Đã đóng"))
    completion_rate = round((resolved_or_closed / total) * 100, 1) if total else 0.0

    breached_count = sum(1 for t in all_tickets if get_sla_info(t)["is_breached"])
    # % đạt SLA chỉ xét phiếu đã xử lý xong (Đã xử lý / Đã đóng). Trước đây chia cho tổng số phiếu nên
    # phiếu đang mở chưa quá hạn cũng bị tính là "đạt", làm tỷ lệ cao hơn thực tế.
    finished = [t for t in all_tickets if t.status in ("Đã xử lý", "Đã đóng")]
    met_count = sum(1 for t in finished if get_sla_info(t)["state"] == "met")
    sla_rate = round(met_count / len(finished) * 100, 1) if finished else 100.0

    # Accurate MTTR using resolved_at (fallback closed_at) - created_at
    resolve_durations = []
    frt_minutes = []
    for t in all_tickets:
        if t.first_response_at and t.created_at and t.first_response_at >= t.created_at:
            frt_minutes.append((t.first_response_at - t.created_at).total_seconds() / 60.0)
        end_dt = t.resolved_at or t.closed_at
        if t.status in ("Đã xử lý", "Đã đóng") and end_dt and t.created_at and end_dt >= t.created_at:
            resolve_durations.append((end_dt - t.created_at).total_seconds() / 3600.0)
    avg_hours = round(sum(resolve_durations) / len(resolve_durations), 1) if resolve_durations else 0.0
    avg_frt_mins = round(sum(frt_minutes) / len(frt_minutes)) if frt_minutes else 0

    rated = [t.csat_score for t in all_tickets if t.csat_score is not None]
    csat_count = len(rated)
    csat_avg = round(sum(rated) / csat_count, 2) if csat_count else 0.0
    csat_dist = [sum(1 for s in rated if s == star) for star in (5, 4, 3, 2, 1)]

    staff_users = User.query.filter_by(role="it_support", is_active=True).order_by(User.full_name.asc()).all()
    load = []
    for u in staff_users:
        doing = sum(1 for t in all_tickets if t.assignee_id == u.id and t.status == "Đang xử lý")
        done = sum(1 for t in all_tickets if t.assignee_id == u.id and t.status in ("Đã xử lý", "Đã đóng"))
        tot_u = doing + done
        rate = round((done / tot_u) * 100) if tot_u else 0
        load.append(dict(id=u.id, full_name=u.full_name, doing=doing, done=done, total=tot_u, rate=rate))

    summary = dict(
        total=total,
        open_count=open_count,
        unassigned_count=unassigned_count,
        completion_rate=completion_rate,
        breached_count=breached_count,
        sla_rate=sla_rate,
        avg_hours=avg_hours,
        avg_frt_mins=avg_frt_mins,
        csat_avg=csat_avg,
        csat_count=csat_count,
        csat_dist=csat_dist,
    )
    return base_q, all_tickets, summary, load


@dashboard_bp.route("/dashboard")
@login_required(["manager", "admin"])
def index():
    check_and_escalate_sla()

    days = request.args.get("days", "all").strip()
    if days not in DAYS_LABELS:
        days = "all"

    base_q, all_tickets, summary, load = _compute_metrics(days)

    categories = [c.name for c in Category.query.filter_by(is_active=True).order_by(Category.name.asc()).all()]
    departments = [d.name for d in Department.query.filter_by(is_active=True).order_by(Department.name.asc()).all()]

    by_status = [sum(1 for t in all_tickets if t.status == s) for s in STATUSES]
    by_prio = [sum(1 for t in all_tickets if t.priority == p) for p in PRIO]
    by_cat = [sum(1 for t in all_tickets if t.category == c) for c in categories]
    by_dept = [sum(1 for t in all_tickets if t.department == d) for d in departments]

    trend_days = int(days) if days in ("7", "14", "30") else 14
    today = datetime.now().date()
    day_keys = [(today - timedelta(days=i)) for i in range(trend_days - 1, -1, -1)]
    trend_labels = [d.strftime("%d/%m") for d in day_keys]
    key_strs = [d.strftime("%Y-%m-%d") for d in day_keys]
    created_map = {k: 0 for k in key_strs}
    done_map = {k: 0 for k in key_strs}
    for t in all_tickets:
        if t.created_at:
            c_day = t.created_at.strftime("%Y-%m-%d")
            if c_day in created_map:
                created_map[c_day] += 1
        done_dt = t.resolved_at or t.closed_at
        if t.status in ("Đã xử lý", "Đã đóng") and done_dt:
            u_day = done_dt.strftime("%Y-%m-%d")
            if u_day in done_map:
                done_map[u_day] += 1

    # Bản đồ nhiệt: số phiếu tạo theo thứ trong tuần (hàng) × khung giờ làm việc (cột 7h–20h)
    heat_hours = list(range(7, 21))
    heat = [[0] * len(heat_hours) for _ in range(7)]
    for t in all_tickets:
        if t.created_at:
            h = min(max(t.created_at.hour, heat_hours[0]), heat_hours[-1])  # ngoài giờ gộp vào cột đầu/cuối
            heat[t.created_at.weekday()][h - heat_hours[0]] += 1
    heat_max = max((v for row in heat for v in row), default=0)

    urgent = (
        base_q.filter(Ticket.status != "Đã đóng", Ticket.priority.in_(["P1", "P2"]))
        .order_by(Ticket.priority.asc(), Ticket.created_at.asc())
        .all()
    )

    return render_template(
        "dashboard.html",
        days=days,
        **summary,
        categories=categories,
        departments=departments,
        by_status=by_status,
        by_prio=by_prio,
        by_cat=by_cat,
        by_dept=by_dept,
        trend_days=trend_days,
        trend_labels=trend_labels,
        trend_created=[created_map[k] for k in key_strs],
        trend_done=[done_map[k] for k in key_strs],
        staff_names=[r["full_name"] for r in load],
        staff_doing=[r["doing"] for r in load],
        staff_done=[r["done"] for r in load],
        load=load,
        urgent=urgent,
        heat=heat,
        heat_hours=heat_hours,
        heat_max=heat_max,
        heat_days=["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"],
    )


@dashboard_bp.route("/dashboard/export.csv")
@login_required(["manager", "admin"])
def export_csv():
    days = request.args.get("days", "all").strip()
    tickets = _filter_by_days(Ticket.query, days).order_by(Ticket.id.desc()).all()

    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    writer.writerow([
        "Mã phiếu", "Tiêu đề", "Danh mục", "Phòng ban", "Mức ưu tiên",
        "Trạng thái", "Tình trạng SLA", "Hạn SLA", "Người tạo",
        "Người xử lý", "CSAT", "Ngày tạo", "Hoàn tất lúc", "Ghi chú khắc phục",
    ])
    for t in tickets:
        sla = get_sla_info(t)
        writer.writerow([
            t.ticket_code, t.title, t.category, t.department, t.priority,
            t.status, sla["label"], fmt_dt(t.sla_due_at) if t.sla_due_at else "",
            t.requester, t.assignee or "", f"{t.csat_score}/5" if t.csat_score else "",
            fmt_dt(t.created_at), fmt_dt(t.resolved_at) if t.resolved_at else "",
            t.resolution_note or "",
        ])

    filename = f"helpdesk_report_{datetime.now().strftime('%Y%m%d')}.csv"
    return Response(
        buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@dashboard_bp.route("/dashboard/export.xlsx")
@login_required(["manager", "admin"])
def export_xlsx():
    days = request.args.get("days", "all").strip()
    if days not in DAYS_LABELS:
        days = "all"
    _, tickets, summary, _ = _compute_metrics(days)
    data = build_excel_report(tickets, summary, DAYS_LABELS[days])
    filename = f"helpdesk_report_{datetime.now().strftime('%Y%m%d')}.xlsx"
    return Response(
        data,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@dashboard_bp.route("/dashboard/export.pdf")
@login_required(["manager", "admin"])
def export_pdf():
    days = request.args.get("days", "all").strip()
    if days not in DAYS_LABELS:
        days = "all"
    _, tickets, summary, load = _compute_metrics(days)
    data = build_pdf_report(tickets, summary, load, DAYS_LABELS[days])
    filename = f"helpdesk_report_{datetime.now().strftime('%Y%m%d')}.pdf"
    return Response(
        data,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
