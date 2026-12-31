"""Backend FastAPI למעקב קרנות — עוטף את מודולי ה-Python הקיימים (cma_api, peer_ranking,
returns, storage, harbituach_import) ומגיש JSON בדיוק במבנה שאפליקציית ה-React מצפה לו.

הרצה:  .venv/bin/python -m uvicorn backend.main:app --reload --port 8000
"""
import hashlib
import os
import re
import secrets
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Annotated, Optional
from urllib.parse import urlsplit

import requests
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import AfterValidator, BaseModel, StringConstraints

# טעינת backend/.env לפני ייבוא config (שקורא STORAGE_BACKEND בזמן import).
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import cma_api
import config
import datasource
import fund_search
import peer_ranking
import returns
import tracks
import updates
from storage import get_storage

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

# בלי CORS: הממשק תמיד מוגש מאותה כתובת כמו ה-API (Vercel, start.py, או ה-proxy של Vite).
app = FastAPI(title="Funds Tracker API")

if config.AUTH_MODE not in ("local", "supabase"):
    raise RuntimeError(f"AUTH_MODE לא מוכר: {config.AUTH_MODE!r} (local / supabase)")
# מצב local פותח את ה-API ללא התחברות — מותר רק מול SQLite מקומי ולא בפריסה לענן,
# אחרת כל מי שמגיע לכתובת היה כותב לאותו פרופיל משותף.
if config.AUTH_MODE == "local" and (config.STORAGE_BACKEND != "local" or os.environ.get("VERCEL")):
    raise RuntimeError("AUTH_MODE=local מותר רק עם STORAGE_BACKEND=local ובהרצה מקומית")

store = get_storage()

# ---------- הגנה על מצב local ----------
# אין התחברות, ולכן כל אתר שפתוח בדפדפן היה יכול לפנות ל-127.0.0.1 ולשנות את התיק.
# Origin זר = בקשה מאתר אחר. Host זר = DNS rebinding (דומיין של תוקף שמצביע ל-127.0.0.1).
_LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def _is_loopback(url: str) -> bool:
    try:
        return urlsplit(url).hostname in _LOOPBACK
    except ValueError:
        return False


@app.middleware("http")
async def local_requests_only(request, call_next):
    if config.AUTH_MODE == "local":
        origin = request.headers.get("origin")
        if (not _is_loopback("//" + request.headers.get("host", ""))
                or (origin is not None and not _is_loopback(origin))):
            return JSONResponse({"detail": "הגישה מותרת רק מהאפליקציה במחשב הזה"}, status_code=403)
    return await call_next(request)


# ---------- אימות: וידוא ה-JWT מול Supabase וחילוץ המשתמש המחובר ----------
_user_cache: dict = {}  # token -> (user, expiry)


def _local_user() -> dict:
    """מצב local: פרופיל SQLite יחיד לפי שם (FUNDS_LOCAL_USER), נוצר בפעם הראשונה."""
    name = config.LOCAL_USER_NAME
    uid = next((u for u, n in store.list_users() if n == name), None)
    if uid is None:
        uid = store.create_user(name)
    return {"id": uid, "email": None}


def current_user(authorization: Optional[str] = Header(None)) -> dict:
    """מאמת את ה-Bearer token מול Supabase ומחזיר את המשתמש (id, email). 401 אם לא תקין.
    במקום טוקן אפשר לשלוח מפתח אישי של אייג׳נט (gw_...).
    במצב AUTH_MODE=local — מחזיר את המשתמש המקומי בלי לבדוק טוקן."""
    if config.AUTH_MODE == "local":
        return _local_user()
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "חסר טוקן התחברות")
    token = authorization.split(" ", 1)[1].strip()
    if token.startswith(AGENT_KEY_PREFIX):
        return _user_from_agent_key(token)
    now = time.time()
    hit = _user_cache.get(token)
    if hit and hit[1] > now:
        return hit[0]
    try:
        r = requests.get(
            f"{SUPABASE_URL}/auth/v1/user",
            headers={"Authorization": f"Bearer {token}", "apikey": SUPABASE_KEY},
            timeout=10,
        )
    except requests.RequestException:
        raise HTTPException(503, "שירות האימות אינו זמין")
    if r.status_code != 200:
        raise HTTPException(401, "טוקן לא תקין או פג תוקף")
    user = r.json()
    _user_cache[token] = (user, now + 60)
    return user


# ---------- מפתח אישי לאייג׳נט (גרסת הענן) ----------
# מאפשר לאייג׳נט לנהל את התיק בלי כניסה בדפדפן. אחד לכל משתמש, ומפתח חדש מחליף את הקודם.
AGENT_KEY_PREFIX = "gw_"
AGENT_KEY_DAYS = 365
AGENT_KEY_TOUCH_EVERY = timedelta(minutes=5)  # לא כותבים "שימוש אחרון" בכל בקשה


