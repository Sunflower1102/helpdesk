from __future__ import annotations  # cho phép cú pháp "str | None" chạy được trên Python 3.9

import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _as_bool(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _normalize_db_url(raw_url: str | None) -> str:
    if not raw_url:
        return f"sqlite:///{os.path.join(BASE_DIR, 'helpdesk.db')}"
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql://", 1)
    if raw_url.startswith("sqlite:///") and not os.path.isabs(raw_url[len("sqlite:///"):]):
        rel = raw_url[len("sqlite:///"):]
        return f"sqlite:///{os.path.join(BASE_DIR, rel)}"
    return raw_url


def _engine_options(db_url: str) -> dict:
    opts = {"pool_pre_ping": True}
    if db_url.startswith("postgresql://"):
        opts.update({"pool_size": 10, "max_overflow": 20, "pool_recycle": 1800})
    return opts


class Config:
    # Không viết cứng khóa phiên: nếu .env chưa khai báo thì sinh ngẫu nhiên mỗi lần chạy
    SECRET_KEY = os.getenv("SECRET_KEY", "").strip() or secrets.token_hex(32)
    DEBUG = _as_bool(os.getenv("FLASK_DEBUG"), default=False)
    PORT = int(os.getenv("PORT", "5000"))
    # Hiện 3 nút điền nhanh tài khoản demo ở trang đăng nhập (bật khi trình diễn, tắt khi triển khai thật)
    SHOW_DEMO_ACCOUNTS = _as_bool(os.getenv("SHOW_DEMO_ACCOUNTS"), default=False)

    SQLALCHEMY_DATABASE_URI = _normalize_db_url(os.getenv("DATABASE_URL"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = _engine_options(SQLALCHEMY_DATABASE_URI)

    # Upload settings (5 MB max per request)
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    # Session & CSRF security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _as_bool(os.getenv("SESSION_COOKIE_SECURE"), default=False)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    WTF_CSRF_TIME_LIMIT = 3600

    # Chống dò mật khẩu: nhập sai LOGIN_MAX_ATTEMPTS lần liên tiếp thì khóa tạm LOGIN_LOCK_MINUTES phút
    LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
    LOGIN_LOCK_MINUTES = int(os.getenv("LOGIN_LOCK_MINUTES", "15"))

    # External Notifications (optional)
    SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "").strip()
    SMTP_PASS = os.getenv("SMTP_PASS", "").strip()
    SMTP_FROM = os.getenv("SMTP_FROM", "").strip() or os.getenv("SMTP_USER", "").strip()
    SMTP_USE_TLS = _as_bool(os.getenv("SMTP_USE_TLS"), default=True)
    TEAMS_WEBHOOK_URL = os.getenv("TEAMS_WEBHOOK_URL", "").strip()
    SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
