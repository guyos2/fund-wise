"""בדיקות אינטגרציה ל-backend/main.py דרך FastAPI TestClient — ללא רשת.

מזריקים datasource מזויף (רשומות קנויות) + storage מזויף (תיק קנוי) + עוקפים את
האימות, כך שהבדיקות דטרמיניסטיות ומהירות. מאמתות את *התנהגות ה-endpoints*:
מבנה התשובה, המספרים הנגזרים (ממוצע קטגוריה, מאז-הצטרפות, win-rate) ואכיפת אימות.
"""
import datetime
import os
import sys

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
# ברירות מחדל בטוחות אם קובץ זה הוא הראשון שמייבא main (בלי .env / בלי רשת):
os.environ.setdefault("STORAGE_BACKEND", "local")
os.environ.setdefault("FUNDS_DB_PATH", "/tmp/test_api_funds.db")
os.environ.setdefault("DATA_SOURCE", "live")
os.environ.setdefault("AUTH_MODE", "supabase")  # הבדיקות כאן מכסות את מצב ההתחברות; local נבדק בנפרד

from fastapi.testclient import TestClient  # noqa: E402
from models import UserProduct            # noqa: E402

LATEST = "202404"
LOCAL_URL = "http://127.0.0.1:8765"  # במצב local השרת עונה רק לכתובת מקומית


def _rec(fid, corp, ytd, m1=1.0):
    return {
        "FUND_ID": fid, "FUND_NAME": f"קרן {fid}", "MANAGING_CORPORATION": corp,
        "REPORT_PERIOD": LATEST, "FUND_CLASSIFICATION": "השתלמות",
        "SPECIALIZATION": "מניות", "SUB_SPECIALIZATION": "—",
        "MONTHLY_YIELD": m1, "YEAR_TO_DATE_YIELD": ytd,
        "YIELD_TRAILING_3_YRS": 30.0, "YIELD_TRAILING_5_YRS": 50.0,
        "AVG_ANNUAL_MANAGEMENT_FEE": 0.5, "SHARPE_RATIO": 1.0, "STANDARD_DEVIATION": 8.0,
        "STOCK_MARKET_EXPOSURE": 90.0, "FOREIGN_EXPOSURE": 60.0, "FOREIGN_CURRENCY_EXPOSURE": 55.0,
        "CURRENT_DATE": "2024-04-01",
    }


# 3 קרנות gemel באותה קבוצת השוואה (חברות מרכזיות). ממוצע YTD = (10+6+2)/3 = 6.0.
PERIOD_RECORDS = {
    "gemel": [_rec("100", "מגדל", 10.0), _rec("200", "הראל", 6.0), _rec("300", "כלל", 2.0)],
    "pensia": [],
}


def _hist(fid, monthly):
    out, p = [], 202401
    for y in monthly:
        out.append({"FUND_ID": fid, "REPORT_PERIOD": str(p), "MONTHLY_YIELD": y})
        p += 1
    return out


HIST = {
    ("gemel", "100"): _hist("100", [1.0, 2.0, 3.0, 1.0]),
    ("gemel", "200"): _hist("200", [0.5, 1.0, 0.5, 1.0]),
    ("gemel", "300"): _hist("300", [0.0, 0.5, 0.0, 0.5]),
}


class FakeStore:
    """תיק קנוי: המשתמש u1 מחזיק את קרן gemel-100, מועד הצטרפות 202401."""
    def __init__(self):
        self._p = [UserProduct(id="p1", user_id="u1", dataset="gemel",
                               fund_id="100", nickname="שלי", join_date="202401")]

    def get_user_products(self, uid):
        return [p for p in self._p if p.user_id == uid]


