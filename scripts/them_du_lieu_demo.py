"""Thêm dữ liệu demo vào helpdesk.db đang dùng (KHÔNG sửa seed.py, không ảnh hưởng bộ test).

Thêm: 3 phòng ban, 3 danh mục, 12 nhân viên, 2 kỹ thuật viên và ~180 phiếu trải trong 90 ngày,
kèm lịch sử thao tác, bình luận qua lại, đánh giá hài lòng và vài thông báo.

Cách chạy (từ thư mục gốc dự án, nên tắt web trước):
    .venv/Scripts/python.exe scripts/them_du_lieu_demo.py

- Trước khi thêm, tự sao lưu CSDL thành helpdesk.backup.db (chép ngược lại nếu muốn quay về).
- Chạy lại lần hai: tự phát hiện đã thêm và bỏ qua, không nhân đôi.
- Dùng hạt giống ngẫu nhiên cố định nên kết quả giống nhau giữa các lần chạy trên cùng dữ liệu gốc.
- Mật khẩu mọi tài khoản mới: 123456
"""
import os
import random
import sqlite3
import sys
from datetime import timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from backend import create_app  # noqa: E402
from backend.constants import SLA_HOURS  # noqa: E402
from backend.extensions import db  # noqa: E402
from backend.models import (  # noqa: E402
    Category, Department, Notification, Ticket, TicketComment, TicketLog, User, hash_password, now_dt,
)

MARKER_USER = "nv5"          # có tài khoản này nghĩa là đã chạy script rồi
DAYS = 90
rnd = random.Random(20261207)

NEW_DEPTS = ["Phòng Marketing", "Phòng Kho vận – Logistics", "Phòng Sản xuất"]
NEW_CATS = ["Máy in & Thiết bị văn phòng", "Email & Cộng tác", "Bảo mật & Virus"]

# (username, họ tên, email, phòng ban)
NEW_EMPLOYEES = [
    ("nv5", "Trương Ngọc Ánh", "anh.tn", "Phòng Kế toán – Tài chính"),
    ("nv6", "Phan Thanh Tùng", "tung.pt", "Phòng Kinh doanh"),
    ("nv7", "Lý Hải Yến", "yen.lh", "Phòng Kinh doanh"),
    ("nv8", "Đỗ Quang Vinh", "vinh.dq", "Phòng Marketing"),
    ("nv9", "Mai Phương Thảo", "thao.mp", "Phòng Marketing"),
    ("nv10", "Châu Minh Trí", "tri.cm", "Phòng Kho vận – Logistics"),
    ("nv11", "Hồ Thị Ngân", "ngan.ht", "Phòng Kho vận – Logistics"),
    ("nv12", "Tạ Văn Lực", "luc.tv", "Phòng Sản xuất"),
    ("nv13", "Kiều Bảo Ngọc", "ngoc.kb", "Phòng Sản xuất"),
    ("nv14", "Vũ Hoàng Long", "long.vh", "Phòng Hành chính – Nhân sự"),
    ("nv15", "Dương Khánh Vy", "vy.dk", "Ban Giám đốc"),
    ("nv16", "La Gia Bảo", "bao.lg", "Phòng Kế toán – Tài chính"),
]
NEW_KTV = [("ktv4", "Nguyễn Hữu Phước", "phuoc.nh"), ("ktv5", "Đinh Thị Mai", "mai.dt")]

