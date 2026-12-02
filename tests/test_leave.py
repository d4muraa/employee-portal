from app.models import LeaveRequest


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