def test_security_headers_present(client):
    response = client.get("/login")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert "Referrer-Policy" in response.headers

def test_session_cookie_flags(client, make_user):
    make_user("budi", "pw12345", "employee")
    response = client.post("/login", data={"username": "budi", "password": "pw12345"})
    cookie = " ".join(response.headers.getlist("Set-Cookie"))
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie

def test_csp_defines_directives_without_fallback(client):
    csp = client.get("/login").headers["Content-Security-Policy"]
    assert "base-uri 'self'" in csp
    assert "form-action 'self'" in csp


def test_permissions_policy_is_set(client):
    assert "Permissions-Policy" in client.get("/login").headers


def test_authenticated_page_is_not_cacheable(client, make_user):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get("/payslips")
    assert response.status_code == 200
    assert "no-store" in response.headers.get("Cache-Control", "")