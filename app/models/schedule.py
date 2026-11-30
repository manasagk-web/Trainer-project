from app.extensions import db
from app.models.user import utc_now


class TrainerAssignment(db.Model):
    """Scheduled training session assigning a trainer to a batch."""

    __tablename__ = "trainer_assignments"

    ROLES = ("lead", "assistant")
    STATUSES = ("scheduled", "completed", "cancelled")

    id = db.Column(db.Integer, primary_key=True)
    trainer_id = db.Column(
        db.Integer,
        db.ForeignKey("trainers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("batches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_title = db.Column(db.String(160), nullable=False)
    session_date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    role_in_batch = db.Column(db.String(32), nullable=False, default="lead")
    status = db.Column(db.String(32), nullable=False, default="scheduled", index=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    trainer = db.relationship("Trainer", back_populates="assignments")
    batch = db.relationship("Batch", back_populates="assignments")
    attendance_record = db.relationship(
        "AttendanceRecord",
        back_populates="assignment",
        uselist=False,
        cascade="all, delete-orphan",
    )

    @staticmethod
    def find_conflict(trainer_id: int, session_date, start_time, end_time, exclude_id: int | None = None):
        """Return an overlapping non-cancelled assignment for the same trainer, if any."""
        query = TrainerAssignment.query.filter(
            TrainerAssignment.trainer_id == trainer_id,
            TrainerAssignment.session_date == session_date,
            TrainerAssignment.status != "cancelled",
            TrainerAssignment.start_time < end_time,
            TrainerAssignment.end_time > start_time,
        )
        if exclude_id is not None:
            query = query.filter(TrainerAssignment.id != exclude_id)
        return query.first()

    def __repr__(self) -> str:
        return f"<TrainerAssignment trainer={self.trainer_id} batch={self.batch_id} {self.session_date}>"
