"""בונה/מרענן את ה-snapshot ב-Supabase מתוך data.gov.il.

שימוש:
  python backend/snapshot_build.py              # refresh: מה שחסר + 2 חודשים אחורה (הריצה היומית)
  python backend/snapshot_build.py --check      # בדיקת גישה ל-data.gov.il, בלי לכתוב
  python backend/snapshot_build.py --backfill   # מילוי כל החודשים מ-START_PERIOD (חד-פעמי)

דורש משתני סביבה: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY.
(לוקאלית הם נטענים מ-backend/.env; ב-GitHub Action — מ-secrets.)

יעיל ועדין על data.gov.il: מושך לפי *חודש* (fetch_period_records, מדפדף), לא לפי קופה.
backfill = ~24 חודשים × 2 datasets ≈ ~48 קריאות בלבד. refresh רגיל = ~6 קריאות.
"""
import argparse
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv

# backend/.env (לוקאלי). ב-CI הקובץ לא קיים — load_dotenv פשוט לא עושה כלום,
# והערכים מגיעים מסביבת ה-job.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
sys.path.insert(0, _ROOT)

import cma_api
import config
import datasource  # FIELD_MAP, NUMERIC_CKAN — אותו מיפוי שהקורא משתמש בו

START_PERIOD = "202401"  # ה-resource של data.gov.il מתחיל ב-2024
RECHECK_MONTHS = 2       # חודשים שכבר נשמרו ונמשכים שוב, לתיקונים בדיעבד
_BATCH = 500             # upsert בקבוצות


def _to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _month_range(start: str, end: str):
    """רשימת חודשים 'YYYYMM' מ-start עד end (כולל)."""
    y, m = int(start[:4]), int(start[4:6])
    ey, em = int(end[:4]), int(end[4:6])
    out = []
    while (y, m) <= (ey, em):
        out.append(f"{y:04d}{m:02d}")
        m += 1
        if m > 12:
            m, y = 1, y + 1
    return out


def _record_to_row(dataset: str, rec: dict) -> dict:
    """רשומת CKAN -> שורת fund_monthly (לפי datasource.FIELD_MAP)."""
    row = {"dataset": dataset}
    for ckan, col in datasource.FIELD_MAP.items():
        v = rec.get(ckan)
        if ckan in datasource.NUMERIC_CKAN:
            row[col] = _to_float(v)
        else:
            row[col] = str(v) if v is not None else None
    return row


def _upsert(client, rows):
    for i in range(0, len(rows), _BATCH):
        client.table("fund_monthly").upsert(rows[i:i + _BATCH]).execute()


def periods_to_load(stored, latest: str, backfill: bool = False):
    """אילו חודשים למשוך. ברענון רגיל: כל חודש שפורסם מאז הרענון הקודם, ועוד
    RECHECK_MONTHS אחורה כדי לקלוט תיקונים בדיעבד. כך ריצה שפוספסה לא משאירה חור."""
    if backfill or not stored:
        return _month_range(START_PERIOD, latest)
    y, m = divmod(int(stored[:4]) * 12 + int(stored[4:6]) - 1 - RECHECK_MONTHS, 12)
    return _month_range(max(START_PERIOD, f"{y:04d}{m + 1:02d}"), latest)


def check():
    """בדיקת גישה ל-data.gov.il בלבד: בלי Supabase ובלי לכתוב כלום."""
    for ds in config.DATASETS:
        latest = cma_api.latest_period(ds)
        print(f"{ds}: latest={latest} rows={len(cma_api.fetch_period_records(ds, latest))}")


def build(backfill: bool, client=None):
    if client is None:
        from supabase import create_client
        client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])

    for ds in config.DATASETS:
        latest = cma_api.latest_period(ds)
        meta = client.table("snapshot_meta").select("latest_period").eq("dataset", ds).execute().data
        stored = meta[0]["latest_period"] if meta else None
        total = 0
        for period in periods_to_load(stored, latest, backfill):
            recs = cma_api.fetch_period_records(ds, period)
            if not recs:
                # עוצרים לפני עדכון snapshot_meta: האפליקציה ממשיכה להציג את החודש
                # המלא הקודם, וההרצה הבאה מנסה שוב.
                raise RuntimeError(f"{ds} {period}: לא התקבלו נתונים מ-data.gov.il")
            # dedupe לפי fund_id בתוך אותו חודש (ליתר ביטחון מול ה-PK)
            rows = list({r["fund_id"]: r for r in (_record_to_row(ds, x) for x in recs)}.values())
            _upsert(client, rows)
            total += len(rows)
            print(f"  {ds} {period}: {len(rows)} rows")

        updated = cma_api.data_updated_at(ds)
        client.table("snapshot_meta").upsert({
            "dataset": ds,
            "latest_period": latest,
            "updated_at": updated.isoformat() if updated else None,
            "refreshed_at": datetime.now(timezone.utc).isoformat(),
        }).execute()
        print(f"{ds}: latest={latest} updated={updated} total_rows={total}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill", action="store_true",
                    help=f"מילוי כל החודשים מ-{START_PERIOD}. בלי הדגל: מה שחסר, ועוד {RECHECK_MONTHS} חודשים אחורה.")
    ap.add_argument("--check", action="store_true", help="רק בודק גישה ל-data.gov.il, בלי לכתוב")
    args = ap.parse_args()
    if args.check:
        check()
    else:
        build(args.backfill)
    print("done.")