def _key_hash(key: str) -> str:
    # המפתח אקראי וארוך (256 ביט), ולכן hash מהיר בלי salt מספיק: אין מה לנחש.
    return hashlib.sha256(key.encode()).hexdigest()


def _user_from_agent_key(key: str) -> dict:
    """בלי מטמון, כדי שביטול של מפתח ייכנס לתוקף מיד בכל השרתים."""
    row = store.find_agent_key(_key_hash(key))
    now = datetime.now(timezone.utc)
    if row is None or datetime.fromisoformat(row["expires_at"]) <= now:
        raise HTTPException(401, "המפתח לא תקין, בוטל או שפג תוקפו. אפשר ליצור מפתח חדש באתר, תחת חיבור אייג׳נט")
    used = row["last_used_at"]
    if used is None or now - datetime.fromisoformat(used) > AGENT_KEY_TOUCH_EVERY:
        try:
            store.touch_agent_key(row["key_hash"], now.isoformat())
        except Exception:  # מידע לתצוגה בלבד, לא סיבה להכשיל את הבקשה
            pass
    return {"id": row["user_id"], "email": None, "agent": True}


def account_owner(user: dict = Depends(current_user)) -> dict:
    """פעולות על החשבון עצמו: רק מי שנכנס לחשבון, ולא אייג׳נט עם מפתח."""
    if user.get("agent"):
        raise HTTPException(403, "הפעולה הזו זמינה רק אחרי כניסה לחשבון, ולא עם מפתח של אייג׳נט")
    if config.AUTH_MODE == "local":
        raise HTTPException(404, "אין חשבון בהרצה מקומית")
    return user


_HEB_MONTHS = {1: "ינואר", 2: "פברואר", 3: "מרץ", 4: "אפריל", 5: "מאי", 6: "יוני",
               7: "יולי", 8: "אוגוסט", 9: "ספטמבר", 10: "אוקטובר", 11: "נובמבר", 12: "דצמבר"}


# ---------- caching של קריאות data.gov.il (לכל חיי התהליך; הנתונים מתעדכנים חודשית) ----------
@lru_cache(maxsize=8)
def _latest(dataset: str) -> str:
    return datasource.latest_period(dataset)


@lru_cache(maxsize=8)
def _period_quotes(dataset: str, period: str):
    return [cma_api.to_quote(r, dataset) for r in datasource.period_records(dataset, period)]


@lru_cache(maxsize=8)
def _rolling_year(dataset: str) -> dict:
    """תשואה מצטברת ב-12 החודשים האחרונים לכל קרן ב-dataset: {fund_id: % או None}.

    נבנה מ-12 דוחות חודשיים (בקשה אחת לכל חודש) ולא מהיסטוריה של כל קרן בנפרד —
    כך אפשר לחשב גם את ממוצע הקטגוריה בדשבורד בלי למשוך מאות היסטוריות.
    קרן שחסרה לה תשואה באחד מ-12 החודשים מקבלת None (ולא תשואה חלקית, ולא 0%).
    """
    periods = [returns.months_back(_latest(dataset), n) for n in range(12)]
    with ThreadPoolExecutor(max_workers=6) as ex:
        per_period = list(ex.map(lambda p: datasource.period_records(dataset, p), periods))
    yields: dict = defaultdict(dict)  # fund_id -> {period: yield}
    for period, recs in zip(periods, per_period):
        for r in recs:
            yields[str(r.get("FUND_ID"))][period] = _to_float(r.get("MONTHLY_YIELD"))
    out = {}
    for fid, by_period in yields.items():
        ys = [by_period.get(p) for p in periods]
        out[fid] = None if None in ys else returns.compound(ys)
    return out


# cache של היסטוריות (מפתח: (dataset, fund_id)). dict ידני ולא lru_cache, כדי
# ש-_prefetch_histories יוכל לזרוע אותו משאילתה מרוכזת אחת.
_hist_cache: dict = {}
# משיכה שנכשלה לא נשמרת כהיסטוריה ריקה, אבל גם לא מנסים שוב מיד: כל ניסיון יכול לקחת
# עשרות שניות, ובקשה אחת צריכה את אותה היסטוריה כמה פעמים.
HIST_RETRY_AFTER = 60  # שניות
_hist_failed: dict = {}  # (dataset, fund_id) -> מתי מותר לנסות שוב


def _history_failed(key) -> bool:
    return _hist_failed.get(key, 0.0) > time.time()


