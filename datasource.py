"""שכבת מקור-נתונים: live (data.gov.il) או snapshot (Supabase).

נבחר ע"י משתנה הסביבה DATA_SOURCE:
  - "live"     (ברירת מחדל): קורא חי מ-data.gov.il דרך cma_api — לפיתוח מקומי.
  - "snapshot" : קורא מטבלת fund_monthly ב-Supabase — לפרודקשן (מהיר, משותף, יציב).

העיקרון שמבטיח שכלום לא נשבר: בשני המצבים הפונקציות מחזירות *רשומות dict עם אותם
מפתחות CKAN בדיוק* (FUND_ID, MONTHLY_YIELD, YEAR_TO_DATE_YIELD, ...). לכן
cma_api.to_quote / returns.py / peer_ranking.py אינם יודעים כלל מהיכן הגיעו הנתונים,
ואף שורת חישוב לא משתנה.
"""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import lru_cache
from typing import Dict, List, Optional

import cma_api

MODE = os.environ.get("DATA_SOURCE", "live").lower()

# מפתח CKAN -> עמודה ב-fund_monthly. המקור היחיד לאמת גם לכתיבה (snapshot_build)
# וגם לקריאה (כאן), כך שהצד הכותב והקורא לעולם לא מתפצלים.
FIELD_MAP = {
    "FUND_ID": "fund_id",
    "FUND_NAME": "fund_name",
    "MANAGING_CORPORATION": "managing_corp",
    "REPORT_PERIOD": "period",
    "FUND_CLASSIFICATION": "classification",
    "SPECIALIZATION": "specialization",
    "SUB_SPECIALIZATION": "sub_specialization",
    "TARGET_POPULATION": "target_population",
    "MONTHLY_YIELD": "monthly_yield",
    "YEAR_TO_DATE_YIELD": "ytd_yield",
    "YIELD_TRAILING_3_YRS": "yield_3yr",
    "YIELD_TRAILING_5_YRS": "yield_5yr",
    "AVG_ANNUAL_MANAGEMENT_FEE": "mgmt_fee",
    "SHARPE_RATIO": "sharpe",
    "STANDARD_DEVIATION": "std",
    "STOCK_MARKET_EXPOSURE": "stock_exposure",
    "FOREIGN_EXPOSURE": "foreign_exposure",
    "FOREIGN_CURRENCY_EXPOSURE": "fx_exposure",
    "CURRENT_DATE": "current_date_raw",
}
_COL_TO_CKAN = {col: ckan for ckan, col in FIELD_MAP.items()}

# שדות שנשמרים כמספר (double precision). השאר — טקסט.
NUMERIC_CKAN = {
    "MONTHLY_YIELD", "YEAR_TO_DATE_YIELD", "YIELD_TRAILING_3_YRS", "YIELD_TRAILING_5_YRS",
    "AVG_ANNUAL_MANAGEMENT_FEE", "SHARPE_RATIO", "STANDARD_DEVIATION",
    "STOCK_MARKET_EXPOSURE", "FOREIGN_EXPOSURE", "FOREIGN_CURRENCY_EXPOSURE",
}


# ---------------------------------------------------------------- live ----
def _live_latest_period(dataset: str) -> str:
    return cma_api.latest_period(dataset)


def _live_period_records(dataset: str, period: str) -> List[dict]:
    return cma_api.fetch_period_records(dataset, period)


def _live_fund_history(dataset: str, fund_id: str) -> List[dict]:
    return cma_api.fetch_fund_history(dataset, fund_id)


def _live_data_updated_at(dataset: str) -> Optional[datetime]:
    return cma_api.data_updated_at(dataset)


def _live_fund_histories(dataset: str, fund_ids: List[str]) -> Dict[str, List[dict]]:
    """live: משיכה מקבילית per-fund (אין IN ב-CKAN). קופה שהמשיכה שלה נכשלה לא נכללת בתוצאה."""
    def fetch(f):
        try:
            return f, _live_fund_history(dataset, f)
        except Exception:
            return f, None

    ids = list(dict.fromkeys(fund_ids))
    with ThreadPoolExecutor(max_workers=8) as ex:
        return {f: recs for f, recs in ex.map(fetch, ids) if recs is not None}


# ------------------------------------------------------------ snapshot ----
@lru_cache(maxsize=1)
def _client():
    from supabase import create_client
    url = os.environ["SUPABASE_URL"]
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    return create_client(url, key)


