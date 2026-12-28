"""בדיקות ל-fund_list: קריאת רשימה שהודבקה, והתאמה שלא מנחשת."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fund_list
import fund_search
from test_fund_search import HAREL, ITEMS, MAIN, _q, _type


def _match(line, items=ITEMS):
    def search(query):
        return fund_search.search(items, query, _type, main_companies=MAIN, limit=None)
    (entry,) = fund_list.parse(line)
    status, hits = fund_list.match(entry, items, search)
    return status, [q.fund_id for _, q in hits]


@pytest.mark.parametrize("text, expected", [
    ("154", [("154", None)]),
    ("154, 2184;8801", [("154", None), ("2184", None), ("8801", None)]),
    ("154:202001,2184", [("154", "202001"), ("2184", None)]),
    ("154 01/2020 2184 2021-05", [("154", "202001"), ("2184", "202105")]),
    ("01/2020 154", [("154", "202001")]),
    ("154 15/01/2020", [("154", "202001")]),
    ("1. 154\n2. 2184\n\n- 8801", [("154", None), ("2184", None), ("8801", None)]),
    ("154 13/2020", [("154", "202013")]),  # החודש הלא תקין נשמר, והשרת מדווח עליו
])
def test_lines_of_numbers(text, expected):
    assert [(e.fund_id, e.month) for e in fund_list.parse(text)] == expected


def test_number_with_dataset():
    assert [(e.dataset, e.fund_id) for e in fund_list.parse("gemel-154, pensia-2184")] == [
        ("gemel", "154"), ("pensia", "2184")]


@pytest.mark.parametrize("text, query, month", [
    ("הראל השתלמות כללי, הצטרפתי 03/2019", "הראל השתלמות כללי", "201903"),
    ("הראל השתלמות כללי | 120,000 ₪", "הראל השתלמות כללי", None),
    ("• הראל גמל לגילאי 50 ומטה", "הראל גמל לגילאי 50 ומטה", None),
    ("הראל השתלמות S&P 500", "הראל השתלמות S&P 500", None),
])
def test_lines_with_names(text, query, month):
    (e,) = fund_list.parse(text)
    assert (e.fund_id, e.query, e.month) == (None, query, month)


@pytest.mark.parametrize("line, fund", [
    ("14", "14"),
    ("הראל השתלמות כללי", "14"),
    ("14 הראל השתלמות כללי", "14"),
    ("הראל השתלמות כללי (קוד 14)", "14"),
    ("מספר קופה 14", "14"),
    ("הראל פנסיה לבני 50 ומטה", "22"),
    ("קרן השתלמות הראל - מסלול כללי", "14"),
])
def test_found(line, fund):
    assert _match(line) == ("found", [fund])


def test_exact_name_wins_over_longer_names():
    items = ITEMS + [("gemel", _q("99", "הראל השתלמות כללי פלוס", HAREL, sub="כללי"))]
    assert _match("הראל השתלמות כללי", items) == ("found", ["14"])


def test_ambiguous_name_is_not_guessed():
    status, ids = _match("הראל השתלמות")
    assert status == "choose" and ids[0] == "14" and len(ids) == 5


def test_number_that_contradicts_the_name_is_not_guessed():
    status, ids = _match("16 הראל השתלמות כללי")  # 16 היא קופה של כלל
    assert status == "choose" and set(ids) == {"16", "14"}


def test_account_number_next_to_a_name():
    assert _match("הראל השתלמות כללי 123456789") == ("choose", ["14"])


@pytest.mark.parametrize("line", ["777", "קופה שלא קיימת", "₪"])
def test_missing(line):
    assert _match(line) == ("missing", [])


def test_same_number_in_both_sources():
    items = ITEMS + [("pensia", _q("14", "פנסיה אחרת", HAREL, "קרנות חדשות"))]
    assert _match("14", items) == ("choose", ["14", "14"])
    assert _match("pensia-14", items) == ("found", ["14"])
