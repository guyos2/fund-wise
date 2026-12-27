"""חשבונות בענן: בידוד בין שני משתמשים ומחיקת חשבון, דרך ה-endpoints האמיתיים."""
import time
from types import SimpleNamespace

import pytest

from tests.test_api import TestClient, main_mod  # noqa: F401  (fixture)
from models import UserProduct
from storage.supabase_store import SupabaseStore


class Store:
    def __init__(self):
        self.items = [UserProduct(id="a", user_id="u1", dataset="gemel", fund_id="100", nickname="של u1", join_date=None),
                      UserProduct(id="b", user_id="u2", dataset="gemel", fund_id="200", nickname="של u2", join_date=None)]
        self.deleted = []

    def get_user_products(self, uid):
        return [p for p in self.items if p.user_id == uid]

    def remove_product(self, pid):
        self.items = [p for p in self.items if p.id != pid]

    def rename_product(self, pid, nickname):
        next(p for p in self.items if p.id == pid).nickname = nickname

    def set_join_date(self, pid, join_date):
        next(p for p in self.items if p.id == pid).join_date = join_date

    def delete_user(self, uid):
        self.deleted.append(uid)


@pytest.fixture
def cloud(main_mod, monkeypatch):  # noqa: F811
    """שני משתמשים מחוברים, דרך האימות עצמו (טוקן מוכר ב-cache) ולא בעקיפה שלו."""
    store = Store()
    monkeypatch.setattr(main_mod, "store", store)
    monkeypatch.setattr(main_mod.config, "AUTH_MODE", "supabase")
    exp = time.time() + 60
    monkeypatch.setattr(main_mod, "_user_cache", {"t1": ({"id": "u1"}, exp), "t2": ({"id": "u2"}, exp)})
    return TestClient(main_mod.app), store, main_mod


def _as(token):
    return {"Authorization": f"Bearer {token}"}


def test_each_user_sees_only_their_own(cloud):
    client, _, _ = cloud
    assert [f["fund_id"] for f in client.get("/api/watchlist", headers=_as("t1")).json()] == ["100"]
    assert [f["fund_id"] for f in client.get("/api/watchlist", headers=_as("t2")).json()] == ["200"]


def test_cannot_change_another_users_product(cloud):
    client, store, _ = cloud
    url = "/api/watchlist/gemel/100"  # שייכת ל-u1
    assert client.patch(url, json={"nickname": "x"}, headers=_as("t2")).json() == {"ok": False}
    assert client.patch(url + "/joindate", json={"join_date": "202401"}, headers=_as("t2")).json() == {"ok": False}
    assert client.delete(url, headers=_as("t2")).json() == {"ok": False}
    p = store.get_user_products("u1")[0]
    assert (p.nickname, p.join_date) == ("של u1", None)


def test_delete_account_removes_only_the_caller(cloud):
    client, store, main = cloud
    assert client.delete("/api/account", headers=_as("t1")).json() == {"ok": True}
    assert store.deleted == ["u1"]
    assert set(main._user_cache) == {"t2"}  # הטוקן הישן לא ממשיך לעבוד מה-cache


def test_delete_account_requires_login(cloud):
    client, store, _ = cloud
    assert client.delete("/api/account").status_code == 401
    assert store.deleted == []


def test_delete_account_unavailable_locally(cloud, monkeypatch):
    client, store, main = cloud
    monkeypatch.setattr(main.config, "AUTH_MODE", "local")
    monkeypatch.setattr(main, "_local_user", lambda: {"id": 1, "email": None})
    client.base_url = "http://127.0.0.1:8765"
    assert client.delete("/api/account").status_code == 404
    assert store.deleted == []


def test_supabase_store_deletes_the_auth_user():
    calls = []
    store = SupabaseStore.__new__(SupabaseStore)
    store.client = SimpleNamespace(auth=SimpleNamespace(admin=SimpleNamespace(delete_user=calls.append)))
    store.delete_user("u1")
    assert calls == ["u1"]


def test_warm_cloud_server_picks_up_refreshed_data(cloud, monkeypatch):
    client, _, main = cloud
    monkeypatch.setattr(main.datasource, "MODE", "snapshot")
    client.get("/api/meta")
    monkeypatch.setattr(main.datasource, "latest_period", lambda ds: "202404")
    assert client.get("/api/meta").json()["gemel"]["period"] == "202403"   # עדיין מהזיכרון
    monkeypatch.setattr(main, "_caches_since", time.time() - main.SNAPSHOT_CACHE_TTL - 1)
    assert client.get("/api/meta").json()["gemel"]["period"] == "202404"
