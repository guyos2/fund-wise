"""Client ל-data.gov.il (CKAN datastore). שולף קטלוג קרנות ותשואות.

dataset-aware: מקבל "gemel"/"pensia" ומשתמש ב-resource המתאים מ-config.DATASETS.
השכבה הזו טהורה (בלי Streamlit) — caching נעשה בשכבת ה-UI.
"""
import time
from datetime import datetime
from typing import Dict, List, Optional

import requests

import config
import tracks
from models import FundQuote

_TIMEOUT = 30
_RETRIES = 3           # ניסיונות על שגיאות חולפות (429/5xx/רשת) — חשוב ב-serverless עם המון בקשות מקבילות
_BACKOFF = 0.6         # שניות, גדל ליניארית בין ניסיונות


def _resource_id(dataset: str) -> str:
    return config.DATASETS[dataset]["resource_id"]


def _ckan_search(resource_id: str, *, filters: Optional[dict] = None,
                 limit: int = 100, offset: int = 0, sort: Optional[str] = None,
                 fields: Optional[str] = None) -> dict:
    """קריאה בודדת ל-datastore_search. מחזיר את אובייקט result.

    עם retry+backoff על שגיאות חולפות (data.gov.il מגביל תחת עומס של בקשות מקבילות).
    """
    params = {"resource_id": resource_id, "limit": limit, "offset": offset}
    if filters:
        import json
        params["filters"] = json.dumps(filters, ensure_ascii=False)
    if sort:
        params["sort"] = sort
    if fields:
        params["fields"] = fields
    last_exc = None
    for attempt in range(_RETRIES):
        try:
            resp = requests.get(f"{config.CKAN_BASE}/datastore_search", params=params, timeout=_TIMEOUT)
            if resp.status_code == 429 or resp.status_code >= 500:
                raise requests.HTTPError(f"transient {resp.status_code}")
            resp.raise_for_status()
            payload = resp.json()
            if not payload.get("success"):
                raise RuntimeError(f"CKAN החזיר שגיאה עבור resource {resource_id}")
            return payload["result"]
        except (requests.RequestException, ValueError) as e:
            last_exc = e
            if attempt < _RETRIES - 1:
                time.sleep(_BACKOFF * (attempt + 1))
    raise last_exc


def _to_float(v) -> Optional[float]:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def latest_period(dataset: str) -> str:
    """חודש הדיווח האחרון הזמין (YYYYMM)."""
    result = _ckan_search(_resource_id(dataset), limit=1, sort="REPORT_PERIOD desc")
    return str(result["records"][0]["REPORT_PERIOD"])


def data_updated_at(dataset: str) -> Optional[datetime]:
    """תאריך העדכון של הנתונים (שדה CURRENT_DATE), לאינדיקטור הטריות."""
    result = _ckan_search(_resource_id(dataset), limit=1, sort="REPORT_PERIOD desc")
    raw = result["records"][0].get("CURRENT_DATE")
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", ""))
    except ValueError:
        return None


def fetch_period_records(dataset: str, period: str) -> List[dict]:
    """כל שורות הדיווח של חודש מסוים (עם pagination)."""
    rid = _resource_id(dataset)
    records: List[dict] = []
    offset, page = 0, 10000
    while True:
        result = _ckan_search(rid, filters={"REPORT_PERIOD": period}, limit=page, offset=offset)
        batch = result["records"]
        records.extend(batch)
        if len(batch) < page:
            break
        offset += page
    return records


def to_quote(record: dict, dataset: str) -> FundQuote:
    """ממיר שורת CKAN גולמית ל-FundQuote, כולל מפתח קבוצת ההשוואה."""
    return FundQuote(
        fund_id=str(record.get("FUND_ID")),
        fund_name=tracks.fix_sp500(record.get("FUND_NAME")),
        managing_corp=record.get("MANAGING_CORPORATION") or "",
        report_period=str(record.get("REPORT_PERIOD")),
        classification=record.get("FUND_CLASSIFICATION") or "",
        peer_key=tracks.peer_key(record, dataset),
        yields={f: _to_float(record.get(f)) for f in config.YIELD_FIELDS},
        management_fee=_to_float(record.get("AVG_ANNUAL_MANAGEMENT_FEE")),
        sharpe=_to_float(record.get("SHARPE_RATIO")),
        std=_to_float(record.get("STANDARD_DEVIATION")),
        # בפנסיה השדה לא קיים, וכל הקרנות פתוחות.
        open_to_public=record.get("TARGET_POPULATION") in (None, "", "כלל האוכלוסיה"),
    )


def fetch_fund_history(dataset: str, fund_id: str) -> List[dict]:
    """כל רשומות ההיסטוריה של קרן בודדת (כל התקופות הזמינות), ממוינות עולה לפי חודש.

    משמש לבניית גרף מסלול תשואה מצטבר ולחישוב תשואות טריילינג (returns.py).
    """
    rid = _resource_id(dataset)
    records: List[dict] = []
    offset, page = 0, 10000
    while True:
        result = _ckan_search(rid, filters={"FUND_ID": fund_id}, limit=page, offset=offset)
        batch = result["records"]
        records.extend(batch)
        if len(batch) < page:
            break
        offset += page
    records.sort(key=lambda r: str(r.get("REPORT_PERIOD")))
    return records


def fetch_archive(dataset: str, fund_ids: List[str]) -> Dict[str, List[dict]]:
    """התשואות החודשיות שלפני config.DATA_START, לקבוצת קופות: {fund_id: רשומות}.

    בקשה אחת לכל קובץ (ולא לכל קופה), ורק השדות שנחוצים לתשואה מצטברת. קופה שלא הייתה
    קיימת אז מקבלת רשימה ריקה. אם אחד הקבצים לא נקרא נזרקת שגיאה, ולא מוחזר חלק מהתקופה.
    """
    out: Dict[str, List[dict]] = {str(f): [] for f in fund_ids}
    if not out:
        return out
    for rid in config.DATASETS[dataset]["archive_ids"]:
        offset = 0
        while True:
            result = _ckan_search(rid, filters={"FUND_ID": list(out)}, limit=32000, offset=offset,
                                  sort="FUND_ID,REPORT_PERIOD", fields="FUND_ID,REPORT_PERIOD,MONTHLY_YIELD")
            batch = result["records"]
            for rec in batch:
                out[str(rec["FUND_ID"])].append(rec)
            offset += len(batch)
            if not batch or offset >= result["total"]:
                break
    return out


def build_catalog(dataset: str, period: Optional[str] = None) -> List[dict]:
    """קטלוג הקרנות הזמינות (לחודש האחרון) לבורר ההוספה.

    מחזיר רשומות פשוטות: fund_id, fund_name, managing_corp, classification, track.
    """
    period = period or latest_period(dataset)
    catalog = []
    seen = set()
    for rec in fetch_period_records(dataset, period):
        fid = str(rec.get("FUND_ID"))
        if fid in seen:
            continue
        seen.add(fid)
        track = " · ".join(str(k) for k in tracks.peer_key(rec, dataset)[1:] if k) or "—"
        catalog.append({
            "fund_id": fid,
            "fund_name": tracks.fix_sp500(rec.get("FUND_NAME")),
            "managing_corp": rec.get("MANAGING_CORPORATION") or "",
            "classification": rec.get("FUND_CLASSIFICATION") or "",
            "track": track,
        })
    catalog.sort(key=lambda r: (r["managing_corp"], r["fund_name"]))
    return catalog
