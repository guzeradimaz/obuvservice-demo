import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import load_config  # noqa: E402
from app.db import Repo  # noqa: E402

NOW = datetime(2026, 12, 7, 11, 0)
ADMIN = 1000


@pytest.fixture
def cfg(monkeypatch, tmp_path):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.setenv("ADMIN_IDS", str(ADMIN))
    monkeypatch.setenv("DEMO_MODE", "1")
    c = load_config(env_file=tmp_path / "none.env")
    monkeypatch.setattr(type(c), "now", lambda self: NOW)
    return c


@pytest.fixture
def repo(cfg, tmp_path):
    return Repo(cfg, str(tmp_path / "t.db"))