@pytest.fixture
def main_mod(monkeypatch):
    from backend import main
    monkeypatch.setattr(main.datasource, "latest_period", lambda ds: LATEST)
    monkeypatch.setattr(main.datasource, "period_records", lambda ds, period: list(PERIOD_RECORDS.get(ds, [])))
    monkeypatch.setattr(main.datasource, "fund_history", lambda ds, fid: list(HIST.get((ds, fid), [])))
    monkeypatch.setattr(main.datasource, "fund_histories",
                        lambda ds, ids: {f: list(HIST.get((ds, f), [])) for f in ids})
    monkeypatch.setattr(main.cma_api, "fetch_archive", lambda ds, ids: {f: [] for f in ids})
    monkeypatch.setattr(main.datasource, "data_updated_at", lambda ds: datetime.datetime(2024, 4, 1))
    monkeypatch.setattr(main, "store", FakeStore())
    main._latest.cache_clear()
    main._period_quotes.cache_clear()
    main._rolling_year.cache_clear()
    main._hist_cache.clear()
    main._hist_failed.clear()
    main._archive_cache.clear()
    yield main
    main.app.dependency_overrides.clear()
    main._latest.cache_clear()
    main._period_quotes.cache_clear()
    main._rolling_year.cache_clear()
    main._hist_cache.clear()
    main._hist_failed.clear()
    main._archive_cache.clear()


@pytest.fixture
def client(main_mod):
    main_mod.app.dependency_overrides[main_mod.current_user] = lambda: {"id": "u1", "email": "t@t"}
    return TestClient(main_mod.app)


# ---------------------------------------------------------------- auth ----
def test_watchlist_requires_auth(main_mod):
    main_mod.app.dependency_overrides.clear()  # בלי עקיפה — האימות אמור לדחות
    r = TestClient(main_mod.app).get("/api/watchlist")  # בלי Authorization
    assert r.status_code == 401


def test_meta_is_public(client):
    r = client.get("/api/meta")
    assert r.status_code == 200
    assert r.json()["gemel"]["period"] == LATEST


# ------------------------------------------------------------ watchlist ----
def test_watchlist_returns_owned_with_derived_numbers(client):
    r = client.get("/api/watchlist")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    f = data[0]
    assert f["fund_id"] == "100" and f["nickname"] == "שלי"
    assert f["returns"]["ytd"] == 10.0
    assert f["catAvgYtd"] == 6.0           # (10+6+2)/3
    assert f["peerCount"] == 3
    assert f["returnSinceJoin"] is not None and f["returnSinceJoin"] > 0
    assert f["joinDate"] == "202401"


# ------------------------------------------------------------- category ----
def test_category_returns_focused_and_sorted_peers(client):
    r = client.get("/api/category/gemel/100")
    assert r.status_code == 200
    body = r.json()
    assert body["focused"]["fund_id"] == "100"
    assert len(body["peers"]) == 3
    assert body["joinDate"] == "202401"
    # כל מתחרה מקבל תשואה "מאז הצטרפות" (מועד ההצטרפות של הקופה הממוקדת)
    assert all("sinceJoin" in p["returns"] for p in body["peers"])


def test_category_404_for_unknown_fund(client):
    assert client.get("/api/category/gemel/999").status_code == 404


# ------------------------------------------------------------- deepdive ----
def test_deepdive_winrate_and_monthly(client):
    r = client.get("/api/deepdive/gemel/100")
    assert r.status_code == 200
    d = r.json()
    # קרן 100 מנצחת את ממוצע הקטגוריה בכל 4 החודשים.
    assert d["winRate"] == {"wins": 4, "total": 4}
    assert len(d["monthlyHistory"]) == 4


def test_major_companies(main_mod):
    assert main_mod._is_major('מיטב גמל ופנסיה בע"מ')
    assert main_mod._is_major('הפניקס פנסיה וגמל בע"מ')
    assert main_mod._is_major('מור גמל ופנסיה בע"מ')
    # "מור" בתוך "למורים" אינו חברת מור
    assert not main_mod._is_major('קרנות השתלמות למורים ולגננות - חברה מנהלת בע"מ')


# --------------------------------------------------------------- search ----
def test_search_lists_funds(client):
    r = client.get("/api/search", params={"q": "", "type": "הכל"})
    assert r.status_code == 200
    ids = {f["fund_id"] for f in r.json()}
    assert {"100", "200", "300"} <= ids


def test_search_filters_by_type(client):
    r = client.get("/api/search", params={"q": "", "type": "קרן פנסיה"})
    assert r.status_code == 200
    assert r.json() == []  # אין קרנות פנסיה בנתונים הקנויים


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))


