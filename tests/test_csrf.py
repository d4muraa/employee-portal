from app import create_app, db
from app.models import LeaveRequest, User
from app.config import TestingConfig

from datetime import date

class CsrfConfig(TestingConfig):
    WTF_CSRF_ENABLED = True


def test_post_without_csrf_token_is_rejected():
    client = create_app(CsrfConfig).test_client()
    response = client.post("/logout")
    assert response.status_code == 400

def test_approve_without_csrf_token_is_rejected():
    app = create_app(CsrfConfig)
    with app.app_context():
        db.create_all()
        hr = User(username="hr1", role="hr")
        hr.set_password("pw12345")
        budi = User(username="budi", role="employee")
        budi.set_password("pw12345")
        db.session.add_all([hr, budi])
        db.session.commit()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client = app.test_client()
    response = client.post(f"/admin/leaves/{leave_id}/approve")
    assert response.status_code == 400
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "pending"