def _history(dataset: str, fund_id: str):
    # עמיד לשגיאות: אם המקור נכשל (data.gov.il או Supabase), מחזיר [] במקום להפיל
    # את כל הבקשה — מתחרה בודד בלי היסטוריה פשוט לא יציג תשואות טריילינג.
    key = (dataset, fund_id)
    recs = _hist_cache.get(key)
    if recs is None:
        if _history_failed(key):
            return []
        try:
            recs = _hist_cache[key] = datasource.fund_history(dataset, fund_id)
        except Exception:
            _hist_failed[key] = time.time() + HIST_RETRY_AFTER
            return []
    return recs


def _prefetch_histories(dataset: str, fund_ids):
    """מחמם את ה-cache של ההיסטוריות. ב-snapshot זו שאילתה מרוכזת אחת (IN) לכל הקבוצה —
    הופך 138 round-trips (פנסיה) ל-~1. ב-live נופל חזרה למשיכה מקבילית per-fund."""
    missing = [f for f in dict.fromkeys(fund_ids)
               if (dataset, f) not in _hist_cache and not _history_failed((dataset, f))]
    if not missing:
        return
    try:
        batch = datasource.fund_histories(dataset, missing)
    except Exception:
        batch = {}
    for f in missing:
        if f in batch:
            _hist_cache[(dataset, f)] = batch[f]
        else:
            _hist_failed[(dataset, f)] = time.time() + HIST_RETRY_AFTER


# היסטוריה שלפני config.DATA_START. נשמרת בנפרד ולא מתנקה ברענון: הקבצים האלה סגורים.
# נקראת תמיד ישירות מ-data.gov.il, גם כשהנתונים השוטפים מגיעים מה-snapshot.
_archive_cache: dict = {}


def _needs_archive(join_date: Optional[str]) -> bool:
    return bool(join_date) and join_date < config.DATA_START


def _prefetch_archive(dataset: str, fund_ids) -> None:
    missing = [f for f in dict.fromkeys(fund_ids)
               if (dataset, f) not in _archive_cache and not _history_failed((dataset, f, "archive"))]
    if not missing:
        return
    try:
        for f, recs in cma_api.fetch_archive(dataset, missing).items():
            _archive_cache[(dataset, f)] = recs
    except Exception:  # נמדוד מתחילת הקובץ השוטף, והממשק יציין את זה
        for f in missing:
            _hist_failed[(dataset, f, "archive")] = time.time() + HIST_RETRY_AFTER


def _history_since(dataset: str, fund_id: str, join_date: Optional[str]) -> list:
    """ההיסטוריה למדידה מאז join_date, כולל השנים הישנות אם צריך (אחרי _prefetch_archive)."""
    recent = _history(dataset, fund_id)
    # בלי הנתונים השוטפים הארכיון לבדו היה נמדד עד סוף 2023 ונראה כמו תשואה עד היום.
    if not recent or not _needs_archive(join_date):
        return recent
    return _archive_cache.get((dataset, fund_id), []) + recent


def _to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# ---------- מיפוי FundQuote -> המבנה של React ----------
def _product_type(classification: str, dataset: str) -> str:
    if dataset == "pensia":
        return "קרן פנסיה"
    c = classification or ""
    if "השתלמות" in c:
        return "קרן השתלמות"
    if "להשקעה" in c:
        return "גמל להשקעה"
    return "קופת גמל"


def _category_of(q) -> str:
    return tracks.fix_sp500(" · ".join(str(x) for x in q.peer_key if x) or q.classification)


def _fee_str(v) -> str:
    return f"{v:.2f}%" if v is not None else "—"


def _month_label(period: str) -> str:
    p = str(period)
    return f"{p[4:6]}/{p[:4]}" if len(p) >= 6 else p


def _owned_set(uid: str) -> set:
    return {(p.dataset, p.fund_id) for p in store.get_user_products(uid)}


def _fund_dict(q, dataset: str, owned: set, with_trailing: bool = True) -> dict:
    m4 = y2 = None
    if with_trailing:
        hist = _history(dataset, q.fund_id)
        m4 = returns.trailing_return(hist, 4, _latest(dataset))
        y2 = returns.trailing_return(hist, 24, _latest(dataset))
    y1 = _rolling_year(dataset).get(q.fund_id)  # שנה מתגלגלת (12 החודשים האחרונים)
    return {
        "id": f"{dataset}-{q.fund_id}",
        "dataset": dataset,
        "fund_id": q.fund_id,
        "name": q.fund_name,
        "company": q.managing_corp,
        "category": _category_of(q),
        "type": _product_type(q.classification, dataset),
        "code": q.fund_id,
        "isOwned": (dataset, q.fund_id) in owned,
        "returns": {
            "m1": q.yields.get("MONTHLY_YIELD"),
            "m4": m4,
            "ytd": q.yields.get("YEAR_TO_DATE_YIELD"),
            "y1": y1,
            "y2": y2,
            "y3": q.yields.get("YIELD_TRAILING_3_YRS"),
            "y5": q.yields.get("YIELD_TRAILING_5_YRS"),
        },
        "sharpeRatio": q.sharpe,
        "avgMgmtFee": _fee_str(q.management_fee),
    }