# ---------------------------------------------------------- local mode ----
class FakeLocalStore(FakeStore):
    """כמו FakeStore, עם פרופילים — כדי לבדוק את איתור/יצירת המשתמש המקומי."""
    def __init__(self, users=None):
        super().__init__()
        self.users = list(users or [])

    def list_users(self):
        return list(self.users)

    def create_user(self, name):
        uid = len(self.users) + 1
        self.users.append((uid, name))
        return uid


@pytest.fixture
def local_mod(main_mod, monkeypatch):
    monkeypatch.setattr(main_mod.config, "AUTH_MODE", "local")
    monkeypatch.setattr(main_mod.config, "LOCAL_USER_NAME", "local")
    return main_mod


def test_local_mode_needs_no_token(local_mod, monkeypatch):
    st = FakeLocalStore(users=[(7, "local")])
    st._p[0].user_id = 7
    monkeypatch.setattr(local_mod, "store", st)
    r = TestClient(local_mod.app, base_url=LOCAL_URL).get("/api/watchlist")  # בלי Authorization
    assert r.status_code == 200
    assert [f["nickname"] for f in r.json()] == ["שלי"]


def test_local_mode_creates_profile_once(local_mod, monkeypatch):
    st = FakeLocalStore()
    monkeypatch.setattr(local_mod, "store", st)
    c = TestClient(local_mod.app, base_url=LOCAL_URL)
    assert c.get("/api/watchlist").status_code == 200
    assert c.get("/api/watchlist").status_code == 200
    assert st.users == [(1, "local")]


@pytest.mark.parametrize("headers, status", [
    ({}, 200),                                          # ניווט רגיל / start.py
    ({"Origin": "http://127.0.0.1:8765"}, 200),         # הממשק עצמו
    ({"Origin": "http://localhost:5173"}, 200),         # Vite בפיתוח
    ({"Origin": "https://evil.example"}, 403),
    ({"Origin": "http://127.0.0.1.evil.example"}, 403),
    ({"Origin": "null"}, 403),                          # iframe מבודד / קובץ מקומי
    ({"Host": "evil.example:8765"}, 403),               # DNS rebinding
    ({"Host": "localhost:8765"}, 200),
])
def test_local_mode_rejects_other_sites(local_mod, monkeypatch, headers, status):
    monkeypatch.setattr(local_mod, "store", FakeLocalStore())
    c = TestClient(local_mod.app, base_url=LOCAL_URL)
    for r in (c.get("/api/watchlist", headers=headers), c.post("/api/refresh", headers=headers)):
        assert r.status_code == status
        assert "access-control-allow-origin" not in r.headers


def test_local_mode_blocks_foreign_write_and_preflight(local_mod, monkeypatch):
    st = FakeLocalStore(users=[(7, "local")])
    st._p[0].user_id = 7
    monkeypatch.setattr(local_mod, "store", st)  # בלי remove_product: הגעה אליו הייתה מפילה את הבדיקה
    c = TestClient(local_mod.app, base_url=LOCAL_URL)
    evil = {"Origin": "https://evil.example", "Access-Control-Request-Method": "DELETE"}
    assert c.delete("/api/watchlist/gemel/100", headers=evil).status_code == 403
    assert c.options("/api/watchlist/gemel/100", headers=evil).status_code == 403


def test_cloud_mode_allows_its_own_domain(client):
    r = client.get("/api/watchlist", headers={"Host": "app.example", "Origin": "https://app.example"})
    assert r.status_code == 200


# ------------------------------------------------- כשל במשיכת היסטוריה ----
def test_one_failed_history_does_not_empty_the_others(client, main_mod, monkeypatch):
    calls = []

    def live_history(ds, fid):
        calls.append(fid)
        if fid == "200" and calls.count("200") == 1:
            raise RuntimeError("transient")
        return list(HIST[(ds, fid)])
    monkeypatch.setattr(main_mod.datasource, "fund_histories", main_mod.datasource._live_fund_histories)
    monkeypatch.setattr(main_mod.datasource, "_live_fund_history", live_history)
    monkeypatch.setattr(main_mod.datasource, "fund_history", live_history)

    def since():
        peers = client.get("/api/category/gemel/100").json()["peers"]
        return {p["fund_id"]: p["returns"]["sinceJoin"] for p in peers}

    first = since()
    assert first["200"] is None and first["100"] is not None and first["300"] is not None
    since()
    assert calls.count("200") == 1  # לא מנסים שוב מיד
    now = main_mod.time.time()
    monkeypatch.setattr(main_mod.time, "time", lambda: now + main_mod.HIST_RETRY_AFTER + 1)
    assert since()["200"] is not None  # הכשל לא נשמר לתמיד
    assert calls.count("100") == 1     # ומה שהצליח נשאר במטמון


