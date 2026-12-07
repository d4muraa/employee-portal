from datetime import datetime, timedelta, timezone

from flask_wtf import FlaskForm
from wtforms import DateField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, ValidationError

WIB = timezone(timedelta(hours=7))


def strip_text(value):
    return value.strip() if isinstance(value, str) else value


def today_wib():
    return datetime.now(WIB).date()


class LoginForm(FlaskForm):
    username = StringField("Username", filters=[strip_text], validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Masuk")


class LeaveForm(FlaskForm):
    start_date = DateField("Tanggal Mulai", validators=[DataRequired()])
    end_date = DateField("Tanggal Selesai", validators=[DataRequired()])
    reason = StringField("Alasan", filters=[strip_text], validators=[DataRequired(), Length(max=255)])
    submit = SubmitField("Ajukan")

    def validate_start_date(self, field):
        if field.data and field.data < today_wib():
            raise ValidationError("Tanggal mulai tidak boleh di masa lalu.")

    def validate_end_date(self, field):
        if field.data and self.start_date.data:
            if field.data < self.start_date.data:
                raise ValidationError("Tanggal selesai tidak boleh sebelum tanggal mulai.")
            if (field.data - self.start_date.data).days + 1 > 30:
                raise ValidationError("Durasi cuti maksimal 30 hari.")


class ProfileForm(FlaskForm):
    display_name = StringField("Nama", filters=[strip_text], validators=[DataRequired(), Length(max=100)])
    submit = SubmitField("Simpan")