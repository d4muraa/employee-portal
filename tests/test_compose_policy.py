from pathlib import Path

import re
import yaml

COMPOSE_PATH = Path(__file__).resolve().parent.parent / "compose.yaml"
COMPOSE = yaml.safe_load(COMPOSE_PATH.read_text())


def test_db_has_no_published_ports():
    db = COMPOSE["services"]["db"]
    assert "ports" not in db

def test_no_docker_socket_mounts():
    for name, service in COMPOSE["services"].items():
        for volume in service.get("volumes", []):
            assert "docker.sock" not in str(volume), name

def test_compose_no_privilaged_or_host_network():
    for name, cfg in COMPOSE["services"].items():
        assert cfg.get("privileged") is not True, f"{name} must not run privileged"
        assert cfg.get("network_mode") != "host", f"{name} must not use host network"

def test_compose_no_root_user():
    for name, cfg in COMPOSE["services"]. items():
        user = str(cfg.get("user", "")).strip().lower()
        assert user not in ("root", "0", "0:0"), f"{name} must not specify root user"

def test_compose_no_secret_literals():
    secret_keys = ("SECRET_KEY", "PASSWORD", "POSTGRES_PASSWORD", "APP_DB_PASSWORD")
    for name, cfg in COMPOSE["services"].items():
        env = cfg.get("environment", {})
        if isinstance(env, dict):
            items = env.items()
        elif isinstance(env, list):
            items = (item.split("=", 1) for item in env if "=" in item)
        else:
            continue
        
        for key, val in items:
            if any(s in key.upper() for s in secret_keys):
                val_str = str(val or "").strip()
                assert re.search(r"\$\{[A-Za-z0-9_]+\}", val_str), (
                    f"{name}.{key} appears to contain a hardcoded secret literal"
                )

def test_web_ports_loopback_only():
    for port in COMPOSE["services"]["web"].get("ports", []):
        assert str(port).startswith("127.0.0.1:"), f"port terbuka: {port}"

def test_long_running_services_restart():
    for name in ("db", "web"):
        assert COMPOSE["services"][name].get("restart") == "unless-stopped", name