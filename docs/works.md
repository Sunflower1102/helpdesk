# Đánh giá Hạn chế & Kế hoạch Cải tiến Dự án IT Helpdesk

> **Dự án:** Hệ thống quản lý yêu cầu hỗ trợ CNTT nội bộ (IT Helpdesk – Công ty TNHH TM & DV Minh Phát)  
> **Mục tiêu tài liệu:** Tổng hợp đầy đủ các hạn chế hiện tại của phiên bản prototype và đề xuất danh sách cải tiến Frontend/Backend để nâng cấp thành hệ thống chuyên dùng cho doanh nghiệp.

---

## Phần I. Danh sách các hạn chế hiện tại của dự án

### 1. Hạn chế về chức năng nghiệp vụ
- **Chưa có quản lý tài khoản & danh mục động:** Danh sách người dùng chỉ được nạp cứng trong hàm `seed()` (mật khẩu mặc định `123456`); phòng ban (`DEPTS`), danh mục (`CATEGORIES`) và mức ưu tiên (`PRIO`) đều hardcode trong `app.py`, chưa có giao diện Admin để thêm/sửa/xóa.
- **Chưa có đổi mật khẩu / quên mật khẩu:** Người dùng không thể tự đổi mật khẩu hoặc khôi phục tài khoản khi quên.
- **Chưa hỗ trợ đính kèm file / ảnh chụp màn hình:** Khi báo lỗi, nhân viên chỉ nhập được văn bản thuần, không thể tải lên ảnh chụp lỗi hay tài liệu liên quan.
- **Chưa có luồng bình luận / trao đổi 2 chiều:** Chỉ ghi chú được tại thời điểm đổi trạng thái phiếu, chưa có khung comment hỏi-đáp hoặc ghi chú nội bộ riêng cho bộ phận IT.
- **SLA mới ở mức hiển thị tĩnh:** Cam kết thời gian phản hồi/xử lý (`P1`–`P4`) mới chỉ là dòng chữ mô tả, chưa có cơ chế tính thời hạn thực tế, đếm ngược, cảnh báo sắp quá hạn hoặc tự động leo thang (escalation).
- **Chưa có hệ thống thông báo:** Không gửi thông báo qua Email, Teams/Slack hay chuông thông báo trong ứng dụng khi có phiếu mới, được phân công hoặc đã xử lý xong.
- **Chưa có đánh giá hài lòng (CSAT) & Knowledge Base:** Chưa ghi nhận điểm đánh giá sau khi đóng phiếu và chưa có kho câu hỏi thường gặp (FAQ) để nhân viên tự xử lý các lỗi cơ bản.
- **Chưa hỗ trợ sửa/hủy phiếu và xuất báo cáo:** Nhân viên không sửa hoặc thu hồi được phiếu vừa tạo nhầm; quản lý chưa lọc được thống kê theo khoảng thời gian (tuần/tháng/quý) và chưa xuất được file Excel/PDF.

### 2. Hạn chế về bảo mật
- **Hardcode cấu hình nhạy cảm:** `app.secret_key = "minh-phat-helpdesk-demo"` viết trực tiếp trong `app.py` và bật sẵn `debug=True` (rủi ro lộ Werkzeug Debugger nếu triển khai ra ngoài).
- **Chưa chống tấn công CSRF:** Các form `POST` (`/login`, `/tickets/new`, `/tickets/<tid>/action`) chưa có CSRF token.
- **Chưa chống brute-force đăng nhập:** Không giới hạn số lần đăng nhập sai hoặc khóa tạm tài khoản.
- **Chưa cấu hình đầy đủ bảo mật phiên (Session):** Chưa thiết lập `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_SAMESITE` và thời gian tự hết hạn phiên (session timeout).
- **Còn nút điền nhanh tài khoản demo:** `templates/login.html` hiển thị công khai mật khẩu và tài khoản mẫu.
- **Chưa có xác thực tập trung (SSO):** Chưa tích hợp đăng nhập qua tài khoản doanh nghiệp (Microsoft Entra ID / Google Workspace / Active Directory).

