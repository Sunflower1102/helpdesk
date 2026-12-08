"""Bộ kiểm thử tự động IT Helpdesk (bản gộp) – TC01–TC30 + kiểm tra L01, chống dò mật khẩu, dữ liệu mẫu, 404, chạy offline.

Cách chạy (từ thư mục gốc dự án, đã cài requirements.txt):   python tests/test_tu_dong.py
Kịch bản tự sao chép mã nguồn sang thư mục tạm và tạo CSDL mới (không đọc .env),
nên KHÔNG làm thay đổi helpdesk.db, uploads/ hay cấu hình đang dùng để demo.
Lần chạy mất khoảng 20–40 giây do băm mật khẩu pbkdf2.
"""
import io
import os
import re
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = tempfile.mkdtemp(prefix="helpdesk_test_")
for name in ("app.py",):
    shutil.copy(os.path.join(ROOT, name), WORK)
for sub in ("backend", "frontend", "migrations"):
    shutil.copytree(os.path.join(ROOT, sub), os.path.join(WORK, sub),
                    ignore=shutil.ignore_patterns("__pycache__"))
for k in ("DATABASE_URL", "SECRET_KEY", "SHOW_DEMO_ACCOUNTS", "SMTP_HOST", "TEAMS_WEBHOOK_URL", "SLACK_WEBHOOK_URL"):
    os.environ.pop(k, None)
sys.path.insert(0, WORK)
os.chdir(WORK)

from backend import create_app  # noqa: E402
from backend.config import Config  # noqa: E402
from backend.extensions import db  # noqa: E402
from backend.models import Notification, Ticket, TicketLog, User  # noqa: E402


class TestConfig(Config):
    WTF_CSRF_ENABLED = False       # các test nghiệp vụ; riêng TC18 kiểm tra CSRF bằng app bật CSRF
    SHOW_DEMO_ACCOUNTS = True


app = create_app(TestConfig)       # LẦN CHẠY ĐẦU TIÊN trên CSDL trống
c = app.test_client()
results = []


def check(code, name, cond, detail=""):
    results.append((code, name, bool(cond), str(detail)))


def H(r):
    return r.get_data(as_text=True)


def login(u, pw="123456"):
    c.post("/logout")
    return c.post("/login", data={"username": u, "password": pw}, follow_redirects=True)


def post(url, data, **kw):
    return c.post(url, data=data, follow_redirects=True, **kw)


def T(tid):
    with app.app_context():
        return db.session.get(Ticket, tid)


def q(fn):
    with app.app_context():
        return fn()


def uid(username):
    return q(lambda: User.query.filter_by(username=username).first().id)


def codes(html):
    return re.findall(r'class="code"[^>]*>(IT-\d+)<', html)


# ---------- Khởi tạo ----------
check("SEED", "Lần chạy đầu đã có dữ liệu mẫu (9 tài khoản, 16 phiếu)",
      q(lambda: (User.query.count(), Ticket.query.count())) == (9, 16), q(lambda: (User.query.count(), Ticket.query.count())))
pw = q(lambda: User.query.filter_by(username="nv1").first().password)
check("L01", "Mật khẩu băm bằng pbkdf2:sha256", pw.startswith("pbkdf2:sha256"), pw[:14])

# ---------- Luồng chính (kịch bản IT-0017) ----------
r = login("nv1")
check("TC01", "Đăng nhập đúng", "Phiếu của tôi" in H(r))
r = login("nv1", "sai")
check("TC02", "Đăng nhập sai mật khẩu", "Sai tên đăng nhập" in H(r))
login("nv1")
r = post("/tickets/new", {"title": "Máy in tầng 2 không in được", "category": "Phần cứng & Thiết bị",
                          "priority": "P4", "description": "Bấm in nhưng máy in không nhận lệnh."})
t = T(17)
check("TC03", "Tạo phiếu đủ thông tin", t and t.ticket_code == "IT-0017" and t.status == "Mới tạo"
      and (t.sla_due_at - t.created_at).total_seconds() == 24 * 3600, t.ticket_code if t else None)
