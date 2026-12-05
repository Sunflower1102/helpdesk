from flask import Blueprint, g, redirect, render_template, url_for

from ..extensions import db
from ..models import Notification
from .auth import login_required

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@notifications_bp.route("/")
@login_required()
def index():
    items = (
        Notification.query.filter_by(user_id=g.user.id)
        .order_by(Notification.is_read.asc(), Notification.id.desc())
        .limit(50)
        .all()
    )
    return render_template("notifications.html", items=items)


@notifications_bp.route("/<int:nid>/open")
@login_required()
def open_item(nid: int):
    n = Notification.query.filter_by(id=nid, user_id=g.user.id).first()
    if n:
        n.is_read = True
        db.session.commit()
        if n.ticket_id:
            return redirect(url_for("tickets.detail", tid=n.ticket_id))
    return redirect(url_for("notifications.index"))


@notifications_bp.route("/read-all", methods=["POST"])
@login_required()
def mark_all_read():
    Notification.query.filter_by(user_id=g.user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return redirect(url_for("notifications.index"))
