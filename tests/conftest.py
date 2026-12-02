import pytest
from app import create_app, db
from app.models import User
from app.config import TestingConfig

@pytest.fixture
def app():
    return create_app(TestingConfig)

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def make_user(app):
    def _make(username, password, role="employee"):
        with app.app_context():
            user = User(username=username, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
    return _make