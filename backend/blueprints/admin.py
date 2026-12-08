from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from ..constants import ROLE_NAME
from ..extensions import db
from ..models import Category, Department, User, hash_password
from .auth import login_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@login_required(["admin"])
def index():
    tab = request.args.get("tab", "users")
    users = User.query.order_by(User.is_active.desc(), User.role.asc(), User.full_name.asc()).all()
    departments = Department.query.order_by(Department.is_active.desc(), Department.name.asc()).all()
    categories = Category.query.order_by(Category.is_active.desc(), Category.name.asc()).all()
    return render_template(
        "admin.html",
        tab=tab,
        users=users,
        departments=departments,
        categories=categories,
    )


@admin_bp.route("/users/create", methods=["POST"])
@login_required(["admin"])
def create_user():
    username = request.form.get("username", "").strip().lower()
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower() or None
    role = request.form.get("role", "").strip()
    dept_name = request.form.get("department", "").strip()
    password = request.form.get("password", "").strip()

    dept = Department.query.filter_by(name=dept_name).first()
    if not username or not full_name or role not in ROLE_NAME or not dept or len(password) < 6:
        flash("Vui lòng nhập đầy đủ thông tin (mật khẩu tối thiểu 6 ký tự).", "danger")
        return redirect(url_for("admin.index", tab="users"))
    if User.query.filter_by(username=username).first():
        flash(f"Tên đăng nhập '{username}' đã tồn tại.", "danger")
        return redirect(url_for("admin.index", tab="users"))
    if email and User.query.filter_by(email=email).first():
        flash(f"Email '{email}' đã được sử dụng cho tài khoản khác.", "danger")
        return redirect(url_for("admin.index", tab="users"))

    db.session.add(
        User(
            username=username,
            password=hash_password(password),
            full_name=full_name,
            email=email,
            role=role,
            department_id=dept.id,
            is_active=True,
        )
    )
    db.session.commit()
    flash(f"Đã tạo tài khoản '{username}' ({ROLE_NAME[role]}).", "success")
    return redirect(url_for("admin.index", tab="users"))


@admin_bp.route("/users/<int:uid>/update", methods=["POST"])
@login_required(["admin"])
def update_user(uid: int):
    u = db.session.get(User, uid)
    if not u:
        flash("Không tìm thấy tài khoản.", "danger")
        return redirect(url_for("admin.index", tab="users"))

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower() or None
    role = request.form.get("role", "").strip()
    dept_name = request.form.get("department", "").strip()
    dept = Department.query.filter_by(name=dept_name).first()

    if not full_name or role not in ROLE_NAME or not dept:
        flash("Thông tin cập nhật không hợp lệ.", "danger")
        return redirect(url_for("admin.index", tab="users"))
    if u.id == g.user.id and role != "admin":
        flash("Không thể tự hạ quyền Quản trị hệ thống của chính mình.", "danger")
        return redirect(url_for("admin.index", tab="users"))
    if email and User.query.filter(User.email == email, User.id != u.id).first():
        flash(f"Email '{email}' đã được sử dụng cho tài khoản khác.", "danger")
        return redirect(url_for("admin.index", tab="users"))

    u.full_name = full_name
    u.email = email
    u.role = role
    u.department_id = dept.id
    db.session.commit()
    flash(f"Đã cập nhật tài khoản '{u.username}'.", "success")
    return redirect(url_for("admin.index", tab="users"))


@admin_bp.route("/users/<int:uid>/toggle", methods=["POST"])
@login_required(["admin"])
def toggle_user(uid: int):
    u = db.session.get(User, uid)
    if not u:
        flash("Không tìm thấy tài khoản.", "danger")
        return redirect(url_for("admin.index", tab="users"))
    if u.id == g.user.id:
        flash("Không thể tự khóa tài khoản đang đăng nhập.", "danger")
        return redirect(url_for("admin.index", tab="users"))
    u.is_active = not u.is_active
    db.session.commit()
    flash(f"Đã {'mở khóa' if u.is_active else 'khóa'} tài khoản '{u.username}'.", "success")
    return redirect(url_for("admin.index", tab="users"))


@admin_bp.route("/users/<int:uid>/unlock", methods=["POST"])
@login_required(["admin"])
def unlock_user(uid: int):
    """Gỡ khóa tạm do nhập sai mật khẩu nhiều lần (không đổi mật khẩu)."""
    u = db.session.get(User, uid)
    if not u:
        flash("Không tìm thấy tài khoản.", "danger")
        return redirect(url_for("admin.index", tab="users"))
    u.failed_logins, u.locked_until = 0, None
    db.session.commit()
    flash(f"Đã gỡ khóa tạm cho tài khoản '{u.username}'.", "success")
    return redirect(url_for("admin.index", tab="users"))


@admin_bp.route("/users/<int:uid>/reset-password", methods=["POST"])
@login_required(["admin"])
def reset_password(uid: int):
    u = db.session.get(User, uid)
    new_pw = request.form.get("new_password", "").strip()
    if not u or len(new_pw) < 6:
        flash("Mật khẩu mới phải có ít nhất 6 ký tự.", "danger")
        return redirect(url_for("admin.index", tab="users"))
    u.password = hash_password(new_pw)
    u.failed_logins, u.locked_until = 0, None   # đặt lại mật khẩu thì gỡ luôn khóa tạm
    db.session.commit()
    flash(f"Đã đặt lại mật khẩu cho tài khoản '{u.username}'.", "success")
    return redirect(url_for("admin.index", tab="users"))


@admin_bp.route("/departments/create", methods=["POST"])
@login_required(["admin"])
def create_department():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Vui lòng nhập tên phòng ban.", "danger")
    elif Department.query.filter_by(name=name).first():
        flash("Phòng ban này đã tồn tại.", "danger")
    else:
        db.session.add(Department(name=name, is_active=True))
        db.session.commit()
        flash(f"Đã thêm phòng ban '{name}'.", "success")
    return redirect(url_for("admin.index", tab="departments"))


@admin_bp.route("/departments/<int:did>/toggle", methods=["POST"])
@login_required(["admin"])
def toggle_department(did: int):
    d = db.session.get(Department, did)
    if d:
        d.is_active = not d.is_active
        db.session.commit()
        flash(f"Đã {'kích hoạt' if d.is_active else 'ẩn'} phòng ban '{d.name}'.", "success")
    return redirect(url_for("admin.index", tab="departments"))


@admin_bp.route("/categories/create", methods=["POST"])
@login_required(["admin"])
def create_category():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Vui lòng nhập tên danh mục.", "danger")
    elif Category.query.filter_by(name=name).first():
        flash("Danh mục này đã tồn tại.", "danger")
    else:
        db.session.add(Category(name=name, is_active=True))
        db.session.commit()
        flash(f"Đã thêm danh mục '{name}'.", "success")
    return redirect(url_for("admin.index", tab="categories"))


@admin_bp.route("/categories/<int:cid>/toggle", methods=["POST"])
@login_required(["admin"])
def toggle_category(cid: int):
    c = db.session.get(Category, cid)
    if c:
        c.is_active = not c.is_active
        db.session.commit()
        flash(f"Đã {'kích hoạt' if c.is_active else 'ẩn'} danh mục '{c.name}'.", "success")
    return redirect(url_for("admin.index", tab="categories"))
