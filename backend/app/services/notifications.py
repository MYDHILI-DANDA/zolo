"""Database-backed notification service (no silent external messages)."""
from typing import Optional
from sqlalchemy.orm import Session
from app.models.user import Notification


def create_notification(
    db: Session,
    user_id: int,
    module: str,
    category: str,
    title: str,
    message: str,
    link: Optional[str] = None,
    is_synthetic: bool = False,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        module=module,
        category=category,
        title=title,
        message=message,
        link=link,
        is_read=False,
        is_synthetic=is_synthetic,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif
