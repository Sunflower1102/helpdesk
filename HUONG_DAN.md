# Hướng dẫn sử dụng – IT Helpdesk Minh Phát

Tài liệu dành cho người dùng và người trình diễn. Cài đặt chi tiết (môi trường ảo, `.env`, PostgreSQL, Email) xem [README.md](README.md).

---

## 1. Chạy nhanh

```powershell
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env
python app.py
```
Mở **http://127.0.0.1:5000**. Lần chạy đầu mất khoảng 10 giây để tạo 9 tài khoản và 16 phiếu mẫu.

**(Tùy chọn) Nạp thêm dữ liệu demo** để Thống kê, Kanban, danh sách phiếu có nhiều số liệu (~170 phiếu trong 90 ngày, thêm 14 tài khoản, 3 phòng ban, 3 danh mục). Chạy **sau** lần chạy đầu ở trên, và tắt web (Ctrl+C) trước khi chạy:
```powershell
python scripts/them_du_lieu_demo.py
```
Script tự sao lưu CSDL thành `helpdesk.backup.db` (chép đè lại `helpdesk.db` nếu muốn quay về) và chạy lại lần hai sẽ tự bỏ qua. Tài khoản mới `nv5`…`nv16`, `ktv4`, `ktv5` đều có mật khẩu `123456`.
Yêu cầu: Python 3.9 trở lên. Lúc chạy **không cần internet** (Bootstrap, biểu tượng, Chart.js đã lưu sẵn trong `frontend/static/vendor/`).

## 2. Tài khoản demo

Khi `.env` có `SHOW_DEMO_ACCOUNTS=true`, trang đăng nhập có 4 nút điền nhanh.

| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| Quản trị hệ thống | `admin` | `Admin@123` |
| Quản lý IT | `quanly` | `123456` |
| Kỹ thuật viên IT | `ktv1`, `ktv2`, `ktv3` | `123456` |
| Nhân viên | `nv1`, `nv2`, `nv3`, `nv4` | `123456` |

Mỗi người có thể tự đổi mật khẩu: bấm vào **tên mình** ở cuối thanh bên trái → **Đổi mật khẩu** (cũng tại đây có nút **Đăng xuất**).

