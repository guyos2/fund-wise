"""דירוג מוצר מול קבוצת ההשוואה שלו.

קבוצת השוואה = כל הקרנות באותו dataset עם אותו peer_key (אותו סוג מוצר +
אותו מסלול בגמל / אותו סיווג בפנסיה) באותו חודש דיווח.
"""
from statistics import median
from typing import Dict, List, Optional

import config
from models import FundQuote, PeerRanking


def peer_group(all_quotes: List[FundQuote], target: FundQuote) -> List[FundQuote]:
    """כל הקרנות בקבוצת ההשוואה של target (כולל target עצמו)."""
    return [q for q in all_quotes if q.peer_key == target.peer_key]


def _rank_in_group(value: Optional[float], group_values: List[float]) -> PeerRanking:
    """מחשב מקום, חציון ואחוזון. גבוה = טוב (תשואה גבוהה)."""
    field = ""  # נקבע ע"י הקורא
    n = len(group_values)
    if value is None or n == 0:
        return PeerRanking(field=field, value=value, rank=None,
                           group_size=n, percentile=None,
                           median=median(group_values) if n else None)
    # מקום: כמה קרנות טובות ממך + 1.
    better = sum(1 for v in group_values if v > value)
    rank = better + 1
    # אחוזון: אחוז הקרנות שאתה שווה/עדיף עליהן.
    at_or_below = sum(1 for v in group_values if v <= value)
    percentile = round(100 * at_or_below / n, 1)
    return PeerRanking(field=field, value=value, rank=rank, group_size=n,
                       percentile=percentile, median=round(median(group_values), 2))


def rank_product(all_quotes: List[FundQuote], target: FundQuote) -> Dict[str, PeerRanking]:
    """דירוג target בכל חלונות התשואה. מחזיר field -> PeerRanking."""
    group = peer_group(all_quotes, target)
    rankings: Dict[str, PeerRanking] = {}
    for field in config.YIELD_FIELDS:
        group_values = [q.yields.get(field) for q in group]
        group_values = [v for v in group_values if v is not None]
        r = _rank_in_group(target.yields.get(field), group_values)
        r.field = field
        rankings[field] = r
    return rankings


def performance_flag(rankings: Dict[str, PeerRanking], field: str = config.PRIMARY_YIELD_FIELD) -> str:
    """דגל צבע לפי חלון תשואה נתון (ברירת מחדל: 3 שנים). green/yellow/red/unknown."""
    r = rankings.get(field)
    if r is None or r.percentile is None:
        return "unknown"
    if r.percentile >= 66:
        return "green"
    if r.percentile >= 33:
        return "yellow"
    return "red"