# Mẫu sự cố theo danh mục: (tiêu đề, mô tả, các mức ưu tiên hay gặp, ghi chú khắc phục)
T = {
    "Mạng & Kết nối": [
        ("Mất mạng cả phòng", "Cả phòng không vào được internet và mạng nội bộ.", "P1P2", "Thay cổng switch lỗi, khởi động lại thiết bị mạng tầng."),
        ("VPN không kết nối được khi làm việc tại nhà", "Kết nối VPN báo lỗi xác thực, không vào được máy chủ file.", "P2P3", "Cấp lại chứng chỉ VPN và cập nhật phần mềm FortiClient."),
        ("Wifi chập chờn ở khu vực họp", "Wifi lúc có lúc mất, họp online bị rớt.", "P3", "Đổi kênh phát và dời access point ra giữa phòng."),
        ("Không truy cập được ổ mạng dùng chung", "Ổ Z: báo không tìm thấy đường dẫn mạng.", "P2P3", "Ánh xạ lại ổ mạng và sửa lỗi DNS trên máy."),
        ("Mạng chậm khi tải tệp lớn", "Tải tệp lên máy chủ rất chậm, có lúc bị ngắt.", "P3P4", "Giới hạn băng thông cập nhật Windows, thay cáp mạng Cat6."),
        ("Cáp mạng bàn làm việc bị đứt", "Dây mạng bị kẹt ghế và đứt, máy không có mạng.", "P3", "Bấm lại đầu cáp mới và đi dây gọn dưới gầm bàn."),
    ],
    "Phần cứng & Thiết bị": [
        ("Laptop không lên nguồn", "Cắm sạc bật nguồn không có phản ứng.", "P2", "Thay adapter sạc mới, máy hoạt động bình thường."),
        ("Màn hình phụ không nhận tín hiệu", "Màn hình thứ hai báo No Signal.", "P3", "Thay cáp HDMI và cập nhật driver card màn hình."),
        ("Bàn phím bị liệt vài phím", "Phím A, S và Enter không gõ được.", "P4", "Cấp bàn phím mới từ kho IT."),
        ("Máy tính kêu to và nóng", "Quạt kêu to, máy nóng và tự tắt khi chạy lâu.", "P3", "Vệ sinh quạt, thay keo tản nhiệt CPU."),
        ("Cấp laptop cho nhân viên mới", "Nhân viên mới đi làm thứ Hai, cần máy đã cài sẵn phần mềm.", "P4", "Đã cài đặt và bàn giao laptop kèm biên bản."),
        ("Ổ cứng báo lỗi sắp hỏng", "Windows cảnh báo ổ cứng có lỗi, máy rất chậm.", "P2P3", "Sao lưu dữ liệu, thay SSD mới và cài lại máy."),
        ("Máy chiếu phòng họp mờ", "Hình chiếu mờ, màu bị ám vàng.", "P3P4", "Vệ sinh ống kính và thay bóng đèn máy chiếu."),
    ],
    "Phần mềm & Ứng dụng": [
        ("Phần mềm kế toán báo lỗi khi khóa sổ", "Chạy khóa sổ cuối kỳ báo lỗi và thoát.", "P1P2", "Cập nhật bản vá phần mềm và chạy lại bảo trì dữ liệu."),
        ("Excel bị treo khi mở tệp lớn", "Mở tệp báo cáo 30MB thì Excel không phản hồi.", "P3", "Cài Office 64-bit và tắt các add-in không cần thiết."),
        ("Cài phần mềm thiết kế cho phòng Marketing", "Cần cài Adobe Illustrator bản quyền công ty.", "P4", "Đã cài đặt và kích hoạt bản quyền."),
        ("Phần mềm CRM không lưu được đơn hàng", "Bấm Lưu báo lỗi kết nối cơ sở dữ liệu.", "P2", "Khởi động lại dịch vụ ứng dụng và tăng giới hạn kết nối."),
        ("Windows cập nhật bị lỗi giữa chừng", "Máy khởi động lại liên tục sau khi cập nhật.", "P2P3", "Gỡ bản cập nhật lỗi ở chế độ Safe Mode."),
        ("Không mở được tệp PDF có chữ ký số", "Tệp hóa đơn điện tử báo chữ ký không hợp lệ.", "P3P4", "Cài chứng thư gốc và cập nhật Foxit Reader."),
        ("Phần mềm quản lý kho chạy chậm", "Tra cứu tồn kho mất vài phút mới ra kết quả.", "P3", "Đánh lại chỉ mục cơ sở dữ liệu, tốc độ đã cải thiện."),
    ],
    "Tài khoản & Phân quyền": [
        ("Quên mật khẩu đăng nhập máy tính", "Không đăng nhập được vào máy từ sáng nay.", "P2", "Đặt lại mật khẩu miền, yêu cầu đổi khi đăng nhập."),
        ("Tài khoản bị khóa do nhập sai mật khẩu", "Nhập sai nhiều lần, tài khoản bị khóa.", "P2", "Mở khóa tài khoản và hướng dẫn đổi mật khẩu mạnh."),
        ("Xin quyền truy cập thư mục dự án", "Cần quyền đọc/ghi thư mục dự án quý 4.", "P3P4", "Đã thêm vào nhóm quyền tương ứng."),
        ("Tạo tài khoản cho nhân viên mới", "Cần tài khoản email, máy tính và phần mềm nội bộ.", "P4", "Đã tạo tài khoản và gửi thông tin qua quản lý trực tiếp."),
        ("Khóa tài khoản nhân viên nghỉ việc", "Nhân viên nghỉ từ hôm nay, cần khóa toàn bộ quyền truy cập.", "P3", "Đã khóa tài khoản, chuyển hộp thư cho quản lý."),
    ],
    "Máy in & Thiết bị văn phòng": [
        ("Máy in bị kẹt giấy liên tục", "In vài trang là kẹt giấy, báo lỗi Paper Jam.", "P3", "Thay bánh xe kéo giấy và vệ sinh khay."),
        ("Máy in không nhận lệnh in qua mạng", "Gửi lệnh in nhưng máy in không chạy.", "P3", "Cấp lại IP tĩnh cho máy in và cài lại driver."),
        ("Máy scan không gửi được tệp vào email", "Quét tài liệu xong không gửi email được.", "P3P4", "Cập nhật cấu hình SMTP trên máy scan."),
        ("Hết mực máy in tầng 3", "Bản in mờ, máy báo sắp hết mực.", "P4", "Đã thay hộp mực mới."),
        ("Điện thoại bàn không có tín hiệu", "Nhấc máy không có tiếng tút.", "P3", "Cấu hình lại tài khoản SIP trên điện thoại IP."),
    ],
    "Email & Cộng tác": [
        ("Outlook không nhận thư mới", "Từ hôm qua không nhận được email nào.", "P2P3", "Tạo lại profile Outlook, đồng bộ lại hộp thư."),
        ("Hộp thư bị đầy dung lượng", "Báo hộp thư đầy, không gửi được email.", "P3", "Bật lưu trữ trực tuyến và dọn thư cũ."),
        ("Không chia sẻ màn hình được trên Teams", "Bấm chia sẻ màn hình thì Teams bị treo.", "P3P4", "Cập nhật Teams và driver card màn hình."),
        ("Email gửi khách hàng bị vào thư rác", "Khách báo nhận email công ty trong mục Spam.", "P2P3", "Cấu hình lại bản ghi SPF/DKIM cho tên miền."),
        ("Lịch họp chung không đồng bộ", "Lịch phòng họp không hiển thị cuộc họp mới.", "P4", "Cấp lại quyền xem lịch và đồng bộ lại."),
    ],
    "Bảo mật & Virus": [
        ("Nghi máy bị nhiễm virus", "Máy tự mở trang quảng cáo, chạy rất chậm.", "P2", "Quét và gỡ phần mềm độc hại, đổi mật khẩu tài khoản."),
        ("Nhận email lừa đảo giả mạo ngân hàng", "Nhận email yêu cầu đăng nhập tài khoản ngân hàng.", "P2P3", "Chặn tên miền gửi, cảnh báo toàn công ty."),
        ("USB bị phần mềm diệt virus chặn", "Cắm USB của khách thì bị cảnh báo và chặn.", "P3P4", "Quét USB, xác nhận an toàn và hướng dẫn quy trình."),
        ("Phần mềm diệt virus hết hạn", "Biểu tượng diệt virus báo hết hạn bản quyền.", "P3", "Gia hạn bản quyền và cập nhật mẫu nhận diện mới."),
    ],
}
CAT_WEIGHT = {"Mạng & Kết nối": 18, "Phần cứng & Thiết bị": 20, "Phần mềm & Ứng dụng": 22, "Tài khoản & Phân quyền": 14,
              "Máy in & Thiết bị văn phòng": 12, "Email & Cộng tác": 10, "Bảo mật & Virus": 6}
