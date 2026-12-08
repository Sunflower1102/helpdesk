from __future__ import annotations  # Python 3.9

from datetime import datetime
from werkzeug.security import generate_password_hash
from .constants import IMAGE_EXTENSIONS
from .extensions import db


def hash_password(raw: str) -> str:
    """Băm mật khẩu bằng pbkdf2:sha256 – chạy được trên mọi bản Python >= 3.9.
    (scrypt mặc định của Werkzeug không có trên một số máy macOS – lỗi L01.)"""
    return generate_password_hash(raw, method="pbkdf2:sha256")


def now_dt() -> datetime:
    return datetime.now().replace(microsecond=0)


def fmt_dt(val: datetime | str | None) -> str:
    if not val:
        return "—"
    if isinstance(val, str):
        return val[:16]
    return val.strftime("%Y-%m-%d %H:%M")


def fmt_ago(val: datetime | None) -> str:
    """Thời gian tương đối kiểu '5 phút trước', '2 giờ trước' – hiển thị cạnh ngày giờ đầy đủ (title)."""
    if not val or isinstance(val, str):
        return fmt_dt(val)
    secs = int((now_dt() - val).total_seconds())
    future = secs < 0
    secs = abs(secs)
    if secs < 60:
        return "vừa xong"
    for size, unit in ((86400 * 30, "tháng"), (86400 * 7, "tuần"), (86400, "ngày"), (3600, "giờ"), (60, "phút")):
        if secs >= size:
            n = secs // size
            return f"{n} {unit} {'nữa' if future else 'trước'}"
    return fmt_dt(val)


