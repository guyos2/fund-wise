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

    חודש בלי תשואה מדווחת נספר כ-0% (נדיר, לא פוגם במגמה הכללית).
    """
    series = []
    idx = base
    for period, y in _monthly_yields(records):
        idx *= 1 + (y or 0.0) / 100
        series.append((period, round(idx, 3)))
    return series


def _next_period(period: str) -> str:
    y, m = int(period[:4]), int(period[4:6])
    return f"{y + 1}01" if m == 12 else f"{y}{m + 1:02d}"


def covered_from(records: List[dict]) -> Optional[str]:
    """החודש (YYYYMM) שממנו יש תשואה מדווחת ברצף עד החודש האחרון. None אם אין.

    המקור הציבורי מתחיל ב-01/2024, קופה חדשה מופיעה בו לפני שיש לה תשואה, ולמעט קופות
    חסר חודש באמצע. לפני החודש הזה אין על מה לבסס תשואה מצטברת.
    """
    start = None
    for period, y in reversed(_monthly_yields(records)):
        if y is None or (start is not None and _next_period(period) != start):
            break
        start = period
    return start


def measured_from(records: List[dict], join_date: Optional[str]) -> Optional[str]:
    """מאיזה חודש אפשר למדוד את "מאז הצטרפות": חודש ההצטרפות, או תחילת הנתונים אם היא מאוחרת ממנו."""
    start = covered_from(records)
    return max(str(join_date), start) if join_date and start else None


def return_since(records: List[dict], from_period: Optional[str]) -> Optional[float]:
    """תשואה מצטברת (%) מתחילת from_period (YYYYMM, כולל) ועד החודש האחרון.

    None אם הנתונים לא מכסים את כל התקופה: תשואה חלקית הייתה נראית כמו תשואה מלאה.
    """
    start = covered_from(records)
    if not from_period or start is None or str(from_period) < start:
        return None
    ys = [y for period, y in _monthly_yields(records) if period >= str(from_period)]
    if not ys:
        return None
    factor = 1.0
    for y in ys:
        factor *= 1 + y / 100
    return round((factor - 1) * 100, 2)


def trailing_return(records: List[dict], months: int) -> Optional[float]:
    """תשואה מצטברת ב-N החודשים האחרונים (%), מבוססת על אינדקס התשואה.

    None אם אין מספיק היסטוריה (פחות מ-N+1 חודשי דיווח).
    """
    series = index_series(records)
    if len(series) <= months:
        return None
    end = series[-1][1]
    start = series[-1 - months][1]
    if not start:
        return None
    return round((end / start - 1) * 100, 2)
