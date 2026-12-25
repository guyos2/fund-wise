"""בדיקות להודעה על גרסה חדשה (updates.py ו-/api/update), בלי רשת."""
import json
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


@pytest.fixture
def published(tmp_path, monkeypatch):
    """מותקן id=2. מחזיר dict שקובע מה GitHub "עונה" וסופר פניות."""
    f = tmp_path / "whats_new.json"
    f.write_text(json.dumps([{"id": 2, "text": "ב"}, {"id": 1, "text": "א"}]), encoding="utf-8")
    monkeypatch.setattr(updates, "_LOCAL_FILE", str(f))
    monkeypatch.setattr(updates, "_cache", {"until": 0.0, "entries": []})
    state = {"data": [], "calls": 0}

    def get(url, timeout):
        state["calls"] += 1
        if isinstance(state["data"], Exception):
            raise state["data"]
        return _Resp(state["data"])
    monkeypatch.setattr(updates.requests, "get", get)
    return state


def test_newer_changes_newest_first(published):
    published["data"] = [{"id": i, "text": str(i)} for i in (1, 2, 3, 4)]
    assert updates.new_changes() == ["4", "3"]


def test_same_version_and_daily_cache(published):
    published["data"] = [{"id": 2, "text": "ב"}]
    assert updates.new_changes() == [] and updates.new_changes() == []
    assert published["calls"] == 1


@pytest.mark.parametrize("bad", [requests.ConnectionError(), ValueError(), {"x": 1}, [{"id": "9"}, 5]])
def test_failure_is_silent(published, bad):
    published["data"] = bad
    assert updates.new_changes() == []


def test_shipped_file_is_valid():
    with open(os.path.join(_ROOT, "whats_new.json"), encoding="utf-8") as f:
        data = json.load(f)
    ids = [e["id"] for e in data]
    assert updates._valid(data) == data and len(set(ids)) == len(ids)


@pytest.mark.parametrize("mode, version, expected", [
    ("local", "2026.12.25-abc", ["3"]), ("local", "dev", []), ("supabase", "2026.12.25-abc", [])])
def test_endpoint_only_for_local_install(published, monkeypatch, mode, version, expected):
    import backend.main as m
    published["data"] = [{"id": 3, "text": "3"}]
    monkeypatch.setattr(m.config, "AUTH_MODE", mode)
    monkeypatch.setattr(m, "_app_version", lambda: version)
    assert TestClient(m.app).get("/api/update").json() == {"version": version, "changes": expected}
