def test_login_is_rate_limited(client, make_user):
    make_user("budi", "pw12345", "employee")
    for _ in range (5):
        client.post("/login", data={"username": "budi", "password": "salah"})
    response = client.post("/login", data={"username": "budi", "password": "salah"})
    assert response.status_code == 429
    assert "Retry-After" in response.headers