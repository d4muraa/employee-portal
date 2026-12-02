def test_admin_requires_login(client):
    response = client.get("/admin")
    assert response.status_code in (302, 401, 403)