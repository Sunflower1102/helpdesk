STATUSES = ["Mới tạo", "Đang xử lý", "Đã xử lý", "Đã đóng"]

DEFAULT_CATEGORIES = [
    "Mạng & Kết nối",
    "Phần cứng & Thiết bị",
    "Phần mềm & Ứng dụng",
    "Tài khoản & Phân quyền",
]

DEFAULT_DEPTS = [
    "Ban Giám đốc",
    "Phòng Kế toán – Tài chính",
    "Phòng Kinh doanh",
    "Phòng Hành chính – Nhân sự",
    "Bộ phận CNTT / IT",
]

PRIO = {
    "P1": (
        "Khẩn cấp",
        "Tê liệt cả phòng ban / toàn công ty (mất mạng diện rộng, sập máy chủ kế toán)",
        "Phản hồi 15 phút · xử lý ≤ 2 giờ",
    ),
    "P2": (
        "Cao",
        "Một cá nhân ngưng hoàn toàn công việc chính, không có cách làm tạm (hỏng PC, khóa tài khoản)",
        "Phản hồi 30 phút · xử lý ≤ 4 giờ",
    ),
    "P3": (
        "Trung bình",
        "Giảm hiệu suất nhưng vẫn làm tạm được (máy chậm, lỗi in ấn nhẹ)",
        "Phản hồi 2 giờ · xử lý ≤ 8 giờ",
    ),
    "P4": (
        "Thấp",
        "Cài phần mềm phụ, cấp phát thiết bị, tư vấn sử dụng",
        "Phản hồi 4 giờ · xử lý ≤ 24 giờ",
    ),
}

ROLE_NAME = {
    "admin": "Quản trị hệ thống",
    "manager": "Quản lý IT",
    "it_support": "Kỹ thuật viên IT",
    "employee": "Nhân viên",
}

ALLOWED_EXTENSIONS = {
    "png", "jpg", "jpeg", "gif", "webp",
    "pdf", "txt", "log", "csv", "doc", "docx", "xlsx",
}
IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

# Resolution SLA deadline in hours per priority level
SLA_HOURS = {
    "P1": 2,
    "P2": 4,
    "P3": 8,
    "P4": 24,
}