n0 = q(lambda: Ticket.query.count())
r = post("/tickets/new", {"title": "x", "category": "Mạng & Kết nối", "priority": "P3", "description": "  "})
check("TC04", "Tạo phiếu thiếu mô tả", q(lambda: Ticket.query.count()) == n0 and "Vui lòng nhập đủ" in H(r))
r = c.get("/tickets/3")
check("TC05", "Nhân viên xem phiếu của người khác", r.status_code == 403, r.status_code)

login("quanly")
r = post("/tickets/17/action", {"action": "assign", "assignee_id": str(uid("ktv2"))})
t = T(17)
check("TC06", "Quản lý phân công", t.status == "Đang xử lý" and t.assignee_id == uid("ktv2") and "Đã giao phiếu" in H(r))
r = post("/tickets/17/action", {"action": "priority", "priority": "P3", "note": "Máy in là thiết bị dùng chung"})
t = T(17)
lg = q(lambda: TicketLog.query.filter_by(ticket_id=17, action="Điều chỉnh mức ưu tiên").first())
check("TC11", "Điều chỉnh mức ưu tiên + tính lại hạn SLA", t.priority == "P3" and lg and lg.old_value == "P4"
      and (t.sla_due_at - t.created_at).total_seconds() == 8 * 3600)

login("ktv2")
r = post("/tickets/17/action", {"action": "resolve", "note": "  "})
check("TC07", "Hoàn tất thiếu ghi chú", T(17).status == "Đang xử lý" and "Cần nhập ghi chú" in H(r))
r = post("/tickets/17/action", {"action": "resolve", "note": "Gỡ kẹt giấy, cài lại driver máy in."})
check("TC08", "Hoàn tất có ghi chú", T(17).status == "Đã xử lý" and "Gỡ kẹt giấy" in H(r))
n_logs = q(lambda: TicketLog.query.filter_by(ticket_id=17).count())
check("4.2.3", "Lịch sử IT-0017 có đủ 5 sự kiện", n_logs == 5, f"{n_logs} sự kiện")

login("nv1")
r = post("/tickets/17/action", {"action": "close", "csat_score": "5", "note": "Đã in được"})
t = T(17)
check("TC09", "Nhân viên đóng phiếu + chấm CSAT", t.status == "Đã đóng" and t.csat_score == 5)

login("nv3")
r = post("/tickets/9/action", {"action": "close"})
check("TC10", "Nhảy cóc trạng thái bị chặn", T(9).status == "Mới tạo" and "không hợp lệ" in H(r))
r = c.get("/dashboard")
check("TC12", "Nhân viên mở Dashboard", r.status_code == 403, r.status_code)

login("quanly")
r = c.get("/tickets?status=Đang xử lý&priority=P2")
check("TC13", "Lọc theo trạng thái + ưu tiên", sorted(codes(H(r))) == ["IT-0003", "IT-0016"], ", ".join(codes(H(r))))

# ---------- SLA ----------
r = c.get("/tickets?quick=breached")
check("TC14", "Tab Quá hạn SLA", sorted(codes(H(r))) == ["IT-0003", "IT-0011"] and "Quá hạn" in H(r), ", ".join(codes(H(r))))
r = c.get("/dashboard")
check("TC15", "Dashboard: % đạt SLA chỉ tính phiếu đã xử lý xong (9/10 = 90%)", r.status_code == 200 and "90.0%" in H(r))
r = c.get("/tickets/5")
check("TC16", "Phiếu xử lý trễ hiện 'Trễ SLA'", "Trễ SLA" in H(r))
esc = q(lambda: sorted(t.ticket_id for t in TicketLog.query.filter_by(action="Cảnh báo quá hạn SLA").all()))
c.get("/tickets")
esc2 = q(lambda: TicketLog.query.filter_by(action="Cảnh báo quá hạn SLA").count())
check("TC30", "Leo thang SLA đúng 2 phiếu quá hạn, không lặp lại", esc == [3, 11] and esc2 == 2, esc)

