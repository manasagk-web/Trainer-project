from datetime import date

from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

SCORE_CHOICES = [
    (5, "5 - Outstanding"),
    (4, "4 - Exceeds Expectations"),
    (3, "3 - Meets Expectations"),
    (2, "2 - Needs Improvement"),
    (1, "1 - Unsatisfactory"),
]


class PerformanceReviewForm(FlaskForm):
    trainer_id = SelectField("Trainer", coerce=int, validators=[DataRequired()])
    batch_id = SelectField("Batch (Optional)", coerce=int, validators=[Optional()])
    review_date = DateField("Review Date", default=date.today, validators=[DataRequired()])
    rating = SelectField("Overall Rating", choices=SCORE_CHOICES, coerce=int, validators=[DataRequired()])
    punctuality_score = SelectField("Punctuality", choices=SCORE_CHOICES, coerce=int, validators=[DataRequired()])
    delivery_score = SelectField("Content Delivery", choices=SCORE_CHOICES, coerce=int, validators=[DataRequired()])
    engagement_score = SelectField("Learner Engagement", choices=SCORE_CHOICES, coerce=int, validators=[DataRequired()])
    feedback_comments = TextAreaField("Feedback Comments", validators=[Optional(), Length(max=1500)])
    submit = SubmitField("Save Review")
