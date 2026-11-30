from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from app.blueprints.programs.forms import BatchForm, ProgramForm
from app.decorators import role_required
from app.extensions import db
from app.models import Batch, TrainerAssignment, TrainingProgram, User

programs_bp = Blueprint("programs", __name__, url_prefix="/programs")


def _load_program_choices(form: BatchForm) -> None:
    programs = TrainingProgram.query.order_by(TrainingProgram.title.asc()).all()
    form.program_id.choices = [(p.id, f"{p.code} - {p.title}") for p in programs]


@programs_bp.route("/")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def list_programs():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    query = TrainingProgram.query
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            TrainingProgram.title.ilike(like_q) | TrainingProgram.code.ilike(like_q)
        )

    pagination = db.paginate(
        query.order_by(TrainingProgram.created_at.desc()),
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )
    return render_template("programs/programs_list.html", pagination=pagination, programs=pagination.items, q=q)


@programs_bp.route("/new", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def create_program():
    form = ProgramForm()
    if form.validate_on_submit():
        program = TrainingProgram(
            code=form.code.data.strip(),
            title=form.title.data.strip(),
            category=form.category.data.strip(),
            duration_hours=form.duration_hours.data,
            level=form.level.data,
            description=form.description.data.strip() if form.description.data else None,
            is_active=form.is_active.data,
        )
        db.session.add(program)
        db.session.commit()
        flash(f"Program '{program.title}' created.", "success")
        return redirect(url_for("programs.view_program", program_id=program.id))

    return render_template("programs/program_form.html", form=form, is_edit=False)


@programs_bp.route("/<int:program_id>")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def view_program(program_id: int):
    program = db.get_or_404(TrainingProgram, program_id)
    batches = Batch.query.filter_by(program_id=program.id).order_by(Batch.start_date.desc()).all()
    return render_template("programs/program_detail.html", program=program, batches=batches)


@programs_bp.route("/<int:program_id>/edit", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def edit_program(program_id: int):
    program = db.get_or_404(TrainingProgram, program_id)
    form = ProgramForm(obj=program, program_id=program.id)
    if form.validate_on_submit():
        program.code = form.code.data.strip()
        program.title = form.title.data.strip()
        program.category = form.category.data.strip()
        program.duration_hours = form.duration_hours.data
        program.level = form.level.data
        program.description = form.description.data.strip() if form.description.data else None
        program.is_active = form.is_active.data
        db.session.commit()
        flash("Program updated successfully.", "success")
        return redirect(url_for("programs.view_program", program_id=program.id))

    return render_template("programs/program_form.html", form=form, program=program, is_edit=True)


@programs_bp.route("/batches")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def list_batches():
    status = request.args.get("status", "").strip()
    program_id = request.args.get("program_id", type=int)
    page = request.args.get("page", 1, type=int)

    query = Batch.query
    if status in Batch.STATUSES:
        query = query.filter_by(status=status)
    if program_id:
        query = query.filter_by(program_id=program_id)

    pagination = db.paginate(
        query.order_by(Batch.start_date.desc()),
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )
    programs = TrainingProgram.query.order_by(TrainingProgram.title.asc()).all()
    return render_template(
        "programs/batches_list.html",
        pagination=pagination,
        batches=pagination.items,
        programs=programs,
        selected_status=status,
        selected_program_id=program_id,
    )


@programs_bp.route("/batches/new", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def create_batch():
    form = BatchForm()
    _load_program_choices(form)

    if not form.program_id.choices:
        flash("Please create a training program before adding a batch.", "warning")
        return redirect(url_for("programs.create_program"))

    if request.method == "GET" and request.args.get("program_id", type=int):
        form.program_id.data = request.args.get("program_id", type=int)

    if form.validate_on_submit():
        batch = Batch(
            program_id=form.program_id.data,
            batch_code=form.batch_code.data.strip(),
            name=form.name.data.strip(),
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            capacity=form.capacity.data,
            enrolled_count=form.enrolled_count.data,
            mode=form.mode.data,
            location_or_link=form.location_or_link.data.strip() if form.location_or_link.data else None,
            status=form.status.data,
        )
        db.session.add(batch)
        db.session.commit()
        flash(f"Batch '{batch.name}' created.", "success")
        return redirect(url_for("programs.view_batch", batch_id=batch.id))

    return render_template("programs/batch_form.html", form=form, is_edit=False)


@programs_bp.route("/batches/<int:batch_id>")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def view_batch(batch_id: int):
    batch = db.get_or_404(Batch, batch_id)
    assignments = (
        TrainerAssignment.query.filter_by(batch_id=batch.id)
        .order_by(TrainerAssignment.session_date.asc(), TrainerAssignment.start_time.asc())
        .all()
    )
    return render_template("programs/batch_detail.html", batch=batch, assignments=assignments)


@programs_bp.route("/batches/<int:batch_id>/edit", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def edit_batch(batch_id: int):
    batch = db.get_or_404(Batch, batch_id)
    form = BatchForm(obj=batch, batch_id=batch.id)
    _load_program_choices(form)

    if form.validate_on_submit():
        batch.program_id = form.program_id.data
        batch.batch_code = form.batch_code.data.strip()
        batch.name = form.name.data.strip()
        batch.start_date = form.start_date.data
        batch.end_date = form.end_date.data
        batch.capacity = form.capacity.data
        batch.enrolled_count = form.enrolled_count.data
        batch.mode = form.mode.data
        batch.location_or_link = form.location_or_link.data.strip() if form.location_or_link.data else None
        batch.status = form.status.data
        db.session.commit()
        flash("Batch updated successfully.", "success")
        return redirect(url_for("programs.view_batch", batch_id=batch.id))

    return render_template("programs/batch_form.html", form=form, batch=batch, is_edit=True)
