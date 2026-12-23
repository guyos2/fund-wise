"""בדיקות יחידה ל-datasource — מיפוי snapshot (CKAN ↔ עמודות). ללא רשת.

מגן על ההבטחה הקריטית: הקורא מה-snapshot מחזיר רשומות עם *אותם מפתחות CKAN*
שהקוד במעלה הזרם (to_quote/returns/peer_ranking) מצפה להם. שבירה כאן = נתונים
שגויים בלי שום חריגה גלויה.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import datasource


def test_numeric_fields_are_subset_of_field_map():
    # כל שדה שמוגדר מספרי חייב להיות ממופה לעמודה.
    assert datasource.NUMERIC_CKAN <= set(datasource.FIELD_MAP.keys())


def test_field_map_covers_everything_the_code_reads():
    # השדות ש-cma_api.to_quote + deepdive + returns קוראים — חייבים להיות ב-FIELD_MAP.
    required = {
        "FUND_ID", "FUND_NAME", "MANAGING_CORPORATION", "REPORT_PERIOD",
        "FUND_CLASSIFICATION", "SPECIALIZATION", "SUB_SPECIALIZATION",
        "MONTHLY_YIELD", "YEAR_TO_DATE_YIELD", "YIELD_TRAILING_3_YRS", "YIELD_TRAILING_5_YRS",
        "AVG_ANNUAL_MANAGEMENT_FEE", "SHARPE_RATIO", "STANDARD_DEVIATION",
        "STOCK_MARKET_EXPOSURE", "FOREIGN_EXPOSURE", "FOREIGN_CURRENCY_EXPOSURE", "CURRENT_DATE",
    }
    missing = required - set(datasource.FIELD_MAP.keys())
    assert not missing, f"שדות חסרים ב-FIELD_MAP: {missing}"


def test_row_to_ckan_restores_ckan_keys():
    # שורת DB (שמות עמודות) -> רשומת CKAN (מפתחות CKAN), מתעלמת מעמודות לא-ממופות (dataset).
    row = {
        "dataset": "gemel", "fund_id": "968", "period": "202403",
        "fund_name": "פניקס השתלמות", "managing_corp": "הפניקס", "classification": "השתלמות",
        "specialization": "מניות", "sub_specialization": "—",
        "monthly_yield": 1.23, "ytd_yield": 10.0, "yield_3yr": 30.0, "yield_5yr": 50.0,
        "mgmt_fee": 0.5, "sharpe": 1.1, "std": 8.0,
        "stock_exposure": 90.0, "foreign_exposure": 60.0, "fx_exposure": 55.0,
        "current_date_raw": "2024-04-01",
    }
    rec = datasource._row_to_ckan(row)
    assert rec["FUND_ID"] == "968"
    assert rec["REPORT_PERIOD"] == "202403"
    assert rec["MONTHLY_YIELD"] == 1.23
    assert rec["YEAR_TO_DATE_YIELD"] == 10.0
    assert rec["MANAGING_CORPORATION"] == "הפניקס"
    assert rec["SPECIALIZATION"] == "מניות"
    assert "dataset" not in rec and "fund_id" not in rec  # עמודות DB לא דולפות כמפתחות


def test_row_to_ckan_feeds_to_quote_unchanged():
    # הוכחה שהרשומה המשוחזרת מתפרשת נכון ע"י cma_api.to_quote (אותו קוד כמו live).
    import cma_api
    row = {
        "dataset": "gemel", "fund_id": "968", "period": "202403",
        "fund_name": "פניקס", "managing_corp": "הפניקס", "classification": "השתלמות",
        "specialization": "מניות", "sub_specialization": "—",
        "monthly_yield": 1.0, "ytd_yield": 10.0, "yield_3yr": 30.0, "yield_5yr": 50.0,
        "mgmt_fee": 0.5, "sharpe": 1.1, "std": 8.0,
    }
    q = cma_api.to_quote(datasource._row_to_ckan(row), "gemel")
    assert q.fund_id == "968"
    assert q.yields["YEAR_TO_DATE_YIELD"] == 10.0
    assert q.peer_key == ("השתלמות", "מניות", "—")  # peer_keys של gemel


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok  {name}")
    print("כל בדיקות datasource עברו ✅")
