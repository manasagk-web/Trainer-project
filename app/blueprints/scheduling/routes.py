from datetime import datetime

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.blueprints.scheduling.forms import AssignmentForm
from app.decorators import role_required
from app.extensions import db
from app.models import Batch, Trainer, TrainerAssignment, User
from app.services.notifications import notify_user

scheduling_bp = Blueprint("scheduling", __name__, url_prefix="/scheduling")


def _populate_assignment_choices(form: AssignmentForm) -> None:
    trainers = Trainer.query.filter(Trainer.status != Trainer.STATUS_INACTIVE).order_by(Trainer.full_name.asc()).all()
    batches = Batch.query.filter(Batch.status != "cancelled").order_by(Batch.start_date.desc()).all()
    form.trainer_id.choices = [(t.id, f"{t.full_name} ({t.employee_code})") for t in trainers]
    form.batch_id.choices = [(b.id, f"{b.batch_code} - {b.name}") for b in batches]


@scheduling_bp.route("/")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def list_assignments():
    trainer_id = request.args.get("trainer_id", type=int)
    batch_id = request.args.get("batch_id", type=int)
    status = request.args.get("status", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()
    page = request.args.get("page", 1, type=int)

    query = TrainerAssignment.query
    if trainer_id:
        query = query.filter_by(trainer_id=trainer_id)
    if batch_id:
        query = query.filter_by(batch_id=batch_id)
    if status in TrainerAssignment.STATUSES:
        query = query.filter_by(status=status)
    if date_from:
        try:
            query = query.filter(TrainerAssignment.session_date >= datetime.strptime(date_from, "%Y-%m-%d").date())
        except ValueError:
            pass
    if date_to:
        try:
            query = query.filter(TrainerAssignment.session_date <= datetime.strptime(date_to, "%Y-%m-%d").date())
        except ValueError:
            pass

    pagination = db.paginate(
        query.order_by(TrainerAssignment.session_date.desc(), TrainerAssignment.start_time.asc()),
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )
    trainers = Trainer.query.order_by(Trainer.full_name.asc()).all()
    batches = Batch.query.order_by(Batch.start_date.desc()).all()

    return render_template(
        "scheduling/list.html",
        pagination=pagination,
        assignments=pagination.items,
        trainers=trainers,
        batches=batches,
        selected_trainer_id=trainer_id,
        selected_batch_id=batch_id,
        selected_status=status,
        date_from=date_from,
        date_to=date_to,
    )


@scheduling_bp.route("/new", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def create_assignment():
    form = AssignmentForm()
    _populate_assignment_choices(form)

    if not form.trainer_id.choices or not form.batch_id.choices:
        flash("Both an active trainer and an active batch are required before scheduling.", "warning")
        return redirect(url_for("scheduling.list_assignments"))

    if form.validate_on_submit():
        if form.status.data != "cancelled":
            conflict = TrainerAssignment.find_conflict(
                trainer_id=form.trainer_id.data,
                session_date=form.session_date.data,
                start_time=form.start_time.data,
                end_time=form.end_time.data,
            )
            if conflict:
                flash(
                    f"Scheduling conflict: Trainer is already booked for '{conflict.session_title}' "
                    f"({conflict.start_time.strftime('%H:%M')} - {conflict.end_time.strftime('%H:%M')}).",
                    "danger",
                )
                return render_template("scheduling/form.html", form=form, is_edit=False)

        assignment = TrainerAssignment(
            trainer_id=form.trainer_id.data,
            batch_id=form.batch_id.data,
            session_title=form.session_title.data.strip(),
            session_date=form.session_date.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data,
            role_in_batch=form.role_in_batch.data,
            status=form.status.data,
            notes=form.notes.data.strip() if form.notes.data else None,
        )
        db.session.add(assignment)
        db.session.flush()

        trainer = db.session.get(Trainer, assignment.trainer_id)
        if trainer and trainer.user_id:
            notify_user(
                user_id=trainer.user_id,
                title="New Session Assigned",
                message=(
                    f"Assigned to '{assignment.session_title}' on "
                    f"{assignment.session_date.strftime('%Y-%m-%d')} "
                    f"({assignment.start_time.strftime('%H:%M')} - {assignment.end_time.strftime('%H:%M')})."
                ),
                category="schedule",
                link_url=url_for("scheduling.my_schedule"),
            )

        db.session.commit()
        flash("Trainer assignment scheduled successfully.", "success")
        return redirect(url_for("scheduling.list_assignments"))

    return render_template("scheduling/form.html", form=form, is_edit=False)


@scheduling_bp.route("/<int:assignment_id>/edit", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def edit_assignment(assignment_id: int):
    assignment = db.get_or_404(TrainerAssignment, assignment_id)
    form = AssignmentForm(obj=assignment)
    _populate_assignment_choices(form)

    if form.validate_on_submit():
        if form.status.data != "cancelled":
            conflict = TrainerAssignment.find_conflict(
                trainer_id=form.trainer_id.data,
                session_date=form.session_date.data,
                start_time=form.start_time.data,
                end_time=form.end_time.data,
                exclude_id=assignment.id,
            )
            if conflict:
                flash(
                    f"Scheduling conflict with '{conflict.session_title}' "
                    f"({conflict.start_time.strftime('%H:%M')} - {conflict.end_time.strftime('%H:%M')}).",
                    "danger",
                )
                return render_template("scheduling/form.html", form=form, assignment=assignment, is_edit=True)

        assignment.trainer_id = form.trainer_id.data
        assignment.batch_id = form.batch_id.data
        assignment.session_title = form.session_title.data.strip()
        assignment.session_date = form.session_date.data
        assignment.start_time = form.start_time.data
        assignment.end_time = form.end_time.data
        assignment.role_in_batch = form.role_in_batch.data
        assignment.status = form.status.data
        assignment.notes = form.notes.data.strip() if form.notes.data else None

        trainer = db.session.get(Trainer, assignment.trainer_id)
        if trainer and trainer.user_id:
            notify_user(
                user_id=trainer.user_id,
                title="Schedule Updated",
                message=(
                    f"Session '{assignment.session_title}' on {assignment.session_date.strftime('%Y-%m-%d')} "
                    f"was updated (status: {assignment.status})."
                ),
                category="schedule",
                link_url=url_for("scheduling.my_schedule"),
            )

        db.session.commit()
        flash("Assignment updated.", "success")
        return redirect(url_for("scheduling.list_assignments"))

    return render_template("scheduling/form.html", form=form, assignment=assignment, is_edit=True)


@scheduling_bp.route("/<int:assignment_id>/status", methods=["POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def update_status(assignment_id: int):
    assignment = db.get_or_404(TrainerAssignment, assignment_id)
    new_status = request.form.get("status", "").strip()
    if new_status in TrainerAssignment.STATUSES:
        assignment.status = new_status
        db.session.commit()
        flash(f"Session status updated to {new_status}.", "info")
    return redirect(url_for("scheduling.list_assignments"))


@scheduling_bp.route("/<int:assignment_id>/delete", methods=["POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def delete_assignment(assignment_id: int):
    assignment = db.get_or_404(TrainerAssignment, assignment_id)
    db.session.delete(assignment)
    db.session.commit()
    flash("Assignment deleted.", "info")
    return redirect(url_for("scheduling.list_assignments"))


@scheduling_bp.route("/my-schedule")
@login_required
def my_schedule():
    trainer = Trainer.query.filter_by(user_id=current_user.id).first()
    assignments = []
    if trainer:
        assignments = (
            TrainerAssignment.query.filter_by(trainer_id=trainer.id)
            .order_by(TrainerAssignment.session_date.desc(), TrainerAssignment.start_time.asc())
            .all()
        )
    return render_template("scheduling/my_schedule.html", trainer=trainer, assignments=assignments)
