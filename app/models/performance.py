from datetime import date

from app.extensions import db
from app.models.user import utc_now


class PerformanceReview(db.Model):
    """Structured trainer performance rating and feedback record."""

    __tablename__ = "performance_reviews"

    id = db.Column(db.Integer, primary_key=True)
    trainer_id = db.Column(
        db.Integer,
        db.ForeignKey("trainers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("batches.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    rating = db.Column(db.Integer, nullable=False)
    punctuality_score = db.Column(db.Integer, nullable=False)
    delivery_score = db.Column(db.Integer, nullable=False)
    engagement_score = db.Column(db.Integer, nullable=False)
    feedback_comments = db.Column(db.Text, nullable=True)
    review_date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    trainer = db.relationship("Trainer", back_populates="performance_reviews")
    batch = db.relationship("Batch")
    reviewer = db.relationship("User", foreign_keys=[reviewer_id])

    def __repr__(self) -> str:
        return f"<PerformanceReview trainer={self.trainer_id} rating={self.rating}>"
