"""בדיקת אינטגרציה קלה מול ה-API החי של data.gov.il.

דורשת רשת. מאמתת ששני ה-datasets מחזירים נתונים עם שדות לא ריקים.
הרצה:  python tests/test_cma_api.py
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cma_api

pytestmark = pytest.mark.live  # דורשת רשת — מודרת מהסוויטה המהירה


def test_live_datasets():
    for ds in ("gemel", "pensia"):
        period = cma_api.latest_period(ds)
        assert period.isdigit() and len(period) == 6, f"{ds}: period לא תקין: {period}"

        records = cma_api.fetch_period_records(ds, period)
        assert len(records) > 50, f"{ds}: מעט מדי שורות ({len(records)})"

        q = cma_api.to_quote(records[0], ds)
        assert q.fund_id and q.fund_name and q.managing_corp
        assert any(v is not None for v in q.yields.values()), f"{ds}: אין ערכי תשואה"

        catalog = cma_api.build_catalog(ds, period)
        assert len(catalog) > 20, f"{ds}: קטלוג קטן מדי ({len(catalog)})"
        print(f"ok  {ds}: period={period}, שורות={len(records)}, קרנות בקטלוג={len(catalog)}")


if __name__ == "__main__":
    test_live_datasets()
    print("בדיקת ה-API החי עברה ✅")
