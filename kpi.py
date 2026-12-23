"""סיווג סטטוס-קופה וספירת ה-tiles — צד שרת.

**חייב להישאר זהה ל-`frontend/src/logic.js`** (אותם ספים ±1%). שני הצדדים נבדקים:
JS ב-`logic.test.js`, Python ב-`tests/test_kpi.py`. אם משנים סף פה — משנים גם שם.
"""
from typing import Optional


def classify(ytd: Optional[float], cat_avg: Optional[float]) -> str:
    """'top' אם YTD גבוה ב-1%+ מהממוצע, 'lag' אם נמוך ב-1%+, אחרת 'avg'.
    חסר נתוני השוואה → 'avg'."""
    if ytd is None or cat_avg is None:
        return "avg"
    diff = ytd - cat_avg
    if diff >= 1.0:
        return "top"
    if diff >= -1.0:
        return "avg"
    return "lag"


def kpi_counts(watchlist) -> dict:
    """סופר top/avg/lag מתוך פלט build_watchlist (dict עם ['returns']['ytd'] ו-['catAvgYtd'])."""
    counts = {"top": 0, "avg": 0, "lag": 0}
    for f in watchlist:
        ytd = (f.get("returns") or {}).get("ytd")
        counts[classify(ytd, f.get("catAvgYtd"))] += 1
    return counts
