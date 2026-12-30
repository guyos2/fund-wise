"""מפתח אישי לאייג׳נט: מה הוא מאפשר, מה חסום, ומתי הוא מפסיק לעבוד. דרך ה-endpoints
וה-SupabaseStore האמיתי, מול לקוח Supabase מדומה בזיכרון."""
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from storage.supabase_store import SupabaseStore
from tests.test_api import TestClient, main_mod  # noqa: F401  (fixture)

PRIMARY_KEY = {"user_products": "id", "agent_keys": "user_id", "email_prefs": "user_id"}


class Query:
    """החלק של ה-query builder של Supabase שהאחסון משתמש בו."""
    def __init__(self, rows, key):
        self.rows, self.key, self.filters, self.action, self.n = rows, key, [], lambda hits: hits, None

    def select(self, *_):
        return self

    def eq(self, column, value):
        self.filters.append((column, value))
        return self

    def order(self, *_):
        return self

    def limit(self, n):
        self.n = n
        return self

    def update(self, values):
        self.action = lambda hits: [h.update(values) or h for h in hits]
        return self

    def delete(self):
        def run(hits):
            self.rows[:] = [r for r in self.rows if r not in hits]
            return hits
        self.action = run
        return self

    def insert(self, row):
        def run(_):
            self.rows.append({"id": f"p{len(self.rows)}", **row})
            return [self.rows[-1]]
        self.action = run
        return self

    def upsert(self, row):
        def run(_):
            self.rows[:] = [r for r in self.rows if r[self.key] != row[self.key]] + [dict(row)]
            return [row]
        self.action = run
        return self

    def execute(self):
        hits = [r for r in self.rows if all(r[c] == v for c, v in self.filters)]
        return SimpleNamespace(data=[dict(r) for r in self.action(hits)][:self.n])


class FakeSupabase:
    def __init__(self):
        product = {"dataset": "gemel", "nickname": "שלי", "join_date": None}
        self.tables = {"agent_keys": [], "email_prefs": [], "user_products": [
            {"id": "a", "user_id": "u1", "fund_id": "100", **product},
            {"id": "b", "user_id": "u2", "fund_id": "200", **product}]}
        self.auth = SimpleNamespace(admin=SimpleNamespace(delete_user=self._delete_user))

    def table(self, name):
        return Query(self.tables[name], PRIMARY_KEY[name])

    def _delete_user(self, uid):  # on delete cascade
        for rows in self.tables.values():
            rows[:] = [r for r in rows if r["user_id"] != uid]


@pytest.fixture
def cloud(main_mod, monkeypatch):  # noqa: F811
    db = FakeSupabase()
    store = SupabaseStore.__new__(SupabaseStore)
    store.client = db
    monkeypatch.setattr(main_mod, "store", store)
    monkeypatch.setattr(main_mod.config, "AUTH_MODE", "supabase")
    exp = time.time() + 60
    monkeypatch.setattr(main_mod, "_user_cache", {"t1": ({"id": "u1"}, exp), "t2": ({"id": "u2"}, exp)})
    # מפתח לא אמור להגיע לאימות של Supabase
    monkeypatch.setattr(main_mod.requests, "get", lambda *a, **k: pytest.fail("פנייה לרשת"))
    return TestClient(main_mod.app), db


def _as(token):
    return {"Authorization": f"Bearer {token}"}


def _create(client, token="t1"):
    r = client.post("/api/agent-key", headers=_as(token))
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    return r.json()["key"]


def _funds(client, token):
    r = client.get("/api/watchlist", headers=_as(token))
    return [f["fund_id"] for f in r.json()] if r.status_code == 200 else r.status_code


def test_key_manages_only_its_owners_portfolio(cloud):
    client, db = cloud
    h = _as(_create(client))
    assert _funds(client, h["Authorization"][7:]) == ["100"]
    assert client.get("/api/search?q=קרן", headers=h).status_code == 200
    assert client.post("/api/watchlist", json={"fund_id": "300"}, headers=h).json()["name"] == "קרן 300"
    assert client.patch("/api/watchlist/gemel/300", json={"nickname": "חדש"}, headers=h).status_code == 200
    assert client.patch("/api/watchlist/gemel/300/joindate", json={"join_date": "202401"}, headers=h).status_code == 200
    assert client.delete("/api/watchlist/gemel/100", headers=h).status_code == 200
    assert client.delete("/api/watchlist/gemel/200", headers=h).status_code == 404  # של u2
    assert {(p["user_id"], p["fund_id"], p["nickname"], p["join_date"]) for p in db.tables["user_products"]} == {
        ("u1", "300", "חדש", "202401"), ("u2", "200", "שלי", None)}


