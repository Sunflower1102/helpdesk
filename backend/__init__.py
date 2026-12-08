import os
import sys
from flask import Flask, g, render_template
from flask_wtf.csrf import CSRFError
from sqlalchemy import inspect

from .blueprints import admin_bp, auth_bp, dashboard_bp, kb_bp, notifications_bp, tickets_bp
from .blueprints.auth import load_logged_in_user
from .config import BASE_DIR, Config
from .constants import PRIO, ROLE_NAME, STATUSES
from .extensions import csrf, db, migrate
from .models import Category, Department, Notification, fmt_ago, fmt_dt, fmt_iso
from .seed import seed_if_empty
from .services import get_sla_info, seed_kb_if_empty


def create_app(config_class=Config) -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "frontend", "templates"),
        static_folder=os.path.join(BASE_DIR, "frontend", "static"),
    )
    app.config.from_object(config_class)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    app.jinja_env.filters["dt"] = fmt_dt
    app.jinja_env.filters["ago"] = fmt_ago
    app.jinja_env.filters["iso"] = fmt_iso
    app.before_request(load_logged_in_user)

    @app.context_processor
    def inject_globals():
        cats = [c.name for c in Category.query.filter_by(is_active=True).order_by(Category.name.asc()).all()]
        depts = [d.name for d in Department.query.filter_by(is_active=True).order_by(Department.name.asc()).all()]
        unread = 0
        if g.get("user"):
            unread = Notification.query.filter_by(user_id=g.user.id, is_read=False).count()
        return dict(
            me=g.get("user"),
            ROLE_NAME=ROLE_NAME,
            PRIO=PRIO,
            STATUSES=STATUSES,
            CATEGORIES=cats,
            DEPTS=depts,
            unread_notifs=unread,
            sla_info=get_sla_info,
            SHOW_DEMO_ACCOUNTS=app.config.get("SHOW_DEMO_ACCOUNTS", False),
        )

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("error.html", msg="Bạn không có quyền truy cập trang này."), 403

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", msg="Không tìm thấy nội dung bạn cần."), 404

    @app.errorhandler(500)
    def server_error(_):
        return render_template("error.html", msg="Hệ thống gặp lỗi khi xử lý yêu cầu. Vui lòng thử lại sau."), 500

    @app.errorhandler(413)
    def too_large(_):
        return render_template("error.html", msg="Tệp tải lên vượt quá dung lượng tối đa 5 MB."), 413

    @app.errorhandler(CSRFError)
    def handle_csrf_error(_):
        return (
            render_template(
                "error.html",
                msg="Phiên làm việc hoặc mã bảo mật CSRF đã hết hạn. Vui lòng tải lại trang và thử lại.",
            ),
            400,
        )

    app.register_blueprint(auth_bp)
    app.register_blueprint(tickets_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(kb_bp)

    # Skip automatic table creation during `flask db ...` migration CLI commands
    is_migrate_cli = len(sys.argv) >= 2 and "db" in sys.argv
    if not is_migrate_cli:
        with app.app_context():
            if not inspect(db.engine).has_table("users"):
                db.create_all()
                # Đánh dấu CSDL đã ở phiên bản migration mới nhất, để sau này chạy `flask db upgrade` không bị lỗi bảng đã tồn tại
                try:
                    from flask_migrate import stamp
                    stamp(directory=os.path.join(BASE_DIR, "migrations"))
                except Exception:
                    pass
            # Tạo inspector MỚI: inspector cũ còn giữ kết quả "chưa có bảng" nên trước đây
            # lần chạy đầu bỏ qua bước nạp dữ liệu mẫu (CSDL trống, không đăng nhập được).
            if inspect(db.engine).has_table("users"):
                _add_lockout_columns()
                seed_if_empty()
                # CSDL tạo từ phiên bản cũ chưa có bảng kb_articles: create_all() chỉ tạo bảng còn thiếu
                if not inspect(db.engine).has_table("kb_articles"):
                    db.create_all()
                seed_kb_if_empty()

    return app


def _add_lockout_columns():
    """CSDL tạo từ phiên bản cũ chưa có 2 cột chống dò mật khẩu: thêm vào, giữ nguyên dữ liệu."""
    cols = {c["name"] for c in inspect(db.engine).get_columns("users")}
    with db.engine.begin() as conn:
        if "failed_logins" not in cols:
            conn.exec_driver_sql("ALTER TABLE users ADD COLUMN failed_logins INTEGER NOT NULL DEFAULT 0")
        if "locked_until" not in cols:
            conn.exec_driver_sql("ALTER TABLE users ADD COLUMN locked_until TIMESTAMP")
