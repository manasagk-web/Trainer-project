from app.extensions import db
from app.models.user import utc_now


class TrainingProgram(db.Model):
    """Reusable training curriculum/program definition."""

    __tablename__ = "training_programs"

    LEVELS = ("beginner", "intermediate", "advanced")

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    duration_hours = db.Column(db.Integer, nullable=False, default=8)
    level = db.Column(db.String(32), nullable=False, default="intermediate")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    batches = db.relationship(
        "Batch",
        back_populates="program",
        cascade="all, delete-orphan",
        order_by="Batch.start_date.desc()",
    )

    def __repr__(self) -> str:
        return f"<TrainingProgram {self.code}: {self.title}>"


class Batch(db.Model):
    """Scheduled cohort/delivery instance of a training program."""

    __tablename__ = "batches"

    MODES = ("in_person", "virtual", "hybrid")
    STATUSES = ("planned", "ongoing", "completed", "cancelled")

    id = db.Column(db.Integer, primary_key=True)
    program_id = db.Column(
        db.Integer,
        db.ForeignKey("training_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    batch_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=20)
    enrolled_count = db.Column(db.Integer, nullable=False, default=0)
    mode = db.Column(db.String(32), nullable=False, default="hybrid")
    location_or_link = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(32), nullable=False, default="planned", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    program = db.relationship("TrainingProgram", back_populates="batches")
    assignments = db.relationship(
        "TrainerAssignment",
        back_populates="batch",
        cascade="all, delete-orphan",
        order_by="TrainerAssignment.session_date.asc(), TrainerAssignment.start_time.asc()",
    )

    def __repr__(self) -> str:
        return f"<Batch {self.batch_code}: {self.name}>"
