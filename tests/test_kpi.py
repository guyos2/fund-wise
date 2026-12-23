"""בדיקות ל-backend/kpi.py — חייב להישאר זהה ל-frontend/src/logic.test.js (ספי ±1%)."""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import kpi  # noqa: E402


def _f(ytd, cat):
    return {"returns": {"ytd": ytd}, "catAvgYtd": cat}


def test_classify_thresholds():
    assert kpi.classify(11, 10) == "top"      # +1% בדיוק
    assert kpi.classify(10.5, 10) == "avg"
    assert kpi.classify(9, 10) == "avg"       # -1% בדיוק = עדיין במעקב
    assert kpi.classify(8.99, 10) == "lag"    # מתחת ל--1%


def test_classify_missing_data_is_avg():
    assert kpi.classify(None, 10) == "avg"
    assert kpi.classify(10, None) == "avg"


def test_kpi_counts():
    wl = [_f(15, 10), _f(15, 10), _f(10, 10), _f(5, 10), _f(10, None)]
    assert kpi.kpi_counts(wl) == {"top": 2, "avg": 2, "lag": 1}


def test_kpi_counts_empty():
    assert kpi.kpi_counts([]) == {"top": 0, "avg": 0, "lag": 0}
