"""בדיקות יחידה ל-returns (אינדקס מצטבר ותשואות טריילינג) — ללא רשת."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import returns


def _recs(monthly_yields, start_period=202401):
    """בונה רשומות CKAN מדומות מרשימת תשואות חודשיות (%), חודש אחר חודש."""
    out = []
    p = start_period
    for y in monthly_yields:
        out.append({"REPORT_PERIOD": p, "MONTHLY_YIELD": y})
        p += 1
        if p % 100 == 13:  # גלישת שנה: 202413 -> 202501
            p += 100 - 12  # 202413 + 88 = 202501
    return out


def test_index_series_compounds():
    recs = _recs([10, 10])  # +10% ואז +10% -> 100 * 1.1 * 1.1 = 121
    series = returns.index_series(recs)
    assert series[-1][1] == 121.0


def test_index_series_sorted_regardless_of_input_order():
    recs = _recs([5, -5])
    shuffled = [recs[1], recs[0]]
    assert returns.index_series(shuffled) == returns.index_series(recs)


def test_trailing_return_exact_window():
    # 12 חודשים של +1% כל אחד: (1.01**12 - 1) * 100
    recs = _recs([1.0] * 13)  # צריך N+1 נקודות כדי לקבל תשואה טריילינג ל-12 חודשים
    r = returns.trailing_return(recs, 12)
    expected = round((1.01 ** 12 - 1) * 100, 2)
    assert r == expected


def test_trailing_return_insufficient_history():
    recs = _recs([1.0] * 5)
    assert returns.trailing_return(recs, 12) is None


def test_trailing_return_missing_month_treated_as_zero():
    recs = _recs([10, None, 10])
    r = returns.trailing_return(recs, 2)
    # רק 2 חודשי returns אחרונים (None, 10) -> (1 * 1.1 - 1) * 100 = 10.0
    assert r == 10.0


def test_since_join_covers_join_month():
    recs = _recs([1.0, 2.0, 3.0])
    assert returns.measured_from(recs, "202402") == "202402"
    assert returns.return_since(recs, "202402") == 5.06


def test_since_join_before_data_starts():
    recs = _recs([1.0, 2.0, 3.0])
    assert returns.measured_from(recs, "201901") == "202401"
    assert returns.return_since(recs, "201901") is None  # לא מציגים תשואה חלקית כמלאה
    assert returns.return_since(recs, "202401") == 6.11


def test_covered_from_skips_unreported_start_and_gaps():
    assert returns.covered_from(_recs([None, None, 1.0, 1.0])) == "202403"
    assert returns.covered_from(_recs([1.0] * 14)) == "202401"  # מעבר שנה הוא רצף
    gap = _recs([1.0] * 5)
    del gap[1]
    assert returns.covered_from(gap) == "202403"
    assert returns.covered_from(_recs([1.0, None])) is None
    assert returns.covered_from([]) is None


def test_since_join_without_data():
    recs = _recs([1.0, 2.0])
    assert returns.return_since(recs, returns.measured_from(recs, "202405")) is None  # עוד לא פורסם
    assert returns.measured_from(recs, None) is None
    assert returns.return_since([], returns.measured_from([], "202401")) is None


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok  {name}")
    print("כל הבדיקות עברו ✅")