def _find_quote(dataset: str, fund_id: str):
    if dataset not in config.DATASETS:
        return None
    quotes = _period_quotes(dataset, _latest(dataset))
    return next((q for q in quotes if q.fund_id == fund_id), None)


# רק החברות הגדולות (לבקשת המשתמש) — טבלת ההשוואה מצומצמת אליהן. התאמה לפי מילה
# שלמה בשם התאגיד המנהל ("פניקס" מתאים ל"הפניקס פנסיה וגמל", אבל "מור" לא ל"למורים").
MAJOR_COMPANIES = ["איילון", "הראל", "מגדל", "ילין לפידות", "כלל", "אנליסט",
                   "אינפיניטי", "מנורה", "פניקס", "מור", "אלטשולר", "מיטב"]


def _is_major(name: str) -> bool:
    return fund_search.is_main_company(name, MAJOR_COMPANIES)


def _major_group(dataset: str, target, owned: set):
    """קבוצת ההשוואה מצומצמת לקופות של החברות הגדולות שפתוחות לכל הציבור: ההשוואה אמורה
    להראות לאן אפשר לעבור. הקופות שבמעקב המשתמש נכללות תמיד."""
    group = peer_ranking.peer_group(_period_quotes(dataset, _latest(dataset)), target)
    filtered = [q for q in group
                if (_is_major(q.managing_corp) and q.open_to_public) or (dataset, q.fund_id) in owned]
    return filtered or group


# ---------- Endpoints ----------
def _app_version() -> str:
    """גרסת החבילה (קובץ VERSION שנוצר בבניית ההתקנה); "dev" בהרצה מתוך הריפו."""
    try:
        with open(os.path.join(ROOT_DIR, "VERSION"), encoding="utf-8") as f:
            return f.read().strip() or "dev"
    except OSError:
        return "dev"


@app.get("/api/health")
def health():
    """בדיקת חיים קלה (בלי רשת) — start.py משתמש בה כדי לדעת אם האפליקציה כבר רצה."""
    return {"app": "gemelwise", "version": _app_version()}


@app.get("/api/update")
def update_info():
    """האם יש גרסה חדשה להתקנה המקומית. בענן ובהרצה מהקוד אין מה לעדכן, ולכן לא בודקים."""
    version = _app_version()
    return {"version": version,
            "update": updates.available(version) if config.AUTH_MODE == "local" else None}


@app.get("/api/meta")
def meta():
    out = {}
    for ds in config.DATASETS:
        period = _latest(ds)
        updated = datasource.data_updated_at(ds)
        out[ds] = {
            "period": period,
            "periodLabel": f"{_HEB_MONTHS.get(int(period[4:6]), '')} {period[:4]}",
            "updated": updated.strftime("%d/%m/%Y") if updated else None,
            "label": config.DATASETS[ds]["label"],
        }
    return out


# ---------- רענון ידני (מצב local) ----------
# בהרצה מקומית הנתונים נשמרים בזיכרון לכל חיי התהליך. הכפתור בממשק מנקה את הזיכרון
# כדי למשוך מחדש מ-data.gov.il (למשל אחרי פרסום חודש חדש) בלי להפעיל את השרת מחדש.
# בפרודקשן הנתונים מגיעים מה-snapshot היומי, ולכן ה-endpoint זמין רק ב-local.
REFRESH_MIN_INTERVAL = 30  # שניות — מונע הצפה של data.gov.il בלחיצות חוזרות
_last_refresh = 0.0
# שרת שנשאר דולק מנקה את הזיכרון לבד, אחרת היה ממשיך להציג את החודש הקודם: ב-snapshot
# (שאילתה מהירה) פעם בשעה, וב-live פעמיים ביום.
SNAPSHOT_CACHE_TTL = 3600
LIVE_CACHE_TTL = 12 * 3600
_caches_since = time.time()


@app.middleware("http")
async def expire_caches(request, call_next):
    global _caches_since
    ttl = SNAPSHOT_CACHE_TTL if datasource.MODE == "snapshot" else LIVE_CACHE_TTL
    if time.time() - _caches_since > ttl:
        clear_data_caches()
        _caches_since = time.time()
    return await call_next(request)


