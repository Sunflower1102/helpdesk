# IT Helpdesk – Công ty TNHH TM & DV Minh Phát

Hệ thống quản lý yêu cầu hỗ trợ CNTT nội bộ (IT Helpdesk) chuẩn doanh nghiệp, xây dựng bằng **Python Flask** theo kiến trúc tách biệt `backend/` – `frontend/`, sử dụng **SQLAlchemy ORM + Alembic (`Flask-Migrate`)**, bảo vệ **CSRF (`Flask-WTF`)**, đếm ngược & leo thang **SLA tự động**, thông báo đa kênh (**In-app + Email SMTP + Teams/Slack**), đánh giá hài lòng **CSAT**, **Kho kiến thức**, **bảng Kanban** kéo thả và xuất báo cáo **Excel / PDF / CSV**.

> Đồ án nhóm **DOANHNGHIEP03** · Lớp **14DHKHDL02**

---

## 1. Tính năng nổi bật

- **Phân quyền 4 vai trò rõ ràng:**
  - **Quản trị hệ thống (`admin`):** Toàn quyền quản trị tài khoản, phòng ban, danh mục sự cố (`/admin`), xem thống kê (`/dashboard`), điều phối và xử lý mọi phiếu.
  - **Quản lý IT (`manager`):** Xem toàn bộ phiếu, phân công / đổi kỹ thuật viên, điều chỉnh mức ưu tiên (tự động tính lại hạn SLA), xem thống kê & xuất báo cáo Excel/PDF/CSV.
  - **Kỹ thuật viên IT (`it_support`):** Xem phiếu được giao & phiếu chưa phân công, tự nhận việc, trao đổi công khai hoặc ghi chú nội bộ IT, cập nhật ghi chú khắc phục.
  - **Nhân viên (`employee`):** Tạo phiếu mới kèm ảnh chụp lỗi / tài liệu (tối đa 5 MB), theo dõi tiến độ SLA, bình luận, xác nhận đóng phiếu + đánh giá **CSAT (1–5 sao)** hoặc yêu cầu xử lý lại.
- **Đếm ngược & Leo thang SLA tự động:** Tính hạn xử lý theo `P1` (2 giờ), `P2` (4 giờ), `P3` (8 giờ), `P4` (24 giờ), hiển thị nhãn ghi đầy đủ chữ (vd: *Còn 6 giờ 20 phút*) tự cập nhật trên trang, đồng hồ đếm ngược ở trang chi tiết và tự động cảnh báo Quản lý IT khi quá hạn (hệ thống kiểm tra mỗi khi có người mở danh sách phiếu hoặc trang Thống kê). Nếu Quản lý IT đổi mức ưu tiên, hạn SLA được tính lại theo mức mới.
- **Một nguồn quy tắc duy nhất:** ma trận chuyển trạng thái theo vai trò nằm trong hàm `allowed_actions()` (`backend/blueprints/tickets.py`); giao diện dùng hàm này để hiện nút, máy chủ dùng chính hàm này để kiểm tra thao tác.
- **Chống dò mật khẩu:** nhập sai mật khẩu 5 lần liên tiếp thì tài khoản bị **tạm khóa 15 phút** (từ lần sai thứ 3 có cảnh báo số lần còn lại); Quản trị hệ thống thấy trạng thái *Tạm khóa* và gỡ khóa được ngay. Số lần và thời gian khóa đổi được qua `LOGIN_MAX_ATTEMPTS`, `LOGIN_LOCK_MINUTES` trong `.env`.
- **Kiểm thử tự động:** `tests/test_tu_dong.py` – 52 mục kiểm tra (TC01–TC30 và các kiểm tra bổ sung).
- **Thông báo đa kênh:** Trung tâm thông báo nội bộ (`/notifications`) kèm chuông đỏ; hỗ trợ gửi **Email SMTP** và webhook **Microsoft Teams / Slack** ở luồng nền.
- **Thống kê tổng quan (`/dashboard`):** 3 thẻ nổi bật (% đạt SLA so với mục tiêu 85%, phiếu quá hạn, phiếu chờ phân công) và 5 thẻ số liệu (gồm **MTTR**, **FRT**, **CSAT**), 6 biểu đồ tương tác (nhấn để lọc phiếu), bản đồ nhiệt giờ phát sinh sự cố, bảng xếp hạng kỹ thuật viên, bộ lọc 7/14/30 ngày và xuất báo cáo **Excel (`.xlsx`)**, **PDF (`.pdf`)**, **CSV (`.csv`)**.
- **Kho kiến thức (`/kb/`):** bài hướng dẫn tự xử lý sự cố thường gặp; khi nhân viên gõ tiêu đề phiếu, hệ thống gợi ý bài liên quan (không phân biệt dấu). Bộ phận IT thêm / sửa bài.
- **Bảng Kanban (`/board`):** 4 cột theo trạng thái, kéo thả thẻ để chuyển trạng thái (chỉ các bước hợp lệ với vai trò). Dành cho Quản trị, Quản lý IT, Kỹ thuật viên.
- **Giao diện:** thanh bên thu gọn được (**Ctrl+B**), menu tài khoản gọn (đổi mật khẩu, đăng xuất), **Tìm nhanh (Ctrl+K)** theo mã phiếu hoặc từ khóa, bảng danh sách có thanh cuộn ngang phía trên và cột mã phiếu cố định, trang đăng nhập có hiệu ứng tên lửa chạy theo tiến độ đăng nhập. Hiệu ứng tự tắt khi máy bật chế độ giảm chuyển động.
- **Dữ liệu demo phong phú:** `scripts/them_du_lieu_demo.py` nạp thêm khoảng 170 phiếu trong 90 ngày (kèm bình luận, lịch sử, CSAT) để trình bày Thống kê, Kanban.
- **Hoạt động hoàn toàn nội bộ (không phụ thuộc CDN):** Bootstrap 5.3.3, Bootstrap Icons 1.11.3, Chart.js 4.4.3 và font Be Vietnam Pro đều được tự host trong `frontend/static/vendor/`.

