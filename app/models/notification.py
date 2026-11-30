from app.extensions import db
from app.models.user import utc_now


class Notification(db.Model):
    """In-app notification delivered to a user."""

    __tablename__ = "notifications"

    CATEGORIES = ("schedule", "attendance", "performance", "system")

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(140), nullable=False)
    message = db.Column(db.String(400), nullable=False)
    category = db.Column(db.String(32), nullable=False, default="system")
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    link_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)

    user = db.relationship("User", back_populates="notifications")

    def __repr__(self) -> str:
        return f"<Notification user={self.user_id} read={self.is_read} title={self.title}>"