# ---------- Dữ liệu không hợp lệ ----------
login("nv2")
n0 = q(lambda: Ticket.query.count())
r = post("/tickets/new", {"title": "a", "category": "Mạng & Kết nối", "description": "b"})
r2 = c.get("/tickets/new")
# Form mới dùng 4 nút radio name="priority": phải có đủ 4 mức và KHÔNG mức nào được chọn sẵn
prio_radios = re.findall(r'<input[^>]*name="priority"[^>]*>', H(r2))
check("TC17", "Gửi phiếu không chọn mức ưu tiên", "Vui lòng nhập đủ" in H(r)
      and q(lambda: Ticket.query.count()) == n0
      and len(prio_radios) == 4 and not any("checked" in x for x in prio_radios))

login("quanly")
r = post("/tickets/10/action", {"action": "assign", "assignee_id": "abc"})
check("TC19", "Mã kỹ thuật viên không hợp lệ", r.status_code == 200 and "Vui lòng chọn kỹ thuật viên" in H(r))
p = T(10).priority
r = post("/tickets/10/action", {"action": "priority", "priority": p})
check("TC20", "Lưu mức ưu tiên không đổi", "Mức ưu tiên không thay đổi" in H(r)
      and q(lambda: TicketLog.query.filter_by(ticket_id=10, action="Điều chỉnh mức ưu tiên").count()) == 0)

login("nv4")
post("/tickets/7/action", {"action": "reopen", "note": ""})
ok1 = T(7).status == "Đã xử lý"
post("/tickets/7/action", {"action": "reopen", "note": "Outlook vẫn chưa nhận thư"})
check("TC21", "Xử lý lại: thiếu lý do bị chặn, có lý do thì về Đang xử lý", ok1 and T(7).status == "Đang xử lý")

login("ktv1")
r = c.post("/tickets/3/action", data={"action": "resolve", "note": "x"})
check("TC22", "Kỹ thuật viên thao tác phiếu của người khác", r.status_code == 403 and T(3).status == "Đang xử lý")
r = c.get("/tickets/9")
check("TC23", "KTV thấy nút Nhận việc, không thấy Phân công / Điều chỉnh ưu tiên",
      "Nhận việc này" in H(r) and "Phân công và bắt đầu" not in H(r) and "Lưu mức ưu tiên" not in H(r))

# ---------- Chức năng mở rộng ----------
r = post("/tickets/9/comments", {"body": "Kho còn 2 bộ chuột phím Logitech", "is_internal": "1"})
login("nv3")
r = c.get("/tickets/9")
check("TC24", "Nhân viên không thấy ghi chú nội bộ IT", r.status_code == 200 and "Kho còn 2 bộ" not in H(r))

login("nv1")
r = post("/tickets/1/attachments", {"attachments": (io.BytesIO(b"<script>alert(1)</script>"), "x.html")},
         content_type="multipart/form-data")
bad = "không thuộc định dạng" in H(r)
png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
r = post("/tickets/1/attachments", {"attachments": (io.BytesIO(png), "loi.png")}, content_type="multipart/form-data")
aid = q(lambda: __import__("backend.models", fromlist=["Attachment"]).Attachment.query.filter_by(ticket_id=1).first())
own = c.get(f"/tickets/1/attachments/{aid.id}").status_code if aid else None
login("nv2")
other = c.get(f"/tickets/1/attachments/{aid.id}").status_code if aid else None
check("TC25", "Đính kèm: chặn .html, nhận .png, người khác không tải được", bad and own == 200 and other == 403, (own, other))

login("quanly")
post("/tickets/2/action", {"action": "close", "csat_score": "1"})
t = T(2)
check("TC26", "Quản lý đóng hộ không được chấm CSAT", t.status == "Đã đóng" and t.csat_score is None)

r = c.get("/admin/")
forbid = r.status_code
login("admin", "Admin@123")
r = c.get("/admin/")
post("/admin/users/create", {"username": "nv5", "full_name": "Lý Thu Trang", "email": "", "role": "employee",
                             "department": "Phòng Kinh doanh", "password": "matkhau1"})
new_pw = q(lambda: User.query.filter_by(username="nv5").first().password)
r2 = login("nv5", "matkhau1")
check("TC27", "Admin tạo tài khoản (pbkdf2), quản lý không vào được /admin",
      forbid == 403 and new_pw.startswith("pbkdf2:sha256") and "Phiếu của tôi" in H(r2), forbid)

