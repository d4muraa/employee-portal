from datetime import datetime, timezone
import hashlib
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import uuid

from flask import current_app, g, has_app_context, has_request_context, request
from flask_login import current_user

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_AUDIT_LOG_PATH = BASE_DIR / "logs" / "audit.jsonl"

_logger = logging.getLogger("audit")
_logger.setLevel(logging.INFO)

if not _logger.handlers:
    _log_path = Path(os.environ.get("AUDIT_LOG_PATH", DEFAULT_AUDIT_LOG_PATH))
    _log_path.parent.mkdir(parents=True, exist_ok=True)
    _handler = RotatingFileHandler(
        _log_path,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(_handler)

_EVENT_TYPE_MAP = {
    "auth": "authentication",
    "authz": "authorization",
    "security": "security",
    "leave": "leave",
    "payslip": "payslip",
    "profile": "profile",
}


def hash_identifier(value):
    if not value:
        return None
    salt = current_app.config.get("SECRET_KEY", "") if has_app_context() else ""
    payload = f"{salt}:{value}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _resolve_event_type(action):
    prefix = action.split(".", 1)[0] if action else ""
    return _EVENT_TYPE_MAP.get(prefix, "application")


def log_action(
    action,
    result,
    object_type=None,
    object_id=None,
    reason_code=None,
    event_type=None,
    http_status=None,
    old_status=None,
    new_status=None,
    account_key_hash=None,
    limit_id=None,
    retry_after=None,
):
    actor_id = None
    actor_role = "anonymous"
    src_ip = None
    http_method = None
    route = None
    request_id = None

    if has_request_context():
        src_ip = request.remote_addr
        http_method = request.method
        route = request.url_rule.rule if request.url_rule else None
        request_id = getattr(g, "request_id", None)
        if getattr(current_user, "is_authenticated", False):
            actor_id = current_user.id
            actor_role = current_user.role

    event = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "schema_version": 1,
        "event_id": "evt-" + uuid.uuid4().hex,
        "request_id": request_id,
        "event_type": event_type or _resolve_event_type(action),
        "action": action,
        "result": result,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "object_type": object_type,
        "object_id": object_id,
        "reason_code": reason_code,
        "src_ip": src_ip,
        "http_method": http_method,
        "route": route,
        "http_status": http_status,
    }

    optional_fields = {
        "old_status": old_status,
        "new_status": new_status,
        "account_key_hash": account_key_hash,
        "limit_id": limit_id,
        "retry_after": retry_after,
    }
    for key, val in optional_fields.items():
        if val is not None:
            event[key] = val

    _logger.info(json.dumps(event))