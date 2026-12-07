import secrets
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app import db, login_manager


def _generate_session_token():
    return secrets.token_hex(32)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="employee")
    is_active = db.Column(
        db.Boolean, nullable=False, default=True, server_default=db.true()
    )
    session_token = db.Column(
        db.String(64), nullable=False, default=_generate_session_token
    )
    
    __table_args__ = (
        db.CheckConstraint(
            "role IN ('employee', 'hr', 'admin')",
            name="ck_users_role",
        ),
        db.Index("ix_users_username_lower", db.func.lower(username), unique=True),
    )
    
    def get_id(self):
        return f"{self.id}:{self.session_token}"
    
    def rotate_session_token(self):
        self.session_token = _generate_session_token()
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        self.rotate_session_token()
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
class Payslip(db.Model):
    __tablename__ = "payslips"
    __table_args__ = (
        db.UniqueConstraint("user_id", "period", name="uq_payslips_user_period"),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    period = db.Column(db.String(7), nullable=False)
    amount = db.Column(db.Integer, nullable=False)

class LeaveRequest(db.Model):
    __tablename__ = "leave_requests"
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_leave_requests_status",
        ),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
    approver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    decided_at = db.Column(db.DateTime(timezone=True), nullable=True)
    decision_reason = db.Column(db.String(255), nullable=True)

class EmployeeProfile(db.Model):
    __tablename__ = "employee_profiles"
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False
    )
    display_name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(80), nullable=True)

@login_manager.user_loader
def load_user(user_id):
    if not user_id or ":" not in user_id:
        return None
    raw_id, token = user_id.split(":", 1)
    try:
        uid = int(raw_id)
    except ValueError:
        return None
    user = db.session.get(User, uid)
    if user is None or not user.is_active or not secrets.compare_digest(user.session_token, token):
        return None
    return user