def _row_to_ckan(row: dict) -> dict:
    """שורת DB -> רשומת CKAN (אותם מפתחות שה-live מחזיר)."""
    return {_COL_TO_CKAN[col]: val for col, val in row.items() if col in _COL_TO_CKAN}


def _paginate(build_query) -> List[dict]:
    """PostgREST מחזיר עד 1000 שורות בבקשה — מדפדפים עם range עד שנגמר.
    build_query חייב למיין לפי מפתח ייחודי, אחרת שורות חוזרות או נעלמות בין עמודים."""
    out: List[dict] = []
    page, start = 1000, 0
    while True:
        res = build_query().range(start, start + page - 1).execute()
        batch = res.data or []
        out.extend(batch)
        if len(batch) < page:
            break
        start += page
    return out


def _snap_latest_period(dataset: str) -> str:
    res = _client().table("snapshot_meta").select("latest_period").eq("dataset", dataset).execute()
    if not res.data:
        raise RuntimeError(f"אין snapshot ל-{dataset} (הרץ snapshot_build.py --backfill)")
    return res.data[0]["latest_period"]


def _snap_period_records(dataset: str, period: str) -> List[dict]:
    rows = _paginate(lambda: _client().table("fund_monthly").select("*")
                     .eq("dataset", dataset).eq("period", period).order("fund_id"))
    return [_row_to_ckan(r) for r in rows]


def _snap_fund_history(dataset: str, fund_id: str) -> List[dict]:
    rows = _paginate(lambda: _client().table("fund_monthly").select("*")
                     .eq("dataset", dataset).eq("fund_id", fund_id).order("period"))
    return [_row_to_ckan(r) for r in rows]


def _snap_fund_histories(dataset: str, fund_ids: List[str]) -> Dict[str, List[dict]]:
    """snapshot: היסטוריות של קבוצת קופות בשאילתה מרוכזת אחת (IN), במקום קריאה-לכל-קופה.
    מחלק ל-chunks כדי לא לחרוג מאורך URL של PostgREST."""
    ids = list(dict.fromkeys(fund_ids))
    result: Dict[str, List[dict]] = {f: [] for f in ids}
    CH = 100
    for i in range(0, len(ids), CH):
        chunk = ids[i:i + CH]
        rows = _paginate(lambda c=chunk: _client().table("fund_monthly").select("*")
                         .eq("dataset", dataset).in_("fund_id", c).order("fund_id").order("period"))
        for row in rows:
            rec = _row_to_ckan(row)
            result.setdefault(str(rec.get("FUND_ID")), []).append(rec)
    for f in result:
        result[f].sort(key=lambda r: str(r.get("REPORT_PERIOD")))
    return result


def _snap_data_updated_at(dataset: str) -> Optional[datetime]:
    res = _client().table("snapshot_meta").select("updated_at").eq("dataset", dataset).execute()
    raw = res.data[0]["updated_at"] if res.data else None
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", ""))
    except ValueError:
        return None


# ------------------------------------------------------------ dispatch ----
_SNAPSHOT = MODE == "snapshot"


def latest_period(dataset: str) -> str:
    return _snap_latest_period(dataset) if _SNAPSHOT else _live_latest_period(dataset)


def period_records(dataset: str, period: str) -> List[dict]:
    return _snap_period_records(dataset, period) if _SNAPSHOT else _live_period_records(dataset, period)


def fund_history(dataset: str, fund_id: str) -> List[dict]:
    return _snap_fund_history(dataset, fund_id) if _SNAPSHOT else _live_fund_history(dataset, fund_id)


def fund_histories(dataset: str, fund_ids: List[str]) -> Dict[str, List[dict]]:
    """היסטוריות של קבוצת קופות. snapshot = שאילתה מרוכזת; live = מקבילי per-fund.
    קופה שחסרה בתוצאה = המשיכה נכשלה (להבדיל מרשימה ריקה: אין לה היסטוריה)."""
    return _snap_fund_histories(dataset, fund_ids) if _SNAPSHOT else _live_fund_histories(dataset, fund_ids)


def data_updated_at(dataset: str) -> Optional[datetime]:
    return _snap_data_updated_at(dataset) if _SNAPSHOT else _live_data_updated_at(dataset)
