from datetime import date, datetime

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.blueprints.attendance.forms import AttendanceForm
from app.decorators import role_required
from app.extensions import db
from app.models import AttendanceRecord, Trainer, TrainerAssignment, User
from app.services.notifications import notify_user

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


def _parse_time_str(value: str | None):
    if not value:
        return None
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(value.strip(), fmt).time()
        except ValueError:
            continue
    return None


def _upsert_attendance(
    assignment: TrainerAssignment,
    status: str,
    check_in_time=None,
    check_out_time=None,
    remarks: str | None = None,
    marked_by_id: int | None = None,
) -> AttendanceRecord:
    record = AttendanceRecord.query.filter_by(assignment_id=assignment.id).first()
    if record is None:
        record = AttendanceRecord(
            assignment_id=assignment.id,
            trainer_id=assignment.trainer_id,
            date=assignment.session_date,
        )
        db.session.add(record)

    record.status = status
    record.date = assignment.session_date
    record.check_in_time = check_in_time
    record.check_out_time = check_out_time
    record.remarks = remarks
    record.marked_by = marked_by_id

    if status in ("present", "late") and assignment.status == "scheduled":
        assignment.status = "completed"

    return record


@attendance_bp.route("/")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def overview():
    date_str = request.args.get("date", "").strip()
    target_date = date.today()
    if date_str:
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            pass

    sessions = (
        TrainerAssignment.query.filter(
            TrainerAssignment.session_date == target_date,
            TrainerAssignment.status != "cancelled",
        )
        .order_by(TrainerAssignment.start_time.asc())
        .all()
    )
    return render_template(
        "attendance/overview.html",
        target_date=target_date,
        sessions=sessions,
    )


@attendance_bp.route("/assignment/<int:assignment_id>/mark", methods=["POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def mark_single(assignment_id: int):
    assignment = db.get_or_404(TrainerAssignment, assignment_id)
    status = request.form.get("status", "present").strip()
    if status not in AttendanceRecord.STATUSES:
        flash("Invalid attendance status.", "danger")
        return redirect(url_for("attendance.overview", date=assignment.session_date.isoformat()))

    check_in = _parse_time_str(request.form.get("check_in_time"))
    check_out = _parse_time_str(request.form.get("check_out_time"))
    remarks = (request.form.get("remarks") or "").strip()[:255] or None

    _upsert_attendance(
        assignment=assignment,
        status=status,
        check_in_time=check_in,
        check_out_time=check_out,
        remarks=remarks,
        marked_by_id=current_user.id,
    )

    if assignment.trainer and assignment.trainer.user_id and status == "absent":
        notify_user(
            user_id=assignment.trainer.user_id,
            title="Attendance Marked Absent",
            message=f"You were marked absent for '{assignment.session_title}' on {assignment.session_date}.",
            category="attendance",
            link_url=url_for("attendance.my_attendance"),
        )

    db.session.commit()
    flash(f"Attendance saved for {assignment.trainer.full_name} ({status}).", "success")
    return redirect(url_for("attendance.overview", date=assignment.session_date.isoformat()))


@attendance_bp.route("/mark", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def mark_attendance():
    form = AttendanceForm()
    assignments = (
        TrainerAssignment.query.filter(TrainerAssignment.status != "cancelled")
        .order_by(TrainerAssignment.session_date.desc(), TrainerAssignment.start_time.asc())
        .limit(100)
        .all()
    )
    form.assignment_id.choices = [
        (a.id, f"{a.session_date} | {a.trainer.full_name} - {a.session_title}")
        for a in assignments
    ]

    if not form.assignment_id.choices:
        flash("No scheduled sessions available to mark attendance.", "warning")
        return redirect(url_for("attendance.overview"))

    if form.validate_on_submit():
        assignment = db.get_or_404(TrainerAssignment, form.assignment_id.data)
        _upsert_attendance(
            assignment=assignment,
            status=form.status.data,
            check_in_time=form.check_in_time.data,
            check_out_time=form.check_out_time.data,
            remarks=form.remarks.data.strip() if form.remarks.data else None,
            marked_by_id=current_user.id,
        )
        db.session.commit()
        flash("Attendance record saved.", "success")
        return redirect(url_for("attendance.history"))

    return render_template("attendance/mark.html", form=form)


@attendance_bp.route("/history")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def history():
    trainer_id = request.args.get("trainer_id", type=int)
    status = request.args.get("status", "").strip()
    page = request.args.get("page", 1, type=int)

    query = AttendanceRecord.query
    if trainer_id:
        query = query.filter_by(trainer_id=trainer_id)
    if status in AttendanceRecord.STATUSES:
        query = query.filter_by(status=status)

    total_records = query.count()
    present_count = query.filter(AttendanceRecord.status.in_(["present", "late"])).count()
    rate = round((present_count / total_records) * 100, 1) if total_records else 0.0

    pagination = db.paginate(
        query.order_by(AttendanceRecord.date.desc(), AttendanceRecord.marked_at.desc()),
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )
    trainers = Trainer.query.order_by(Trainer.full_name.asc()).all()

    return render_template(
        "attendance/history.html",
        pagination=pagination,
        records=pagination.items,
        trainers=trainers,
        selected_trainer_id=trainer_id,
        selected_status=status,
        attendance_rate=rate,
    )


@attendance_bp.route("/my-attendance")
@login_required
def my_attendance():
    trainer = Trainer.query.filter_by(user_id=current_user.id).first()
    records = []
    rate = 0.0
    if trainer:
        records = (
            AttendanceRecord.query.filter_by(trainer_id=trainer.id)
            .order_by(AttendanceRecord.date.desc())
            .all()
        )
        present_count = sum(1 for r in records if r.status in ("present", "late"))
        rate = round((present_count / len(records)) * 100, 1) if records else 0.0

    return render_template(
        "attendance/my_attendance.html",
        trainer=trainer,
        records=records,
        attendance_rate=rate,
    )
