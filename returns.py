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


def return_since(records: List[dict], from_period: str) -> Optional[float]:
    """תשואה מצטברת (%) מתחילת חודש ההצטרפות (from_period, YYYYMM) ועד החודש האחרון.

    כוללת את תשואת חודש ההצטרפות עצמו והלאה. None אם אין חודשים מתאימים.
    """
    if not from_period:
        return None
    factor, found = 1.0, False
    for period, y in _monthly_yields(records):
        if str(period) >= str(from_period):
            found = True
            factor *= 1 + (y or 0.0) / 100
    return round((factor - 1) * 100, 2) if found else None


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