def clear_data_caches() -> None:
    _latest.cache_clear()
    _period_quotes.cache_clear()
    _rolling_year.cache_clear()
    _hist_cache.clear()
    _hist_failed.clear()


@app.post("/api/refresh")
def refresh(user: dict = Depends(current_user)):
    global _last_refresh
    if config.AUTH_MODE != "local":
        raise HTTPException(404, "רענון ידני זמין רק בהרצה מקומית")
    now = time.time()
    if now - _last_refresh >= REFRESH_MIN_INTERVAL:
        clear_data_caches()
        _last_refresh = now
    return meta()


def _valid_join_date(value: Optional[str]) -> Optional[str]:
    """YYYYMM של חודש אמיתי שכבר התחיל. ריק = אין מועד הצטרפות."""
    if not value:
        return None
    # עד יום קדימה: בישראל החודש מתחיל כמה שעות לפני השעון של השרת (UTC).
    if (not re.fullmatch(r"(?:19|20)\d{2}(?:0[1-9]|1[0-2])", value)
            or value > time.strftime("%Y%m", time.gmtime(time.time() + 86400))):
        raise ValueError("חודש הצטרפות לא תקין")
    return value


def _join_date(product) -> Optional[str]:
    """מועד ההצטרפות השמור, או None אם נשמר בעבר ערך לא תקין."""
    try:
        return _valid_join_date(product.join_date)
    except ValueError:
        return None


JoinDate = Annotated[Optional[str], AfterValidator(_valid_join_date)]
Nickname = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


def build_watchlist(uid: str) -> list:
    """בונה את רשימת המעקב של המשתמש (עם תשואות, ממוצע קטגוריה, מאז-הצטרפות)."""
    products = store.get_user_products(uid)
    owned = {(p.dataset, p.fund_id) for p in products}

    # משיכת ההיסטוריות של כל הקופות במעקב במקביל (הדשבורד הראשי — להאיץ טעינה ראשונית).
    for ds in {p.dataset for p in products}:
        _prefetch_histories(ds, [p.fund_id for p in products if p.dataset == ds])
        _prefetch_archive(ds, [p.fund_id for p in products if p.dataset == ds and _needs_archive(_join_date(p))])

    out = []
    for p in products:
        q = _find_quote(p.dataset, p.fund_id)
        if q is None:
            continue
        d = _fund_dict(q, p.dataset, owned, with_trailing=True)
        d["nickname"] = tracks.fix_sp500(p.nickname)  # כינויים שנשמרו עם השם המשובש
        d["product_id"] = p.id
        join_date = _join_date(p)
        d["joinDate"] = join_date  # YYYYMM או None
        hist = _history_since(p.dataset, p.fund_id, join_date)
        # מאוחר מ-joinDate כשהנתונים מתחילים אחרי ההצטרפות; הממשק מציין את זה.
        end = _latest(p.dataset)
        d["sinceFrom"] = returns.measured_from(hist, join_date, end)
        d["returnSinceJoin"] = returns.return_since(hist, d["sinceFrom"], end)
        group = _major_group(p.dataset, q, owned)
        ys = [x.yields.get("YEAR_TO_DATE_YIELD") for x in group]
        ys = [v for v in ys if v is not None]
        d["catAvgYtd"] = round(sum(ys) / len(ys), 2) if ys else None
        # ממוצע הקטגוריה ל-12 חודשים — הבסיס לסטטוס (מוביל/במעקב/בפיגור) ולכרטיסי ה-KPI.
        y1s = [v for v in (_rolling_year(p.dataset).get(x.fund_id) for x in group) if v is not None]
        d["catAvgY1"] = round(sum(y1s) / len(y1s), 2) if y1s else None
        d["peerCount"] = len(group)
        out.append(d)
    return out


@app.get("/api/watchlist")
def watchlist(user: dict = Depends(current_user)):
    return build_watchlist(user["id"])


@app.delete("/api/account")
def delete_account(user: dict = Depends(account_owner)):
    """מחיקה מלאה: חשבון ההתחברות, התיק והמפתח של האייג׳נט (cascade ב-DB)."""
    store.delete_user(user["id"])
    for token in [t for t, (u, _) in list(_user_cache.items()) if u["id"] == user["id"]]:
        _user_cache.pop(token, None)
    return {"ok": True}


def _key_info(row: dict) -> dict:
    return {"createdAt": row["created_at"], "expiresAt": row["expires_at"], "lastUsedAt": row["last_used_at"],
            "expired": datetime.fromisoformat(row["expires_at"]) <= datetime.now(timezone.utc)}


