from datetime import date, time, timedelta

from app.extensions import db
from app.models import (
    AttendanceRecord,
    Batch,
    Notification,
    PerformanceReview,
    Trainer,
    TrainerAssignment,
    TrainingProgram,
    User,
)


def seed_demo_data(
    admin_email: str = "admin@trainerplatform.com",
    admin_password: str = "ChangeMe123!",
) -> None:
    """Populate initial users, trainers, programs, batches, schedules, and analytics data."""
    if User.query.filter_by(email=admin_email).first():
        return

    admin = User(full_name="System Admin", email=admin_email, role=User.ROLE_ADMIN)
    admin.set_password(admin_password)

    manager = User(
        full_name="Priya Nair",
        email="manager@trainerplatform.com",
        role=User.ROLE_MANAGER,
    )
    manager.set_password("Manager123!")

    trainer_user_1 = User(
        full_name="Alex Mercer",
        email="alex.mercer@trainerplatform.com",
        role=User.ROLE_TRAINER,
    )
    trainer_user_1.set_password("Trainer123!")

    trainer_user_2 = User(
        full_name="Elena Rostova",
        email="elena.rostova@trainerplatform.com",
        role=User.ROLE_TRAINER,
    )
    trainer_user_2.set_password("Trainer123!")

    db.session.add_all([admin, manager, trainer_user_1, trainer_user_2])
    db.session.flush()

    t1 = Trainer(
        user_id=trainer_user_1.id,
        employee_code="TRN-1001",
        full_name="Alex Mercer",
        email=trainer_user_1.email,
        phone="+1-555-0101",
        specialization="Cloud Architecture & DevOps",
        certifications="AWS Solutions Architect, CKA",
        experience_years=8,
        employment_type=Trainer.EMPLOYMENT_FULL_TIME,
        hourly_rate=95.00,
        status=Trainer.STATUS_ACTIVE,
        bio="Senior cloud instructor specializing in Kubernetes and enterprise CI/CD.",
    )
    t2 = Trainer(
        user_id=trainer_user_2.id,
        employee_code="TRN-1002",
        full_name="Elena Rostova",
        email=trainer_user_2.email,
        phone="+1-555-0102",
        specialization="Python & Data Engineering",
        certifications="Databricks Certified Data Engineer",
        experience_years=6,
        employment_type=Trainer.EMPLOYMENT_FULL_TIME,
        hourly_rate=85.00,
        status=Trainer.STATUS_ACTIVE,
        bio="Backend and analytics trainer focused on scalable Python systems.",
    )
    t3 = Trainer(
        employee_code="TRN-1003",
        full_name="Marcus Vance",
        email="marcus.vance@trainerplatform.com",
        phone="+1-555-0103",
        specialization="Cybersecurity & Compliance",
        certifications="CISSP, CEH",
        experience_years=10,
        employment_type=Trainer.EMPLOYMENT_CONTRACT,
        hourly_rate=110.00,
        status=Trainer.STATUS_ON_LEAVE,
        bio="Security practitioner leading enterprise threat-modeling workshops.",
    )
    db.session.add_all([t1, t2, t3])
    db.session.flush()

    p1 = TrainingProgram(
        code="PRG-PY101",
        title="Enterprise Python & Flask Bootcamp",
        category="Software Engineering",
        description="Hands-on web engineering with Flask, SQLAlchemy, and MySQL.",
        duration_hours=40,
        level="intermediate",
        is_active=True,
    )
    p2 = TrainingProgram(
        code="PRG-CL201",
        title="Cloud Native Kubernetes Operations",
        category="Cloud & DevOps",
        description="Production container orchestration, observability, and security.",
        duration_hours=32,
        level="advanced",
        is_active=True,
    )
    db.session.add_all([p1, p2])
    db.session.flush()

    today = date.today()
    b1 = Batch(
        program_id=p1.id,
        batch_code="BTH-2026-01",
        name="Flask Q4 Cohort A",
        start_date=today - timedelta(days=5),
        end_date=today + timedelta(days=15),
        capacity=25,
        enrolled_count=22,
        mode="hybrid",
        location_or_link="Room 3B / Teams Link",
        status="ongoing",
    )
    b2 = Batch(
        program_id=p2.id,
        batch_code="BTH-2026-02",
        name="Kubernetes Ops Winter Batch",
        start_date=today + timedelta(days=2),
        end_date=today + timedelta(days=20),
        capacity=20,
        enrolled_count=16,
        mode="virtual",
        location_or_link="Virtual Lab Portal",
        status="planned",
    )
    db.session.add_all([b1, b2])
    db.session.flush()

    a1 = TrainerAssignment(
        trainer_id=t2.id,
        batch_id=b1.id,
        session_title="Flask Blueprints & Jinja2 Architecture",
        session_date=today - timedelta(days=2),
        start_time=time(9, 0),
        end_time=time(12, 0),
        role_in_batch="lead",
        status="completed",
        notes="Covered application factory and blueprint structure.",
    )
    a2 = TrainerAssignment(
        trainer_id=t1.id,
        batch_id=b1.id,
        session_title="MySQL Schema Design & Migrations",
        session_date=today,
        start_time=time(10, 0),
        end_time=time(13, 0),
        role_in_batch="lead",
        status="scheduled",
        notes="Live coding lab with Flask-Migrate.",
    )
    a3 = TrainerAssignment(
        trainer_id=t1.id,
        batch_id=b2.id,
        session_title="Cluster Networking & Ingress",
        session_date=today + timedelta(days=3),
        start_time=time(14, 0),
        end_time=time(17, 0),
        role_in_batch="lead",
        status="scheduled",
    )
    db.session.add_all([a1, a2, a3])
    db.session.flush()

    att1 = AttendanceRecord(
        assignment_id=a1.id,
        trainer_id=t2.id,
        date=a1.session_date,
        check_in_time=time(8, 55),
        check_out_time=time(12, 5),
        status="present",
        remarks="Started on schedule.",
        marked_by=manager.id,
    )
    db.session.add(att1)

    rev1 = PerformanceReview(
        trainer_id=t2.id,
        batch_id=b1.id,
        reviewer_id=manager.id,
        rating=5,
        punctuality_score=5,
        delivery_score=5,
        engagement_score=5,
        feedback_comments="Clear explanations and strong hands-on examples.",
        review_date=today - timedelta(days=1),
    )
    rev2 = PerformanceReview(
        trainer_id=t1.id,
        batch_id=b1.id,
        reviewer_id=admin.id,
        rating=4,
        punctuality_score=5,
        delivery_score=4,
        engagement_score=4,
        feedback_comments="Well-structured architecture lab and responsive Q&A.",
        review_date=today - timedelta(days=1),
    )
    db.session.add_all([rev1, rev2])

    notif1 = Notification(
        user_id=trainer_user_1.id,
        title="Upcoming Session Today",
        message="You are scheduled for 'MySQL Schema Design & Migrations' at 10:00.",
        category="schedule",
        link_url="/scheduling/my-schedule",
    )
    notif2 = Notification(
        user_id=admin.id,
        title="Platform Seeded",
        message="Demo trainers, programs, batches, and schedules are ready.",
        category="system",
        link_url="/",
    )
    db.session.add_all([notif1, notif2])
    db.session.commit()