### 3. Hạn chế về cơ sở dữ liệu & kiến trúc kỹ thuật
- **Dùng SQLite cho môi trường nhiều người dùng:** SQLite phù hợp demo/quy mô nhỏ nhưng dễ xảy ra tranh chấp khóa ghi (`database is locked`) khi có nhiều người thao tác đồng thời.
- **Thiếu ràng buộc toàn vẹn & chỉ mục (Index):** Các bảng trong `init_db()` chưa khai báo `FOREIGN KEY`, chưa có `INDEX` trên các cột hay truy vấn (`status`, `priority`, `assignee_id`, `requester_id`) và chưa có cơ chế migration (như Alembic).
- **Kiến trúc nguyên khối trong 1 file:** Toàn bộ logic DB, xác thực, xử lý phiếu và thống kê gom chung trong 1 file `app.py` (344 dòng), khó bảo trì và mở rộng theo nhóm.
- **Chưa có phân trang (Pagination):** Trang `/tickets` tải toàn bộ phiếu thỏa điều kiện trong 1 lần truy vấn, sẽ chậm khi dữ liệu lên hàng nghìn phiếu.
- **Chưa có REST API & kiểm thử tự động:** Không có bộ test (unit test / integration test) và chưa tách API để tích hợp ứng dụng di động hoặc hệ thống khác.

### 4. Hạn chế về giao diện & trải nghiệm người dùng (UI/UX)
- **Lỗi giao diện trên màn hình nhỏ (Mobile/Tablet):** Trong `static/style.css`, đoạn `@media(max-width:900px)` đặt `.me { display: none }` khiến **ẩn luôn thông tin người dùng và nút Đăng xuất** trên điện thoại.
- **Phụ thuộc hoàn toàn vào CDN bên ngoài:** Bootstrap, Bootstrap Icons, Chart.js và Google Fonts đều tải từ Internet; nếu chạy trong mạng nội bộ không có Internet, giao diện và biểu đồ sẽ không hiển thị đúng.
- **Chưa cập nhật theo thời gian thực:** Người dùng phải tải lại trang (F5) thủ công mới thấy phiếu mới hoặc trạng thái vừa thay đổi.
- **Thiếu hộp thoại xác nhận & trạng thái loading:** Bấm nút gửi/đóng phiếu không có modal xác nhận hay khóa nút tạm thời nên dễ bị bấm đúp gây gửi trùng yêu cầu.

### 5. Hạn chế về triển khai & vận hành (DevOps)
- **Chạy bằng Flask development server:** Không phù hợp môi trường thực tế; chưa cấu hình WSGI server (Gunicorn/Waitress), Reverse Proxy (Nginx + HTTPS) hay đóng gói Docker.
- **Chưa có hệ thống ghi log lỗi & sao lưu tự động:** Chưa có logging ra file/hệ thống giám sát và chưa có lịch backup cơ sở dữ liệu định kỳ.

---

## Phần II. Danh sách cải tiến để đạt chuẩn doanh nghiệp

### 1. Cải tiến Frontend (UI/UX)
- **Sửa lỗi responsive mobile:** Thay thế sidebar ẩn `.me` bằng menu drawer / topbar có đầy đủ thông tin tài khoản và nút Đăng xuất.
- **Tự host tài nguyên tĩnh:** Đóng gói cục bộ Bootstrap, Bootstrap Icons, Chart.js và font chữ (không phụ thuộc CDN) để hoạt động ổn định trong mạng nội bộ (intranet).
- **Ẩn nút đăng nhập demo ở production:** Điều khiển hiển thị khối tài khoản demo trên `login.html` qua biến môi trường.
- **Đính kèm ảnh/file trực quan:** Hỗ trợ kéo-thả hoặc dán (`Ctrl+V`) ảnh chụp màn hình khi tạo phiếu và xem ảnh dạng lightbox ở trang chi tiết.
- **Luồng bình luận & ghi chú nội bộ:** Thêm khung trao đổi 2 chiều trên trang chi tiết phiếu kèm chế độ *Ghi chú nội bộ* chỉ bộ phận IT thấy.
- **Hiển thị đếm ngược SLA:** Gắn badge thời gian thực (*Còn 45 phút*, *Sắp quá hạn*, *Quá hạn SLA*) trên danh sách và chi tiết phiếu.
- **Phân trang, sắp xếp & thao tác hàng loạt:** Thêm phân trang, sắp xếp cột, tab lọc nhanh (*Chưa phân công*, *Quá hạn SLA*, *Của tôi*) và giao việc hàng loạt cho Quản lý.
- **Đánh giá hài lòng (CSAT):** Hiển thị popup chấm điểm 1–5 sao và góp ý khi nhân viên xác nhận đóng phiếu.
- **Cổng tự phục vụ (Knowledge Base / FAQ):** Gợi ý bài viết hướng dẫn khắc phục nhanh ngay khi nhân viên nhập tiêu đề lỗi.
- **Dashboard nâng cao:** Bộ lọc theo tuần/tháng/quý, chỉ số tỷ lệ đạt SLA (%), thời gian xử lý trung bình (MTTR), nút xuất báo cáo Excel/PDF và click biểu đồ để lọc phiếu.
- **Thông báo real-time & UX bảo vệ thao tác:** Chuông thông báo, modal xác nhận trước hành động quan trọng và khóa nút (loading state) khi đang gửi form.

