from flask_wtf import FlaskForm
from wtforms import BooleanField, DateField, IntegerField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError

from app.models.program import Batch, TrainingProgram


class ProgramForm(FlaskForm):
    code = StringField("Program Code", validators=[DataRequired(), Length(max=40)])
    title = StringField("Program Title", validators=[DataRequired(), Length(max=160)])
    category = StringField("Category", validators=[DataRequired(), Length(max=80)])
    duration_hours = IntegerField(
        "Duration (Hours)",
        validators=[DataRequired(), NumberRange(min=1, max=2000)],
        default=16,
    )
    level = SelectField(
        "Difficulty Level",
        choices=[("beginner", "Beginner"), ("intermediate", "Intermediate"), ("advanced", "Advanced")],
        validators=[DataRequired()],
    )
    description = TextAreaField("Description", validators=[Optional(), Length(max=1500)])
    is_active = BooleanField("Active Program", default=True)
    submit = SubmitField("Save Program")

    def __init__(self, *args, program_id: int | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.program_id = program_id

    def validate_code(self, field):
        existing = TrainingProgram.query.filter_by(code=field.data.strip()).first()
        if existing and existing.id != self.program_id:
            raise ValidationError("Program code already exists.")


class BatchForm(FlaskForm):
    program_id = SelectField("Training Program", coerce=int, validators=[DataRequired()])
    batch_code = StringField("Batch Code", validators=[DataRequired(), Length(max=40)])
    name = StringField("Batch Name", validators=[DataRequired(), Length(max=160)])
    start_date = DateField("Start Date", validators=[DataRequired()])
    end_date = DateField("End Date", validators=[DataRequired()])
    capacity = IntegerField("Capacity", validators=[DataRequired(), NumberRange(min=1, max=1000)], default=20)
    enrolled_count = IntegerField(
        "Enrolled Trainees",
        validators=[DataRequired(), NumberRange(min=0, max=1000)],
        default=0,
    )
    mode = SelectField(
        "Delivery Mode",
        choices=[("in_person", "In Person"), ("virtual", "Virtual"), ("hybrid", "Hybrid")],
        validators=[DataRequired()],
    )
    location_or_link = StringField("Location or Meeting Link", validators=[Optional(), Length(max=255)])
    status = SelectField(
        "Status",
        choices=[
            ("planned", "Planned"),
            ("ongoing", "Ongoing"),
            ("completed", "Completed"),
            ("cancelled", "Cancelled"),
        ],
        validators=[DataRequired()],
    )
    submit = SubmitField("Save Batch")

    def __init__(self, *args, batch_id: int | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.batch_id = batch_id

    def validate_batch_code(self, field):
        existing = Batch.query.filter_by(batch_code=field.data.strip()).first()
        if existing and existing.id != self.batch_id:
            raise ValidationError("Batch code already exists.")

    def validate_end_date(self, field):
        if self.start_date.data and field.data and field.data < self.start_date.data:
            raise ValidationError("End date must be on or after the start date.")

    def validate_enrolled_count(self, field):
        if self.capacity.data is not None and field.data is not None and field.data > self.capacity.data:
            raise ValidationError("Enrolled count cannot exceed batch capacity.")
