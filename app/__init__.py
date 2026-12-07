import os

from dotenv import load_dotenv
from flask import Flask, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from app.config import Config
from app.utils.audit import log_action

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address)
migrate = Migrate()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    trusted_proxies = int(os.environ.get("TRUSTED_PROXY_COUNT", "0"))
    if trusted_proxies > 0:
        app.wsgi_app = ProxyFix(
            app.wsgi_app,
            x_for=trusted_proxies,
            x_proto=trusted_proxies,
            x_host=trusted_proxies,
        )
    
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY is not set. Copy .env.example to .env and fill it in."
        )
    
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    migrate.init_app(app, db)
    login_manager.login_view = "auth.login"
    
    from app import models
    
    if app.config.get("TESTING"):
        with app.app_context():
            db.create_all()
    
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp)
    
    from app.routes.admin import admin_bp
    app.register_blueprint(admin_bp)
    
    from app.routes.hr import hr_bp
    app.register_blueprint(hr_bp)
    
    from app.routes.employee import employee_bp
    app.register_blueprint(employee_bp)
    
    
    @app.errorhandler(401)
    def handle_401(e):
        log_action("auth.unauthorized", "denied", reason_code="401")
        return "Unauthorized", 401
    
    @app.errorhandler(403)
    def forbidden(e):
        log_action("authz.forbidden", "failure", reason_code="forbidden")
        return render_template(
            "error.html",
            code=403,
            title="Akses Ditolak",
            message="Anda tidak memiliki izin untuk mengakses halaman atau aksi ini.",
        ), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template(
            "error.html",
            code=404,
            title="Halaman Tidak Ditemukan",
            message="Halaman yang Anda cari tidak tersedia atau telah dipindahkan.",
        ), 404

    @app.errorhandler(429)
    def ratelimit_handler(e):
        log_action("auth.ratelimit", "failure", reason_code="rate_limited")
        return render_template(
            "error.html",
            code=429,
            title="Terlalu Banyak Percobaan",
            message="Anda melakukan terlalu banyak permintaan. Silakan tunggu beberapa saat sebelum mencoba lagi.",
        ), 429
    
    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        log_action("security.csrf_failed", "denied", reason_code="csrf_error")
        return e.description, 400
    
    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none';"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.is_secure:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
    
    @app.route("/")
    def home():
        return render_template("home.html")
    
    return app