from datetime import date

from app import db
from app.models import LeaveRequest, User


def test_leave_reason_is_escaped_in_hr_list(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("hr1", "pw12345", "hr")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        db.session.add(
            LeaveRequest(
                user_id=budi.id,
                start_date=date(2026, 12, 20),
                end_date=date(2026, 12, 22),
                reason="<b>inert-test</b>",
            )
        )
        db.session.commit()
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    response = client.get("/admin/leaves")
    assert response.status_code == 200
    assert b"&lt;b&gt;inert-test&lt;/b&gt;" in response.data
    assert b"<b>inert-test</b>" not in response.data