@app.get("/api/agent-key")
def agent_key(user: dict = Depends(account_owner)):
    """פרטי המפתח של המשתמש, או null אם אין. המפתח עצמו לא נשמר ולכן לא מוחזר."""
    row = store.get_agent_key(user["id"])
    return _key_info(row) if row else None


@app.post("/api/agent-key")
def create_agent_key(response: Response, user: dict = Depends(account_owner)):
    """יוצר מפתח ומחזיר אותו פעם אחת. אם כבר היה מפתח, הוא מפסיק לעבוד."""
    key = AGENT_KEY_PREFIX + secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    created, expires = now.isoformat(), (now + timedelta(days=AGENT_KEY_DAYS)).isoformat()
    store.save_agent_key(user["id"], _key_hash(key), created, expires)
    response.headers["Cache-Control"] = "no-store"
    return {"key": key, **_key_info({"created_at": created, "expires_at": expires, "last_used_at": None})}


@app.delete("/api/agent-key")
def revoke_agent_key(user: dict = Depends(account_owner)):
    store.delete_agent_key(user["id"])
    return {"ok": True}


# ---------- הסכמה להודעות במייל (גרסת הענן) ----------
# שולחים רק למי שאישר. כל מייל צריך לכלול קישור ל-/unsubscribe?token=<unsubscribe_token>,
# ובכותרות: List-Unsubscribe עם /api/unsubscribe?token=... ו-List-Unsubscribe-Post.
EMAIL_CONSENT_VERSION = "2026-12"  # הנוסח שאושר (frontend/src/EmailPrefs.jsx). מעדכנים כשהוא משתנה


class EmailPrefsItem(BaseModel):
    reminders: bool
    marketing: bool


def _save_email_prefs(user_id: str, old: Optional[dict], choice: dict) -> None:
    now = datetime.now(timezone.utc).isoformat()
    row = {"user_id": user_id, "updated_at": now,
           # הקישור במיילים שכבר נשלחו חייב להמשיך לעבוד, ולכן לא מתחלף
           "unsubscribe_token": old["unsubscribe_token"] if old else secrets.token_urlsafe(32)}
    for kind, allowed in choice.items():
        row[kind] = allowed
        newly = allowed and not (old and old[kind])
        # מועד האישור והנוסח נשמרים גם אחרי הסרה: הם ההוכחה להודעות שנשלחו לפניה
        for field, value in (("approved_at", now), ("version", EMAIL_CONSENT_VERSION)):
            row[f"{kind}_{field}"] = value if newly else (old or {}).get(f"{kind}_{field}")
    store.save_email_prefs(row)


@app.get("/api/email-prefs")
def email_prefs(user: dict = Depends(account_owner)):
    """מה אושר, או null אם עוד לא נשאלה השאלה."""
    row = store.get_email_prefs(user["id"])
    return {"reminders": row["reminders"], "marketing": row["marketing"]} if row else None


@app.put("/api/email-prefs")
def set_email_prefs(item: EmailPrefsItem, user: dict = Depends(account_owner)):
    _save_email_prefs(user["id"], store.get_email_prefs(user["id"]), item.model_dump())
    return item


@app.post("/api/unsubscribe")
def unsubscribe(token: str):
    """הסרה מכל ההודעות לפי הקישור שבמייל, בלי כניסה. POST בלבד: פתיחת הקישור לא מסירה."""
    if config.AUTH_MODE == "local":
        raise HTTPException(404, "אין חשבון בהרצה מקומית")
    row = store.find_email_prefs(token)
    if row is None:
        raise HTTPException(404, "הקישור לא תקין")
    _save_email_prefs(row["user_id"], row, {"reminders": False, "marketing": False})
    return {"ok": True}


def _valid_fund_id(value: str) -> str:
    value = value.strip()
    if not re.fullmatch(r"[0-9]{1,10}", value):
        raise ValueError("צריך מספר קופה. אפשר למצוא אותו לפי שם ב-GET /api/search")
    return value


# בענן בלבד. נאכף גם במסד הנתונים (supabase/schema.sql), כי אפשר לכתוב אליו גם בלי השרת.
MAX_FUNDS = 50


class WatchItem(BaseModel):
    dataset: Optional[str] = None  # לא חובה: בלעדיו מחפשים את המספר בגמל ובפנסיה יחד
    fund_id: Annotated[str, AfterValidator(_valid_fund_id)]
    nickname: Optional[Nickname] = None
    join_date: JoinDate = None  # YYYYMM


