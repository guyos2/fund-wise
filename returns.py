"""חישוב סדרת אינדקס תשואה מצטבר ותשואות טריילינג מתוך היסטוריית תשואות חודשיות.

טהור (בלי Streamlit) — פועל על רשומות CKAN גולמיות מ-cma_api.fetch_fund_history.
"""
from typing import List, Optional, Tuple


def _monthly_yields(records: List[dict]) -> List[Tuple[str, Optional[float]]]:
    out = []
    for r in records:
        try:
            y = float(r.get("MONTHLY_YIELD"))
        except (TypeError, ValueError):
            y = None
        out.append((str(r.get("REPORT_PERIOD")), y))
    return sorted(out)


def index_series(records: List[dict], base: float = 100.0) -> List[Tuple[str, float]]:
    """סדרת אינדקס מצטבר (בסיס 100) מתשואות חודשיות, ממוינת עולה לפי חודש.

    לגרף בלבד: חודש בלי תשואה מדווחת מוצג כקו ישר (0%). לתשואה לתקופה משתמשים ב-trailing_return.
    """
    series = []
    idx = base
    for period, y in _monthly_yields(records):
        idx *= 1 + (y or 0.0) / 100
        series.append((period, round(idx, 3)))
    return series


def months_back(period: str, n: int) -> str:
    """החודש שלפני period ב-n חודשים."""
    i = int(period[:4]) * 12 + int(period[4:6]) - 1 - n
    return f"{i // 12}{i % 12 + 1:02d}"


def compound(yields: List[float]) -> float:
    """תשואה מצטברת (%) מתשואות חודשיות (%)."""
    factor = 1.0
    for y in yields:
        factor *= 1 + y / 100
    return round((factor - 1) * 100, 2)


def covered_from(records: List[dict], end: Optional[str] = None) -> Optional[str]:
    """החודש (YYYYMM) שממנו יש תשואה מדווחת ברצף עד end (ברירת מחדל: החודש האחרון ברשומות).

    קופה חדשה מופיעה בנתונים לפני שיש לה תשואה, ולחלק מהקופות חסרים חודשים באמצע.
    לפני החודש הזה אין על מה לבסס תשואה מצטברת. None אם אין תשואה ב-end עצמו.
    """
    start = None
    for period, y in reversed(_monthly_yields(records)):
        if end and period > end:
            continue
        expected = end if start is None else months_back(start, 1)
        if y is None or (expected and period != expected):
            break
        start = period
    return start


def measured_from(records: List[dict], join_date: Optional[str], end: Optional[str] = None) -> Optional[str]:
    """מאיזה חודש אפשר למדוד את "מאז הצטרפות": חודש ההצטרפות, או תחילת הנתונים אם היא מאוחרת ממנו."""
    start = covered_from(records, end)
    return max(str(join_date), start) if join_date and start else None


def return_since(records: List[dict], from_period: Optional[str], end: Optional[str] = None) -> Optional[float]:
    """תשואה מצטברת (%) מתחילת from_period (YYYYMM, כולל) ועד end (ברירת מחדל: החודש האחרון).

    None אם הנתונים לא מכסים את כל התקופה: תשואה חלקית הייתה נראית כמו תשואה מלאה.
    """
    start = covered_from(records, end)
    if not from_period or start is None or str(from_period) < start:
        return None
    ys = [y for period, y in _monthly_yields(records)
          if period >= str(from_period) and (not end or period <= end)]
    return compound(ys) if ys else None


def trailing_return(records: List[dict], months: int, end: Optional[str] = None) -> Optional[float]:
    """תשואה מצטברת (%) ב-N החודשים שמסתיימים ב-end. None אם אחד מהם לא דווח."""
    if not end:
        if not records:
            return None
        end = max(str(r.get("REPORT_PERIOD")) for r in records)
    return return_since(records, months_back(end, months - 1), end)