### 2. Cải tiến Backend (Kiến trúc, Bảo mật & Vận hành)
- **Bảo mật bắt buộc:**
  - Tích hợp `Flask-WTF` để chống CSRF cho mọi form `POST`.
  - Đưa `SECRET_KEY`, cấu hình DB và `DEBUG` ra biến môi trường (`.env`).
  - Bật cờ bảo mật cookie session (`HttpOnly`, `Secure`, `SameSite=Lax`) và session timeout.
  - Giới hạn tốc độ đăng nhập (`Flask-Limiter`) chống brute-force; bổ sung chức năng đổi mật khẩu / quên mật khẩu.
  - Xác thực tập trung SSO (Microsoft Entra ID, Google Workspace hoặc LDAP/Active Directory).
  - Kiểm tra MIME type, dung lượng và lưu trữ an toàn file đính kèm (ngoài thư mục thực thi hoặc S3/MinIO).
- **Kiến trúc & Cơ sở dữ liệu:**
  - Chuyển từ SQLite sang **PostgreSQL / MySQL** với **SQLAlchemy + Alembic** để quản lý migration.
  - Tách `app.py` theo **Flask Blueprints** (`auth/`, `tickets/`, `dashboard/`, `admin/`, `models/`, `services/`).
  - Chuẩn hóa dữ liệu (`departments`, `categories`, `sla_policies`, `attachments`, `comments`), bổ sung `FOREIGN KEY` và đánh `INDEX`.
  - Cung cấp REST API (OpenAPI/Swagger) để dễ tích hợp hệ thống khác hoặc ứng dụng mobile.
- **Vận hành & Tự động hóa:**
  - Động cơ tính SLA theo giờ hành chính, tự động cảnh báo và leo thang (escalation) bằng Celery/APScheduler + Redis.
  - Gửi thông báo đa kênh tự động qua Email, Microsoft Teams, Slack hoặc Zalo OA.
  - Xây dựng **Admin Panel** để quản trị người dùng, phân quyền RBAC, phòng ban, danh mục và chính sách SLA.
  - Ghi structured log, sao lưu cơ sở dữ liệu định kỳ, viết bộ test tự động (`pytest`), triển khai bằng **Gunicorn/Waitress + Nginx (HTTPS) + Docker**.

---

## Phần III. Lộ trình triển khai đề xuất

| Giai đoạn | Hạng mục trọng tâm |
| :--- | :--- |
| **Giai đoạn 1 – Nền tảng & Bảo mật** | Tách Flask Blueprints, thêm CSRF + `.env`, chuyển PostgreSQL/SQLAlchemy, sửa lỗi responsive mobile, tự host CSS/JS. |
| **Giai đoạn 2 – Nghiệp vụ cốt lõi** | Đính kèm file/ảnh, khung bình luận trên phiếu, trang quản trị (Admin Panel), phân trang & lọc nâng cao. |
| **Giai đoạn 3 – Tự động hóa doanh nghiệp** | Đếm ngược & cảnh báo SLA tự động, thông báo Email/Teams/Slack, đánh giá CSAT, xuất báo cáo Excel/PDF. |
| **Giai đoạn 4 – Mở rộng & Vận hành** | Tích hợp SSO (AD/Google/Microsoft), Knowledge Base (FAQ), kiểm thử tự động, đóng gói Docker + CI/CD + backup định kỳ. |