def _already_owned(product, join_date: Optional[str]) -> dict:
    """הקופה כבר בתיק ולא מתווספת שוב, אבל חודש הצטרפות חדש שנשלח נשמר."""
    updated = bool(join_date) and join_date != product.join_date
    if updated:
        store.set_join_date(product.id, join_date)
    return {"ok": True, "already": True, "joinDateUpdated": updated}


@app.post("/api/watchlist")
def add_watch(item: WatchItem, user: dict = Depends(current_user)):
    """מוסיף קופה לתיק לפי מספר. את המספר מוצאים לפי שם ב-GET /api/search."""
    uid = user["id"]
    products = store.get_user_products(uid)
    for p in products:
        if item.dataset in (None, p.dataset) and p.fund_id == item.fund_id:
            return _already_owned(p, item.join_date)
    if config.AUTH_MODE != "local" and len(products) >= MAX_FUNDS:
        raise HTTPException(409, f"אפשר לשמור עד {MAX_FUNDS} קופות. צריך להסיר קופה כדי להוסיף אחרת")
    datasets = [item.dataset] if item.dataset else config.DATASETS
    found = [(ds, q) for ds in datasets if (q := _find_quote(ds, item.fund_id))]
    if not found:
        raise HTTPException(404, "הקופה לא נמצאה")
    if len(found) > 1:  # היום אין מספר שמופיע בשניהם. אם יהיה, לא מנחשים
        raise HTTPException(409, "המספר מופיע גם בגמל וגם בפנסיה. צריך לציין dataset")
    dataset, q = found[0]
    store.add_product(uid, dataset, q.fund_id, item.nickname or q.fund_name, item.join_date)
    return {"ok": True, "dataset": dataset, "fund_id": q.fund_id, "name": q.fund_name}


def _owned_product(uid: str, dataset: str, fund_id: str):
    for p in store.get_user_products(uid):
        if p.dataset == dataset and p.fund_id == fund_id:
            return p
    raise HTTPException(404, "הקופה לא נמצאת בתיק")


class JoinDateItem(BaseModel):
    join_date: JoinDate = None  # YYYYMM או ריק לניקוי


@app.patch("/api/watchlist/{dataset}/{fund_id}/joindate")
def set_join_date(dataset: str, fund_id: str, item: JoinDateItem, user: dict = Depends(current_user)):
    product = _owned_product(user["id"], dataset, fund_id)
    store.set_join_date(product.id, item.join_date)
    return {"ok": True}


@app.delete("/api/watchlist/{dataset}/{fund_id}")
def remove_watch(dataset: str, fund_id: str, user: dict = Depends(current_user)):
    product = _owned_product(user["id"], dataset, fund_id)
    store.remove_product(product.id)
    return {"ok": True}


class RenameItem(BaseModel):
    nickname: Nickname


@app.patch("/api/watchlist/{dataset}/{fund_id}")
def rename_watch(dataset: str, fund_id: str, item: RenameItem, user: dict = Depends(current_user)):
    product = _owned_product(user["id"], dataset, fund_id)
    store.rename_product(product.id, item.nickname)
    return {"ok": True}


@app.get("/api/search")
def search(q: str = "", type: str = "הכל", limit: int = 50, user: dict = Depends(current_user)):
    owned = _owned_set(user["id"])
    items = ((ds, quote) for ds in config.DATASETS for quote in _period_quotes(ds, _latest(ds)))
    hits = fund_search.search(items, q, _product_type, main_companies=MAJOR_COMPANIES,
                              type_filter=type, limit=limit)
    return [_fund_dict(quote, ds, owned, with_trailing=False) for ds, quote in hits]


@app.get("/api/category/{dataset}/{fund_id}")
def category(dataset: str, fund_id: str, user: dict = Depends(current_user)):
    target = _find_quote(dataset, fund_id)
    if target is None:
        raise HTTPException(404, "fund not found")
    uid = user["id"]
    owned = _owned_set(uid)
    group = _major_group(dataset, target, owned)

    # משיכת ההיסטוריות של כל המתחרים במקביל (אחרת פנסיה חורגת מ-timeout ב-serverless).
    _prefetch_histories(dataset, [target.fund_id] + [q.fund_id for q in group])

    # מועד ההצטרפות של המשתמש לקופה הממוקדת — לחישוב תשואת כל מתחרה מאותו תאריך.
    fp = next((p for p in store.get_user_products(uid)
               if p.dataset == dataset and p.fund_id == fund_id), None)
    join_date = _join_date(fp) if fp else None
    end = _latest(dataset)  # כל הקופות נמדדות עד אותו חודש

    focused = _fund_dict(target, dataset, owned, with_trailing=True)
    peers = [_fund_dict(q, dataset, owned, with_trailing=True) for q in group]
    # כולם נמדדים מאותו חודש: מתחרה שאין לו נתונים לכל התקופה מקבל None, ולא תשואה חלקית.
    since = None
    if join_date:
        if _needs_archive(join_date):
            _prefetch_archive(dataset, [target.fund_id] + [q.fund_id for q in group])
        hist = _history_since(dataset, target.fund_id, join_date)
        since = returns.measured_from(hist, join_date, end)
        focused["returns"]["sinceJoin"] = returns.return_since(hist, since, end)
        for pd, q in zip(peers, group):
            pd["returns"]["sinceJoin"] = returns.return_since(_history_since(dataset, q.fund_id, since), since, end)
    return {"focused": focused, "peers": peers, "joinDate": join_date, "sinceFrom": since}


