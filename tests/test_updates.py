"""בדיקות להודעה על גרסה חדשה (updates.py ו-/api/update), בלי רשת."""
import os
import sys

import pytest
import requests

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
os.environ.setdefault("STORAGE_BACKEND", "local")
os.environ.setdefault("FUNDS_DB_PATH", "/tmp/test_api_funds.db")
os.environ.setdefault("AUTH_MODE", "supabase")

from fastapi.testclient import TestClient  # noqa: E402
import updates  # noqa: E402


class _Resp:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


def _release(tag, body="- חדש", assets=("gemelwise.zip",)):
    return {"tag_name": tag, "body": body, "assets": [{"name": a} for a in assets]}


@pytest.fixture
def github(monkeypatch):
    """קובע מה GitHub "עונה" וסופר פניות."""
    monkeypatch.setattr(updates, "_cache", {"until": 0.0, "release": None})
    state = {"data": None, "calls": 0}

    def get(url, timeout):
        state["calls"] += 1
        if isinstance(state["data"], Exception):
            raise state["data"]
        return _Resp(state["data"])
    monkeypatch.setattr(updates.requests, "get", get)
    return state


@pytest.mark.parametrize("installed, latest, newer", [
    ("1.0.0", "v1.0.1", True), ("1.9.0", "v1.10.0", True),   # מספרי, לא לפי א"ב
    ("1.0.0", "v1.0.0", False), ("1.1.0", "v1.0.9", False),
    ("1.0.0", "latest", False), ("dev", "v9.0.0", False), ("2026.12.25-abc", "v9999.0.0", False)])
def test_version_compare(github, installed, latest, newer):
    github["data"] = _release(latest)
    assert (updates.available(installed) is not None) == newer


def test_notes_as_plain_lines(github):
    github["data"] = _release("v1.1.0", "## מה חדש\r\n\r\n- **חיפוש** מהיר\r\n* תיקון\n\n**Full Changelog**: https://x")
    assert updates.available("1.0.0") == {"version": "1.1.0", "notes": ["חיפוש מהיר", "תיקון"]}


def test_checked_once_a_day(github):
    github["data"] = _release("v1.1.0")
    assert updates.available("1.0.0") and updates.available("1.0.0")
    assert github["calls"] == 1


def test_waits_until_package_is_attached(github):
    github["data"] = _release("v1.1.0", assets=())
    assert updates.available("1.0.0") is None
    assert updates._cache["until"] < updates.time.time() + updates.CHECK_EVERY / 2


@pytest.mark.parametrize("bad", [requests.ConnectionError(), ValueError(), [1], {"assets": [5]}, None])
def test_failure_is_silent(github, bad):
    github["data"] = bad
    assert updates.available("1.0.0") is None


@pytest.mark.parametrize("mode, version, shown", [
    ("local", "1.0.0", True), ("local", "dev", False), ("supabase", "1.0.0", False)])
def test_endpoint_only_for_local_install(github, monkeypatch, mode, version, shown):
    import backend.main as m
    github["data"] = _release("v1.1.0")
    monkeypatch.setattr(m.config, "AUTH_MODE", mode)
    monkeypatch.setattr(m, "_app_version", lambda: version)
    out = TestClient(m.app, base_url="http://127.0.0.1:8765").get("/api/update").json()
    assert out == {"version": version, "update": {"version": "1.1.0", "notes": ["חדש"]} if shown else None}
