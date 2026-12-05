# BÁO CÁO CHỨC NĂNG & PHÂN QUYỀN HỆ THỐNG IT HELPDESK

**Đơn vị áp dụng:** Công ty TNHH TM & DV Minh Phát  
**Kiến trúc:** Flask (`backend/` + `frontend/`), SQLAlchemy ORM (hỗ trợ SQLite & PostgreSQL), Flask-WTF (CSRF), Chart.js, SMTP Email / Webhook.

---

## 1. Tổng quan phân quyền 4 vai trò

Hệ thống phân chia quyền hạn chặt chẽ theo 4 vai trò nghiệp vụ trong doanh nghiệp:

| Chức năng | Quản trị hệ thống (`admin`) | Quản lý IT (`manager`) | Kỹ thuật viên IT (`it_support`) | Nhân viên (`employee`) |
| :--- | :---: | :---: | :---: | :---: |
| Tạo phiếu hỗ trợ & đính kèm ảnh/file | ✅ | ✅ | ✅ | ✅ |
| Xem phiếu của mình | ✅ | ✅ | ✅ | ✅ |
| Xem phiếu chưa phân công & tự nhận việc | ✅ | ✅ | ✅ | ❌ |
| Xem toàn bộ phiếu của toàn công ty | ✅ | ✅ | ❌ | ❌ |
| Phân công / đổi kỹ thuật viên & đổi ưu tiên | ✅ | ✅ | ❌ | ❌ |
| Cập nhật ghi chú khắc phục → `Đã xử lý` | ✅ | ✅ | ✅ *(phiếu được giao)* | ❌ |
| Xác nhận đóng phiếu + đánh giá CSAT (1–5★) / Mở lại | ✅ | ✅ | ❌ | ✅ *(phiếu của mình)* |
| Xem & viết **Ghi chú nội bộ IT** | ✅ | ✅ | ✅ | ❌ |
| Trung tâm thông báo & Email tự động | ✅ | ✅ | ✅ | ✅ |
| Xem **Thống kê tổng quan** & Xuất Excel/PDF/CSV | ✅ | ✅ | ❌ | ❌ |
| **Quản trị hệ thống** (Tài khoản, Phòng ban, Danh mục) | ✅ | ❌ | ❌ | ❌ |

### Vòng đời xử lý phiếu & Cam kết SLA
- **Vòng đời:** `Mới tạo` → `Đang xử lý` → `Đã xử lý` → `Đã đóng` *(có thể mở lại về `Đang xử lý` nếu người tạo phiếu chưa hài lòng)*.
- **Cam kết SLA tự động:** `P1` (Khẩn cấp – ≤ 2 giờ), `P2` (Cao – ≤ 4 giờ), `P3` (Trung bình – ≤ 8 giờ), `P4` (Thấp – ≤ 24 giờ). Khi phiếu đang mở vượt quá hạn SLA, hệ thống tự động gắn nhãn đỏ **Quá hạn SLA**, ghi lịch sử và gửi cảnh báo đến Quản lý IT.

---

## 2. Minh họa chi tiết từng màn hình & chức năng

### 2.1. Màn hình Đăng nhập hệ thống (`/login`)

![Màn hình Đăng nhập](images/01_login.png)

**Giải thích chức năng:**
- Cổng đăng nhập tập trung chuẩn doanh nghiệp (không hiển thị tài khoản mẫu công khai), sử dụng tài khoản nội bộ do Quản trị hệ thống cấp.
- Hỗ trợ nút hiện/ẩn mật khẩu, bảo vệ bằng **CSRF token** (`Flask-WTF`), mật khẩu được băm an toàn (`werkzeug.security`), phiên đăng nhập sử dụng cookie bảo mật (`HttpOnly`, `SameSite=Lax`, tự hết hạn sau 8 giờ).
- Tự động chặn đăng nhập nếu tài khoản đã bị Quản trị hệ thống khóa (`is_active = False`).

---

### 2.2. Vai trò Quản trị hệ thống (`admin`)

#### a) Danh sách phiếu hỗ trợ toàn công ty (`/tickets`)

![Danh sách phiếu - Quản trị hệ thống](images/02_admin_tickets.png)