---

## 2. Cấu trúc thư mục dự án

```text
helpdesk/
├── app.py                        # Điểm khởi chạy ứng dụng Flask
├── requirements.txt              # Danh sách thư viện Python
├── .env.example                  # File cấu hình mẫu (sao chép thành .env)
├── backend/                      # Toàn bộ logic phía máy chủ
│   ├── __init__.py               # App Factory (create_app), error handlers, filters
│   ├── config.py                 # Đọc cấu hình từ .env (DB, Session, SMTP, Webhook)
│   ├── constants.py              # Trạng thái, SLA, phân quyền, định dạng file
│   ├── extensions.py             # SQLAlchemy, Migrate, CSRF, SQLite WAL & FK pragma
│   ├── models.py                 # 9 bảng ORM chuẩn 3NF + CheckConstraint + Composite Index
│   ├── seed.py                   # Dữ liệu mẫu (9 tài khoản, 16 phiếu)
│   ├── blueprints/               # auth.py, tickets.py (kèm Kanban, tìm nhanh), dashboard.py, admin.py, notifications.py, kb.py
│   └── services/                 # sla.py, notifications.py, reports.py (Excel/PDF), kb.py (tìm & gợi ý bài)
├── frontend/                     # Toàn bộ giao diện người dùng
│   ├── templates/                # Giao diện Jinja2 (HTML)
│   └── static/                   # style.css, ui.js, ui-extra.js, login-fx.js & thư viện vendor tự host
├── migrations/                   # Lịch sử migration cơ sở dữ liệu (Alembic)
├── scripts/them_du_lieu_demo.py  # Nạp thêm dữ liệu demo (~170 phiếu, 90 ngày)
├── tests/test_tu_dong.py         # Kiểm thử tự động (chạy trên bản sao, không đụng CSDL demo)
├── HUONG_DAN.md                  # Hướng dẫn sử dụng theo vai trò & kịch bản demo
└── report/                       # Báo cáo chức năng & 15 ảnh chụp màn hình các vai trò
```

---

## 3. Hướng dẫn chi tiết cách cài đặt và chạy dự án

### Bước 1: Yêu cầu môi trường
- **Python 3.9+** (khuyến nghị **Python 3.12**)
- **Git** (nếu tải mã nguồn từ GitHub)

### Bước 2: Tải mã nguồn (nếu chưa có trên máy)
```powershell
git clone https://github.com/Sunflower1102/helpdesk.git
cd helpdesk
```

### Bước 3: Tạo và kích hoạt môi trường ảo (`.venv`)
```powershell
python -m venv .venv
```

