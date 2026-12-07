from __future__ import annotations  # Python 3.9

from flask import Blueprint, abort, flash, g, jsonify, redirect, render_template, request, url_for

from ..extensions import db
from ..models import Category, KbArticle, now_dt
from ..services import search_articles
from .auth import login_required

kb_bp = Blueprint("kb", __name__, url_prefix="/kb")
EDITORS = ("manager", "admin", "it_support")


@kb_bp.route("/")
@login_required()
def index():
    q = request.args.get("q", "").strip()
    cat = request.args.get("category", "").strip()
    if q:
        items = search_articles(q, limit=50, min_score=1)
    else:
        items = KbArticle.query.filter_by(is_active=True).order_by(KbArticle.views.desc(), KbArticle.id.asc()).all()
    if cat:
        items = [a for a in items if a.category == cat]
    return render_template("kb_list.html", items=items, q=q, cat=cat, can_edit=g.user.role in EDITORS)


@kb_bp.route("/<int:aid>")
@login_required()
def view(aid: int):
    a = db.session.get(KbArticle, aid)
    if not a or (not a.is_active and g.user.role not in EDITORS):
        abort(404)
    a.views = (a.views or 0) + 1
    db.session.commit()
    related = [x for x in KbArticle.query.filter_by(is_active=True, category_id=a.category_id).limit(4) if x.id != a.id][:3]
    return render_template("kb_view.html", a=a, related=related, can_edit=g.user.role in EDITORS)


@kb_bp.route("/<int:aid>/helpful", methods=["POST"])
@login_required()
def helpful(aid: int):
    a = db.session.get(KbArticle, aid)
    if not a:
        abort(404)
    a.helpful = (a.helpful or 0) + 1
    db.session.commit()
    flash("Cảm ơn bạn! Rất vui vì bài viết đã giúp bạn tự xử lý được sự cố.", "success")
    return redirect(url_for("kb.view", aid=aid))


@kb_bp.route("/suggest")
@login_required()
def suggest():
    q = request.args.get("q", "").strip()[:200]
    items = search_articles(q) if len(q) >= 4 else []
    return jsonify(
        [
            dict(id=a.id, title=a.title, summary=a.summary, category=a.category, url=url_for("kb.view", aid=a.id))
            for a in items
        ]
    )


def _form_save(a: KbArticle | None):
    f = request.form
    title = f.get("title", "").strip()
    body = f.get("body", "").strip()
    if not title or not body:
        flash("Vui lòng nhập tiêu đề và nội dung bài viết.", "danger")
        return None
    cat = Category.query.filter_by(name=f.get("category", "")).first()
    ts = now_dt()
    if a is None:
        a = KbArticle(author_id=g.user.id, created_at=ts)
        db.session.add(a)
    a.title = title[:200]
    a.body = body
    a.keywords = f.get("keywords", "").strip()[:400] or None
    a.category_id = cat.id if cat else None
    a.is_active = f.get("is_active", "1") == "1"
    a.updated_at = ts
    db.session.commit()
    return a


@kb_bp.route("/new", methods=["GET", "POST"])
@login_required(list(EDITORS))
def create():
    if request.method == "POST":
        a = _form_save(None)
        if a:
            flash("Đã thêm bài viết vào Kho kiến thức.", "success")
            return redirect(url_for("kb.view", aid=a.id))
        return render_template("kb_form.html", a=None, f=request.form)
    return render_template("kb_form.html", a=None, f={})


@kb_bp.route("/<int:aid>/edit", methods=["GET", "POST"])
@login_required(list(EDITORS))
def edit(aid: int):
    a = db.session.get(KbArticle, aid)
    if not a:
        abort(404)
    if request.method == "POST":
        if _form_save(a):
            flash("Đã lưu bài viết.", "success")
            return redirect(url_for("kb.view", aid=a.id))
        return render_template("kb_form.html", a=a, f=request.form)
    return render_template("kb_form.html", a=a, f={})
