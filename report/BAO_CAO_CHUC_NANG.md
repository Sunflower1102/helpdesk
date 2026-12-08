# BÁO CÁO CHỨC NĂNG & PHÂN QUYỀN HỆ THỐNG IT HELPDESK

**Đơn vị áp dụng:** Công ty TNHH TM & DV Minh Phát  
**Kiến trúc:** Flask (`backend/` + `frontend/`), SQLAlchemy ORM + Alembic (SQLite hoặc PostgreSQL), Flask-WTF (CSRF), Chart.js, SMTP Email / Webhook Teams, Slack.  
**Ảnh chụp:** giao diện bản hiện tại, khung màn hình 1850×1000, dữ liệu gồm bộ mẫu gốc (9 tài khoản, 16 phiếu) cộng dữ liệu demo nạp bằng `scripts/them_du_lieu_demo.py` (khoảng 190 phiếu trong 90 ngày, 23 tài khoản, 8 phòng ban, 7 danh mục).

---

## 1. Tổng quan phân quyền 4 vai trò

| Chức năng | Quản trị hệ thống (`admin`) | Quản lý IT (`manager`) | Kỹ thuật viên IT (`it_support`) | Nhân viên (`employee`) |
| :--- | :---: | :---: | :---: | :---: |
| Tạo phiếu hỗ trợ & đính kèm ảnh/tệp | ✅ | ✅ | ✅ | ✅ |
| Xem phiếu của mình | ✅ | ✅ | ✅ | ✅ |
| Xem phiếu chưa phân công & tự nhận việc | ✅ | ✅ | ✅ | ❌ |
| Xem toàn bộ phiếu của công ty | ✅ | ✅ | ❌ | ❌ |
| Phân công / đổi kỹ thuật viên & điều chỉnh mức ưu tiên | ✅ | ✅ | ❌ | ❌ |
| Nhập ghi chú khắc phục → `Đã xử lý` | ✅ | ✅ | ✅ *(phiếu được giao)* | ❌ |
| Xác nhận đóng phiếu + chấm CSAT (1–5) / Yêu cầu xử lý lại | ✅ | ✅ *(đóng hộ, không chấm CSAT)* | ❌ | ✅ *(phiếu của mình)* |
| Xem & viết **Ghi chú nội bộ IT** | ✅ | ✅ | ✅ | ❌ |
| **Bảng Kanban** kéo thả theo trạng thái | ✅ | ✅ | ✅ | ❌ |
| Xem **Kho kiến thức** | ✅ | ✅ | ✅ | ✅ |
| Thêm / sửa bài Kho kiến thức | ✅ | ✅ | ✅ | ❌ |
| Trung tâm thông báo & Email tự động | ✅ | ✅ | ✅ | ✅ |
| **Thống kê tổng quan** & xuất Excel / PDF / CSV | ✅ | ✅ | ❌ | ❌ |
| **Quản trị hệ thống** (Tài khoản, Phòng ban, Danh mục) | ✅ | ❌ | ❌ | ❌ |

### Vòng đời xử lý phiếu & cam kết SLA
- **Vòng đời:** `Mới tạo` → `Đang xử lý` → `Đã xử lý` → `Đã đóng`. Nếu người tạo phiếu chưa hài lòng, phiếu quay về `Đang xử lý` kèm lý do. Nút thao tác và kiểm tra phía máy chủ dùng chung một hàm `allowed_actions()`, nên không thể "nhảy cóc" trạng thái.
- **Cam kết SLA:** `P1` Khẩn cấp ≤ 2 giờ, `P2` Cao ≤ 4 giờ, `P3` Trung bình ≤ 8 giờ, `P4` Thấp ≤ 24 giờ. Nhãn SLA ghi đầy đủ chữ (ví dụ *Còn 6 giờ 20 phút*, *Quá hạn 1 ngày 3 giờ*) và tự cập nhật trên trang không cần tải lại. Phiếu đang mở vượt hạn được gắn nhãn đỏ, ghi lịch sử và gửi cảnh báo cho Quản lý IT và kỹ thuật viên phụ trách.

