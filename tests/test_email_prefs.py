"""הסכמה להודעות במייל: מה נשמר, מי יכול לשנות, ומה עושה הקישור שבמייל."""
import pytest

from tests.test_agent_key import _as, cloud  # noqa: F401  (fixture)
from tests.test_api import main_mod  # noqa: F401  (fixture)

URL = "/api/email-prefs"


def _save(client, reminders, marketing, token="t1"):
    r = client.put(URL, headers=_as(token), json={"reminders": reminders, "marketing": marketing})
    assert r.status_code == 200 and r.json() == {"reminders": reminders, "marketing": marketing}


def _row(db, uid="u1"):
    return next(r for r in db.tables["email_prefs"] if r["user_id"] == uid)


def test_not_asked_yet_is_different_from_no(cloud):  # noqa: F811
    client, _ = cloud
    assert client.get(URL, headers=_as("t1")).json() is None
    _save(client, False, False)
    assert client.get(URL, headers=_as("t1")).json() == {"reminders": False, "marketing": False}
    assert client.get(URL, headers=_as("t2")).json() is None


def test_each_approval_has_its_own_proof(cloud, main_mod):  # noqa: F811
    client, db = cloud
    _save(client, True, False)
    first = dict(_row(db))
    assert first["reminders_approved_at"] and first["reminders_version"] == main_mod.EMAIL_CONSENT_VERSION
    assert first["marketing_approved_at"] is None and first["marketing_version"] is None
    _save(client, True, True)
    assert _row(db)["reminders_approved_at"] == first["reminders_approved_at"]  # לא אושר מחדש
    assert _row(db)["marketing_approved_at"]


def test_unsubscribe_link(cloud):  # noqa: F811
    client, db = cloud
    _save(client, True, True)
    _save(client, True, True, "t2")
    before = dict(_row(db))
    url = f"/api/unsubscribe?token={before['unsubscribe_token']}"
    assert client.get(url).status_code == 405 and _row(db) == before  # פתיחת הקישור לא מסירה
    # כך תוכנות מייל מסירות בלחיצה אחת (RFC 8058): בלי כניסה, וטופס בגוף הבקשה
    assert client.post(url, data={"List-Unsubscribe": "One-Click"}).status_code == 200
    assert client.post(url).status_code == 200  # לחיצה חוזרת
    after = _row(db)
    assert (after["reminders"], after["marketing"]) == (False, False)
    assert after["marketing_approved_at"] == before["marketing_approved_at"]  # ההוכחה נשארת
    assert _row(db, "u2")["reminders"] is True


def test_link_keeps_working_after_changes(cloud):  # noqa: F811
    client, db = cloud
    _save(client, True, False)
    token = _row(db)["unsubscribe_token"]
    _save(client, False, False)
    _save(client, True, True)
    assert client.post(f"/api/unsubscribe?token={token}").status_code == 200
    assert _row(db)["reminders"] is False


@pytest.mark.parametrize("query, status", [("?token=nope", 404), ("?token=", 404), ("", 422)])
def test_bad_link(cloud, query, status):  # noqa: F811
    client, db = cloud
    _save(client, True, True)
    assert client.post("/api/unsubscribe" + query).status_code == status
    assert _row(db)["reminders"] is True


def test_deleting_the_account_removes_the_choice(cloud):  # noqa: F811
    client, db = cloud
    _save(client, True, True)
    assert client.delete("/api/account", headers=_as("t1")).status_code == 200
    assert db.tables["email_prefs"] == []


def test_requires_login_and_cloud(cloud, main_mod, monkeypatch):  # noqa: F811
    client, _ = cloud
    assert client.get(URL).status_code == 401
    monkeypatch.setattr(main_mod.config, "AUTH_MODE", "local")
    monkeypatch.setattr(main_mod, "_local_user", lambda: {"id": 1, "email": None})
    client.base_url = "http://127.0.0.1:8765"
    assert client.get(URL).status_code == 404
    assert client.post("/api/unsubscribe?token=x").status_code == 404
