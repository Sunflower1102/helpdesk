# Thay đổi khi gộp hai bản demo

Bản gộp lấy bản nhiều module (`backend/` + `frontend/`) làm nền, rồi bổ sung các phần đã làm ở bản 1 file `app.py` được phát triển song song.
Kiểm thử: `python tests/test_tu_dong.py` → **37/37 đạt** (Windows, Python 3.12).

## Quyết định chung (đã áp dụng, nhóm có thể đổi)

| Nội dung | Chốt | Ghi chú |
|---|---|---|
| SLA của P4 | **24 giờ** | Chữ hiển thị đổi từ "≤ 24–48 giờ" thành "≤ 24 giờ" cho khớp với cách tính |
| Vai trò `admin` | **Giữ lại** | Trình bày là phần mở rộng ngoài đề cương (đề cương có 3 vai trò) |
| Nút tài khoản demo | **Bật/tắt qua `.env`** | `SHOW_DEMO_ACCOUNTS=true` khi trình diễn, mặc định tắt |

## Sửa lỗi

| # | Lỗi | Sửa ở |
|---|---|---|
| 1 | Chạy `python app.py` lần đầu (bỏ qua `flask db upgrade`) thì CSDL trống, không đăng nhập được; phải khởi động lại | `backend/__init__.py`: kiểm tra lại bảng bằng inspector mới, sau `create_all()` thì `stamp` phiên bản migration |
| 2 | Lỗi L01: mật khẩu băm `scrypt`, không chạy trên một số máy macOS | Hàm `hash_password()` (pbkdf2:sha256) trong `models.py`; dùng ở `seed.py`, `auth.py` (đổi mật khẩu), `admin.py` (tạo / đặt lại) |
| 3 | Không chạy được trên Python 3.9 (cú pháp `str \| None`) | `from __future__ import annotations` ở `config.py`, `models.py`, `services/notifications.py`, `services/reports.py` – **cần chạy thử trên Mac Python 3.9** |
| 4 | Quy tắc chuyển trạng thái viết lặp ở `tickets.py` và `ticket_detail.html` | Hàm `allowed_actions()` trong `tickets.py`; route `/action` và template cùng dùng |
| 5 | Ô mức ưu tiên chọn sẵn P3 (ngược lập luận Vấn đề 1) | `ticket_new.html`: để trống, chặn gửi và nhắc chọn |
| 6 | Lưu mức ưu tiên không đổi vẫn báo "Đã cập nhật phiếu."; giao lại cho đúng KTV hiện tại vẫn ghi lịch sử | `tickets.py`: báo "Mức ưu tiên không thay đổi" / "không có gì thay đổi" |
| 7 | % đạt SLA chia cho tổng số phiếu (phiếu đang mở chưa quá hạn bị tính là đạt) | `dashboard.py`: chỉ xét phiếu đã xử lý xong |
| 8 | CSAT chọn sẵn 5 sao; Quản lý IT đóng hộ cũng chấm được CSAT | `ticket_detail.html`, `tickets.py`: chỉ người tạo phiếu chấm, không chọn sẵn |
| 9 | Dữ liệu mẫu dùng `random` → số liệu SLA mỗi lần tạo lại một khác | `seed.py`: mốc giờ cố định (IT-0003, IT-0011 quá hạn; IT-0005 trễ; IT-0016 sắp hết hạn) |
| 10 | Không có `.env` thì `SECRET_KEY` dùng chuỗi viết cứng | `config.py`: sinh ngẫu nhiên |
| 11 | Xuất PDF trên macOS có thể lỗi font tiếng Việt | `services/reports.py`: thêm đường dẫn font Arial của macOS |
| 12 | Không có trang lỗi 500 riêng | `backend/__init__.py` |
| 13 | README ghi lệnh kích hoạt venv cho macOS/Linux sai (`.venv/Scripts/activate`) | `README.md`: `.venv/bin/activate` |

## Bổ sung

- `tests/test_tu_dong.py`: 37 mục kiểm tra (TC01–TC30 + dữ liệu mẫu, L01, nút demo, 404, chạy offline), chạy trên bản sao nên không đụng CSDL demo.
- `HUONG_DAN.md`: hướng dẫn sử dụng theo 4 vai trò, bảng nhãn SLA, kịch bản demo IT-0017, lỗi thường gặp.
- Trang đăng nhập: 4 nút điền nhanh tài khoản demo (khi bật `SHOW_DEMO_ACCOUNTS`).
- `README.md`: cập nhật Python 3.9+, `.env` mới, ghi chú dữ liệu mẫu, mục Kiểm thử tự động.

## Giao diện & hiệu ứng tương tác

Hiệu ứng giao diện nằm trong `frontend/static/style.css` (phần CSS của `ui.css` cũ đã được gộp vào đây và tệp `ui.css` đã xóa) cùng các tệp JS `frontend/static/ui.js`, `frontend/static/ui-extra.js` (đồng hồ SLA, thu gọn thanh bên, bảng cuộn ngang) và `frontend/static/login-fx.js` (hiệu ứng tên lửa khi đăng nhập).

- Trang xuất hiện mượt (các khối, thẻ số liệu, hàng bảng hiện lần lượt); tiêu đề trang chữ chuyển màu.
- Thanh bên: mục menu trượt nhẹ khi rê chuột, biểu tượng phóng to, chuông thông báo rung, số thông báo chưa đọc nhấp nháy.
- Nút: nổi lên khi rê, lún khi bấm, hiệu ứng gợn sóng; biểu tượng trên nút chuyển động (bút, chìa khóa, ổ khóa, dấu +).
- **Chống bấm đúp**: nút đang gửi form hiện vòng quay và bị khóa tới khi trang tải xong.
- **Hộp thoại xác nhận** trước khi khóa / mở khóa tài khoản, ẩn phòng ban, ẩn danh mục (`data-confirm` trong `admin.html`).
- Thông báo (flash) trượt vào, tự ẩn sau 5–7 giây kèm thanh đếm giờ (thông báo lỗi thì giữ lại).
- Thẻ số liệu Dashboard: nổi lên + vệt sáng khi rê chuột, số đếm tăng dần khi mở trang.
- Bảng: bấm vào cả hàng để mở phiếu (Ctrl+bấm mở tab mới), nhãn "Quá hạn" phát sáng nhẹ, tiêu đề phiếu gạch chân động.
- Chú thích (tooltip) cho các nút chỉ có biểu tượng; phím `/` nhảy tới ô tìm kiếm.
- Trang đăng nhập: nền có khối màu chuyển động chậm, thẻ đăng nhập trượt lên.
- Người dùng bật "giảm chuyển động" trong hệ điều hành sẽ không thấy animation.

## Việc còn lại

- Chạy thử trên **macOS Python 3.9** (lỗi 3 và 11 chỉ kiểm tra được bằng đọc code).
- Chụp lại ảnh trong `report/images/` nếu dùng cho báo cáo: form tạo phiếu (không còn chọn sẵn P3), phần CSAT, trang đăng nhập (có nút demo).
- Cập nhật báo cáo Word theo bản gộp.
