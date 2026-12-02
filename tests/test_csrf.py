from app import create_app
from app.config import TestingConfig


class CsrfConfig(TestingConfig):
    WTF_CSRF_ENABLED = True


def test_post_without_csrf_token_is_rejected():
    client = create_app(CsrfConfig).test_client()
    response = client.post("/logout")
    assert response.status_code == 400