**Mẹo dùng chung:** **Ctrl+K** mở Tìm nhanh (gõ `12` hoặc `IT-0012` để mở thẳng phiếu, gõ chữ để tìm), phím **/** nhảy tới ô tìm kiếm của trang, **Ctrl+B** thu gọn / mở rộng thanh bên.

## 3. Sử dụng theo vai trò

### 3.1. Nhân viên
1. **Tạo phiếu mới**: nhập tiêu đề, chọn danh mục, mô tả lỗi, có thể đính kèm ảnh chụp lỗi / tài liệu (kéo thả được, tối đa 5 MB mỗi lần gửi). Khi gõ tiêu đề, hệ thống gợi ý bài **Kho kiến thức** liên quan để thử tự xử lý trước.
2. **Chọn mức ưu tiên** bằng cách bấm một thẻ P1–P4 ở bảng gợi ý bên phải. Ô này **không chọn sẵn**; chưa chọn thì không gửi được.
3. Theo dõi ở **Phiếu của tôi**: trạng thái, người xử lý, nhãn hạn SLA. Có thể **bình luận** để trao đổi với kỹ thuật viên.
4. Khi phiếu sang *Đã xử lý*:
   - Chấm **mức hài lòng 1–5** (không bắt buộc), góp ý rồi bấm **Đã ổn, đóng phiếu**; hoặc
   - Nhập lý do và bấm **Xử lý lại** → phiếu về *Đang xử lý*, kỹ thuật viên và Quản lý IT được thông báo.

### 3.2. Kỹ thuật viên IT
1. Danh sách chỉ gồm **phiếu được giao cho mình** và **phiếu Mới tạo chưa ai nhận**.
2. Phiếu chưa có người nhận: bấm **Nhận việc này** → *Đang xử lý*.
3. Trao đổi với nhân viên qua **bình luận**, hoặc tích **Ghi chú nội bộ** (chỉ bộ phận IT thấy); tải thêm ảnh minh chứng nếu cần.
4. Xử lý xong: nhập **Ghi chú khắc phục** (bắt buộc) → **Hoàn tất xử lý** → *Đã xử lý*, chờ nhân viên xác nhận.
5. Có thể làm các bước trên ngay trên **Bảng Kanban** bằng cách kéo thẻ phiếu sang cột khác, và thêm / sửa bài **Kho kiến thức**.

### 3.3. Quản lý IT
1. Xem **toàn bộ phiếu**; dùng các tab nhanh *Đang mở / Chưa phân công / Khẩn cấp P1–P2 / Quá hạn SLA / Đã đóng* và bộ lọc theo trạng thái, ưu tiên, danh mục, phòng ban, người xử lý.
2. Trong chi tiết phiếu: **Phân công** (hoặc đổi người xử lý), **Điều chỉnh mức ưu tiên** kèm lý do – hạn SLA được tính lại theo mức mới và ghi vào lịch sử.
3. **Thống kê**: thẻ nổi bật (% đạt SLA, phiếu quá hạn, phiếu chờ phân công), thẻ số liệu (tổng phiếu, đang mở, % hoàn tất, MTTR, CSAT), biểu đồ (bấm vào để lọc phiếu), bản đồ nhiệt giờ phát sinh sự cố, bảng xếp hạng kỹ thuật viên, lọc 7/14/30 ngày, **xuất Excel / PDF / CSV**.
   **Bảng Kanban** (`/board`): xem toàn bộ phiếu theo 4 cột trạng thái, kéo thả để phân công / chuyển trạng thái.
4. Nhận **thông báo** (chuông trên thanh điều hướng) khi có phiếu mới, phiếu bị yêu cầu xử lý lại và phiếu quá hạn SLA.

### 3.4. Quản trị hệ thống (mở rộng ngoài đề cương)
Có mọi quyền của Quản lý IT, cộng thêm trang **Quản trị** (`/admin`): tạo / sửa / khóa tài khoản, đặt lại mật khẩu, **gỡ khóa tạm** cho tài khoản nhập sai mật khẩu nhiều lần, thêm hoặc ẩn **phòng ban** và **danh mục sự cố** mà không cần sửa mã nguồn.

### 3.5. Luồng trạng thái

```
Mới tạo ──(phân công / nhận việc)──> Đang xử lý ──(hoàn tất + ghi chú)──> Đã xử lý ──(xác nhận ổn)──> Đã đóng
                                          ^                                   │
                                          └────────(xử lý lại + lý do)────────┘
```
Nút thao tác chỉ hiện khi hợp lệ với vai trò và trạng thái; máy chủ kiểm tra lại bằng **cùng một hàm** `allowed_actions()`, nên không thể "nhảy cóc" trạng thái kể cả khi gửi yêu cầu trực tiếp.

## 4. Hạn xử lý (SLA)

| Mức | Hạn xử lý (tính từ lúc tạo phiếu) |
|---|---|
| P1 – Khẩn cấp | 2 giờ |
| P2 – Cao | 4 giờ |
| P3 – Trung bình | 8 giờ |
| P4 – Thấp | 24 giờ |

| Nhãn | Ý nghĩa |
|---|---|
| Còn … (xanh), vd *Còn 6 giờ 20 phút* | Đang mở, còn hạn |
| Còn … (vàng) | Sắp hết hạn (còn dưới 25% thời gian hoặc dưới 1 giờ) |
| **Quá hạn …** (đỏ) | Chưa xử lý xong mà đã vượt hạn – hệ thống ghi lịch sử và thông báo cho Quản lý IT, kỹ thuật viên |
| Đạt SLA | Đã xử lý xong trong hạn |
| Trễ SLA … | Đã xử lý xong nhưng vượt hạn |

- **% đạt SLA** trên Thống kê = số phiếu xử lý xong trong hạn / số phiếu đã xử lý xong.
- Giới hạn: tính theo giờ thực (chưa trừ ngoài giờ làm việc, ngày nghỉ); cảnh báo quá hạn được kiểm tra khi có người mở danh sách phiếu hoặc trang Thống kê.

## 5. Kịch bản demo mẫu (phiếu IT-0017, khoảng 3 phút)

1. `nv1` tạo phiếu **"Máy in tầng 2 không in được"**, danh mục *Phần cứng & Thiết bị*, chọn **P4**, đính kèm 1 ảnh chụp.
2. `quanly` mở IT-0017 → giao cho **Trần Thu Hà** → điều chỉnh **P4 → P3**, lý do "Máy in là thiết bị dùng chung" (hạn SLA đổi từ 24 giờ còn 8 giờ).
3. `ktv2` mở chuông thông báo → vào IT-0017 → viết 1 ghi chú nội bộ → nhập ghi chú khắc phục → **Hoàn tất xử lý**.
4. `nv1` mở IT-0017 (không thấy ghi chú nội bộ) → chấm 5 sao → **Đã ổn, đóng phiếu**. Lịch sử hiển thị đủ 5 sự kiện.
5. `quanly` → **Thống kê**: chỉ vào số phiếu quá hạn (IT-0003, IT-0011), % đạt SLA, CSAT; bấm **Xuất Excel**.
6. (Tùy chọn) `admin` → **Quản trị**: thêm một danh mục sự cố mới, cho thấy form tạo phiếu cập nhật ngay.

## 6. Chuẩn bị trước buổi demo

1. Tắt server (`Ctrl + C`), xóa `helpdesk.db` (và `helpdesk.db-wal`, `helpdesk.db-shm` nếu có), xóa thư mục `uploads/`.
2. Chạy lại `python app.py`, chờ khoảng 10 giây → dữ liệu sạch, phiếu tạo mới sẽ là **IT-0017**, hạn SLA của phiếu mẫu tính lại theo giờ hiện tại.
3. Kiểm tra `.env` có `SHOW_DEMO_ACCOUNTS=true`.
   (Tùy chọn) Tắt server, chạy `python scripts/them_du_lieu_demo.py` (xem mục 1) để nạp dữ liệu demo cho Thống kê, Kanban. Lưu ý: sau khi nạp, phiếu tạo mới sẽ không còn là IT-0017.
4. Có thể tắt wifi để chắc chắn giao diện vẫn hiển thị đầy đủ.

## 7. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `ModuleNotFoundError: No module named 'flask_sqlalchemy'` (hoặc thư viện khác) | Chưa cài thư viện: kích hoạt môi trường ảo rồi chạy `pip install -r requirements.txt`. |
| Trang đăng nhập không có nút tài khoản demo | Chưa có file `.env` hoặc `SHOW_DEMO_ACCOUNTS` khác `true`. |
| Báo "Phiên làm việc hoặc mã bảo mật CSRF đã hết hạn" | Trang mở quá lâu hoặc server vừa khởi động lại: tải lại trang (F5) và đăng nhập lại. |
| "Tài khoản tạm khóa do nhập sai mật khẩu 5 lần liên tiếp" | Chờ 15 phút, hoặc đăng nhập `admin` → **Quản trị** → bấm nút mở khóa màu vàng ở dòng tài khoản đó (đặt lại mật khẩu cũng gỡ khóa). |
| "Tệp tải lên vượt quá dung lượng tối đa 5 MB" | Giảm kích thước ảnh hoặc gửi từng tệp. |
| Phiếu mẫu đang mở đều "Quá hạn" | Dữ liệu tạo đã lâu: làm lại mục 6. |
| Cổng 5000 đang bị dùng | Tắt cửa sổ lệnh cũ; trên macOS tắt *AirPlay Receiver* hoặc đổi `PORT` trong `.env`. |
| Xuất PDF lỗi font tiếng Việt | Máy thiếu font Arial/Segoe UI/DejaVu Sans; cài một trong các font này hoặc dùng xuất Excel. |

## 8. Kiểm thử tự động

```powershell
python tests/test_tu_dong.py
```
52 mục kiểm tra, khoảng 20–40 giây, không ảnh hưởng dữ liệu demo. Kết quả mong đợi: `52/52 đạt`.
