from pathlib import Path

import yaml

COMPOSE_PATH = Path(__file__).resolve().parent.parent / "compose.yaml"
COMPOSE = yaml.safe_load(COMPOSE_PATH.read_text())


def test_db_has_no_published_ports():
    db = COMPOSE["services"]["db"]
    assert "ports" not in db