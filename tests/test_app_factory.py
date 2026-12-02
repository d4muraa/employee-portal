from app import create_app
from app.config import TestingConfig

def test_create_app_uses_testing_config():
    app = create_app(TestingConfig)
    assert app.config["TESTING"] is True
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"