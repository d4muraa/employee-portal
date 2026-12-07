import json
import os
import re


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


def test_login_is_rate_limited(client, make_user):
    make_user("budi", "pw12345", "employee")
    for _ in range(5):
        client.post("/login", data={"username": "budi", "password": "salah"})
    response = client.post("/login", data={"username": "budi", "password": "salah"})
    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_ratelimit_ignores_csrf_failures_and_successful_logins(app, client, make_user):
    app.config["WTF_CSRF_ENABLED"] = True
    make_user("budi", "pw123456", "employee")

    # 6 POST tanpa CSRF token -> harus 400 semua dan tidak dihitung sebagai login gagal
    for _ in range(6):
        res = client.post("/login", data={"username": "budi", "password": "wrong"})
        assert res.status_code == 400

    # 6 login sukses berturut-turut -> tetap lolos (tidak mengurangi kuota limiter)
    for _ in range(6):
        res = _post_with_optional_csrf(
            client,
            "/login",
            {"username": "budi", "password": "pw123456"},
        )
        assert res.status_code == 302


def test_account_bucket_does_not_block_other_account_and_logs_throttled(client, make_user, app):
    make_user("budi", "pw123456", "employee")
    make_user("sari", "pw123456", "employee")

    for _ in range(5):
        res = _post_with_optional_csrf(
            client,
            "/login",
            {"username": "budi", "password": "wrong"},
        )
        assert res.status_code == 200

    res_429 = _post_with_optional_csrf(
        client,
        "/login",
        {"username": "budi", "password": "wrong"},
    )
    assert res_429.status_code == 429

    # Akun lain dari IP yang sama tetap bisa login
    res_sari = _post_with_optional_csrf(
        client,
        "/login",
        {"username": "sari", "password": "pw123456"},
    )
    assert res_sari.status_code == 302

    events = _read_audit_events(app)
    throttled = [e for e in events if e["action"] == "auth.login.throttled"][-1]
    assert throttled["http_status"] == 429
    assert throttled["limit_id"] == "login_account"
    assert throttled["account_key_hash"] is not None and len(throttled["account_key_hash"]) == 64
    assert isinstance(throttled["retry_after"], int) and throttled["retry_after"] > 0