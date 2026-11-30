from app.extensions import db
from app.models.notification import Notification


def notify_user(
    user_id: int | None,
    title: str,
    message: str,
    category: str = "system",
    link_url: str | None = None,
    commit: bool = False,
) -> Notification | None:
    """Create an in-app notification for a target user if user_id is present."""
    if not user_id:
        return None
    notification = Notification(
        user_id=user_id,
        title=title[:140],
        message=message[:400],
        category=category,
        link_url=link_url,
    )
    db.session.add(notification)
    if commit:
        db.session.commit()
    return notification
