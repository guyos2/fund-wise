"""בדיקות ל-fund_search: התאמה לפי מילים וסדר התוצאות (מרכזיים קודם)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fund_search
from models import FundQuote

MAIN = ["הראל", "כלל", "פניקס", "מור"]
HAREL, KLAL = 'הראל פנסיה וגמל בע"מ', 'כלל פנסיה וגמל בע"מ'
HISHT, GEMEL = "קרנות השתלמות", "תגמולים ואישית לפיצויים"


def _type(classification, dataset):
    if dataset == "pensia":
        return "קרן פנסיה"
    return "קרן השתלמות" if "השתלמות" in classification else "קופת גמל"


def _q(fid, name, corp, cls=HISHT, sub=None):
    peer = (cls, "x", sub) if sub else (cls,)
    return FundQuote(fid, name, corp, "202611", cls, peer, {}, None, None, None)


ITEMS = [
    ("gemel", _q("10", "קרן השתלמות למורים כללי", "קרנות השתלמות למורים", sub="כללי")),
    ("gemel", _q("11", "הראל השתלמות אשראי ואג\"ח עם מניות (עד 25% מניות)", HAREL, sub='אשראי ואג"ח')),
    ("gemel", _q("12", "הראל השתלמות מסלול מניות", HAREL, sub="מניות")),
    ("gemel", _q("13", "הראל השתלמות עוקב מדד S&P500", HAREL, sub="עוקב מדד s&p 500")),
    ("gemel", _q("14", "הראל השתלמות כללי", HAREL, sub="כללי")),
    ("gemel", _q("15", "הראל השתלמות בניהול אישי", HAREL, sub="כללי")),
    ("gemel", _q("16", "כלל השתלמות כללי", KLAL, sub="כללי")),
    ("gemel", _q("17", "הראל גמל לגילאי 50 ומטה", HAREL, GEMEL, "עד 50")),
    ("pensia", _q("20", "הראל פנסיה עוקב מדד s1;p 500", HAREL, "קרנות חדשות")),
    ("pensia", _q("21", "הראל פנסיה - מקבלי קצבה קיימים", HAREL, "קרנות חדשות")),
    ("pensia", _q("22", "הראל פנסיה - גילאי 50 ומטה", HAREL, "קרנות חדשות")),
]


def _ids(query, **kw):
    return [q.fund_id for _, q in
            fund_search.search(ITEMS, query, _type, main_companies=MAIN, **kw)]


def test_main_tracks_first_then_the_rest():
    assert _ids("הראל השתלמות") == ["14", "13", "12", "11", "15"]


def test_word_order_does_not_matter():
    assert _ids("השתלמות הראל") == _ids("הראל השתלמות")


def test_main_companies_before_others():
    ids = _ids("השתלמות")
    assert ids[-1] == "10"          # "מור" לא נתפס בטעות בתוך "למורים"
    assert set(ids[:2]) == {"14", "16"}


def test_company_name_beats_partial_word():
    assert _ids("כלל השתלמות כללי")[0] == "16"  # "כלל" מופיע גם בתוך "כללי"


def test_product_words_in_company_name_do_not_match():
    assert _ids("הראל פנסיה") == ["22", "20", "21"]


@pytest.mark.parametrize("query", ["הראל s&p 500", "הראל S&P500", "sp500 הראל"])
def test_sp500_spellings(query):
    assert _ids(query) == ["13", "20"]


def test_quotes_ignored():
    assert _ids("הראל אגח") == _ids('הראל אג"ח') == _ids("הראל אג״ח") == ["11"]


def test_code_type_filter_and_limit():
    assert _ids("14") == ["14"]
    assert _ids("", type_filter="קרן פנסיה") == ["22", "20", "21"]
    assert _ids("הראל", limit=1) == ["14"]   # החיתוך אחרי הדירוג
    assert _ids("אין כזה") == []


def test_main_company_match():
    assert fund_search.is_main_company('הפניקס פנסיה וגמל בע"מ', MAIN)
    assert not fund_search.is_main_company("קרנות השתלמות למורים", MAIN)


def test_age_track_wording_does_not_matter():
    assert _ids("הראל פנסיה לבני 50 ומטה") == _ids("הראל פנסיה גילאי 50 ומטה") == ["22"]
    assert _ids("גילאי")  # כשזה כל מה שהוקלד, עדיין מחפשים
