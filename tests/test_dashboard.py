def test_hr_home_shows_hr_dashboard(client, make_user):
    make_user("hr1", "pw12345", "hr")
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    response = client.get("/")
    assert b"Dashboard HR" in response.data

def test_employee_home_shows_employee_dashboard(client, make_user):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get("/")
    assert b"Dashboard Karyawan" in response.data
    assert b"Dashboard HR" not in response.data