from app import db
from app.models import LeaveRequest,User

from datetime import date


def test_employee_leave_starts_pending(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    client.post("/leave/new", data={
        "start_date": "2026-12-10",
        "end_date": "2026-12-12",
        "reason": "Family Gathering",
    })
    with app.app_context():
        leave = LeaveRequest.query.first()
        assert leave is not None
        assert leave.status == "pending"

def test_admin_cannot_approve_leave(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("root", "pw12345", "admin")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "root", "password": "pw12345"})
    response = client.post(f"/admin/leaves/{leave_id}/approve")
    assert response.status_code == 403