# --------------------------------------------- הצטרפות לפני תחילת הנתונים ----
def test_join_before_data_is_reported_from_first_month(client, main_mod, monkeypatch):
    main_mod.store._p[0].join_date = "201901"
    monkeypatch.setitem(HIST, ("gemel", "300"), _hist("300", [None, 0.5, 0.0, 0.5]))  # נפתחה מאוחר יותר
    f = client.get("/api/watchlist").json()[0]
    assert (f["joinDate"], f["sinceFrom"]) == ("201901", "202401")
    assert f["returnSinceJoin"] == 7.17  # 1.01 * 1.02 * 1.03 * 1.01
    body = client.get("/api/category/gemel/100").json()
    assert body["sinceFrom"] == "202401"
    got = {p["fund_id"]: p["returns"]["sinceJoin"] for p in body["peers"]}
    assert got == {"100": 7.17, "200": 3.03, "300": None}  # אין תשואה חלקית בהשוואה


def _archive(first, last, monthly):
    return [{"REPORT_PERIOD": y * 100 + m, "MONTHLY_YIELD": monthly}
            for y in range(first, last + 1) for m in range(1, 13)]


def test_old_join_uses_the_archive(client, main_mod, monkeypatch):
    main_mod.store._p[0].join_date = "202301"
    calls = []

    def fetch_archive(ds, ids):
        calls.append(list(ids))
        full = {"100": _archive(2022, 2023, 1.0), "200": _archive(2023, 2023, 0.0)}
        return {f: full.get(f, []) for f in ids}
    monkeypatch.setattr(main_mod.cma_api, "fetch_archive", fetch_archive)
    f = client.get("/api/watchlist").json()[0]
    assert f["sinceFrom"] == "202301"
    assert f["returnSinceJoin"] == 20.76  # 1.01^12 של 2023, כפול 7.17% של 2024
    body = client.get("/api/category/gemel/100").json()
    got = {p["fund_id"]: p["returns"]["sinceJoin"] for p in body["peers"]}
    assert got == {"100": 20.76, "200": 3.03, "300": None}  # 300 נפתחה ב-2024
    assert body["focused"]["returns"]["y2"] is None  # הארכיון לא משפיע על שאר הטווחים
    client.get("/api/category/gemel/100")
    assert calls == [["100"], ["200", "300"]]  # כל קופה נמשכת פעם אחת


def test_recent_join_does_not_read_the_archive(client, main_mod, monkeypatch):
    def fail(ds, ids):
        raise AssertionError("אין צורך בארכיון")
    monkeypatch.setattr(main_mod.cma_api, "fetch_archive", fail)
    client.get("/api/watchlist")
    client.get("/api/category/gemel/100")
    assert not main_mod._hist_failed


def test_archive_failure_falls_back_to_recent_data(client, main_mod, monkeypatch):
    main_mod.store._p[0].join_date = "202301"
    calls = []

    def fail(ds, ids):
        calls.append(ids)
        raise RuntimeError("down")
    monkeypatch.setattr(main_mod.cma_api, "fetch_archive", fail)
    for _ in range(2):
        f = client.get("/api/watchlist").json()[0]
        assert (f["sinceFrom"], f["returnSinceJoin"]) == ("202401", 7.17)
    assert len(calls) == 1  # לא מנסים שוב מיד


def test_archive_alone_is_not_shown_as_a_current_return(client, main_mod, monkeypatch):
    main_mod.store._p[0].join_date = "202301"
    monkeypatch.setattr(main_mod.cma_api, "fetch_archive",
                        lambda ds, ids: {f: _archive(2023, 2023, 1.0) for f in ids})
    monkeypatch.setattr(main_mod.datasource, "fund_histories", lambda ds, ids: {})  # השוטף נכשל
    assert client.get("/api/watchlist").json()[0]["returnSinceJoin"] is None