**Giải thích chức năng:**
- Hiển thị toàn bộ phiếu hỗ trợ của tất cả phòng ban với **thanh tab lọc nhanh có bộ đếm trực tiếp**: *Tất cả*, *Đang mở*, *Chưa phân công*, *Khẩn cấp (P1–P2)*, *Quá hạn SLA*, *Đã đóng*.
- Bộ lọc nâng cao đa tiêu chí: tìm kiếm từ khóa (mã phiếu, tiêu đề, mô tả), lọc theo **Trạng thái**, **Mức ưu tiên**, **Danh mục**, **Phòng ban**, **Người xử lý** và **Sắp xếp**.
- Mỗi dòng phiếu hiển thị mã phiếu, số lượng bình luận/tệp đính kèm, badge mức ưu tiên, trạng thái và **nhãn đếm ngược SLA trực quan** (*Còn Xg Yp*, *Quá hạn*, *Đạt SLA*), kèm phân trang (10 phiếu/trang).

#### b) Trang Thống kê tổng quan – KPI & 5 Biểu đồ phân tích (`/dashboard`)

![Thống kê tổng quan phần trên](images/03_admin_dashboard_top.png)

**Giải thích chức năng:**
- **Bộ lọc thời gian** (`Tất cả`, `7 ngày`, `14 ngày`, `30 ngày`) và nút **Xuất báo cáo** hỗ trợ 3 định dạng: **Excel (`.xlsx`)**, **PDF (`.pdf`)** hỗ trợ tiếng Việt Unicode và **CSV (`.csv`)**.
- **6 thẻ KPI điều hành:** Tổng số phiếu, Đang mở / chưa giao, Tỷ lệ đạt SLA (%), Tỷ lệ hoàn tất (%), Thời gian xử lý trung bình (giờ), Điểm hài lòng **CSAT (★ / 5.0)**.
- **Hệ thống biểu đồ tương tác (Chart.js tự host nội bộ):**
  1. *Xu hướng phiếu theo ngày* (Line/Area Chart: Tạo mới vs Hoàn tất).
  2. *Phân bố theo trạng thái* (Doughnut Chart hiển thị tổng ở giữa).
  3. *Theo mức ưu tiên P1–P4* (Bar Chart).
  4. *Theo danh mục sự cố* & *Phát sinh theo phòng ban* (Horizontal Bar Chart).
  - Người quản lý có thể **nhấn trực tiếp vào cột/phần của biểu đồ** để chuyển nhanh sang danh sách phiếu đã lọc tương ứng.

#### c) Trang Thống kê tổng quan – Hiệu suất KTV & Phiếu khẩn P1–P2

![Thống kê tổng quan phần dưới](images/04_admin_dashboard_bottom.png)

**Giải thích chức năng:**
- **Biểu đồ tải công việc Kỹ thuật viên (Stacked Bar Chart):** So sánh trực quan số phiếu *Đang xử lý* và *Đã hoàn tất* của từng kỹ thuật viên.
- **Bảng chi tiết hiệu suất KTV:** Hiển thị thanh tiến độ `%` tỷ lệ hoàn tất và liên kết lọc nhanh phiếu của từng người.
- **Danh sách Phiếu khẩn cấp (P1–P2) chưa đóng:** Giúp Quản lý IT tập trung ưu tiên xử lý các sự cố nghiêm trọng nhất.

#### d) Quản trị hệ thống – Quản lý Tài khoản (`/admin/?tab=users`)

![Quản trị tài khoản](images/05_admin_users.png)

**Giải thích chức năng:**
- Dành riêng cho vai trò `admin` (các vai trò khác truy cập sẽ bị chặn lỗi `403`).
- Cho phép **Tạo tài khoản mới**, **Chỉnh sửa** họ tên/email công ty/vai trò/phòng ban, **Đặt lại mật khẩu** và **Khóa / Mở khóa** tài khoản ngay trên giao diện modal.

#### e) Quản trị hệ thống – Quản lý Phòng ban & Danh mục (`/admin/?tab=departments`)

![Quản trị phòng ban](images/06_admin_departments.png)

**Giải thích chức năng:**
- Cho phép thêm mới hoặc ẩn/kích hoạt động các **Phòng ban** và **Danh mục sự cố** trực tiếp trong cơ sở dữ liệu mà không cần chỉnh sửa mã nguồn.

#### f) Trung tâm Thông báo (`/notifications/`)

![Trung tâm thông báo](images/07_admin_notifications.png)

**Giải thích chức năng:**
- Hiển thị chuông đỏ kèm số thông báo chưa đọc ngay trên thanh điều hướng.
- Tự động ghi nhận thông báo cho các sự kiện: tạo phiếu mới, phân công, bình luận công khai, hoàn tất xử lý, mở lại phiếu, đóng phiếu và **cảnh báo quá hạn SLA**.
- Đồng thời gửi **Email tự động qua SMTP** (và hỗ trợ webhook Microsoft Teams / Slack) chạy ở luồng nền khi cấu hình trong `.env`.

