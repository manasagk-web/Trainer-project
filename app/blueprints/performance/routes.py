from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.blueprints.performance.forms import PerformanceReviewForm
from app.decorators import role_required
from app.extensions import db
from app.models import Batch, PerformanceReview, Trainer, User
from app.services.notifications import notify_user

performance_bp = Blueprint("performance", __name__, url_prefix="/performance")


def _load_review_choices(form: PerformanceReviewForm) -> None:
    trainers = Trainer.query.order_by(Trainer.full_name.asc()).all()
    batches = Batch.query.order_by(Batch.start_date.desc()).all()
    form.trainer_id.choices = [(t.id, f"{t.full_name} ({t.employee_code})") for t in trainers]
    form.batch_id.choices = [(0, "-- General / Not Batch Specific --")] + [
        (b.id, f"{b.batch_code} - {b.name}") for b in batches
    ]


@performance_bp.route("/")
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def list_reviews():
    trainer_id = request.args.get("trainer_id", type=int)
    page = request.args.get("page", 1, type=int)

    query = PerformanceReview.query
    if trainer_id:
        query = query.filter_by(trainer_id=trainer_id)

    pagination = db.paginate(
        query.order_by(PerformanceReview.review_date.desc(), PerformanceReview.created_at.desc()),
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )
    trainers = Trainer.query.order_by(Trainer.full_name.asc()).all()
    return render_template(
        "performance/list.html",
        pagination=pagination,
        reviews=pagination.items,
        trainers=trainers,
        selected_trainer_id=trainer_id,
    )


@performance_bp.route("/new", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def create_review():
    form = PerformanceReviewForm()
    _load_review_choices(form)

    if not form.trainer_id.choices:
        flash("Please add a trainer before recording a performance review.", "warning")
        return redirect(url_for("performance.list_reviews"))

    if form.validate_on_submit():
        review = PerformanceReview(
            trainer_id=form.trainer_id.data,
            batch_id=form.batch_id.data if form.batch_id.data and form.batch_id.data > 0 else None,
            reviewer_id=current_user.id,
            review_date=form.review_date.data,
            rating=form.rating.data,
            punctuality_score=form.punctuality_score.data,
            delivery_score=form.delivery_score.data,
            engagement_score=form.engagement_score.data,
            feedback_comments=form.feedback_comments.data.strip() if form.feedback_comments.data else None,
        )
        db.session.add(review)
        db.session.flush()

        trainer = db.session.get(Trainer, review.trainer_id)
        if trainer and trainer.user_id:
            notify_user(
                user_id=trainer.user_id,
                title="New Performance Review",
                message=f"You received a performance review ({review.rating}/5) on {review.review_date}.",
                category="performance",
                link_url=url_for("performance.my_performance"),
            )

        db.session.commit()
        flash("Performance review saved.", "success")
        return redirect(url_for("performance.list_reviews"))

    return render_template("performance/form.html", form=form, is_edit=False)


@performance_bp.route("/<int:review_id>/edit", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def edit_review(review_id: int):
    review = db.get_or_404(PerformanceReview, review_id)
    form = PerformanceReviewForm(obj=review)
    _load_review_choices(form)

    if request.method == "GET":
        form.batch_id.data = review.batch_id or 0

    if form.validate_on_submit():
        review.trainer_id = form.trainer_id.data
        review.batch_id = form.batch_id.data if form.batch_id.data and form.batch_id.data > 0 else None
        review.review_date = form.review_date.data
        review.rating = form.rating.data
        review.punctuality_score = form.punctuality_score.data
        review.delivery_score = form.delivery_score.data
        review.engagement_score = form.engagement_score.data
        review.feedback_comments = form.feedback_comments.data.strip() if form.feedback_comments.data else None
        db.session.commit()
        flash("Performance review updated.", "success")
        return redirect(url_for("performance.list_reviews"))

    return render_template("performance/form.html", form=form, review=review, is_edit=True)


@performance_bp.route("/<int:review_id>/delete", methods=["POST"])
@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def delete_review(review_id: int):
    review = db.get_or_404(PerformanceReview, review_id)
    db.session.delete(review)
    db.session.commit()
    flash("Performance review deleted.", "info")
    return redirect(url_for("performance.list_reviews"))


@performance_bp.route("/my-performance")
@login_required
def my_performance():
    trainer = Trainer.query.filter_by(user_id=current_user.id).first()
    reviews = []
    avg_rating = 0.0
    if trainer:
        reviews = (
            PerformanceReview.query.filter_by(trainer_id=trainer.id)
            .order_by(PerformanceReview.review_date.desc())
            .all()
        )
        avg_rating = trainer.average_rating

    return render_template(
        "performance/my_performance.html",
        trainer=trainer,
        reviews=reviews,
        avg_rating=avg_rating,
    )
