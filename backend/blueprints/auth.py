from functools import wraps
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from ..extensions import db
from ..models import User, hash_password

auth_bp = Blueprint("auth", __name__)


def load_logged_in_user():
    g.user = None
    uid = session.get("uid")
    if uid:
        u = db.session.get(User, uid)
        if u and u.is_active:
            g.user = u
        else:
            session.clear()


def login_required(roles=None):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not g.user:
                return redirect(url_for("auth.login"))
            if roles and g.user.role not in roles:
                abort(403)
            return f(*args, **kwargs)

        return wrapped

    return decorator


@auth_bp.route("/")
def index():
    return redirect(url_for("tickets.list_tickets") if g.user else url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("tickets.list_tickets"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        u = User.query.filter_by(username=username).first()
        if u and not u.is_active:
            flash("Tài khoản này đã bị khóa. Vui lòng liên hệ Quản trị hệ thống.", "danger")
        elif u and check_password_hash(u.password, password):
            session.clear()
            session.permanent = True
            session["uid"] = u.id
            return redirect(url_for("tickets.list_tickets"))
        else:
            flash("Sai tên đăng nhập hoặc mật khẩu. Vui lòng kiểm tra lại.", "danger")
    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required()
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


@auth_bp.route("/account/password", methods=["GET", "POST"])
@login_required()
def change_password():
    if request.method == "POST":
        old_pw = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")
        if not check_password_hash(g.user.password, old_pw):
            flash("Mật khẩu hiện tại không đúng.", "danger")
        elif len(new_pw) < 6:
            flash("Mật khẩu mới phải có ít nhất 6 ký tự.", "danger")
        elif new_pw != confirm_pw:
            flash("Mật khẩu xác nhận không khớp.", "danger")
        else:
            g.user.password = hash_password(new_pw)
            db.session.commit()
            flash("Đã đổi mật khẩu thành công.", "success")
            return redirect(url_for("tickets.list_tickets"))
    return render_template("account_password.html")
