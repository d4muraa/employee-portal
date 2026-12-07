from datetime import datetime, timezone
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import uuid

from flask import has_request_context, request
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


def log_action(action, result, object_type=None, object_id=None, reason_code=None):
    actor_id = None
    actor_role = "anonymous"
    src_ip = None
    http_method = None
    route = None

    if has_request_context():
        src_ip = request.remote_addr
        http_method = request.method
        route = request.url_rule.rule if request.url_rule else None
        if getattr(current_user, "is_authenticated", False):
            actor_id = current_user.id
            actor_role = current_user.role

    event = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "schema_version": 1,
        "event_id": "evt-" + uuid.uuid4().hex,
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
    }
    _logger.info(json.dumps(event))