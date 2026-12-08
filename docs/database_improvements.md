# Báo cáo Cải tiến Cơ sở dữ liệu – Hệ thống IT Helpdesk

**Dự án:** IT Helpdesk – Công ty TNHH TM & DV Minh Phát  
**Phạm vi nâng cấp:** Chuẩn hóa thiết kế 3NF, chuyển đổi kiểu dữ liệu `DateTime`, ràng buộc toàn vẹn mức CSDL, tối ưu chỉ mục ghép (Composite Indexes) và quản lý phiên bản schema bằng **Alembic (`Flask-Migrate`)**.

---

## 1. Bảng so sánh Trước và Sau cải tiến

| Hạng mục | Trước cải tiến | Sau cải tiến |
| :--- | :--- | :--- |
| **Chuẩn hóa (Normalization)** | `users.department`, `tickets.department`, `tickets.category` lưu dạng chuỗi văn bản (`VARCHAR`) dù đã có bảng danh mục | Chuẩn hóa **3NF**: dùng khóa ngoại `department_id` (`FK -> departments.id`) và `category_id` (`FK -> categories.id`) |
| **Kiểu dữ liệu thời gian** | Lưu chuỗi `VARCHAR(32)` (`"YYYY-MM-DD HH:MM"`), không có giây | Kiểu `DATETIME` chuẩn SQL ở toàn bộ 6 bảng có dấu thời gian |
| **Đo lường SLA / MTTR / FRT** | Tính gần đúng bằng `updated_at - created_at` (bị lệch khi có bình luận mới) | Tách riêng 3 mốc độc lập: `first_response_at`, `resolved_at`, `closed_at` để tính chính xác **FRT** và **MTTR** |
| **Ràng buộc toàn vẹn** | SQLite chưa bật `foreign_keys`, chưa có `CheckConstraint`, chưa có `ondelete` | Bật tự động `PRAGMA foreign_keys=ON` & `WAL`; thêm `CheckConstraint` (`role`, `priority`, `status`, `csat_score 1..5`), `UNIQUE` email và `ondelete` (`CASCADE`/`RESTRICT`/`SET NULL`) |
| **Chỉ mục hiệu năng (Index)** | Chỉ có index đơn từng cột | Bổ sung **5 Composite Indexes** cho các truy vấn lọc, sắp xếp, quét SLA và đếm thông báo |
| **Quản lý Schema** | Khởi tạo bằng `db.create_all()`, không có lịch sử thay đổi | Quản lý bài bản bằng **Alembic / Flask-Migrate** (`fb522781c2c7` chuẩn hóa 3NF, `a7c3e91d2b40` thêm bảng `kb_articles`) |
| **Sẵn sàng PostgreSQL** | Chưa có cấu hình Connection Pool | Cấu hình `SQLALCHEMY_ENGINE_OPTIONS` (`pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_recycle=1800`) |

---

## 2. Sơ đồ Thực thể Quan hệ (ERD – Chuẩn 3NF)

```mermaid
erDiagram
    departments ||--o{ users : "has"
    departments ||--o{ tickets : "belongs_to"
    categories ||--o{ tickets : "classifies"
    users ||--o{ tickets : "requests (requester_id)"
    users ||--o{ tickets : "handles (assignee_id)"
    tickets ||--o{ ticket_logs : "records"
    tickets ||--o{ ticket_comments : "discusses"
    tickets ||--o{ attachments : "contains"
    tickets ||--o{ notifications : "triggers"
    users ||--o{ ticket_logs : "performs"
    users ||--o{ ticket_comments : "writes"
    users ||--o{ attachments : "uploads"
    users ||--o{ notifications : "receives"
    categories ||--o{ kb_articles : "groups"
    users ||--o{ kb_articles : "writes (author_id)"

    departments {
        int id PK
        string name UK
        bool is_active
    }
    categories {
        int id PK
        string name UK
        bool is_active
    }
    users {
        int id PK
        string username UK
        string password
        string full_name
        string email UK
        string role "CHECK admin/manager/it_support/employee"
        int department_id FK
        bool is_active
    }
    tickets {
        int id PK
        string ticket_code UK
        string title
        int category_id FK
        int department_id FK
        text description
        string priority "CHECK P1..P4"
        string status "CHECK 4 statuses"
        int requester_id FK
        int assignee_id FK
        text resolution_note
        datetime sla_due_at
        bool sla_escalated
        datetime first_response_at
        datetime resolved_at
        datetime closed_at
        int csat_score "CHECK 1..5"
        text csat_comment
        datetime created_at
        datetime updated_at
    }
    ticket_logs {
        int id PK
        int ticket_id FK
        int user_id FK
        string action
        string old_value
        string new_value
        text note
        datetime created_at
    }
    ticket_comments {
        int id PK
        int ticket_id FK
        int user_id FK
        text body
        bool is_internal
        datetime created_at
    }
    attachments {
        int id PK
        int ticket_id FK
        int uploader_id FK
        string original_name
        string stored_name UK
        string content_type
        int file_size
        datetime created_at
    }
    notifications {
        int id PK
        int user_id FK
        int ticket_id FK
        string title
        text message
        string level
        bool is_read
        datetime created_at
    }
    kb_articles {
        int id PK
        string title
        int category_id FK
        string keywords
        text body
        int views
        int helpful
        bool is_active
        int author_id FK
        datetime created_at
        datetime updated_at
    }
```

---

## 3. Chi tiết các hạng mục đã triển khai

