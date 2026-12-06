from flask_wtf import FlaskForm
from wtforms import DateField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, ValidationError
from datetime import date

class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Masuk")


class LeaveForm(FlaskForm):
    start_date = DateField("Tanggal mulai", validators=[DataRequired()])
    end_date = DateField("Tanggal selesai", validators=[DataRequired()])
    reason = StringField("Alasan", validators=[DataRequired(), Length(max=255)])
    submit = SubmitField("Ajukan")
    
    def validate_start_date(self, field):
        if field.data and field.data < date.today():
            raise ValidationError("Tanggal mulai tidak boleh di masa lalu")
    def validate_end_date(self, field):
        if self.start_date.data and field.data and field.data < self.start_date.data:
            raise ValidationError("Tanggal selesai tidak boleh sebelum tanggal mulai.")


class ProfileForm(FlaskForm):
    display_name = StringField("Nama", validators=[DataRequired(), Length(max=100)])
    submit = SubmitField("Simpan")