---

### 2.3. Vai trò Quản lý IT (`manager`)

#### Chi tiết phiếu & Điều phối công việc (`/tickets/12`)

![Chi tiết phiếu - Quản lý IT](images/08_manager_ticket_detail.png)

**Giải thích chức năng:**
- Quản lý IT xem đầy đủ thông tin phiếu, hạn hoàn tất SLA, tệp đính kèm, luồng trao đổi (bao gồm **Ghi chú nội bộ IT**) và lịch sử xử lý.
- Ở cột **Thao tác xử lý** bên phải, Quản lý IT có quyền **Phân công kỹ thuật viên** (tự động chuyển phiếu từ `Mới tạo` sang `Đang xử lý` và gửi thông báo cho KTV + người tạo phiếu) và **Điều chỉnh mức ưu tiên** (tự động tính lại hạn SLA mới).

---

### 2.4. Vai trò Kỹ thuật viên IT (`it_support`)

#### a) Danh sách phiếu của Kỹ thuật viên (`/tickets`)

![Danh sách phiếu - Kỹ thuật viên IT](images/09_it_tickets.png)

**Giải thích chức năng:**
- Kỹ thuật viên IT chỉ thấy các **phiếu được phân công cho mình** và các **phiếu `Mới tạo` chưa ai nhận** (để có thể chủ động tự nhận việc).
- Không có quyền truy cập trang Thống kê tổng quan hay Quản trị hệ thống.

#### b) Xử lý phiếu, Bình luận nội bộ & Hoàn tất (`/tickets/16`)

![Chi tiết phiếu - Kỹ thuật viên IT](images/10_it_ticket_detail.png)

**Giải thích chức năng:**
- Kỹ thuật viên có thể tải thêm tệp/ảnh minh chứng, trao đổi công khai với nhân viên hoặc tích chọn **Ghi chú nội bộ (chỉ bộ phận IT thấy)** để trao đổi nghiệp vụ với đồng nghiệp/quản lý.
- Sau khi khắc phục xong, KTV nhập **Ghi chú khắc phục** (bắt buộc) và bấm **Hoàn tất xử lý** để chuyển phiếu sang `Đã xử lý`, chờ nhân viên nghiệm thu.

---

### 2.5. Vai trò Nhân viên (`employee`)

#### a) Danh sách "Phiếu của tôi" (`/tickets`)

![Danh sách phiếu - Nhân viên](images/11_employee_tickets.png)

**Giải thích chức năng:**
- Giao diện tối giản, chỉ hiển thị các phiếu do chính nhân viên đó gửi (bảo mật thông tin giữa các nhân viên/phòng ban).
- Cho phép theo dõi nhanh trạng thái xử lý, người phụ trách và tiến độ SLA của từng yêu cầu.

#### b) Tạo phiếu yêu cầu hỗ trợ mới (`/tickets/new`)

![Tạo phiếu mới - Nhân viên](images/12_employee_ticket_new.png)

**Giải thích chức năng:**
- Nhân viên nhập tiêu đề, chọn danh mục sự cố, mô tả chi tiết và **đính kèm nhiều ảnh chụp màn hình / tài liệu lỗi** (tối đa 5 MB).
- Bảng gợi ý bên phải giúp nhân viên chọn đúng **Mức ưu tiên (`P1`–`P4`)** kèm thời gian cam kết SLA tương ứng; phòng ban được tự động điền theo tài khoản đăng nhập.

#### c) Xác nhận đóng phiếu & Đánh giá hài lòng CSAT (`/tickets/2`)

![Xác nhận đóng phiếu & Đánh giá CSAT - Nhân viên](images/13_employee_ticket_csat.png)

**Giải thích chức năng:**
- Khi kỹ thuật viên đã hoàn tất xử lý (`Đã xử lý`), nhân viên xem phần **Ghi chú khắc phục** và chọn:
  - **Chấm điểm CSAT (1–5 sao)** + góp ý rồi bấm **Đã ổn, đóng phiếu** để kết thúc quy trình.
  - Hoặc nhập lý do và bấm **Xử lý lại** nếu sự cố chưa được khắc phục triệt để (phiếu tự động quay về `Đang xử lý` và thông báo lại cho KTV + Quản lý IT).
- Nhân viên không nhìn thấy các ghi chú nội bộ của bộ phận IT.