login("quanly")
ex = [(u, c.get(u)) for u in ("/dashboard/export.csv", "/dashboard/export.xlsx", "/dashboard/export.pdf")]
check("TC28", "Xuất báo cáo CSV / Excel / PDF", all(r.status_code == 200 and len(r.data) > 500 for _, r in ex),
      [r.mimetype.split("/")[-1][:12] for _, r in ex])
n_ktv2 = q(lambda: Notification.query.filter_by(user_id=uid("ktv2")).count())
login("ktv2")
r = c.get("/notifications/")
check("TC29", "Thông báo cho KTV khi được phân công", n_ktv2 >= 1 and r.status_code == 200 and "IT-0017" in H(r), n_ktv2)

# ---------- Bảo mật, giao diện ----------
class CsrfConfig(Config):
    WTF_CSRF_ENABLED = True


app_csrf = create_app(CsrfConfig)
r = app_csrf.test_client().post("/login", data={"username": "nv1", "password": "123456"})
check("TC18", "Form thiếu mã CSRF bị từ chối", r.status_code == 400, r.status_code)
c.post("/logout")
r = c.get("/login")
check("DEMO", "Nút tài khoản demo hiện khi SHOW_DEMO_ACCOUNTS=true", 'data-u="admin"' in H(r))
r = app_csrf.test_client().get("/login")
check("DEMO2", "Mặc định (không có .env) không hiện tài khoản demo", 'data-u="admin"' not in H(r))
login("quanly")
r = c.get("/tickets/999")
check("404", "Phiếu không tồn tại", r.status_code == 404)
ext = [u for u in ("/tickets", "/tickets/new", "/tickets/1", "/dashboard", "/notifications/")
       if re.search(r'(src|href)="https?://', H(c.get(u)))]
c.post("/logout")
if re.search(r'(src|href)="https?://', H(c.get("/login"))):
    ext.append("/login")
check("OFF", "Không trang nào tải tài nguyên từ internet", not ext, ", ".join(ext))

# ---------- Tính năng giao diện mới ----------
import json  # noqa: E402

login("nv1")
r = c.get("/kb/suggest?q=" + "may in khong in duoc")
titles = [a["title"] for a in json.loads(H(r))]
check("KB1", "Gợi ý Kho kiến thức không phân biệt dấu", r.status_code == 200 and titles and "Máy in" in titles[0], titles[:1])
r = c.get("/kb/suggest?q=ab")
check("KB2", "Từ khóa quá ngắn không gợi ý", json.loads(H(r)) == [])
r = c.get("/kb/")
check("KB3", "Nhân viên xem được Kho kiến thức, không thấy nút thêm bài", r.status_code == 200
      and "Thêm bài viết" not in H(r) and c.get("/kb/new").status_code == 403)
check("BRD1", "Nhân viên không vào được bảng Kanban", c.get("/board").status_code == 403)
r = c.get("/tickets/go?code=máy in")
check("GO1", "Tìm nhanh bằng từ khóa chuyển sang danh sách phiếu", r.status_code == 302 and "/tickets?q=" in r.headers["Location"])

login("ktv1")
r = c.get("/board")
check("BRD2", "Kỹ thuật viên mở được bảng Kanban (4 cột)", r.status_code == 200 and H(r).count('class="col"') == 4)
with app.test_request_context():
    from backend.blueprints.tickets import board_moves  # noqa: E402
    ktv = q(lambda: User.query.filter_by(username="ktv1").first())
    new_unassigned = q(lambda: Ticket.query.filter_by(status="Mới tạo", assignee_id=None).first())
    moves = q(lambda: board_moves(db.session.get(User, ktv.id), db.session.get(Ticket, new_unassigned.id))) if new_unassigned else []