# ------------------------------------------------------------- refresh ----
def test_refresh_only_in_local_mode(client):
    assert client.post("/api/refresh").status_code == 404


def test_refresh_clears_caches_and_returns_meta(local_mod, monkeypatch):
    monkeypatch.setattr(local_mod, "store", FakeLocalStore())
    monkeypatch.setattr(local_mod, "_last_refresh", 0.0)
    local_mod._hist_cache[("gemel", "stale")] = []
    r = TestClient(local_mod.app, base_url=LOCAL_URL).post("/api/refresh")
    assert r.status_code == 200
    assert r.json()["gemel"]["period"] == LATEST
    assert ("gemel", "stale") not in local_mod._hist_cache


def test_refresh_is_throttled(local_mod, monkeypatch):
    monkeypatch.setattr(local_mod, "store", FakeLocalStore())
    monkeypatch.setattr(local_mod, "_last_refresh", 0.0)
    c = TestClient(local_mod.app, base_url=LOCAL_URL)
    assert c.post("/api/refresh").status_code == 200
    local_mod._hist_cache[("gemel", "kept")] = []
    assert c.post("/api/refresh").status_code == 200  # מיד שוב — לא מנקה
    assert ("gemel", "kept") in local_mod._hist_cache




# ---------------------------------------------------------------- y1 ----
def test_rolling_year_and_category_avg(client, main_mod, monkeypatch):
    """y1 = מכפלת 12 הדוחות החודשיים האחרונים; קרן שחסרה בחודש אחד → None."""
    def period_records(ds, period):
        recs = [_rec("100", "מגדל", 10.0, m1=1.0), _rec("200", "הראל", 6.0, m1=0.0)]
        if period != "202312":  # קרן 300 לא דיווחה באחד מ-12 החודשים
            recs.append(_rec("300", "כלל", 2.0, m1=2.0))
        return recs if ds == "gemel" else []
    monkeypatch.setattr(main_mod.datasource, "period_records", period_records)
    main_mod._period_quotes.cache_clear()
    main_mod._rolling_year.cache_clear()

    assert main_mod._rolling_year("gemel") == {"100": 12.68, "200": 0.0, "300": None}
    w = client.get("/api/watchlist").json()[0]
    assert w["returns"]["y1"] == 12.68
    assert w["catAvgY1"] == 6.34  # ממוצע של 12.68 ו-0.0 (קרן 300 בלי נתון לא נספרת)


def test_unreported_month_is_not_zero(client, main_mod, monkeypatch):
    """קופה עם שורה בלי תשואה: בלי מספר, ובלי להוריד את ממוצע הקטגוריה עם 0%."""
    def period_records(ds, period):
        if ds != "gemel":
            return []
        return [_rec("100", "מגדל", 10.0, m1=1.0), _rec("200", "הראל", 6.0, m1=1.0),
                _rec("300", "כלל", None, m1=None)]
    monkeypatch.setattr(main_mod.datasource, "period_records", period_records)
    monkeypatch.setitem(HIST, ("gemel", "300"), _hist("300", [None] * 4))
    w = client.get("/api/watchlist").json()[0]
    assert (w["returns"]["y1"], w["catAvgY1"]) == (12.68, 12.68)
    got = {p["fund_id"]: p["returns"] for p in client.get("/api/category/gemel/100").json()["peers"]}
    assert (got["300"]["y1"], got["300"]["m4"]) == (None, None)
    assert got["100"]["m4"] == 7.17  # בדיוק 4 חודשים של נתונים מספיקים


def test_all_funds_are_measured_to_the_same_month(client, main_mod, monkeypatch):
    """היסטוריה שנמשכה אחרי פרסום חודש חדש לא נמדדת עד חודש אחר מהשאר."""
    before = client.get("/api/category/gemel/100").json()["peers"]
    main_mod._hist_cache.clear()
    monkeypatch.setitem(HIST, ("gemel", "200"), _hist("200", [0.5, 1.0, 0.5, 1.0, 50.0]))
    assert client.get("/api/category/gemel/100").json()["peers"] == before
    months = [m["month"] for m in client.get("/api/deepdive/gemel/200").json()["monthlyHistory"]]
    assert months == ["04/2024", "03/2024", "02/2024", "01/2024"]


