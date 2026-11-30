from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField, TimeField
from wtforms.validators import DataRequired, Length, Optional, ValidationError


class AttendanceForm(FlaskForm):
    assignment_id = SelectField("Scheduled Session", coerce=int, validators=[DataRequired()])
    status = SelectField(
        "Attendance Status",
        choices=[
            ("present", "Present"),
            ("late", "Late"),
            ("absent", "Absent"),
            ("excused", "Excused"),
        ],
        validators=[DataRequired()],
    )
    check_in_time = TimeField("Check-In Time", validators=[Optional()])
    check_out_time = TimeField("Check-Out Time", validators=[Optional()])
    remarks = StringField("Remarks", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Save Attendance")

    def validate_check_out_time(self, field):
        if self.check_in_time.data and field.data and field.data < self.check_in_time.data:
            raise ValidationError("Check-out time cannot be earlier than check-in time.")
