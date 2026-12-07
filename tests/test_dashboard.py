def test_hr_home_shows_hr_dashboard(client, make_user):
    make_user("hr1", "pw12345", "hr")
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    response = client.get("/")
    assert b"Dashboard HR" in response.data