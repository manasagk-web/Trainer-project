from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField, TimeField
from wtforms.validators import DataRequired, Length, Optional, ValidationError


class AssignmentForm(FlaskForm):
    trainer_id = SelectField("Trainer", coerce=int, validators=[DataRequired()])
    batch_id = SelectField("Batch", coerce=int, validators=[DataRequired()])
    session_title = StringField("Session Title", validators=[DataRequired(), Length(max=160)])
    session_date = DateField("Session Date", validators=[DataRequired()])
    start_time = TimeField("Start Time", validators=[DataRequired()])
    end_time = TimeField("End Time", validators=[DataRequired()])
    role_in_batch = SelectField(
        "Trainer Role",
        choices=[("lead", "Lead Trainer"), ("assistant", "Assistant Trainer")],
        validators=[DataRequired()],
    )
    status = SelectField(
        "Status",
        choices=[("scheduled", "Scheduled"), ("completed", "Completed"), ("cancelled", "Cancelled")],
        validators=[DataRequired()],
    )
    notes = TextAreaField("Session Notes", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Save Assignment")

    def validate_end_time(self, field):
        if self.start_time.data and field.data and field.data <= self.start_time.data:
            raise ValidationError("End time must be after start time.")