def test_tie_with_the_average_is_not_a_win(client, main_mod, monkeypatch):
    monkeypatch.setattr(main_mod, "_major_group", lambda ds, target, owned: [target])  # קופה יחידה בקבוצה
    d = client.get("/api/deepdive/gemel/100").json()
    assert d["winRate"] == {"wins": 0, "total": 4}
    assert {m["result"] for m in d["monthlyHistory"]} == {"tie"}


def test_month_without_data_is_not_a_loss(client, main_mod, monkeypatch):
    monkeypatch.setitem(HIST, ("gemel", "100"), _hist("100", [1.0, None, 3.0, 1.0]))
    d = client.get("/api/deepdive/gemel/100").json()
    assert [m["result"] for m in d["monthlyHistory"]] == ["win", "win", None, "win"]
    assert d["winRate"] == {"wins": 3, "total": 3}


def test_live_cache_expires(client, main_mod, monkeypatch):
    client.get("/api/meta")
    monkeypatch.setattr(main_mod.datasource, "latest_period", lambda ds: "202405")
    monkeypatch.setattr(main_mod, "_caches_since", main_mod.time.time() - main_mod.LIVE_CACHE_TTL + 60)
    assert client.get("/api/meta").json()["gemel"]["period"] == LATEST
    monkeypatch.setattr(main_mod, "_caches_since", main_mod.time.time() - main_mod.LIVE_CACHE_TTL - 1)
    assert client.get("/api/meta").json()["gemel"]["period"] == "202405"


# --------------------------------------------------------- אימות קלט ----
@pytest.mark.parametrize("value", ["2", "abc", "2024-01", "202413", "202400", "000201", "209912"])
def test_invalid_join_date_is_rejected(client, main_mod, value):
    url = "/api/watchlist/gemel/100/joindate"
    assert client.patch(url, json={"join_date": value}).status_code == 422
    assert client.post("/api/watchlist", json={"dataset": "gemel", "fund_id": "200", "join_date": value}).status_code == 422
    main_mod.store._p[0].join_date = value  # ערך שנשמר לפני שהייתה בדיקה
    f = client.get("/api/watchlist").json()[0]
    assert (f["joinDate"], f["returnSinceJoin"]) == (None, None)


def test_unknown_fund_or_dataset_is_not_saved(client):  # ל-FakeStore אין add_product
    for ds, fid in (("gemel", "999"), ("foo", "100")):
        assert client.post("/api/watchlist", json={"dataset": ds, "fund_id": fid}).status_code == 404
        assert client.get(f"/api/category/{ds}/{fid}").status_code == 404


@pytest.mark.parametrize("name", ["", "   ", "x" * 201])
def test_invalid_nickname_is_rejected(client, name):
    assert client.patch("/api/watchlist/gemel/100", json={"nickname": name}).status_code == 422


# ------------------------------------------------------- קופות סגורות לציבור ----
def test_closed_funds_are_not_peers_unless_owned(client, main_mod, monkeypatch):
    closed = {**_rec("400", "מיטב", 90.0, m1=9.0), "TARGET_POPULATION": "עובדי מפעל/גוף מסויים"}
    recs = [{**r, "TARGET_POPULATION": "כלל האוכלוסיה"} for r in PERIOD_RECORDS["gemel"]] + [closed]
    monkeypatch.setattr(main_mod.datasource, "period_records", lambda ds, p: recs if ds == "gemel" else [])
    monkeypatch.setitem(HIST, ("gemel", "400"), _hist("400", [9.0] * 4))

    def peers():
        return {p["fund_id"] for p in client.get("/api/category/gemel/100").json()["peers"]}
    assert peers() == {"100", "200", "300"}
    assert client.get("/api/watchlist").json()[0]["catAvgY1"] == 12.68
    main_mod.store._p.append(UserProduct(id="p2", user_id="u1", dataset="gemel", fund_id="400", nickname="סגורה"))
    assert peers() == {"100", "200", "300", "400"}


