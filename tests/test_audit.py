import logging
import json

def test_failed_login_log_does_not_contain_password(client, make_user, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "RAHASIA-SALAH-987"})
    assert "auth.login.failure" in caplog.text
    assert "RAHASIA-SALAH-987" not in caplog.text

def test_payslip_read_log_does_not_contain_amount(client, make_user, make_payslip, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    make_user("sari", "pw12345", "employee")
    slip_id = make_payslip("sari", amount=7654321)
    client.post("/login", data={"username": "sari", "password": "pw12345"})
    response = client.get(f"/payslip/{slip_id}")
    assert response.status_code == 200
    assert "payslip.read" in caplog.text
    assert "7654321" not in caplog.text

def test_audit_event_has_required_fields(client, make_user, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "salah"})
    event = json.loads(caplog.records[-1].getMessage())
    required = {"timestamp", "schema_version", "event_id", "action", "result",
                "actor_id", "actor_role", "src_ip", "http_method", "route"}
    assert required <= event.keys()
    assert event["timestamp"].endswith("Z")

def test_failed_login_logs_target_username(client, make_user, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "salah"})
    event = json.loads(caplog.records[-1].getMessage())
    assert event["action"] == "auth.login.failure"
    assert event["object_type"] == "user"
    assert event["object_id"] == "budi"


def test_logout_is_logged(client, make_user, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    client.post("/logout")
    event = json.loads(caplog.records[-1].getMessage())
    assert event["action"] == "auth.logout"
    assert event["result"] == "success"
    assert event["actor_id"] is not None

def test_admin_list_leaves_is_logged(client, make_user, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    make_user("hr1", "pw12345", "hr")
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    res = client.get("/admin/leaves")
    assert res.status_code == 200
    event = json.loads(caplog.records[-1].getMessage())
    assert event["action"] == "leave.list_all"
    assert event["result"] == "success"