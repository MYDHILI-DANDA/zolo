"""Audit logging helper for security-sensitive actions."""
from typing import Any, Dict, Optional
from fastapi import Request
from sqlalchemy.orm import Session
from app.models.user import AuditLog, User


def log_audit_event(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    module: str = "shared",
    actor: Optional[User] = None,
    details: Optional[Dict[str, Any]] = None,
    request: Optional[Request] = None,
) -> AuditLog:
    """Persist a structured audit log entry."""
    ip = None
    if request and request.client:
        ip = request.client.host

    entry = AuditLog(
        actor_user_id=actor.id if actor else None,
        actor_email=actor.email if actor else None,
        actor_role=actor.role.name if (actor and actor.role) else None,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        module=module,
        details=details or {},
        ip_address=ip,
    )
    db.add(entry)
    db.commit()
    return entry
