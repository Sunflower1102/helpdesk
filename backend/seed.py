import os
from datetime import timedelta

from .constants import DEFAULT_CATEGORIES, DEFAULT_DEPTS, SLA_HOURS
from .extensions import db
from .models import Category, Department, Notification, Ticket, TicketComment, TicketLog, User, hash_password, now_dt


def seed_if_empty():
    if db.session.query(Department.id).first() is None:
        for name in DEFAULT_DEPTS:
            db.session.add(Department(name=name, is_active=True))

    if db.session.query(Category.id).first() is None:
        for name in DEFAULT_CATEGORIES:
            db.session.add(Category(name=name, is_active=True))

    db.session.flush()

    if db.session.query(User.id).first() is not None:
        db.session.commit()
        return

    dept_map = {d.name: d.id for d in Department.query.all()}
    cat_map = {c.name: c.id for c in Category.query.all()}
    admin_email = os.getenv("SMTP_USER", "").strip() or "admin@minhphat.vn"

    users_data = [
        ("admin", "Admin@123", "Nguyễn Minh Quân", admin_email, "admin", DEFAULT_DEPTS[4]),
        ("quanly", "123456", "Phạm Quốc Bảo", "bao.pq@minhphat.vn", "manager", DEFAULT_DEPTS[4]),
        ("ktv1", "123456", "Lê Minh Khang", "khang.lm@minhphat.vn", "it_support", DEFAULT_DEPTS[4]),
        ("ktv2", "123456", "Trần Thu Hà", "ha.tt@minhphat.vn", "it_support", DEFAULT_DEPTS[4]),
        ("ktv3", "123456", "Võ Đức Anh", "anh.vd@minhphat.vn", "it_support", DEFAULT_DEPTS[4]),
        ("nv1", "123456", "Nguyễn Thị Lan", "lan.nt@minhphat.vn", "employee", DEFAULT_DEPTS[1]),
        ("nv2", "123456", "Hoàng Văn Nam", "nam.hv@minhphat.vn", "employee", DEFAULT_DEPTS[2]),
        ("nv3", "123456", "Đặng Mỹ Linh", "linh.dm@minhphat.vn", "employee", DEFAULT_DEPTS[3]),
        ("nv4", "123456", "Bùi Gia Huy", "huy.bg@minhphat.vn", "employee", DEFAULT_DEPTS[0]),
    ]
    users = []
    for username, raw_pwd, full_name, email, role, dept_name in users_data:
        u = User(
            username=username,
            password=hash_password(raw_pwd),
            full_name=full_name,
            email=email,
            role=role,
            department_id=dept_map[dept_name],
            is_active=True,
        )
        db.session.add(u)
        users.append(u)
    db.session.flush()

    admin_u = users[0]
    mgr = users[1]
    it_staff = users[2:5]
    employees = users[5:9]

    # Mốc giờ CỐ ĐỊNH (không dùng random) để mỗi lần tạo lại dữ liệu, trạng thái SLA luôn giống nhau:
    #   IT-0003, IT-0011 đang quá hạn · IT-0005 xử lý xong nhưng trễ hạn · IT-0016 sắp hết hạn (còn ~1 giờ)
    # (tiêu đề, danh mục, mô tả, ưu tiên, trạng thái, người tạo, KTV, ghi chú khắc phục,
    #  tạo cách đây bao nhiêu giờ, xử lý xong sau bao nhiêu giờ, CSAT, góp ý CSAT)
    sample_tickets = [
        ("Mất kết nối mạng toàn phòng Kế toán", 0, "Cả phòng không vào được mạng nội bộ lẫn internet từ sáng.", "P1", "Đã đóng", 0, 0, "Thay patch cord lỗi và khởi động lại switch tầng 2.", 216, 1.5, 5, "Xử lý rất nhanh, mạng ổn định lại ngay."),
        ("Máy chủ phần mềm kế toán không truy cập được", 0, "Không mở được phần mềm kế toán, báo lỗi kết nối server.", "P1", "Đã xử lý", 0, 1, "Khởi động lại dịch vụ SQL Server, đã kiểm tra lại dữ liệu.", 50, 1.75, None, None),
        ("PC không lên nguồn", 1, "Bật máy không có tín hiệu, đèn nguồn không sáng.", "P2", "Đang xử lý", 1, 2, "", 26, None, None, None),
        ("Tài khoản email bị khóa", 3, "Nhập sai mật khẩu nhiều lần, tài khoản bị khóa không gửi được mail cho khách.", "P2", "Đã đóng", 1, 0, "Mở khóa tài khoản và hướng dẫn đặt lại mật khẩu.", 146, 0.75, 5, "Hỗ trợ nhiệt tình, mở khóa trong 15 phút."),
        ("Máy tính chạy rất chậm", 1, "Mở Excel mất hơn 2 phút, máy hay treo.", "P3", "Đã đóng", 2, 1, "Dọn ổ đĩa, tắt chương trình khởi động cùng Windows, nâng RAM lên 8GB.", 170, 10, 4, "Máy đã mượt hơn nhiều."),
        ("Máy in tầng 2 in bị sọc", 1, "Bản in có vệt đen chạy dọc trang.", "P3", "Đang xử lý", 2, 2, "", 5, None, None, None),
        ("Không đồng bộ được Outlook", 2, "Outlook không nhận thư mới từ hôm qua.", "P3", "Đã xử lý", 3, 0, "Tạo lại profile Outlook và đồng bộ lại hộp thư.", 75, 4, None, None),
        ("Cài thêm phần mềm đọc PDF", 2, "Xin cài Foxit Reader để ký số văn bản.", "P4", "Đã đóng", 0, 1, "Đã cài Foxit Reader bản 12.", 194, 20, 5, "Cảm ơn bộ phận IT!"),
        ("Cấp thêm chuột và bàn phím", 1, "Nhân viên mới cần bộ chuột phím không dây.", "P4", "Mới tạo", 2, None, "", 3, None, None, None),
        ("Wifi phòng họp rất yếu", 0, "Họp online hay bị giật, mất tiếng.", "P3", "Mới tạo", 3, None, "", 1, None, None, None),
        ("Xin cấp quyền thư mục dùng chung Kinh doanh", 3, "Cần quyền ghi vào thư mục Báo giá trên máy chủ file.", "P3", "Đang xử lý", 1, 1, "", 50, None, None, None),
        ("Lỗi phần mềm quản lý khách hàng", 2, "Bấm Lưu đơn hàng báo lỗi 500, không lưu được.", "P2", "Mới tạo", 1, None, "", 2, None, None, None),
        ("Quên mật khẩu đăng nhập Windows", 3, "Không đăng nhập được vào máy từ sáng nay.", "P2", "Đã đóng", 2, 2, "Đặt lại mật khẩu miền, yêu cầu đổi lại khi đăng nhập.", 122, 1, 5, "Nhanh gọn."),
        ("Màn hình bị nhấp nháy", 1, "Màn hình thỉnh thoảng nhấp nháy rồi tắt.", "P3", "Đã xử lý", 3, 2, "Thay cáp HDMI mới, màn hình chạy ổn định.", 49, 6, None, None),
        ("Tư vấn dùng họp trực tuyến Teams", 2, "Cần hướng dẫn chia sẻ màn hình khi họp với khách.", "P4", "Đã đóng", 1, 0, "Đã hướng dẫn trực tiếp và gửi tài liệu.", 242, 3, 4, "Hướng dẫn dễ hiểu."),
        ("Máy chiếu phòng họp không nhận tín hiệu", 1, "Cắm laptop nhưng máy chiếu báo không có tín hiệu.", "P2", "Đang xử lý", 2, 0, "", 3, None, None, None),
    ]
    # Quản lý IT phân công sau bao nhiêu phút, tùy mức ưu tiên
    ASSIGN_AFTER_MIN = {"P1": 6, "P2": 12, "P3": 20, "P4": 30}

    cur = now_dt()
    created_tickets = []
    for idx, item in enumerate(sample_tickets, 1):
        title, cat_idx, desc, pr, st, req_idx, asg_idx, note, ago_h, res_h, csat, csat_cmt = item
        req_user = employees[req_idx]
        asg_user = it_staff[asg_idx] if asg_idx is not None else None
        c_dt = cur - timedelta(hours=ago_h)
        sla_due = c_dt + timedelta(hours=SLA_HOURS[pr])

        first_resp = c_dt + timedelta(minutes=ASSIGN_AFTER_MIN[pr]) if asg_user else None
        resolved = c_dt + timedelta(hours=res_h) if st in ("Đã xử lý", "Đã đóng") else None
        closed = resolved + timedelta(hours=3) if st == "Đã đóng" else None
        u_dt = closed or resolved or first_resp or c_dt
        t = Ticket(
            ticket_code=f"IT-{idx:04d}",
            title=title,
            category_id=cat_map[DEFAULT_CATEGORIES[cat_idx]],
            department_id=req_user.department_id,
            description=desc,
            priority=pr,
            status=st,
            requester_id=req_user.id,
            assignee_id=asg_user.id if asg_user else None,
            resolution_note=note,
            sla_due_at=sla_due,
            sla_escalated=False,
            first_response_at=first_resp,
            resolved_at=resolved,
            closed_at=closed,
            csat_score=csat,
            csat_comment=csat_cmt,
            created_at=c_dt,
            updated_at=u_dt,
        )
        db.session.add(t)
        db.session.flush()
        created_tickets.append((t, req_user, asg_user, c_dt))

        def add_log(uid, action, old_v=None, new_v=None, nt=None, ts=c_dt):
            db.session.add(
                TicketLog(
                    ticket_id=t.id,
                    user_id=uid,
                    action=action,
                    old_value=old_v,
                    new_value=new_v,
                    note=nt or None,
                    created_at=ts,
                )
            )

        add_log(req_user.id, "Tạo phiếu", None, "Mới tạo", ts=c_dt)
        if asg_user:
            add_log(mgr.id, "Phân công", None, asg_user.full_name, ts=first_resp)
            add_log(asg_user.id, "Chuyển trạng thái", "Mới tạo", "Đang xử lý", ts=first_resp)
        if st in ("Đã xử lý", "Đã đóng") and asg_user:
            add_log(asg_user.id, "Chuyển trạng thái", "Đang xử lý", "Đã xử lý", note, ts=resolved)
        if st == "Đã đóng":
            add_log(req_user.id, "Chuyển trạng thái", "Đã xử lý", "Đã đóng", csat_cmt or "Đã xác nhận ổn", ts=closed)

    t3, req3, asg3, ts3 = created_tickets[2]
    db.session.add_all([
        TicketComment(
            ticket_id=t3.id,
            user_id=asg3.id,
            body="Chào anh Nam, em đã kiểm tra nguồn điện ổ cắm và đang mang bộ nguồn dự phòng xuống thay thử trong 15 phút nữa.",
            is_internal=False,
            created_at=ts3 + timedelta(minutes=20),
        ),
        TicketComment(
            ticket_id=t3.id,
            user_id=asg3.id,
            body="[Nội bộ] Nghi hỏng PSU Dell 260W, đã lấy 1 bộ trong kho IT tầng 3 để test.",
            is_internal=True,
            created_at=ts3 + timedelta(minutes=25),
        ),
    ])

    t12 = created_tickets[11][0]
    for target in (admin_u, mgr):
        db.session.add(
            Notification(
                user_id=target.id,
                ticket_id=t12.id,
                title=f"Phiếu mới {t12.ticket_code} (P2)",
                message=f"{t12.title} — đang chờ phân công xử lý.",
                level="warning",
                is_read=False,
                created_at=cur,
            )
        )

    db.session.commit()
