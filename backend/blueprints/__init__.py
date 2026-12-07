from .admin import admin_bp
from .auth import auth_bp
from .dashboard import dashboard_bp
from .kb import kb_bp
from .notifications import notifications_bp
from .tickets import tickets_bp

__all__ = ["admin_bp", "auth_bp", "dashboard_bp", "kb_bp", "notifications_bp", "tickets_bp"]