Kích hoạt môi trường ảo tương ứng với terminal bạn đang dùng:

- **PowerShell (Windows / VS Code):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
  *(Nếu PowerShell báo lỗi chặn script, chạy lệnh sau 1 lần rồi kích hoạt lại)*:
  ```powershell
  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
  ```
- **Command Prompt (CMD):**
  ```cmd
  .venv\Scripts\activate.bat
  ```
- **Git Bash (Windows):**
  ```bash
  source .venv/Scripts/activate
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

> Khi kích hoạt thành công, đầu dòng lệnh sẽ hiển thị `(.venv)`.

### Bước 4: Cài đặt thư viện
```powershell
pip install -r requirements.txt
```

### Bước 5: Tạo file cấu hình `.env`
Sao chép file mẫu `.env.example` thành `.env`:

- **PowerShell:**
  ```powershell
  Copy-Item .env.example .env
  ```
- **CMD:**
  ```cmd
  copy .env.example .env
  ```
- **Git Bash / Linux / macOS:**
  ```bash
  cp .env.example .env
  ```

Mở `.env` và chỉnh sửa theo nhu cầu (mặc định chạy sẵn với SQLite cục bộ):
```env
SECRET_KEY=doi-thanh-chuoi-bi-mat-bat-ky
FLASK_DEBUG=true
PORT=5000
DATABASE_URL=sqlite:///helpdesk.db
SESSION_COOKIE_SECURE=false
SHOW_DEMO_ACCOUNTS=true    # hiện nút điền nhanh tài khoản demo ở trang đăng nhập (đặt false khi triển khai thật)
```
> Nếu không có file `.env`, ứng dụng vẫn chạy với SQLite và một `SECRET_KEY` ngẫu nhiên (đăng nhập sẽ mất khi khởi động lại server), nút tài khoản demo bị ẩn.

### Bước 6: Khởi tạo cơ sở dữ liệu bằng Alembic Migration (khuyến nghị)
```powershell
flask --app app db upgrade
```
*(Lệnh này tạo đủ 9 bảng chuẩn 3NF, khóa ngoại, `CheckConstraint` và 5 Composite Indexes trong `helpdesk.db`.)*  
Nếu bỏ qua bước này, lần chạy đầu `python app.py` vẫn tự tạo bảng, nạp dữ liệu mẫu và đánh dấu phiên bản migration, nên sau này chạy `flask --app app db upgrade` cũng không lỗi.

### Bước 7: Chạy website
```powershell
python app.py
```

Hoặc chạy nhanh không cần kích hoạt môi trường ảo trên Windows:
```powershell
.\.venv\Scripts\python.exe app.py
```

Khi chạy lần đầu, hệ thống tự động nạp sẵn **9 tài khoản** (đủ 4 vai trò) và **16 phiếu mẫu** (mất khoảng 10 giây do băm mật khẩu).  
Phiếu mẫu có mốc thời gian cố định tính từ lúc tạo dữ liệu: **IT-0003, IT-0011** quá hạn SLA, **IT-0005** xử lý trễ hạn, **IT-0016** sắp hết hạn.  
Mở trình duyệt và truy cập: **http://127.0.0.1:5000**

**(Tùy chọn) Nạp thêm dữ liệu demo** để Thống kê, Kanban có nhiều số liệu. Tắt server rồi chạy:
```powershell
python scripts/them_du_lieu_demo.py
```
Script tự sao lưu CSDL thành `helpdesk.backup.db`, chạy lại lần hai sẽ tự bỏ qua. Thêm 14 tài khoản (`nv5`…`nv16`, `ktv4`, `ktv5`, mật khẩu `123456`), 3 phòng ban, 3 danh mục và khoảng 170 phiếu.

Để dừng server, nhấn `Ctrl + C`. Để thoát môi trường ảo, gõ `deactivate`.

---

## 4. Danh sách tài khoản đăng nhập mặc định

| Vai trò | Tên đăng nhập | Mật khẩu | Họ tên | Phòng ban |
| :--- | :--- | :--- | :--- | :--- |
| **Quản trị hệ thống (`admin`)** | `admin` | `Admin@123` | Nguyễn Minh Quân | Bộ phận CNTT / IT |
| **Quản lý IT (`manager`)** | `quanly` | `123456` | Phạm Quốc Bảo | Bộ phận CNTT / IT |
| **Kỹ thuật viên IT (`it_support`)** | `ktv1` | `123456` | Lê Minh Khang | Bộ phận CNTT / IT |
| **Kỹ thuật viên IT (`it_support`)** | `ktv2` | `123456` | Trần Thu Hà | Bộ phận CNTT / IT |
| **Kỹ thuật viên IT (`it_support`)** | `ktv3` | `123456` | Võ Đức Anh | Bộ phận CNTT / IT |
| **Nhân viên (`employee`)** | `nv1` | `123456` | Nguyễn Thị Lan | Phòng Kế toán – Tài chính |
| **Nhân viên (`employee`)** | `nv2` | `123456` | Hoàng Văn Nam | Phòng Kinh doanh |
| **Nhân viên (`employee`)** | `nv3` | `123456` | Đặng Mỹ Linh | Phòng Hành chính – Nhân sự |
| **Nhân viên (`employee`)** | `nv4` | `123456` | Bùi Gia Huy | Ban Giám đốc |

---

## 5. Cấu hình nâng cao (Tùy chọn)

### Bật gửi thông báo qua Email (Gmail SMTP)
1. Bật **Xác minh 2 bước** trên tài khoản Google và tạo **App Password (16 ký tự)** tại https://myaccount.google.com/apppasswords.
2. Điền vào file `.env`:
   ```env
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your_email@gmail.com
   SMTP_PASS=xxxxxxxxxxxxxxxx
   SMTP_FROM=your_email@gmail.com
   SMTP_USE_TLS=true
   ```
3. Cập nhật email nhận thông báo của từng người dùng tại mục **Quản trị hệ thống (`/admin`) → Tài khoản**, rồi khởi động lại server.

### Chuyển từ SQLite sang PostgreSQL (Production)
1. Tạo database trống trên PostgreSQL (ví dụ `helpdesk`).
2. Cập nhật `DATABASE_URL` trong `.env`:
   ```env
   DATABASE_URL=postgresql://postgres:your_password@localhost:5432/helpdesk
   FLASK_DEBUG=false
   ```
3. Chạy `flask --app app db upgrade` và khởi chạy lại ứng dụng.

---

## 6. Truy vấn & Khôi phục dữ liệu mẫu

### Truy vấn nhanh SQLite bằng Python 3.12+
```powershell
python -m sqlite3 helpdesk.db
```
```sql
.headers on
.mode column
.tables
SELECT ticket_code, title, priority, status, sla_due_at FROM tickets;
```

### Khôi phục lại dữ liệu mẫu ban đầu
Tắt server (`Ctrl + C`), xóa các file `helpdesk.db` (cùng `helpdesk.db-wal`, `helpdesk.db-shm` nếu có), rồi chạy lại:
```powershell
flask --app app db upgrade
python app.py
```
> Nên làm bước này **ngay trước buổi demo**: hạn SLA của phiếu mẫu tính theo thời điểm tạo dữ liệu, để lâu thì phiếu đang mở sẽ đều thành quá hạn; phiếu tạo mới khi demo sẽ ra đúng mã **IT-0017**. Có thể xóa thêm thư mục `uploads/` để bỏ các tệp đính kèm đã thử.

---

## 7. Kiểm thử tự động

```powershell
python tests/test_tu_dong.py
```
Chạy 52 mục kiểm tra (TC01–TC30 và 22 kiểm tra bổ sung: dữ liệu mẫu lần chạy đầu, băm mật khẩu, nút demo, trang 404, không tải tài nguyên từ internet, Kho kiến thức, Kanban, tìm nhanh, giao diện chi tiết phiếu và thống kê, chống dò mật khẩu). Kịch bản tự sao chép mã nguồn sang thư mục tạm và tạo CSDL mới nên **không làm thay đổi** `helpdesk.db`, `uploads/` hay `.env`. Kết quả mong đợi: `52/52 đạt`.

---

## 8. Tài liệu tham khảo kèm theo trong dự án
- [HUONG_DAN.md](HUONG_DAN.md): Hướng dẫn sử dụng theo vai trò, kịch bản demo và xử lý lỗi thường gặp.
- [report/BAO_CAO_CHUC_NANG.md](report/BAO_CAO_CHUC_NANG.md): Báo cáo chức năng từng vai trò kèm 15 ảnh chụp màn hình thực tế.