FIRST_RESP_MIN = {"P1": 8, "P2": 18, "P3": 45, "P4": 120}

CSAT_CMT = {
    5: ["Xử lý rất nhanh, cảm ơn bộ phận IT!", "Hỗ trợ nhiệt tình, giải thích dễ hiểu.", "Tuyệt vời, máy chạy ổn định lại ngay.", "Rất hài lòng."],
    4: ["Ổn, chỉ hơi lâu một chút.", "Đã xử lý tốt.", "Hài lòng, mong phản hồi sớm hơn."],
    3: ["Xử lý được nhưng phải chờ khá lâu.", "Tạm ổn."],
    2: ["Chờ quá lâu, ảnh hưởng công việc.", "Lỗi tái diễn sau một ngày."],
}
KTV_FIRST = [
    "Chào {x}, em đã nhận phiếu và đang kiểm tra, khoảng 15 phút nữa em qua chỗ {x} nhé.",
    "Chào {x}, em đã tiếp nhận. {x} cho em xin thêm ảnh chụp thông báo lỗi được không ạ?",
    "Em đã nhận phiếu, đang kiểm tra từ xa qua UltraViewer, {x} để máy mở giúp em nhé.",
    "Chào {x}, em đang xử lý phiếu trước, khoảng 30 phút nữa em hỗ trợ {x} ngay.",
]
EMP_REPLY = [
    "Cảm ơn em, chị/anh đang ở chỗ ngồi, em qua lúc nào cũng được.",
    "Mình gửi ảnh chụp màn hình rồi nhé, lỗi hiện ngay khi mở chương trình.",
    "Ok em, máy đang bật sẵn rồi.",
    "Việc này hơi gấp vì chiều nay có báo cáo, em ưu tiên giúp nhé.",
]
KTV_INTERNAL = [
    "[Nội bộ] Lỗi lặp lại ở phòng này lần thứ 3 trong tháng, cần kiểm tra lại switch tầng.",
    "[Nội bộ] Đã đặt linh kiện thay thế, dự kiến giao trong 1–2 ngày.",
    "[Nội bộ] Nên bổ sung bài hướng dẫn vào Kho kiến thức cho lỗi này.",
]
KTV_DONE = [
    "Em đã xử lý xong, {x} kiểm tra lại giúp em. Nếu ổn {x} bấm xác nhận đóng phiếu nhé.",
    "Đã khắc phục xong ạ: {n}",
]


