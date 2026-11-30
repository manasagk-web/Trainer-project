from flask_wtf import FlaskForm
from wtforms import DecimalField, IntegerField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, ValidationError

from app.models.trainer import Trainer


class TrainerForm(FlaskForm):
    employee_code = StringField("Employee Code", validators=[DataRequired(), Length(max=40)])
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email Address", validators=[DataRequired(), Email(), Length(max=160)])
    phone = StringField("Phone Number", validators=[Optional(), Length(max=40)])
    specialization = StringField("Specialization", validators=[DataRequired(), Length(max=160)])
    certifications = TextAreaField("Certifications", validators=[Optional(), Length(max=500)])
    experience_years = IntegerField(
        "Years of Experience",
        validators=[DataRequired(), NumberRange(min=0, max=60)],
        default=0,
    )
    employment_type = SelectField(
        "Employment Type",
        choices=[
            (Trainer.EMPLOYMENT_FULL_TIME, "Full Time"),
            (Trainer.EMPLOYMENT_CONTRACT, "Contract"),
            (Trainer.EMPLOYMENT_PART_TIME, "Part Time"),
        ],
        validators=[DataRequired()],
    )
    hourly_rate = DecimalField(
        "Hourly Rate ($)",
        places=2,
        validators=[Optional(), NumberRange(min=0, max=10000)],
    )
    status = SelectField(
        "Status",
        choices=[
            (Trainer.STATUS_ACTIVE, "Active"),
            (Trainer.STATUS_ON_LEAVE, "On Leave"),
            (Trainer.STATUS_INACTIVE, "Inactive"),
        ],
        validators=[DataRequired()],
    )
    user_id = SelectField("Linked Portal Account (Optional)", coerce=int, validators=[Optional()])
    bio = TextAreaField("Bio / Notes", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Save Trainer")

    def __init__(self, *args, trainer_id: int | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.trainer_id = trainer_id

    def validate_employee_code(self, field):
        existing = Trainer.query.filter_by(employee_code=field.data.strip()).first()
        if existing and existing.id != self.trainer_id:
            raise ValidationError("Employee code is already in use.")

    def validate_email(self, field):
        existing = Trainer.query.filter_by(email=field.data.strip().lower()).first()
        if existing and existing.id != self.trainer_id:
            raise ValidationError("Email address is already assigned to another trainer.")
