from app.extensions import db
from app.models.user import utc_now


class AttendanceRecord(db.Model):
    """Attendance entry tied to a scheduled trainer session."""

    __tablename__ = "attendance_records"

    STATUSES = ("present", "absent", "late", "excused")

    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(
        db.Integer,
        db.ForeignKey("trainer_assignments.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    trainer_id = db.Column(
        db.Integer,
        db.ForeignKey("trainers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    date = db.Column(db.Date, nullable=False, index=True)
    check_in_time = db.Column(db.Time, nullable=True)
    check_out_time = db.Column(db.Time, nullable=True)
    status = db.Column(db.String(32), nullable=False, default="present", index=True)
    remarks = db.Column(db.String(255), nullable=True)
    marked_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    marked_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    assignment = db.relationship("TrainerAssignment", back_populates="attendance_record")
    trainer = db.relationship("Trainer", back_populates="attendance_records")
    marker = db.relationship("User", foreign_keys=[marked_by])

    def __repr__(self) -> str:
        return f"<AttendanceRecord trainer={self.trainer_id} date={self.date} status={self.status}>"
