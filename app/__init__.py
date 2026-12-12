import os
import time
import uuid

from dotenv import load_dotenv
from flask import Flask, g, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from app.config import Config
from app.utils.audit import hash_identifier, log_action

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
    
    
    @app.before_request
    def assign_request_id():
        g.request_id = f"req-{uuid.uuid4().hex[:16]}"

    @app.errorhandler(401)
    def handle_401(e):
        log_action("auth.unauthorized", "denied", reason_code="401", http_status=401)
        return render_template(
            "error.html",
            code=401,
            title="Perlu Login",
            message="Silakan login untuk mengakses halaman ini.",
        ), 401

    @app.errorhandler(403)
    def forbidden(e):
        log_action("authz.forbidden", "failure", reason_code="forbidden", http_status=403)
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
        limit_obj = getattr(e, "limit", None)
        key_func = getattr(limit_obj, "key_func", None)
        if getattr(key_func, "__name__", "") == "login_account_key":
            limit_id = "login_account"
        elif request.endpoint == "auth.login":
            limit_id = "login_ip"
        else:
            limit_id = "rate_limit"

        retry_after = None
        current_lim = getattr(limiter, "current_limit", None)
        if current_lim is not None and getattr(current_lim, "reset_at", None):
            retry_after = max(1, int(current_lim.reset_at - time.time()))
        elif hasattr(limit_obj, "limit"):
            try:
                retry_after = int(limit_obj.limit.get_expiry())
            except Exception:
                retry_after = None

        raw_username = (request.form.get("username") or "").strip().lower()
        account_key_hash = (
            hash_identifier(raw_username)
            if request.endpoint == "auth.login" and raw_username
            else None
        )
        action_name = (
            "auth.login.throttled"
            if request.endpoint == "auth.login"
            else "http.ratelimit"
        )

        log_action(
            action_name,
            "denied",
            reason_code="rate_limited",
            http_status=429,
            account_key_hash=account_key_hash,
            limit_id=limit_id,
            retry_after=retry_after,
        )
        return render_template(
            "error.html",
            code=429,
            title="Terlalu Banyak Percobaan",
            message="Anda melakukan terlalu banyak permintaan. Silakan tunggu beberapa saat sebelum mencoba lagi.",
        ), 429

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        log_action(
            "security.csrf_failed",
            "denied",
            reason_code="csrf_error",
            http_status=400,
        )
        return e.description, 400

    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none';"
        )
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if hasattr(g, "request_id"):
            response.headers["X-Request-ID"] = g.request_id
        if request.is_secure:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
    
    @app.route("/")
    def home():
        return render_template("home.html")
    
    return app