---

## Phần IV. Tình trạng thực hiện (cập nhật 12/2026)

> Phần I–III là bản đánh giá ban đầu của prototype một tệp `app.py`. Bảng dưới đây ghi lại những gì phiên bản hiện tại đã làm được và những gì còn để lại.

### Đã thực hiện
| Hạng mục | Cách làm trong phiên bản hiện tại |
| :--- | :--- |
| Tách kiến trúc | Flask app factory + Blueprints (`auth`, `tickets`, `dashboard`, `admin`, `notifications`, `kb`) và tầng `services/` (SLA, thông báo, báo cáo, gợi ý KB) |
| Cấu hình & bảo mật | `.env` cho `SECRET_KEY`/`DATABASE_URL`/`DEBUG`; CSRF bằng Flask-WTF; cookie `HttpOnly`, `SameSite=Lax`, `Secure` theo biến môi trường; phiên hết hạn sau 8 giờ; nút tài khoản demo bật/tắt qua cấu hình |
| Cơ sở dữ liệu | SQLAlchemy + Alembic, chuẩn hóa 3NF, khóa ngoại, `CheckConstraint`, 5 chỉ mục ghép, 9 bảng (xem `docs/database_improvements.md`); sẵn sàng đổi sang PostgreSQL qua `DATABASE_URL` |
| Quản trị | Admin Panel: tài khoản, phòng ban, danh mục; mọi người tự đổi mật khẩu |
| Đính kèm | Tải ảnh/tệp (giới hạn 5 MB, kiểm tra loại tệp), đổi tên ngẫu nhiên khi lưu vào `uploads/` |
| Trao đổi trên phiếu | Bình luận hai chiều và ghi chú nội bộ chỉ bộ phận IT thấy |
| SLA | Hạn xử lý theo mức ưu tiên, đồng hồ đếm ngược trực tiếp, cảnh báo sắp hạn/quá hạn, tự động leo thang |
| Thông báo | Chuông thông báo trong ứng dụng; gửi Email/Teams/Slack khi có cấu hình |
| CSAT & Kho kiến thức | Chấm điểm 1–5 khi đóng phiếu; Kho kiến thức và gợi ý bài viết khi nhập tiêu đề phiếu |
| Báo cáo | Dashboard lọc 7/14/30 ngày, % đạt SLA, MTTR, FRT, bản đồ nhiệt, xếp hạng KTV; xuất Excel/PDF/CSV; bấm biểu đồ để lọc phiếu |
| Danh sách phiếu | Phân trang, sắp xếp, tab lọc nhanh (đang mở, chưa giao, khẩn, quá hạn SLA…), bảng Kanban kéo thả, tìm nhanh Ctrl+K |
| Giao diện | Tự host Bootstrap/Icons/Chart.js/font (chạy được không cần Internet); menu tài khoản trên điện thoại; khóa nút khi đang gửi form |
| Kiểm thử | `tests/test_tu_dong.py` với 49 mục kiểm tra tự động |

### Chưa thực hiện (hướng phát triển)
- Giới hạn số lần đăng nhập sai / khóa tạm tài khoản (chống brute-force) và chức năng quên mật khẩu.
- Đăng nhập tập trung SSO (Microsoft Entra ID, Google Workspace, LDAP/AD).
- Cập nhật thời gian thực (WebSocket/SSE): hiện vẫn cần tải lại trang để thấy phiếu mới.
- REST API (OpenAPI/Swagger) cho ứng dụng di động hoặc hệ thống khác.
- Nhân viên sửa/thu hồi phiếu đã tạo.
- Tính SLA theo giờ hành chính; hàng đợi nền (Celery/APScheduler) thay cho việc kiểm tra leo thang khi có request.
- Triển khai production: WSGI server (Waitress/Gunicorn), Nginx + HTTPS, Docker, ghi log ra tệp và sao lưu định kỳ.
