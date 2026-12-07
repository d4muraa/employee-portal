from datetime import date
import pytest
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import LeaveRequest, Payslip, User


def test_user_invalid_role_rejected(app):
    with app.app_context():
        user = User(username="badrole", role="superadmin")
        user.set_password("pw123456")
        db.session.add(user)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_user_case_insensitive_duplicate_rejected(app, make_user):
    make_user("Budi", "pw123456", "employee")
    with app.app_context():
        dup = User(username="budi", role="employee")
        dup.set_password("pw123456")
        db.session.add(dup)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_payslip_duplicate_user_period_rejected(app, make_user):
    make_user("budi", "pw123456", "employee")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        db.session.add(Payslip(user_id=budi.id, period="2026-11", amount=5000000))
        db.session.commit()

        dup = Payslip(user_id=budi.id, period="2026-11", amount=6000000)
        db.session.add(dup)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_leave_invalid_status_rejected(app, make_user):
    make_user("budi", "pw123456", "employee")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 20),
            end_date=date(2026, 12, 21),
            reason="Test status",
            status="cancelled",
        )
        db.session.add(leave)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()