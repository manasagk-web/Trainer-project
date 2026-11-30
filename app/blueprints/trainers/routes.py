from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy import or_

from app.blueprints.trainers.forms import TrainerForm
from app.decorators import role_required
from app.extensions import db
from app.models import AttendanceRecord, PerformanceReview, Trainer, TrainerAssignment, User

trainers_bp = Blueprint("trainers", __name__, url_prefix="/trainers")


def _populate_user_choices(form: TrainerForm, current_trainer_user_id: int | None = None) -> None:
    linked_ids = {
        t.user_id for t in Trainer.query.filter(Trainer.user_id.isnot(None)).all()
    }
    if current_trainer_user_id in linked_ids:
        linked_ids.remove(current_trainer_user_id)

    users = (
        User.query.filter_by(role=User.ROLE_TRAINER, is_active=True)
        .order_by(User.full_name.asc())
        .all()
    )
    choices = [(0, "-- Not linked --")]
    for u in users:
        if u.id not in linked_ids:
            choices.append((u.id, f"{u.full_name} ({u.email})"))
    form.user_id.choices = choices


@trainers_bp.route("/")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def list_trainers():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    page = request.args.get("page", 1, type=int)

    query = Trainer.query
    if q:
        like_pattern = f"%{q}%"
        query = query.filter(
            or_(
                Trainer.full_name.ilike(like_pattern),
                Trainer.employee_code.ilike(like_pattern),
                Trainer.specialization.ilike(like_pattern),
                Trainer.email.ilike(like_pattern),
            )
        )
    if status in Trainer.STATUSES:
        query = query.filter_by(status=status)

    pagination = db.paginate(
        query.order_by(Trainer.full_name.asc()),
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )
    return render_template(
        "trainers/list.html",
        pagination=pagination,
        trainers=pagination.items,
        q=q,
        status=status,
    )


@trainers_bp.route("/new", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def create_trainer():
    form = TrainerForm()
    _populate_user_choices(form)

    if form.validate_on_submit():
        trainer = Trainer(
            employee_code=form.employee_code.data.strip(),
            full_name=form.full_name.data.strip(),
            email=form.email.data.strip().lower(),
            phone=form.phone.data.strip() if form.phone.data else None,
            specialization=form.specialization.data.strip(),
            certifications=form.certifications.data.strip() if form.certifications.data else None,
            experience_years=form.experience_years.data,
            employment_type=form.employment_type.data,
            hourly_rate=form.hourly_rate.data,
            status=form.status.data,
            user_id=form.user_id.data if form.user_id.data and form.user_id.data > 0 else None,
            bio=form.bio.data.strip() if form.bio.data else None,
        )
        db.session.add(trainer)
        db.session.commit()
        flash(f"Trainer {trainer.full_name} created successfully.", "success")
        return redirect(url_for("trainers.view_trainer", trainer_id=trainer.id))

    return render_template("trainers/form.html", form=form, is_edit=False)


@trainers_bp.route("/<int:trainer_id>")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def view_trainer(trainer_id: int):
    trainer = db.get_or_404(Trainer, trainer_id)
    assignments = (
        TrainerAssignment.query.filter_by(trainer_id=trainer.id)
        .order_by(TrainerAssignment.session_date.desc())
        .limit(10)
        .all()
    )
    attendance = (
        AttendanceRecord.query.filter_by(trainer_id=trainer.id)
        .order_by(AttendanceRecord.date.desc())
        .limit(10)
        .all()
    )
    reviews = (
        PerformanceReview.query.filter_by(trainer_id=trainer.id)
        .order_by(PerformanceReview.review_date.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "trainers/detail.html",
        trainer=trainer,
        assignments=assignments,
        attendance=attendance,
        reviews=reviews,
    )


@trainers_bp.route("/<int:trainer_id>/edit", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def edit_trainer(trainer_id: int):
    trainer = db.get_or_404(Trainer, trainer_id)
    form = TrainerForm(obj=trainer, trainer_id=trainer.id)
    _populate_user_choices(form, current_trainer_user_id=trainer.user_id)

    if request.method == "GET":
        form.user_id.data = trainer.user_id or 0

    if form.validate_on_submit():
        trainer.employee_code = form.employee_code.data.strip()
        trainer.full_name = form.full_name.data.strip()
        trainer.email = form.email.data.strip().lower()
        trainer.phone = form.phone.data.strip() if form.phone.data else None
        trainer.specialization = form.specialization.data.strip()
        trainer.certifications = form.certifications.data.strip() if form.certifications.data else None
        trainer.experience_years = form.experience_years.data
        trainer.employment_type = form.employment_type.data
        trainer.hourly_rate = form.hourly_rate.data
        trainer.status = form.status.data
        trainer.user_id = form.user_id.data if form.user_id.data and form.user_id.data > 0 else None
        trainer.bio = form.bio.data.strip() if form.bio.data else None
        db.session.commit()
        flash(f"Trainer {trainer.full_name} updated successfully.", "success")
        return redirect(url_for("trainers.view_trainer", trainer_id=trainer.id))

    return render_template("trainers/form.html", form=form, trainer=trainer, is_edit=True)


@trainers_bp.route("/<int:trainer_id>/status", methods=["POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def toggle_status(trainer_id: int):
    trainer = db.get_or_404(Trainer, trainer_id)
    trainer.status = (
        Trainer.STATUS_INACTIVE
        if trainer.status == Trainer.STATUS_ACTIVE
        else Trainer.STATUS_ACTIVE
    )
    db.session.commit()
    flash(f"{trainer.full_name} marked as {trainer.status.replace('_', ' ')}.", "info")
    return redirect(url_for("trainers.list_trainers"))


@trainers_bp.route("/<int:trainer_id>/delete", methods=["POST"])
@role_required(User.ROLE_ADMIN)
def delete_trainer(trainer_id: int):
    trainer = db.get_or_404(Trainer, trainer_id)
    name = trainer.full_name
    db.session.delete(trainer)
    db.session.commit()
    flash(f"Trainer {name} removed.", "info")
    return redirect(url_for("trainers.list_trainers"))
