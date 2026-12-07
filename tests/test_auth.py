def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200

def test_inactive_user_cannot_login(client, make_user):
    make_user("budi", "pw12345", "employee", is_active=False)
    response = client.post("/login", data={"username": "budi", "password": "pw12345"})
    assert response.status_code == 200
    assert b"Invalid username or password" in response.data
    assert client.get("/payslips").status_code == 302