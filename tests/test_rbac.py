def test_admin_requires_login(client):
    response = client.get("/admin")
    assert response.status_code in (302, 401, 403)

def test_employee_cannot_access_admin(client, make_user):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get("/admin")
    assert response.status_code == 403

def test_admin_can_access_admin(client, make_user):
    make_user("root", "pw12345", "admin")
    client.post("/login", data={"username": "root", "password": "pw12345"})
    response = client.get("/admin")
    assert response.status_code == 200

def test_admin_dashboard_has_title(client, make_user):
    make_user("root", "pw12345", "admin")
    client.post("/login", data={"username": "root", "password": "pw12345"})
    response = client.get("/admin")
    assert b"Dashboard Admin" in response.data