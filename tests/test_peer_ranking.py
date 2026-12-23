"""בדיקות יחידה ל-peer_ranking על נתוני דמו (ללא רשת)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import peer_ranking
from models import FundQuote


def _q(fund_id, peer_key, y3):
    return FundQuote(
        fund_id=fund_id, fund_name=f"קרן {fund_id}", managing_corp="חברה", report_period="202608",
        classification="גמל", peer_key=peer_key,
        yields={"MONTHLY_YIELD": None, "YEAR_TO_DATE_YIELD": None,
                "YIELD_TRAILING_3_YRS": y3, "YIELD_TRAILING_5_YRS": None},
        management_fee=0.5, sharpe=1.0, std=5.0,
    )


def _group():
    # קבוצה אחת (אותו peer_key), 3 שנים: 10, 20, 30, 40, 50
    pk = ("גמל", "כללי", "all")
    return [_q("a", pk, 10), _q("b", pk, 20), _q("c", pk, 30),
            _q("d", pk, 40), _q("e", pk, 50)]


def test_rank_best():
    quotes = _group()
    target = quotes[4]  # 50 = הכי טוב
    r = peer_ranking.rank_product(quotes, target)["YIELD_TRAILING_3_YRS"]
    assert r.rank == 1
    assert r.group_size == 5
    assert r.percentile == 100.0
    assert r.median == 30


def test_rank_worst():
    quotes = _group()
    target = quotes[0]  # 10 = הכי גרוע
    r = peer_ranking.rank_product(quotes, target)["YIELD_TRAILING_3_YRS"]
    assert r.rank == 5
    assert r.percentile == 20.0


def test_peer_group_isolates_by_key():
    quotes = _group()
    other = _q("x", ("גמל", "מניות", "all"), 99)  # מסלול אחר
    quotes.append(other)
    target = quotes[2]  # 30, במסלול כללי
    r = peer_ranking.rank_product(quotes, target)["YIELD_TRAILING_3_YRS"]
    assert r.group_size == 5  # הקרן במסלול אחר לא נספרת
    assert r.rank == 3


def test_flag_colors():
    quotes = _group()
    assert peer_ranking.performance_flag(peer_ranking.rank_product(quotes, quotes[4])) == "green"
    assert peer_ranking.performance_flag(peer_ranking.rank_product(quotes, quotes[0])) == "red"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok  {name}")
    print("כל הבדיקות עברו ✅")