### 3.1. Chuẩn hóa khóa ngoại (3NF)
- Cập nhật `backend/models.py`: thay các cột chuỗi `department`, `category` bằng khóa ngoại `department_id` (`ON DELETE RESTRICT`) và `category_id` (`ON DELETE RESTRICT`).
- Dùng `@property` (`ticket.department`, `ticket.category`, `user.department`) lấy trực tiếp từ quan hệ `joined` để đảm bảo đổi tên phòng ban/danh mục tự động đồng bộ toàn hệ thống mà không phá vỡ giao diện.

### 3.2. Chuẩn hóa `DateTime` & Tách mốc thời gian FRT / MTTR
- Chuyển toàn bộ dấu thời gian từ `VARCHAR(32)` sang kiểu `DateTime` chuẩn SQL.
- Bổ sung 3 mốc chuyên biệt trên bảng `tickets`:
  - `first_response_at`: Ghi nhận ngay khi phiếu được phân công, KTV tự nhận việc hoặc IT phản hồi bình luận đầu tiên → tính **FRT (First Response Time)**.
  - `resolved_at`: Ghi nhận khi chuyển sang `Đã xử lý` (reset về `NULL` nếu bị mở lại `reopen`) → tính **MTTR (Mean Time To Resolution)** và đánh giá **đạt/trễ SLA** chính xác.
  - `closed_at`: Ghi nhận thời điểm người tạo phiếu xác nhận đóng phiếu.

### 3.3. Ràng buộc toàn vẹn dữ liệu & Tối ưu SQLite
- Đăng ký SQLAlchemy event listener trong `backend/extensions.py`:
  - `PRAGMA foreign_keys=ON`: Ép SQLite kiểm tra mọi ràng buộc khóa ngoại.
  - `PRAGMA journal_mode=WAL`: Tăng khả năng đọc/ghi đồng thời, giảm lỗi khóa file (`database is locked`).
- Bổ sung `CheckConstraint`:
  - `ck_users_role`: `role IN ('admin', 'manager', 'it_support', 'employee')`
  - `ck_tickets_priority`: `priority IN ('P1', 'P2', 'P3', 'P4')`
  - `ck_tickets_status`: `status IN ('Mới tạo', 'Đang xử lý', 'Đã xử lý', 'Đã đóng')`
  - `ck_tickets_csat_range`: `csat_score IS NULL OR (csat_score >= 1 AND csat_score <= 5)`
- Thiết lập `UNIQUE` cho `users.email` và chính sách `ondelete="CASCADE"` cho các bảng phụ thuộc phiếu (`ticket_logs`, `ticket_comments`, `attachments`, `notifications`).

### 3.4. Bổ sung 5 Chỉ mục ghép (Composite Indexes)
| Tên Index | Bảng & Cột | Mục đích tối ưu |
| :--- | :--- | :--- |
| `ix_tickets_status_prio_created` | `tickets(status, priority, created_at)` | Sắp xếp danh sách phiếu & truy vấn phiếu khẩn `P1–P2` |
| `ix_tickets_assignee_status` | `tickets(assignee_id, status)` | Phạm vi xem của KTV & thống kê tải công việc |
| `ix_tickets_requester_created` | `tickets(requester_id, created_at)` | Danh sách "Phiếu của tôi" của nhân viên |
| `ix_tickets_sla_open` | `tickets(status, sla_due_at, sla_escalated)` | Quét và tự động leo thang phiếu quá hạn SLA |
| `ix_notifications_user_unread` | `notifications(user_id, is_read, created_at)` | Đếm số thông báo chưa đọc trên thanh điều hướng ở mọi request |

### 3.5. Quản lý Migration bằng Alembic (`Flask-Migrate`)
- Khởi tạo thư mục `migrations/` và bản migration chuẩn đầu tiên (`fb522781c2c7`).
- Bản migration thứ hai (`a7c3e91d2b40_kho_kien_thuc_kb_articles.py`) thêm bảng `kb_articles` cho **Kho kiến thức** (FK `category_id`, `author_id` với `ON DELETE SET NULL`), nâng tổng số bảng lên **9**. Với CSDL tạo từ phiên bản cũ, khi khởi động ứng dụng tự tạo bảng còn thiếu (`kb_articles`) và nạp bài viết mẫu mà không đụng dữ liệu đang có; cũng có thể chạy `flask --app app db upgrade`.
- Khi cần thay đổi schema trong tương lai, chỉ cần sửa `backend/models.py` rồi chạy:
  ```powershell
  .\.venv\Scripts\flask.exe --app app db migrate -m "Mo ta thay doi"
  .\.venv\Scripts\flask.exe --app app db upgrade
  ```
- Để chuyển sang **PostgreSQL** khi triển khai doanh nghiệp, chỉ cần đổi `DATABASE_URL` trong `.env` thành `postgresql://user:pass@host:5432/helpdesk` và chạy lệnh `flask --app app db upgrade`.

---

## 4. Kết quả kiểm thử xác minh
Tất cả các kiểm thử tự động trên cơ sở dữ liệu sau nâng cấp đều vượt qua:
1. `PRAGMA foreign_keys` trả về `1`, `PRAGMA journal_mode` trả về `wal`.
2. Đủ 5 Composite Indexes hiện diện trong `PRAGMA index_list`.
3. `CheckConstraint` chặn thành công `csat_score = 9` (ném `IntegrityError`).
4. `ForeignKey` chặn thành công tạo `User` với `department_id = 9999` không tồn tại (ném `IntegrityError`).
5. Toàn bộ route ứng dụng (`/tickets`, `/dashboard`, `/admin/`, `/notifications/`, xuất Excel `.xlsx` & PDF `.pdf`) hoạt động ổn định với schema mới.
