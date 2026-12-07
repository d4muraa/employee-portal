from app import db
from app.models import User

def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200

def test_inactive_user_cannot_login(client, make_user):
    make_user("budi", "pw12345", "employee", is_active=False)
    response = client.post("/login", data={"username": "budi", "password": "pw12345"})
    assert response.status_code == 200
    assert b"Invalid username or password" in response.data
    assert client.get("/payslips").status_code == 302

def test_deactivated_user_session_is_invalidated(client, make_user, app):
    make_user("budi", "pw12345", "employee", is_active=True)
    res_login = client.post(
        "/login",
        data={"username": "budi", "password": "pw12345"},
        follow_redirects=False,
    )
    assert res_login.status_code == 302

    with app.app_context():
        user = User.query.filter_by(username="budi").first()
        user.is_active = False
        db.session.commit()

    res_profile = client.get("/profile", follow_redirects=False)
    assert res_profile.status_code == 302
    assert "/login" in res_profile.headers["Location"]

def test_login_case_insensitive_and_strips_whitespace(client, make_user):
    make_user("Daffa", "pw12345", "employee")
    res = client.post(
        "/login",
        data={"username": "  daffa  ", "password": "pw12345"},
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "/login" not in res.headers["Location"]

def test_admin_sees_admin_dashboard_on_home(client, make_user):
    make_user("root", "pw12345", "admin")
    client.post("/login", data={"username": "root", "password": "pw12345"})
    res = client.get("/")
    assert res.status_code == 200
    assert b"Dashboard Admin" in res.data
    assert b"/admin" in res.data