import json
import logging
import os
import re

from app.utils.audit import hash_identifier


def _post_with_optional_csrf(client, path, data, csrf_source_path=None):
    res = client.get(csrf_source_path or path)
    payload = dict(data)
    match = re.search(rb'<input[^>]+name=["\']csrf_token["\'][^>]*>', res.data)
    if match:
        val_match = re.search(rb'value=["\']([^"\']+)["\']', match.group(0))
        if val_match:
            payload["csrf_token"] = val_match.group(1).decode("utf-8")
    return client.post(path, data=payload)


def _read_audit_events(app):
    from app.utils.audit import DEFAULT_AUDIT_LOG_PATH, _logger

    log_path = app.config.get("AUDIT_LOG_PATH") or os.environ.get("AUDIT_LOG_PATH")
    if not log_path and _logger.handlers and hasattr(_logger.handlers[0], "baseFilename"):
        log_path = _logger.handlers[0].baseFilename
    if not log_path:
        log_path = DEFAULT_AUDIT_LOG_PATH
    with open(log_path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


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
    required = {
        "timestamp",
        "schema_version",
        "event_id",
        "action",
        "result",
        "actor_id",
        "actor_role",
        "src_ip",
        "http_method",
        "route",
    }
    assert required <= event.keys()
    assert event["timestamp"].endswith("Z")


def test_failed_login_logs_target_username(client, make_user, caplog, app):
    caplog.set_level(logging.INFO, logger="audit")
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "salah"})
    event = json.loads(caplog.records[-1].getMessage())
    assert event["action"] == "auth.login.failure"
    assert event["object_type"] == "user"
    with app.app_context():
        assert event["object_id"] == hash_identifier("budi")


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


def test_login_failure_hashes_username_and_redacts_raw_input(client, make_user, app):
    make_user("budi", "pw123456", "employee")
    mistyped_secret = "SuperRahasiaSalahKetik!"

    res = _post_with_optional_csrf(
        client,
        "/login",
        {"username": mistyped_secret, "password": "wrong"},
    )
    assert res.status_code == 200

    events = _read_audit_events(app)
    fail_evt = [e for e in events if e["action"] == "auth.login.failure"][-1]
    assert fail_evt["event_type"] == "authentication"
    assert fail_evt["request_id"].startswith("req-")
    assert fail_evt["http_status"] == 200
    assert mistyped_secret not in json.dumps(fail_evt)
    with app.app_context():
        assert fail_evt["object_id"] == hash_identifier(mistyped_secret.lower())


def test_leave_approve_logs_old_and_new_status(client, make_user, make_leave, app):
    make_user("budi", "pw123456", "employee")
    make_user("hr1", "pw123456", "hr")
    leave_id = make_leave("budi")

    _post_with_optional_csrf(
        client,
        "/login",
        {"username": "hr1", "password": "pw123456"},
    )
    res = _post_with_optional_csrf(
        client,
        f"/admin/leaves/{leave_id}/approve",
        {},
        csrf_source_path="/admin/leaves",
    )
    assert res.status_code == 302

    events = _read_audit_events(app)
    approve_evt = [e for e in events if e["action"] == "leave.approve"][-1]
    assert approve_evt["event_type"] == "leave"
    assert approve_evt["old_status"] == "pending"
    assert approve_evt["new_status"] == "approved"
    assert approve_evt["http_status"] == 302

def test_forbidden_event_uses_denied_result(client, make_user, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    assert client.get("/admin").status_code == 403
    events = [json.loads(r.getMessage()) for r in caplog.records]
    forbidden = [e for e in events if e["action"] == "authz.forbidden"]
    assert forbidden, "authz.forbidden event not logged"
    assert forbidden[-1]["result"] == "denied"