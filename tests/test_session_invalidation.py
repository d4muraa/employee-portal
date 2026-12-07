from app import db
from app.models import User


def test_old_session_cookie_invalid_after_logout(client, make_user):
    make_user("budi", "pw12345", "employee")

    # 1. Login untuk mendapatkan session cookie
    res = client.post(
        "/login",
        data={"username": "budi", "password": "pw12345"},
        follow_redirects=False,
    )
    assert res.status_code == 302

    # Simpan cookie sesi sebelum logout
    saved_cookie = client.get_cookie("session")
    assert saved_cookie is not None

    # 2. Logout (token di database dirotasi)
    res_logout = client.post("/logout", follow_redirects=False)
    assert res_logout.status_code == 302

    # 3. Replay cookie lama ke halaman terproteksi -> harus ditolak & redirect ke /login
    client.set_cookie("session", saved_cookie.value)
    res_replay = client.get("/profile", follow_redirects=False)
    assert res_replay.status_code == 302
    assert "/login" in res_replay.headers["Location"]


def test_old_session_cookie_invalid_after_password_reset(client, make_user, app):
    make_user("budi", "pw12345", "employee")

    # 1. Login untuk mendapatkan session cookie
    client.post(
        "/login",
        data={"username": "budi", "password": "pw12345"},
        follow_redirects=False,
    )
    saved_cookie = client.get_cookie("session")
    assert saved_cookie is not None

    # 2. Simulasi reset password (set_password otomatis merotasi session_token)
    with app.app_context():
        user = User.query.filter_by(username="budi").first()
        user.set_password("NewPass123!")
        db.session.commit()

    # 3. Replay cookie lama -> harus ditolak & redirect ke /login
    client.set_cookie("session", saved_cookie.value)
    res_replay = client.get("/profile", follow_redirects=False)
    assert res_replay.status_code == 302
    assert "/login" in res_replay.headers["Location"]