### Giao diện chung (mọi vai trò)
- Thanh bên trái **thu gọn được** chỉ còn biểu tượng (nút ở góc trên hoặc phím **Ctrl+B**), lựa chọn được ghi nhớ cho lần sau.
- Bấm vào **tên mình** ở cuối thanh bên để xem vai trò, phòng ban, **Đổi mật khẩu** và **Đăng xuất**.
- **Tìm nhanh** (**Ctrl+K**): gõ số hoặc mã phiếu (`12`, `IT-0012`) để mở thẳng phiếu, gõ từ khóa để tìm trong danh sách. Phím **/** đưa con trỏ tới ô tìm kiếm của trang.
- Nền màu nhạt có các biểu tượng thiết bị IT trôi nhẹ; cạnh tiêu đề mỗi trang có biểu tượng đồ nghề động. Mọi hiệu ứng tự tắt nếu máy bật chế độ *giảm chuyển động*.
- Toàn bộ thư viện (Bootstrap, Bootstrap Icons, Chart.js, font Be Vietnam Pro) được lưu sẵn trong dự án, chạy được khi **không có internet**.

---

## 2. Minh họa chi tiết từng màn hình & chức năng

### 2.1. Màn hình Đăng nhập (`/login`)

![Màn hình Đăng nhập](images/01_login.png)

**Giải thích chức năng:**
- Bên trái giới thiệu hệ thống kèm minh họa một phiếu mẫu; bên phải là khung đăng nhập, xung quanh có các đồ nghề động (bánh răng, búa gõ "bug", cờ lê, cửa sổ lệnh đang gõ).
- Khi `.env` có `SHOW_DEMO_ACCOUNTS=true`, dưới khung có **4 nút điền nhanh tài khoản demo** theo 4 vai trò (đặt `false` khi triển khai thật).
- Bấm **Đăng nhập**: một **tên lửa bay ngang mép trên màn hình** từ góc trái sang góc phải theo tiến độ đăng nhập, máy chủ trả lời càng nhanh tên lửa về đích càng nhanh. Sai mật khẩu thì tên lửa rơi, khung lắc nhẹ và báo lỗi ngay, không tải lại trang.
- Bảo vệ bằng **CSRF token**, mật khẩu băm `pbkdf2:sha256`, cookie phiên `HttpOnly`, `SameSite=Lax`, tự hết hạn sau 8 giờ. Tài khoản bị khóa không đăng nhập được.
- **Chống dò mật khẩu:** nhập sai 5 lần liên tiếp thì tài khoản bị tạm khóa 15 phút (kể cả khi sau đó nhập đúng); từ lần sai thứ 3, thông báo cho biết còn mấy lần thử. Đăng nhập đúng thì bộ đếm trở về 0.

---

### 2.2. Vai trò Quản trị hệ thống (`admin`)

#### a) Danh sách phiếu toàn công ty (`/tickets`)

![Danh sách phiếu - Quản trị hệ thống](images/02_admin_tickets.png)

**Giải thích chức năng:**
- **Tab lọc nhanh có bộ đếm**: *Tất cả*, *Đang mở*, *Chưa phân công*, *Khẩn cấp (P1–P2)*, *Quá hạn SLA*, *Đã đóng*.
- Bộ lọc nhiều tiêu chí: từ khóa (mã phiếu, tiêu đề, mô tả), **Trạng thái**, **Ưu tiên**, **Danh mục**, **Phòng ban**, **Người xử lý**; sắp xếp theo mặc định, mới tạo, cập nhật gần nhất hoặc ưu tiên P1 → P4; 10 phiếu mỗi trang.
- Mỗi hàng có vạch màu theo mức ưu tiên, nhãn ưu tiên, trạng thái (phiếu *Đang xử lý* có bánh răng quay) và nhãn SLA.
- Bảng rộng có **thanh cuộn ngang ở phía trên** chạy cùng thanh dưới, **cột Mã phiếu cố định** khi cuộn ngang và tiêu đề cột cố định khi cuộn dọc.

#### b) Thống kê tổng quan – phần trên (`/dashboard`)

![Thống kê tổng quan phần trên](images/03_admin_dashboard_top.png)

**Giải thích chức năng:**
- **Bộ lọc thời gian** (`Tất cả`, `7 ngày`, `14 ngày`, `30 ngày`) và nút **Xuất báo cáo**: **Excel (`.xlsx`)**, **PDF (`.pdf`)** hỗ trợ tiếng Việt, **CSV (`.csv`)**.
- **3 thẻ nổi bật**, bấm vào để mở danh sách phiếu tương ứng: % phiếu xử lý xong đạt SLA (so với mục tiêu 85%), số phiếu quá hạn SLA, số phiếu chờ phân công.
- **5 thẻ số liệu**: tổng số phiếu, đang mở, tỉ lệ đã xử lý / đóng, **MTTR** kèm thời gian phản hồi đầu (**FRT**), điểm hài lòng **CSAT**.
- **Biểu đồ tương tác** (Chart.js), bấm vào cột hoặc phần biểu đồ để mở danh sách phiếu đã lọc:
  1. *Xu hướng phiếu theo ngày*: tạo mới so với hoàn tất.
  2. *Phân bố theo trạng thái* (biểu đồ vành khuyên, tổng ở giữa).
  3. *Theo mức ưu tiên P1–P4*.
  4. *Theo danh mục sự cố* và *Phát sinh theo phòng ban* (cột ngang, nhãn dài tự xuống dòng, mỗi cột một màu).

#### c) Thống kê tổng quan – phần dưới

![Thống kê tổng quan phần dưới](images/04_admin_dashboard_bottom.png)

**Giải thích chức năng:**
- **Bản đồ nhiệt "Giờ nào hay phát sinh sự cố?"**: số phiếu theo thứ trong tuần và khung giờ, giúp bố trí người trực.
- **Biểu đồ tải công việc kỹ thuật viên** (đang xử lý so với đã hoàn tất) và **bảng xếp hạng kỹ thuật viên** kèm tỉ lệ hoàn tất.
- **Phiếu khẩn cấp (P1–P2) chưa đóng**: danh sách để Quản lý IT ưu tiên xử lý.

#### d) Quản trị – Tài khoản (`/admin/?tab=users`)

![Quản trị tài khoản](images/05_admin_users.png)

**Giải thích chức năng:**
- Chỉ vai trò `admin` truy cập được (vai trò khác nhận lỗi `403`).
- **Tạo tài khoản**, **sửa** họ tên, email, vai trò, phòng ban, **đặt lại mật khẩu** và **khóa / mở khóa** tài khoản; thao tác khóa có hỏi xác nhận.
- Tài khoản đang bị **tạm khóa** do nhập sai mật khẩu nhiều lần hiện nhãn vàng *Tạm khóa N phút* kèm nút **gỡ khóa** (đặt lại mật khẩu cũng tự gỡ khóa).

#### e) Quản trị – Phòng ban & Danh mục (`/admin/?tab=departments`)

![Quản trị phòng ban](images/06_admin_departments.png)

**Giải thích chức năng:**
- Thêm mới hoặc ẩn / hiện **Phòng ban** và **Danh mục sự cố** ngay trên giao diện, không cần sửa mã nguồn. Danh mục bị ẩn không còn ở form tạo phiếu nhưng phiếu cũ vẫn giữ nguyên dữ liệu.

#### f) Trung tâm thông báo (`/notifications/`)

![Trung tâm thông báo](images/07_admin_notifications.png)

**Giải thích chức năng:**
- Chuông trên thanh bên hiển thị số thông báo chưa đọc và **lắc một lần** khi có thông báo mới.
- Ghi nhận các sự kiện: phiếu mới, phân công, bình luận, hoàn tất xử lý, yêu cầu xử lý lại, đóng phiếu và **cảnh báo quá hạn SLA**.
- Có thể gửi kèm **Email SMTP** và webhook **Microsoft Teams / Slack** (chạy nền) khi cấu hình trong `.env`.

---

### 2.3. Vai trò Quản lý IT (`manager`)

#### a) Chi tiết phiếu & điều phối (`/tickets/12`)

![Chi tiết phiếu - Quản lý IT](images/08_manager_ticket_detail.png)

**Giải thích chức năng:**
- Đầu trang có **thanh tiến trình 4 bước** (Mới tạo → Đang xử lý → Đã xử lý → Đã đóng) kèm thời điểm từng bước; bên phải có **đồng hồ SLA đếm ngược theo từng giây**.
- Khung **Thao tác xử lý**: **Phân công kỹ thuật viên** (phiếu chuyển sang `Đang xử lý`, kỹ thuật viên và người tạo phiếu nhận thông báo) và **Điều chỉnh mức ưu tiên** kèm lý do (hạn SLA được tính lại theo mức mới, ghi vào lịch sử).
- Xem đầy đủ tệp đính kèm, trao đổi (kể cả **Ghi chú nội bộ IT**) và lịch sử xử lý.

#### b) Bảng Kanban (`/board`)

![Bảng Kanban - Quản lý IT](images/14_manager_board.png)

**Giải thích chức năng:**
- 4 cột theo trạng thái, mỗi thẻ phiếu có mã, mức ưu tiên, tiêu đề, người xử lý và nhãn SLA. Cột *Đã đóng* chỉ hiện phiếu đóng trong 7 ngày gần nhất.
- **Kéo thả thẻ sang cột khác** (hoặc dùng nút ⋮ trên thẻ) để chuyển trạng thái. Chỉ những bước hợp lệ với vai trò mới thả được; ví dụ kỹ thuật viên kéo phiếu *Mới tạo* sang *Đang xử lý* là **nhận việc**, kéo sang *Đã xử lý* thì hệ thống yêu cầu nhập ghi chú khắc phục.
- Nhân viên không truy cập được trang này.

---

### 2.4. Vai trò Kỹ thuật viên IT (`it_support`)

#### a) Danh sách phiếu của kỹ thuật viên (`/tickets`)

![Danh sách phiếu - Kỹ thuật viên IT](images/09_it_tickets.png)

**Giải thích chức năng:**
- Chỉ thấy **phiếu được giao cho mình** và **phiếu `Mới tạo` chưa ai nhận** để chủ động nhận việc.
- Không truy cập được Thống kê và Quản trị hệ thống; dùng được Bảng Kanban và Kho kiến thức (thêm, sửa bài).

#### b) Xử lý phiếu, ghi chú nội bộ & hoàn tất (`/tickets/16`)

![Chi tiết phiếu - Kỹ thuật viên IT](images/10_it_ticket_detail.png)

**Giải thích chức năng:**
- Tải thêm tệp / ảnh minh chứng (kéo thả vào ô đính kèm), trao đổi với nhân viên hoặc tích **Ghi chú nội bộ (chỉ bộ phận IT thấy)**.
- Xử lý xong thì nhập **Ghi chú khắc phục** (bắt buộc) và bấm **Hoàn tất xử lý** để chuyển phiếu sang `Đã xử lý`, chờ nhân viên xác nhận.

---

### 2.5. Vai trò Nhân viên (`employee`)

#### a) Danh sách "Phiếu của tôi" (`/tickets`)

![Danh sách phiếu - Nhân viên](images/11_employee_tickets.png)

**Giải thích chức năng:**
- Chỉ hiển thị phiếu do chính nhân viên đó gửi.
- Theo dõi nhanh trạng thái, người phụ trách và nhãn SLA của từng yêu cầu.

#### b) Tạo phiếu mới (`/tickets/new`)

![Tạo phiếu mới - Nhân viên](images/12_employee_ticket_new.png)

**Giải thích chức năng:**
- Nhập tiêu đề (có bộ đếm ký tự), chọn danh mục, mô tả lỗi và **đính kèm ảnh chụp / tài liệu** (kéo thả, tối đa 5 MB); phòng ban tự điền theo tài khoản.
- **Mức ưu tiên** chọn bằng cách bấm một thẻ P1–P4, mỗi thẻ nêu tiêu chí và cam kết thời gian. Ô này không chọn sẵn; chưa chọn thì hệ thống nhắc.
- Khi gõ tiêu đề, hệ thống **gợi ý bài Kho kiến thức** liên quan (không phân biệt có dấu hay không dấu) để nhân viên thử tự xử lý trước.
- Gửi thành công: hiện hiệu ứng dấu ✓ kèm mã phiếu rồi chuyển sang trang chi tiết.

#### c) Xác nhận đóng phiếu & đánh giá CSAT (`/tickets/2`)

![Xác nhận đóng phiếu & Đánh giá CSAT - Nhân viên](images/13_employee_ticket_csat.png)

**Giải thích chức năng:**
- Khi phiếu ở `Đã xử lý`, nhân viên đọc **Ghi chú khắc phục** rồi chọn:
  - **Chấm mức hài lòng** (5 biểu tượng cảm xúc, từ *Rất tệ* đến *Tuyệt vời*, không bắt buộc) + góp ý, bấm **Đã ổn, đóng phiếu**. Đóng phiếu có hiệu ứng pháo giấy.
  - Hoặc nhập lý do và bấm **Xử lý lại**: phiếu quay về `Đang xử lý`, kỹ thuật viên và Quản lý IT được thông báo.
- Nhân viên không nhìn thấy ghi chú nội bộ của bộ phận IT.

#### d) Kho kiến thức (`/kb/`)

![Kho kiến thức - Nhân viên](images/15_employee_kb.png)

**Giải thích chức năng:**
- Bài hướng dẫn tự xử lý các sự cố thường gặp (máy in, Wi-Fi, quên mật khẩu, Outlook, ổ mạng…), tìm theo từ khóa (gõ có dấu hay không dấu đều được) và lọc theo danh mục.
- Mỗi bài có số lượt xem, nút **"Bài viết này hữu ích"** và các bài liên quan cùng danh mục.
- Bộ phận IT (Quản trị, Quản lý IT, Kỹ thuật viên) được thêm và sửa bài; nhân viên chỉ xem.