@pytest.mark.parametrize("method, path", [
    ("DELETE", "/api/account"), ("GET", "/api/agent-key"), ("POST", "/api/agent-key"), ("DELETE", "/api/agent-key"),
    ("GET", "/api/email-prefs"), ("PUT", "/api/email-prefs")])
def test_key_cannot_touch_the_account_or_the_keys(cloud, method, path):
    client, db = cloud
    key = _create(client)
    assert client.request(method, path, headers=_as(key)).status_code == 403
    assert _funds(client, key) == ["100"]  # לא נמחק ולא הוחלף כלום


def test_only_the_hash_is_stored(cloud):
    client, db = cloud
    key = _create(client)
    assert key.startswith("gw_") and len(key) > 40
    assert key not in str(db.tables) and key[3:] not in str(db.tables)
    info = client.get("/api/agent-key", headers=_as("t1")).json()
    assert set(info) == {"createdAt", "expiresAt", "lastUsedAt", "expired"} and info["expired"] is False


def test_new_key_replaces_the_old_one(cloud):
    client, db = cloud
    old, new = _create(client), _create(client)
    assert (_funds(client, old), _funds(client, new), len(db.tables["agent_keys"])) == (401, ["100"], 1)


def test_revoked_key_stops_at_once_and_others_keep_working(cloud):
    client, _ = cloud
    mine, other = _create(client), _create(client, "t2")
    assert _funds(client, mine) == ["100"]
    assert client.delete("/api/agent-key", headers=_as("t1")).json() == {"ok": True}
    assert (_funds(client, mine), _funds(client, other)) == (401, ["200"])
    assert client.get("/api/agent-key", headers=_as("t1")).json() is None
    assert client.delete("/api/agent-key", headers=_as("t1")).status_code == 200  # אפשר לחזור על הביטול


def test_expired_key(cloud):
    client, db = cloud
    key = _create(client)
    row = db.tables["agent_keys"][0]
    days = (datetime.fromisoformat(row["expires_at"]) - datetime.now(timezone.utc)).days
    assert days in (364, 365)
    row["expires_at"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    assert _funds(client, key) == 401
    assert client.get("/api/agent-key", headers=_as("t1")).json()["expired"] is True


def test_deleting_the_account_removes_the_key(cloud):
    client, db = cloud
    key = _create(client)
    assert client.delete("/api/account", headers=_as("t1")).status_code == 200
    assert db.tables["agent_keys"] == [] and _funds(client, key) == 401


@pytest.mark.parametrize("key", ["gw_", "gw_wrong", "gw_' or 1=1"])
def test_unknown_key(cloud, key):
    assert _funds(cloud[0], key) == 401


def test_last_use_is_saved_but_not_on_every_request(cloud, monkeypatch):
    client, db = cloud
    key = _create(client)
    row = lambda: db.tables["agent_keys"][0]  # noqa: E731
    assert row()["last_used_at"] is None
    _funds(client, key)
    first = row()["last_used_at"]
    _funds(client, key)
    assert first and row()["last_used_at"] == first
    row()["last_used_at"] = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    _funds(client, key)
    assert row()["last_used_at"] > first

    def broken(*_):
        raise RuntimeError("db")
    row()["last_used_at"] = None
    monkeypatch.setattr(SupabaseStore, "touch_agent_key", broken)
    assert _funds(client, key) == ["100"]  # כשל ברישום השימוש לא מכשיל את הבקשה


def test_requires_login_and_cloud(cloud, main_mod, monkeypatch):  # noqa: F811
    client, _ = cloud
    assert client.post("/api/agent-key").status_code == 401
    monkeypatch.setattr(main_mod.config, "AUTH_MODE", "local")
    monkeypatch.setattr(main_mod, "_local_user", lambda: {"id": 1, "email": None})
    client.base_url = "http://127.0.0.1:8765"
    assert client.post("/api/agent-key").status_code == 404
