from app.extensions import db
from app.models.user import utc_now


class Trainer(db.Model):
    """Trainer profile storing expertise, employment details, and status."""

    __tablename__ = "trainers"

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_ON_LEAVE = "on_leave"
    STATUSES = (STATUS_ACTIVE, STATUS_INACTIVE, STATUS_ON_LEAVE)

    EMPLOYMENT_FULL_TIME = "full_time"
    EMPLOYMENT_CONTRACT = "contract"
    EMPLOYMENT_PART_TIME = "part_time"
    EMPLOYMENT_TYPES = (EMPLOYMENT_FULL_TIME, EMPLOYMENT_CONTRACT, EMPLOYMENT_PART_TIME)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True)
    employee_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False, index=True)
    email = db.Column(db.String(160), unique=True, nullable=False)
    phone = db.Column(db.String(40), nullable=True)
    specialization = db.Column(db.String(160), nullable=False, index=True)
    certifications = db.Column(db.Text, nullable=True)
    experience_years = db.Column(db.Integer, nullable=False, default=0)
    employment_type = db.Column(db.String(32), nullable=False, default=EMPLOYMENT_FULL_TIME)
    hourly_rate = db.Column(db.Numeric(10, 2), nullable=True)
    status = db.Column(db.String(32), nullable=False, default=STATUS_ACTIVE, index=True)
    bio = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="trainer_profile")
    assignments = db.relationship(
        "TrainerAssignment",
        back_populates="trainer",
        cascade="all, delete-orphan",
        order_by="TrainerAssignment.session_date.desc()",
    )
    attendance_records = db.relationship(
        "AttendanceRecord",
        back_populates="trainer",
        cascade="all, delete-orphan",
    )
    performance_reviews = db.relationship(
        "PerformanceReview",
        back_populates="trainer",
        cascade="all, delete-orphan",
        order_by="PerformanceReview.review_date.desc()",
    )

    @property
    def average_rating(self) -> float:
        if not self.performance_reviews:
            return 0.0
        total = sum(r.rating for r in self.performance_reviews)
        return round(total / len(self.performance_reviews), 2)

    def __repr__(self) -> str:
        return f"<Trainer {self.employee_code} - {self.full_name}>"