def backup(db_path: str) -> str:
    dst = os.path.join(os.path.dirname(db_path), "helpdesk.backup.db")
    src = sqlite3.connect(db_path)
    out = sqlite3.connect(dst)
    with out:
        src.backup(out)
    out.close()
    src.close()
    return dst


def pick_prio(spec: str) -> str:
    opts = [spec[i:i + 2] for i in range(0, len(spec), 2)]
    return rnd.choice(opts)


def main():
    app = create_app()
    with app.app_context():
        if User.query.filter_by(username=MARKER_USER).first():
            print("Dữ liệu demo đã được thêm trước đó – bỏ qua (không nhân đôi).")
            return
        uri = app.config["SQLALCHEMY_DATABASE_URI"]
        if uri.startswith("sqlite:///"):
            print("Đã sao lưu CSDL:", backup(uri[len("sqlite:///"):]))

        # --- Phòng ban, danh mục, người dùng ---
        for n in NEW_DEPTS:
            if not Department.query.filter_by(name=n).first():
                db.session.add(Department(name=n, is_active=True))
        for n in NEW_CATS:
            if not Category.query.filter_by(name=n).first():
                db.session.add(Category(name=n, is_active=True))
        db.session.flush()
        dept = {d.name: d for d in Department.query.all()}
        cat = {c.name: c for c in Category.query.all()}
        pwd = hash_password("123456")
        it_dept = dept["Bộ phận CNTT / IT"]
        for u, name, mail, dn in NEW_EMPLOYEES:
            db.session.add(User(username=u, password=pwd, full_name=name, email=f"{mail}@minhphat.vn",
                                role="employee", department_id=dept[dn].id, is_active=True))
        for u, name, mail in NEW_KTV:
            db.session.add(User(username=u, password=pwd, full_name=name, email=f"{mail}@minhphat.vn",
                                role="it_support", department_id=it_dept.id, is_active=True))
        db.session.flush()

        mgr = User.query.filter_by(role="manager").first()
        ktvs = User.query.filter_by(role="it_support", is_active=True).order_by(User.id).all()
        ktv_w = [5, 4, 4, 3, 3][:len(ktvs)] + [3] * max(0, len(ktvs) - 5)
        emps = User.query.filter_by(role="employee", is_active=True).all()

        # --- Lịch phát sinh phiếu: ngày thường nhiều, cuối tuần ít, 1 đợt sự cố mạng diện rộng ---
        cur = now_dt()
        spike_day = 34
        plan = []  # (thời điểm tạo, danh mục ép buộc hoặc None, ưu tiên ép buộc hoặc None)
        for d in range(DAYS, -1, -1):
            day = (cur - timedelta(days=d)).replace(hour=0, minute=0, second=0)
            weekend = day.weekday() >= 5
            n = rnd.choices([0, 1], [70, 30])[0] if weekend else rnd.choices([1, 2, 3, 4], [20, 40, 28, 12])[0]
            for _ in range(n):
                plan.append((day + timedelta(hours=rnd.uniform(7.8, 17.5)), None, None))
            if d == spike_day:
                for i in range(7):
                    plan.append((day + timedelta(hours=9, minutes=5 + i * 7), "Mạng & Kết nối", rnd.choice(["P1", "P2"])))
        plan = [p for p in plan if p[0] < cur - timedelta(minutes=20)]
        plan.sort(key=lambda p: p[0])

        cat_names = list(CAT_WEIGHT)
        stats = {"tickets": 0, "comments": 0, "logs": 0}
        for c_dt, force_cat, force_pr in plan:
            c_dt = c_dt.replace(microsecond=0)
            cname = force_cat or rnd.choices(cat_names, [CAT_WEIGHT[c] for c in cat_names])[0]
            title, desc, spec, note = rnd.choice(T[cname])
            if force_cat:
                title, desc, spec, note = T[cname][0]
            pr = force_pr or pick_prio(spec)
            req = rnd.choice(emps)
            asg = rnd.choices(ktvs, ktv_w)[0]
            age_h = (cur - c_dt).total_seconds() / 3600
            sla_h = SLA_HOURS[pr]
            sla_due = c_dt + timedelta(hours=sla_h)

            # Thời gian phản hồi và xử lý: ~85% đạt SLA, ~15% trễ
            first = c_dt + timedelta(minutes=FIRST_RESP_MIN[pr] * rnd.uniform(.4, 1.6))
            late = rnd.random() < .15
            res_h = sla_h * (rnd.uniform(1.1, 2.8) if late else rnd.uniform(.2, .95))
            resolved = c_dt + timedelta(hours=res_h)

            # Trạng thái theo tuổi phiếu
            if first > cur and rnd.random() < .9:
                status, asg, first, resolved = "Mới tạo", None, None, None
            elif age_h < 30 and rnd.random() < .4:
                status, asg, first, resolved = "Mới tạo", None, None, None
            elif resolved > cur or rnd.random() < (.55 if age_h < 24 else .35 if age_h < 72 else .2 if age_h < 120 else 0):
                status, resolved = "Đang xử lý", None
            elif age_h > 72 and rnd.random() < .015:
                status, resolved = "Đang xử lý", None   # phiếu tồn lâu: chờ linh kiện
            else:
                status = "Đã đóng" if (age_h > 48 and rnd.random() < .9) or (age_h > 8 and rnd.random() < .5) else "Đã xử lý"
            if first and first > cur:
                first = cur - timedelta(minutes=5)
            closed = None
            if status == "Đã đóng":
                closed = resolved + timedelta(hours=rnd.uniform(.5, 20))
                if closed > cur:
                    closed = cur - timedelta(minutes=10)
            csat = csat_cmt = None
            if status == "Đã đóng" and rnd.random() < .8:
                csat = rnd.choices([5, 4, 3, 2], [55, 30, 11, 4] if not late else [20, 40, 28, 12])[0]
                csat_cmt = rnd.choice(CSAT_CMT[csat]) if rnd.random() < .7 else None
            breached_open = status in ("Mới tạo", "Đang xử lý") and sla_due < cur
            breached_done = resolved is not None and resolved > sla_due

            t = Ticket(title=title, category_id=cat[cname].id, department_id=req.department_id, description=desc,
                       priority=pr, status=status, requester_id=req.id, assignee_id=asg.id if asg else None,
                       resolution_note=note if resolved else "", sla_due_at=sla_due,
                       sla_escalated=bool(breached_open or breached_done),
                       first_response_at=first, resolved_at=resolved, closed_at=closed,
                       csat_score=csat, csat_comment=csat_cmt, created_at=c_dt,
                       updated_at=closed or resolved or first or c_dt)
            db.session.add(t)
            db.session.flush()
            t.ticket_code = f"IT-{t.id:04d}"
            stats["tickets"] += 1

            def log(uid, action, old=None, new=None, nt=None, ts=c_dt):
                db.session.add(TicketLog(ticket_id=t.id, user_id=uid, action=action, old_value=old,
                                         new_value=new, note=nt, created_at=ts))
                stats["logs"] += 1

            def cmt(uid, body, ts, internal=False):
                db.session.add(TicketComment(ticket_id=t.id, user_id=uid, body=body, is_internal=internal, created_at=ts))
                stats["comments"] += 1

            log(req.id, "Tạo phiếu", None, "Mới tạo")
            if asg:
                log(mgr.id, "Phân công", None, asg.full_name, ts=first)
                log(asg.id, "Chuyển trạng thái", "Mới tạo", "Đang xử lý", ts=first)
                # Bình luận qua lại (1–4)
                end = resolved or cur
                span = max(60, (end - first).total_seconds())
                xname = req.full_name.split()[-1]
                ts = first + timedelta(seconds=span * rnd.uniform(.05, .2))
                cmt(asg.id, rnd.choice(KTV_FIRST).format(x=xname), ts)
                if rnd.random() < .6:
                    cmt(req.id, rnd.choice(EMP_REPLY), ts + timedelta(seconds=span * rnd.uniform(.05, .2)))
                if rnd.random() < .25:
                    cmt(asg.id, rnd.choice(KTV_INTERNAL), ts + timedelta(seconds=span * rnd.uniform(.25, .5)), True)
                if resolved and rnd.random() < .55:
                    done = rnd.choice(KTV_DONE).format(x=xname, n=note[0].lower() + note[1:])
                    cmt(asg.id, done, resolved - timedelta(minutes=2))
            if (breached_open or breached_done) and mgr:
                log(mgr.id, "Cảnh báo quá hạn SLA", pr, f"Hạn SLA: {sla_due:%Y-%m-%d %H:%M}",
                    "Hệ thống tự động leo thang cảnh báo đến Quản lý IT.", ts=min(sla_due, cur))
            if resolved:
                log(asg.id, "Chuyển trạng thái", "Đang xử lý", "Đã xử lý", note, ts=resolved)
            if closed:
                log(req.id, "Chuyển trạng thái", "Đã xử lý", "Đã đóng", csat_cmt or "Đã xác nhận ổn", ts=closed)

            # Thông báo cho phiếu gần đây (2 ngày)
            if age_h < 48:
                lvl = "danger" if pr == "P1" else "warning" if pr == "P2" else "info"
                db.session.add(Notification(user_id=mgr.id, ticket_id=t.id, title=f"Phiếu mới {t.ticket_code} ({pr})",
                                            message=f"{t.title} — {req.full_name}, {req.department}.", level=lvl,
                                            is_read=age_h > 20, created_at=c_dt))
                if asg:
                    db.session.add(Notification(user_id=asg.id, ticket_id=t.id, title=f"Bạn được giao {t.ticket_code}",
                                                message=t.title, level=lvl, is_read=age_h > 20, created_at=first))

        db.session.commit()
        by_status = dict(db.session.query(Ticket.status, db.func.count()).group_by(Ticket.status).all())
        print(f"Đã thêm {stats['tickets']} phiếu, {stats['comments']} bình luận, {stats['logs']} dòng lịch sử, "
              f"{len(NEW_EMPLOYEES)} nhân viên, {len(NEW_KTV)} kỹ thuật viên.")
        print("Tổng phiếu theo trạng thái:", by_status)
        print("Mật khẩu tài khoản mới: 123456 (nv5…nv16, ktv4, ktv5)")


if __name__ == "__main__":
    main()
