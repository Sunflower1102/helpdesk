from datetime import datetime, timedelta

from ..constants import SLA_HOURS
from ..extensions import db
from ..models import Ticket, TicketLog, User, fmt_dt, now_dt
from .notifications import notify_users


def _fmt_delta(total_minutes: int) -> str:
    mins = abs(int(total_minutes))
    days, rem = divmod(mins, 1440)
    hours, m = divmod(rem, 60)
    if days > 0:
        return f"{days} ngày {hours} giờ" if hours else f"{days} ngày"
    if hours > 0:
        return f"{hours} giờ {m} phút" if m else f"{hours} giờ"
    return f"{max(1, m)} phút"


def calc_sla_due(created_dt: datetime, priority: str) -> datetime:
    hours = SLA_HOURS.get(priority, 8)
    return created_dt + timedelta(hours=hours)


def get_sla_info(ticket: Ticket) -> dict:
    due_dt = ticket.sla_due_at
    if not due_dt:
        base = ticket.created_at or now_dt()
        due_dt = base + timedelta(hours=SLA_HOURS.get(ticket.priority, 8))

    if ticket.status in ("Đã xử lý", "Đã đóng"):
        done_dt = ticket.resolved_at or ticket.closed_at or ticket.updated_at or now_dt()
        if done_dt <= due_dt:
            return {"state": "met", "label": "Đạt SLA", "css": "sla-met", "is_breached": False}
        late_mins = int((done_dt - due_dt).total_seconds() // 60)
        return {
            "state": "breached",
            "label": f"Trễ SLA {_fmt_delta(late_mins)}",
            "css": "sla-breach",
            "is_breached": True,
        }

    cur = now_dt()
    diff_mins = int((due_dt - cur).total_seconds() // 60)
    if diff_mins < 0:
        return {
            "state": "breached",
            "label": f"Quá hạn {_fmt_delta(diff_mins)}",
            "css": "sla-breach",
            "is_breached": True,
        }

    total_sla_mins = SLA_HOURS.get(ticket.priority, 8) * 60
    if diff_mins <= max(60, int(total_sla_mins * 0.25)):
        return {
            "state": "warning",
            "label": f"Còn {_fmt_delta(diff_mins)}",
            "css": "sla-warn",
            "is_breached": False,
        }
    return {
        "state": "ok",
        "label": f"Còn {_fmt_delta(diff_mins)}",
        "css": "sla-ok",
        "is_breached": False,
    }


def check_and_escalate_sla() -> int:
    """Flag newly breached open tickets, log escalation, and notify managers/assignee."""
    cur = now_dt()
    overdue = (
        Ticket.query.filter(
            Ticket.status.in_(["Mới tạo", "Đang xử lý"]),
            Ticket.sla_due_at.isnot(None),
            Ticket.sla_due_at < cur,
            Ticket.sla_escalated.is_(False),
        ).all()
    )
    if not overdue:
        return 0

    managers = User.query.filter(User.role.in_(["manager", "admin"]), User.is_active.is_(True)).all()
    system_actor = managers[0] if managers else User.query.first()
    count = 0
    for t in overdue:
        t.sla_escalated = True
        due_str = fmt_dt(t.sla_due_at)
        if system_actor:
            db.session.add(
                TicketLog(
                    ticket_id=t.id,
                    user_id=system_actor.id,
                    action="Cảnh báo quá hạn SLA",
                    old_value=t.priority,
                    new_value=f"Hạn SLA: {due_str}",
                    note="Hệ thống tự động leo thang cảnh báo đến Quản lý IT.",
                    created_at=cur,
                )
            )
        targets = list(managers)
        if t.assignee_user and t.assignee_user.is_active:
            targets.append(t.assignee_user)
        notify_users(
            targets,
            title=f"Quá hạn SLA: {t.ticket_code} ({t.priority})",
            message=f"Phiếu '{t.title}' đã quá hạn SLA ({due_str}). Cần ưu tiên xử lý ngay.",
            ticket_id=t.id,
            level="danger",
            broadcast_webhook=True,
        )
        count += 1

    db.session.commit()
    return count