@app.get("/api/deepdive/{dataset}/{fund_id}")
def deepdive(dataset: str, fund_id: str, user: dict = Depends(current_user)):
    target = _find_quote(dataset, fund_id)
    if target is None:
        raise HTTPException(404, "fund not found")
    owned = _owned_set(user["id"])
    group = _major_group(dataset, target, owned)

    # משיכת ההיסטוריות של כל המתחרים במקביל (אחרת פנסיה חורגת מ-timeout ב-serverless).
    _prefetch_histories(dataset, [fund_id] + [q.fund_id for q in group])

    # 12 חודשי הלוח האחרונים (לא 12 הרשומות האחרונות, שאצל קופה עם חור מגיעות רחוק יותר).
    latest = _latest(dataset)
    first = returns.months_back(latest, 11)

    # ממוצע קטגוריה חודשי: ממוצע MONTHLY_YIELD על פני כל הקבוצה, לכל חודש דיווח.
    per_month = defaultdict(list)
    for q in group:
        for rec in _history(dataset, q.fund_id):
            y = _to_float(rec.get("MONTHLY_YIELD"))
            if y is not None:
                per_month[str(rec.get("REPORT_PERIOD"))].append(y)
    cat_avg = {per: sum(v) / len(v) for per, v in per_month.items() if v}

    fund_recs = [r for r in _history(dataset, fund_id) if first <= str(r.get("REPORT_PERIOD")) <= latest]
    monthly = []
    for rec in reversed(fund_recs):
        per = str(rec.get("REPORT_PERIOD"))
        y, avg = _to_float(rec.get("MONTHLY_YIELD")), cat_avg.get(per)
        # לפי הממוצע המדויק ולא המעוגל. שוויון (למשל קופה יחידה בקבוצה) אינו ניצחון.
        if y is None or avg is None:
            result = None
        elif abs(y - avg) < 1e-9:
            result = "tie"
        else:
            result = "win" if y > avg else "lag"
        monthly.append({
            "month": _month_label(per),
            "fundReturn": y,
            "catAvg": round(avg, 2) if avg is not None else None,
            "result": result,
        })
    wins = sum(1 for m in monthly if m["result"] == "win")
    total = sum(1 for m in monthly if m["result"])

    d = _fund_dict(target, dataset, owned, with_trailing=True)
    d["monthlyHistory"] = monthly
    d["winRate"] = {"wins": wins, "total": total}
    return d


# ---------- הגשת הממשק הבנוי (התקנה מקומית) ----------
# בהתקנה המקומית (start.py) אותו שרת מגיש גם את ה-React הבנוי, כך שאין צורך ב-Node
# ויש כתובת אחת. ב-Vercel ובפיתוח (Vite) זה כבוי — רק כש-FUNDS_SERVE_UI=1.
# נרשם אחרון כדי שנתיבי /api/* יקדמו לו.
if os.environ.get("FUNDS_SERVE_UI") == "1":
    from fastapi.staticfiles import StaticFiles

    _ui_dir = os.environ.get("FUNDS_UI_DIR") or os.path.join(ROOT_DIR, "frontend", "dist")
    if not os.path.isfile(os.path.join(_ui_dir, "index.html")):
        raise RuntimeError(f"FUNDS_SERVE_UI=1 אבל לא נמצא ממשק בנוי ב-{_ui_dir}")
    class _UIFiles(StaticFiles):
        """index.html תמיד נבדק מחדש מול השרת, כדי שאחרי עדכון הדפדפן לא יציג גרסה ישנה.
        קובצי assets/ נושאים hash בשם, ולכן מותר להם להישמר במטמון."""

        async def get_response(self, path, scope):
            resp = await super().get_response(path, scope)
            if resp.media_type == "text/html":
                resp.headers["Cache-Control"] = "no-cache"
            return resp

    app.mount("/", _UIFiles(directory=_ui_dir, html=True), name="ui")