def fmt_iso(val: datetime | None) -> str:
    """Định dạng ISO để JavaScript đọc (đồng hồ SLA đếm ngược)."""
    return val.strftime("%Y-%m-%dT%H:%M:%S") if isinstance(val, datetime) else ""


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint(
            "role IN ('admin', 'manager', 'it_support', 'employee')",
            name="ck_users_role",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=True)
    role = db.Column(db.String(32), nullable=False, index=True)
    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    # Chống dò mật khẩu: đếm số lần nhập sai liên tiếp và thời điểm hết khóa tạm
    failed_logins = db.Column(db.Integer, default=0, nullable=False, server_default="0")
    locked_until = db.Column(db.DateTime, nullable=True)

    department_rel = db.relationship("Department", foreign_keys=[department_id], lazy="joined")

    def lock_minutes_left(self) -> int:
        """Số phút còn bị khóa tạm (0 nếu không bị khóa)."""
        if not self.locked_until:
            return 0
        secs = (self.locked_until - now_dt()).total_seconds()
        return max(0, -(-int(secs) // 60))

    @property
    def department(self) -> str:
        return self.department_rel.name if self.department_rel else ""

    @property
    def initials(self) -> str:
        parts = [p for p in self.full_name.strip().split() if p]
        if not parts:
            return "?"
        if len(parts) == 1:
            return parts[0][0].upper()
        return (parts[0][0] + parts[-1][0]).upper()


class Ticket(db.Model):
    __tablename__ = "tickets"
    __table_args__ = (
        db.CheckConstraint(
            "priority IN ('P1', 'P2', 'P3', 'P4')",
            name="ck_tickets_priority",
        ),
        db.CheckConstraint(
            "status IN ('Mới tạo', 'Đang xử lý', 'Đã xử lý', 'Đã đóng')",
            name="ck_tickets_status",
        ),
        db.CheckConstraint(
            "csat_score IS NULL OR (csat_score >= 1 AND csat_score <= 5)",
            name="ck_tickets_csat_range",
        ),
        db.Index("ix_tickets_status_prio_created", "status", "priority", "created_at"),
        db.Index("ix_tickets_assignee_status", "assignee_id", "status"),
        db.Index("ix_tickets_requester_created", "requester_id", "created_at"),
        db.Index("ix_tickets_sla_open", "status", "sla_due_at", "sla_escalated"),
    )

    id = db.Column(db.Integer, primary_key=True)
    ticket_code = db.Column(db.String(32), unique=True, index=True)
    title = db.Column(db.String(200), nullable=False)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(8), nullable=False, index=True)
    status = db.Column(db.String(32), nullable=False, index=True)
    requester_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    assignee_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resolution_note = db.Column(db.Text, nullable=True)

    # Native DateTime columns for accurate SLA, FRT & MTTR calculations
    sla_due_at = db.Column(db.DateTime, nullable=True, index=True)
    sla_escalated = db.Column(db.Boolean, default=False, nullable=False)
    first_response_at = db.Column(db.DateTime, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)

    csat_score = db.Column(db.Integer, nullable=True)
    csat_comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_dt, index=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_dt)

    category_rel = db.relationship("Category", foreign_keys=[category_id], lazy="joined")
    department_rel = db.relationship("Department", foreign_keys=[department_id], lazy="joined")
    requester_user = db.relationship("User", foreign_keys=[requester_id], lazy="joined")
    assignee_user = db.relationship("User", foreign_keys=[assignee_id], lazy="joined")
    logs = db.relationship(
        "TicketLog",
        backref="ticket",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    comments = db.relationship(
        "TicketComment",
        backref="ticket",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    attachments = db.relationship(
        "Attachment",
        backref="ticket",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    @property
    def category(self) -> str:
        return self.category_rel.name if self.category_rel else ""

    @property
    def department(self) -> str:
        return self.department_rel.name if self.department_rel else ""

    @property
    def requester(self) -> str:
        return self.requester_user.full_name if self.requester_user else ""

    @property
    def assignee(self) -> str | None:
        return self.assignee_user.full_name if self.assignee_user else None


class TicketLog(db.Model):
    __tablename__ = "ticket_logs"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    action = db.Column(db.String(64), nullable=False)
    old_value = db.Column(db.String(200), nullable=True)
    new_value = db.Column(db.String(200), nullable=True)
    note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_dt, index=True)

    actor = db.relationship("User", foreign_keys=[user_id], lazy="joined")

    @property
    def full_name(self) -> str:
        return self.actor.full_name if self.actor else ""

    @property
    def role(self) -> str:
        return self.actor.role if self.actor else "employee"


class TicketComment(db.Model):
    __tablename__ = "ticket_comments"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    body = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=now_dt, index=True)

    author = db.relationship("User", foreign_keys=[user_id], lazy="joined")


class Attachment(db.Model):
    __tablename__ = "attachments"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    uploader_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(255), nullable=False, unique=True)
    content_type = db.Column(db.String(120), nullable=True)
    file_size = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=now_dt)

    uploader = db.relationship("User", foreign_keys=[uploader_id], lazy="joined")

    @property
    def ext(self) -> str:
        if "." not in self.original_name:
            return ""
        return self.original_name.rsplit(".", 1)[1].lower()

    @property
    def is_image(self) -> bool:
        return self.ext in IMAGE_EXTENSIONS

    @property
    def size_label(self) -> str:
        if self.file_size < 1024:
            return f"{self.file_size} B"
        if self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        return f"{self.file_size / (1024 * 1024):.1f} MB"


class KbArticle(db.Model):
    """Bài viết Kho kiến thức – dùng để gợi ý tự xử lý khi nhân viên gõ tiêu đề phiếu."""

    __tablename__ = "kb_articles"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    keywords = db.Column(db.String(400), nullable=True)
    body = db.Column(db.Text, nullable=False)
    views = db.Column(db.Integer, nullable=False, default=0)
    helpful = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    author_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, nullable=False, default=now_dt)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_dt)

    category_rel = db.relationship("Category", foreign_keys=[category_id], lazy="joined")
    author = db.relationship("User", foreign_keys=[author_id], lazy="joined")

    @property
    def category(self) -> str:
        return self.category_rel.name if self.category_rel else ""

    @property
    def summary(self) -> str:
        first = next((ln.strip() for ln in self.body.splitlines() if ln.strip()), "")
        return first if len(first) <= 140 else first[:137].rstrip() + "…"


class Notification(db.Model):
    __tablename__ = "notifications"
    __table_args__ = (
        db.Index("ix_notifications_user_unread", "user_id", "is_read", "created_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    level = db.Column(db.String(16), nullable=False, default="info")
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_dt, index=True)

    recipient = db.relationship("User", foreign_keys=[user_id], lazy="joined")
