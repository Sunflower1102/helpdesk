from __future__ import annotations  # Python 3.9

import json
import smtplib
import threading
import urllib.request
from email.message import EmailMessage
from flask import current_app

from ..extensions import db
from ..models import Notification, User, now_dt


def _send_email_async(cfg: dict, recipients: list[str], subject: str, body: str):
    if not cfg.get("SMTP_HOST") or not recipients:
        return
    try:
        msg = EmailMessage()
        msg["Subject"] = f"[IT Helpdesk Minh Phát] {subject}"
        msg["From"] = cfg.get("SMTP_FROM") or "helpdesk@minhphat.vn"
        msg["To"] = ", ".join(recipients)
        msg.set_content(body)

        with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=8) as server:
            if cfg.get("SMTP_USE_TLS"):
                server.starttls()
            if cfg.get("SMTP_USER") and cfg.get("SMTP_PASS"):
                server.login(cfg["SMTP_USER"], cfg["SMTP_PASS"])
            server.send_message(msg)
    except Exception:
        pass


def _post_webhook_async(url: str, payload: dict):
    if not url:
        return
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=6):
            pass
    except Exception:
        pass


def notify_users(
    users: list[User],
    title: str,
    message: str,
    ticket_id: int | None = None,
    level: str = "info",
    broadcast_webhook: bool = False,
):
    seen_ids = set()
    emails = []
    ts = now_dt()
    for u in users:
        if not u or not u.is_active or u.id in seen_ids:
            continue
        seen_ids.add(u.id)
        db.session.add(
            Notification(
                user_id=u.id,
                ticket_id=ticket_id,
                title=title[:160],
                message=message,
                level=level,
                is_read=False,
                created_at=ts,
            )
        )
        if u.email:
            emails.append(u.email)

    try:
        cfg = {
            "SMTP_HOST": current_app.config.get("SMTP_HOST", ""),
            "SMTP_PORT": current_app.config.get("SMTP_PORT", 587),
            "SMTP_USER": current_app.config.get("SMTP_USER", ""),
            "SMTP_PASS": current_app.config.get("SMTP_PASS", ""),
            "SMTP_FROM": current_app.config.get("SMTP_FROM", ""),
            "SMTP_USE_TLS": current_app.config.get("SMTP_USE_TLS", True),
            "TEAMS_WEBHOOK_URL": current_app.config.get("TEAMS_WEBHOOK_URL", ""),
            "SLACK_WEBHOOK_URL": current_app.config.get("SLACK_WEBHOOK_URL", ""),
        }
    except RuntimeError:
        return

    if cfg["SMTP_HOST"] and emails:
        threading.Thread(
            target=_send_email_async,
            args=(cfg, emails, title, f"{title}\n\n{message}"),
            daemon=True,
        ).start()

    if broadcast_webhook:
        if cfg["TEAMS_WEBHOOK_URL"]:
            threading.Thread(
                target=_post_webhook_async,
                args=(cfg["TEAMS_WEBHOOK_URL"], {"text": f"**{title}**\n\n{message}"}),
                daemon=True,
            ).start()
        if cfg["SLACK_WEBHOOK_URL"]:
            threading.Thread(
                target=_post_webhook_async,
                args=(cfg["SLACK_WEBHOOK_URL"], {"text": f"*{title}*\n{message}"}),
                daemon=True,
            ).start()