check("BRD3", "Kéo thả chỉ cho phép thao tác hợp lệ (KTV: nhận việc)", moves == [["Đang xử lý", "take"]], moves)
tid_open = q(lambda: Ticket.query.filter(Ticket.assignee_id == uid("ktv1"), Ticket.status == "Đang xử lý").first().id)
r = c.post(f"/tickets/{tid_open}/action", data={"action": "resolve", "note": "Đã thay cáp", "back": "board"})
check("BRD4", "Thao tác từ Kanban quay về bảng và cập nhật trạng thái",
      r.status_code == 302 and r.headers["Location"].endswith("/board") and T(tid_open).status == "Đã xử lý")
code = T(tid_open).ticket_code
r = c.get(f"/tickets/go?code={int(code[3:])}")
check("GO2", "Tìm nhanh bằng số phiếu mở thẳng trang chi tiết", r.status_code == 302 and r.headers["Location"].endswith(f"/tickets/{tid_open}"))
r = c.get(f"/tickets/{tid_open}")
check("UI1", "Trang chi tiết có thanh tiến trình và đồng hồ SLA", 'class="stepper"' in H(r) and 'class="sla-clock' in H(r)
      and 'aria-current="step"' in H(r))

login("quanly")
r = c.get("/dashboard")
check("UI2", "Thống kê có bản đồ nhiệt và thẻ số liệu bấm được", 'class="heat"' in H(r) and 'quick=breached' in H(r))
r = c.get("/tickets")
check("UI3", "Liên kết bỏ qua + menu đánh dấu trang hiện tại", 'class="skip-link"' in H(r) and 'aria-current="page"' in H(r))

# ---------- Chống dò mật khẩu ----------
c.post("/logout")
for _ in range(4):
    r = c.post("/login", data={"username": "nv3", "password": "sai-mat-khau"}, follow_redirects=True)
warn = "Còn 1 lần thử" in H(r)
c.post("/login", data={"username": "nv3", "password": "sai-mat-khau"})
r = login("nv3")                                     # mật khẩu ĐÚNG nhưng đang khóa tạm
check("SEC1", "Sai mật khẩu 5 lần: cảnh báo trước, khóa tạm 15 phút kể cả khi nhập đúng",
      warn and "tạm khóa" in H(r) and "Phiếu của tôi" not in H(r)
      and q(lambda: User.query.filter_by(username="nv3").first().lock_minutes_left()) == 15)
login("admin", "Admin@123")
r = c.get("/admin/")
shown = "Tạm khóa 15 phút" in H(r)
post(f"/admin/users/{uid('nv3')}/unlock", {})
r = login("nv3")
check("SEC2", "Admin thấy trạng thái Tạm khóa và gỡ khóa được, sau đó đăng nhập bình thường",
      shown and "Phiếu của tôi" in H(r)
      and q(lambda: User.query.filter_by(username="nv3").first().locked_until) is None)

# CSDL từ phiên bản cũ (chưa có 2 cột chống dò mật khẩu): khởi động lại phải tự thêm cột, giữ dữ liệu
import sqlite3  # noqa: E402
with app.app_context():
    db_file = db.engine.url.database
    db.engine.dispose()
con = sqlite3.connect(db_file)
con.execute("ALTER TABLE users DROP COLUMN locked_until")
con.execute("ALTER TABLE users DROP COLUMN failed_logins")
con.commit(); con.close()
n_t = None
app = create_app(TestConfig)
c = app.test_client()
with app.app_context():
    cols = {r[1] for r in db.session.execute(db.text("PRAGMA table_info(users)"))}
    n_t = Ticket.query.count()
r = login("nv1")
check("SEC3", "CSDL bản cũ tự được thêm cột khi khởi động, dữ liệu giữ nguyên",
      {"failed_logins", "locked_until"} <= cols and n_t >= 17 and "Phiếu của tôi" in H(r), n_t)

w = max(len(n) for _, n, _, _ in results)
for code, name, ok, det in results:
    print(f"{'ĐẠT ' if ok else 'LỖI '} {code:5} {name:{w}}  {det}")
print(f"\n{sum(r[2] for r in results)}/{len(results)} đạt")
os.chdir(ROOT)
shutil.rmtree(WORK, ignore_errors=True)
sys.exit(0 if all(r[2] for r in results) else 1)
