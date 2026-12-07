import pytest
from datetime import date
from app import create_app, db, limiter
from app.models import User, Payslip, LeaveRequest
from app.config import TestingConfig

@pytest.fixture
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        limiter.reset()
        return app

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def make_user(app):
    def _make(username, password, role="employee", is_active=True):
        with app.app_context():
            user = User(username=username, role=role, is_active=is_active)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
    return _make

@pytest.fixture
def make_payslip(app):
    def _make(username, period="2026-11", amount=5000000):
        with app.app_context():
            user = User.query.filter_by(username=username).first()
            slip = Payslip(user_id=user.id, period=period, amount=amount)
            db.session.add(slip)
            db.session.commit()
            return slip.id
    return _make

@pytest.fixture
def make_leave(app):
    def _make(username, reason="Keperluan keluarga"):
        with app.app_context():
            user = User.query.filter_by(username=username).first()
            leave = LeaveRequest(
                user_id=user.id,
                start_date=date(2026, 12, 10),
                end_date=date(2026, 12, 12),
                reason=reason,
            )
            db.session.add(leave)
            db.session.commit()
            return leave.id
    return _make