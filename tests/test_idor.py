def test_employee_cannot_read_other_payslip(client, make_user, make_payslip):
    make_user("budi", "pw12345", "employee")
    make_user("sari", "pw12345", "employee")
    slip_id = make_payslip("sari")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get(f"/payslip/{slip_id}")
    assert response.status_code == 404

def test_employee_can_read_own_payslip(client, make_user, make_payslip):
    make_user("sari", "pw12345", "employee")
    slip_id = make_payslip("sari")
    client.post("/login", data={"username": "sari", "password": "pw12345"})
    response = client.get(f"/payslip/{slip_id}")
    assert response.status_code == 200

def test_hr_can_view_all_payslips(client, make_user, make_payslip):
    make_user("hr1", "pw12345", "hr")
    make_user("sari", "pw12345", "employee")
    make_payslip("sari")
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    response = client.get("/hr/payslips")
    assert response.status_code == 200

def test_admin_cannot_view_all_payslips(client, make_user):
    make_user("root", "pw12345", "admin")
    client.post("/login", data={"username": "root", "password": "pw12345"})
    response = client.get("/hr/payslips")
    assert response.status_code == 403

def test_employee_cannot_view_all_payslips(client, make_user):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get("/hr/payslips")
    assert response.status_code == 403

def test_employee_sees_only_own_payslip_list(client, make_user, make_payslip):
    make_user("budi", "pw12345", "employee")
    make_user("sari", "pw12345", "employee")
    make_payslip("budi", period="2026-11")
    make_payslip("sari", period="2026-10")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get("/payslips")
    assert response.status_code == 200
    assert b"2026-11" in response.data
    assert b"2026-10" not in response.data