# ------------------------------------------------------- הוספת רשימת קופות ----
class WritableStore(FakeStore):
    def add_product(self, uid, dataset, fund_id, nickname, join_date=None):
        self._p.append(UserProduct(f"p{len(self._p) + 1}", uid, dataset, fund_id, nickname, join_date))
        return self._p[-1].id

    def set_join_date(self, pid, join_date):
        next(p for p in self._p if p.id == pid).join_date = join_date

    def saved(self):
        return {(p.dataset, p.fund_id): p.join_date for p in self._p}


@pytest.fixture
def writable(client, main_mod, monkeypatch):
    monkeypatch.setattr(main_mod, "store", WritableStore())
    return client


@pytest.mark.parametrize("fund_id", ["200", 200, " 200 "])
def test_fund_number_is_enough(writable, main_mod, fund_id):
    r = writable.post("/api/watchlist", json={"fund_id": fund_id, "join_date": "202003"}).json()
    assert (r["ok"], r["already"], r["dataset"], r["name"]) == (True, False, "gemel", "קרן 200")
    assert main_mod.store.saved()[("gemel", "200")] == "202003"


def test_number_in_both_sources_is_not_guessed(writable, main_mod, monkeypatch):
    monkeypatch.setattr(main_mod.datasource, "period_records", lambda ds, p: [_rec("200", "הראל", 1.0)])
    r = writable.post("/api/watchlist", json={"fund_id": "200"})
    assert r.status_code == 409
    assert [o["dataset"] for o in r.json()["detail"]["options"]] == ["gemel", "pensia"]
    assert len(main_mod.store.saved()) == 1
    assert writable.post("/api/watchlist", json={"fund_id": "200", "dataset": "pensia"}).json()["dataset"] == "pensia"


def test_adding_an_owned_fund_keeps_or_updates_its_join_date(writable, main_mod):
    r = writable.post("/api/watchlist", json={"fund_id": "100"}).json()
    assert (r["already"], r["status"], main_mod.store.saved()) == (True, "already", {("gemel", "100"): "202401"})
    r = writable.post("/api/watchlist", json={"fund_id": "100", "join_date": "202002"}).json()
    assert (r["already"], r["status"], main_mod.store.saved()) == (True, "updated", {("gemel", "100"): "202002"})


def test_match_saves_nothing(writable, main_mod):
    r = writable.post("/api/watchlist/match", json={"text": "100 02/2020\nקרן 200\nקרן\n999\n300 13/2020"}).json()
    assert [i["status"] for i in r["items"]] == ["found", "found", "choose", "missing", "found"]
    first, *_, last = r["items"]
    assert first["options"][0]["isOwned"] and first["options"][0]["joinDate"] == "202401"
    assert first["joinDate"] == "202002"
    assert (last["joinDate"], last["invalidJoinDate"]) == (None, True)
    assert len(main_mod.store.saved()) == 1


def test_match_reports_what_was_left_out(writable, main_mod, monkeypatch):
    monkeypatch.setattr(main_mod.fund_list, "MAX_ENTRIES", 2)
    r = writable.post("/api/watchlist/match", json={"text": "100,200,300"}).json()
    assert (len(r["items"]), r["skipped"]) == (2, 1)


def test_bulk_add_can_be_repeated(writable, main_mod):
    body = {"items": [{"fund_id": 200, "join_date": "202001"}, {"fund_id": "300"}, {"fund_id": "999"}, {"fund_id": "200"}]}
    statuses = [[x["status"] for x in writable.post("/api/watchlist/bulk", json=body).json()["results"]] for _ in range(2)]
    assert statuses == [["added", "added", "not_found", "already"], ["already", "already", "not_found", "already"]]
    assert main_mod.store.saved() == {("gemel", "100"): "202401", ("gemel", "200"): "202001", ("gemel", "300"): None}


def test_list_endpoints_require_auth(main_mod):
    main_mod.app.dependency_overrides.clear()
    c = TestClient(main_mod.app)
    assert c.post("/api/watchlist/match", json={"text": "100"}).status_code == 401
    assert c.post("/api/watchlist/bulk", json={"items": [{"fund_id": "100"}]}).status_code == 401
