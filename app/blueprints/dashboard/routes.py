from datetime import date, timedelta

from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required
from sqlalchemy import func

from app.extensions import db
from app.models import (
    AttendanceRecord,
    Batch,
    PerformanceReview,
    Trainer,
    TrainerAssignment,
    TrainingProgram,
    User,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/health")
def health():
    """Lightweight health check endpoint verifying MySQL/DB connectivity."""
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"status": "ok", "database": "connected"}), 200
    except Exception as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 500


@dashboard_bp.route("/")
@login_required
def index():
    today = date.today()
    week_end = today + timedelta(days=7)

    if current_user.role == User.ROLE_TRAINER:
        trainer = Trainer.query.filter_by(user_id=current_user.id).first()
        upcoming_sessions = []
        recent_attendance = []
        recent_reviews = []
        avg_rating = 0.0
        attendance_rate = 0.0

        if trainer:
            upcoming_sessions = (
                TrainerAssignment.query.filter(
                    TrainerAssignment.trainer_id == trainer.id,
                    TrainerAssignment.session_date >= today,
                    TrainerAssignment.status != "cancelled",
                )
                .order_by(TrainerAssignment.session_date.asc(), TrainerAssignment.start_time.asc())
                .limit(6)
                .all()
            )
            recent_attendance = (
                AttendanceRecord.query.filter_by(trainer_id=trainer.id)
                .order_by(AttendanceRecord.date.desc())
                .limit(5)
                .all()
            )
            recent_reviews = (
                PerformanceReview.query.filter_by(trainer_id=trainer.id)
                .order_by(PerformanceReview.review_date.desc())
                .limit(5)
                .all()
            )
            avg_rating = trainer.average_rating
            total_att = AttendanceRecord.query.filter_by(trainer_id=trainer.id).count()
            present_att = AttendanceRecord.query.filter(
                AttendanceRecord.trainer_id == trainer.id,
                AttendanceRecord.status.in_(["present", "late"]),
            ).count()
            attendance_rate = round((present_att / total_att) * 100, 1) if total_att else 0.0

        return render_template(
            "dashboard/trainer_index.html",
            trainer=trainer,
            upcoming_sessions=upcoming_sessions,
            recent_attendance=recent_attendance,
            recent_reviews=recent_reviews,
            avg_rating=avg_rating,
            attendance_rate=attendance_rate,
            today=today,
        )

    # Admin / Manager Dashboard
    active_trainers = Trainer.query.filter_by(status=Trainer.STATUS_ACTIVE).count()
    total_trainers = Trainer.query.count()
    ongoing_batches = Batch.query.filter_by(status="ongoing").count()
    active_programs = TrainingProgram.query.filter_by(is_active=True).count()
    todays_sessions_count = TrainerAssignment.query.filter(
        TrainerAssignment.session_date == today,
        TrainerAssignment.status != "cancelled",
    ).count()

    total_att = AttendanceRecord.query.count()
    present_att = AttendanceRecord.query.filter(
        AttendanceRecord.status.in_(["present", "late"])
    ).count()
    attendance_rate = round((present_att / total_att) * 100, 1) if total_att else 0.0

    avg_rating_val = db.session.query(func.avg(PerformanceReview.rating)).scalar()
    avg_rating = round(float(avg_rating_val), 2) if avg_rating_val else 0.0

    upcoming_sessions = (
        TrainerAssignment.query.filter(
            TrainerAssignment.session_date >= today,
            TrainerAssignment.session_date <= week_end,
            TrainerAssignment.status != "cancelled",
        )
        .order_by(TrainerAssignment.session_date.asc(), TrainerAssignment.start_time.asc())
        .limit(8)
        .all()
    )

    recent_reviews = (
        PerformanceReview.query.order_by(PerformanceReview.review_date.desc())
        .limit(5)
        .all()
    )

    # Chart payloads for Chart.js
    trainer_status_counts = {
        "Active": Trainer.query.filter_by(status=Trainer.STATUS_ACTIVE).count(),
        "On Leave": Trainer.query.filter_by(status=Trainer.STATUS_ON_LEAVE).count(),
        "Inactive": Trainer.query.filter_by(status=Trainer.STATUS_INACTIVE).count(),
    }

    attendance_breakdown = {
        "Present": AttendanceRecord.query.filter_by(status="present").count(),
        "Late": AttendanceRecord.query.filter_by(status="late").count(),
        "Absent": AttendanceRecord.query.filter_by(status="absent").count(),
        "Excused": AttendanceRecord.query.filter_by(status="excused").count(),
    }

    return render_template(
        "dashboard/index.html",
        active_trainers=active_trainers,
        total_trainers=total_trainers,
        ongoing_batches=ongoing_batches,
        active_programs=active_programs,
        todays_sessions_count=todays_sessions_count,
        attendance_rate=attendance_rate,
        avg_rating=avg_rating,
        upcoming_sessions=upcoming_sessions,
        recent_reviews=recent_reviews,
        trainer_status_counts=trainer_status_counts,
        attendance_breakdown=attendance_breakdown,
        today=today,
    )
