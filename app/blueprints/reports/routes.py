import csv
import io

from flask import Blueprint, Response, flash, jsonify, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from app.decorators import role_required
from app.extensions import db
from app.models import (
    AttendanceRecord,
    Batch,
    Notification,
    PerformanceReview,
    Trainer,
    TrainerAssignment,
    User,
)

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _build_analytics_payload() -> dict:
    # Trainer workload (session counts per trainer)
    workload_rows = (
        db.session.query(Trainer.full_name, func.count(TrainerAssignment.id))
        .outerjoin(TrainerAssignment, Trainer.id == TrainerAssignment.trainer_id)
        .group_by(Trainer.id, Trainer.full_name)
        .order_by(func.count(TrainerAssignment.id).desc())
        .limit(8)
        .all()
    )

    # Top rated trainers
    rating_rows = (
        db.session.query(Trainer.full_name, func.avg(PerformanceReview.rating))
        .join(PerformanceReview, Trainer.id == PerformanceReview.trainer_id)
        .group_by(Trainer.id, Trainer.full_name)
        .order_by(func.avg(PerformanceReview.rating).desc())
        .limit(8)
        .all()
    )

    # Batch status distribution
    batch_status = {
        st.capitalize(): Batch.query.filter_by(status=st).count()
        for st in Batch.STATUSES
    }

    # Attendance distribution
    attendance_dist = {
        st.capitalize(): AttendanceRecord.query.filter_by(status=st).count()
        for st in AttendanceRecord.STATUSES
    }

    return {
        "workload": {
            "labels": [r[0] for r in workload_rows],
            "values": [int(r[1]) for r in workload_rows],
        },
        "ratings": {
            "labels": [r[0] for r in rating_rows],
            "values": [round(float(r[1]), 2) for r in rating_rows],
        },
        "batch_status": batch_status,
        "attendance": attendance_dist,
    }


@reports_bp.route("/")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def analytics():
    payload = _build_analytics_payload()
    total_sessions = TrainerAssignment.query.count()
    completed_sessions = TrainerAssignment.query.filter_by(status="completed").count()
    total_reviews = PerformanceReview.query.count()
    avg_score = db.session.query(func.avg(PerformanceReview.rating)).scalar()

    return render_template(
        "reports/analytics.html",
        analytics=payload,
        total_sessions=total_sessions,
        completed_sessions=completed_sessions,
        total_reviews=total_reviews,
        avg_score=round(float(avg_score), 2) if avg_score else 0.0,
    )


@reports_bp.route("/api/analytics")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def analytics_data():
    return jsonify(_build_analytics_payload())


def _csv_response(filename: str, headers: list[str], rows: list[list]) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@reports_bp.route("/export/trainers.csv")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def export_trainers():
    trainers = Trainer.query.order_by(Trainer.employee_code.asc()).all()
    rows = [
        [
            t.employee_code,
            t.full_name,
            t.email,
            t.phone or "",
            t.specialization,
            t.experience_years,
            t.employment_type,
            t.status,
            t.average_rating,
        ]
        for t in trainers
    ]
    return _csv_response(
        "trainers_report.csv",
        [
            "Employee Code",
            "Full Name",
            "Email",
            "Phone",
            "Specialization",
            "Experience Years",
            "Employment Type",
            "Status",
            "Average Rating",
        ],
        rows,
    )


@reports_bp.route("/export/attendance.csv")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def export_attendance():
    records = AttendanceRecord.query.order_by(AttendanceRecord.date.desc()).all()
    rows = [
        [
            r.date.isoformat(),
            r.trainer.employee_code,
            r.trainer.full_name,
            r.assignment.session_title,
            r.status,
            r.check_in_time.strftime("%H:%M") if r.check_in_time else "",
            r.check_out_time.strftime("%H:%M") if r.check_out_time else "",
            r.remarks or "",
        ]
        for r in records
    ]
    return _csv_response(
        "attendance_report.csv",
        [
            "Date",
            "Employee Code",
            "Trainer",
            "Session",
            "Status",
            "Check In",
            "Check Out",
            "Remarks",
        ],
        rows,
    )


@reports_bp.route("/export/performance.csv")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def export_performance():
    reviews = PerformanceReview.query.order_by(PerformanceReview.review_date.desc()).all()
    rows = [
        [
            r.review_date.isoformat(),
            r.trainer.employee_code,
            r.trainer.full_name,
            r.batch.batch_code if r.batch else "General",
            r.rating,
            r.punctuality_score,
            r.delivery_score,
            r.engagement_score,
            r.feedback_comments or "",
        ]
        for r in reviews
    ]
    return _csv_response(
        "performance_report.csv",
        [
            "Review Date",
            "Employee Code",
            "Trainer",
            "Batch",
            "Overall Rating",
            "Punctuality",
            "Delivery",
            "Engagement",
            "Comments",
        ],
        rows,
    )


@reports_bp.route("/notifications")
@login_required
def notifications():
    items = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return render_template("reports/notifications.html", notifications=items)


@reports_bp.route("/notifications/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_notification_read(notification_id: int):
    notif = db.get_or_404(Notification, notification_id)
    if notif.user_id != current_user.id:
        return jsonify({"error": "forbidden"}), 403
    notif.is_read = True
    db.session.commit()
    return redirect(url_for("reports.notifications"))


@reports_bp.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_all_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    flash("All notifications marked as read.", "info")
    return redirect(url_for("reports.notifications"))
