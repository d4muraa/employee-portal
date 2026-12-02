def test_admin_requires_login(client):
    response = client.get("/admin")
    assert response.status_code in (302, 401, 403)

def test_employee_cannot_acces_admini(client, make_user):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get("/admin")
    assert response.status_code == 403