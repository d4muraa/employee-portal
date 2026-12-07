from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, login_required, logout_user
from flask_limiter.util import get_remote_address

from app import db, limiter
from app.models import User
from app.utils.audit import log_action
from app.forms import LoginForm

from werkzeug.security import check_password_hash, generate_password_hash
from sqlalchemy import func

auth_bp = Blueprint("auth", __name__)
DUMMY_PASSWORD_HASH = generate_password_hash("dummy-timing-protection")

def login_account_key():
    username = (request.form.get("username") or "").strip().lower()
    return f"acct:{username}" if username else f"ip:{get_remote_address()}"

@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per 10 minutes", key_func=login_account_key, methods=["POST"])
@limiter.limit("20 per 10 minutes", methods=["POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        target_username = (form.username.data or "").strip()
        user = None
        if target_username:
            user = User.query.filter(
                func.lower(User.username) == target_username.lower()
            ).first()
        if user is None:
            check_password_hash(DUMMY_PASSWORD_HASH, form.password.data)
            valid_password = False
        else:
            valid_password = user.check_password(form.password.data)
        
        if user is not None and valid_password and login_user(user):
            log_action("auth.login.success", "success")
            return redirect(url_for("home"))
        log_action(
            "auth.login.failure", 
            "failure",
            object_type="user",
            object_id=target_username or None,
            reason_code="invalid_credentials",
        )
        flash("Invalid username or password")
    return render_template("login.html", form=form)

@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    current_user.rotate_session_token()
    db.session.commit()
    log_action("auth.logout", "success")
    logout_user()
    return redirect(url_for("auth.login"))