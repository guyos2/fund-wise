"""בדיקת חוזה: הרשומות ב-snapshot (Supabase) זהות לרשומות החיות מ-data.gov.il.

זו הערובה שהמעבר ל-snapshot לא משנה שום חישוב — אם הרשומות הגולמיות זהות בשדות
שהקוד קורא, כל חישוב במעלה הזרם (פונקציות טהורות) זהה בהכרח.

דורשת רשת + Supabase מאוכלס (snapshot_build.py). מודרת מהסוויטה המהירה (@live).
הרצה:  ./test.sh --live   או   pytest -m live tests/test_snapshot_parity.py
"""
import os
import sys

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from dotenv import load_dotenv  # noqa: E402
load_dotenv(os.path.join(_ROOT, "backend", ".env"))

pytestmark = pytest.mark.live

SAMPLE = [("gemel", "968"), ("gemel", "13245"), ("pensia", "13572")]


def _norm(rec, keys, numeric):
    out = {}
    for k in keys:
        v = rec.get(k)
        if k in numeric:
            try:
                v = round(float(v), 6)
            except (TypeError, ValueError):
                v = None
        else:
            v = str(v) if v is not None else None
        out[k] = v
    return out


@pytest.mark.skipif(not os.environ.get("SUPABASE_URL"), reason="אין פרטי Supabase")
def test_latest_period_counts_match():
    import cma_api
    import datasource
    for ds in ("gemel", "pensia"):
        lp = cma_api.latest_period(ds)
        nlive = len(cma_api.fetch_period_records(ds, lp))
        nsnap = len(datasource._snap_period_records(ds, lp))
        assert nlive == nsnap, f"{ds}: live={nlive} snap={nsnap}"


@pytest.mark.skipif(not os.environ.get("SUPABASE_URL"), reason="אין פרטי Supabase")
def test_fund_history_records_identical():
    import cma_api
    import datasource
    keys = list(datasource.FIELD_MAP.keys())
    numeric = datasource.NUMERIC_CKAN
    for ds, fid in SAMPLE:
        live = sorted((_norm(r, keys, numeric) for r in cma_api.fetch_fund_history(ds, fid)),
                      key=lambda r: r["REPORT_PERIOD"])
        snap = sorted((_norm(r, keys, numeric) for r in datasource._snap_fund_history(ds, fid)),
                      key=lambda r: r["REPORT_PERIOD"])
        assert live == snap, f"{ds}-{fid}: רשומות live/snapshot נבדלות"
