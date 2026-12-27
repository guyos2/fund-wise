"""בדיקות ל-cma_api.fetch_archive: ההיסטוריה שלפני 2024."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cma_api
import config
import returns


def test_reads_all_files_and_pages(monkeypatch):
    old, y2023 = config.DATASETS["gemel"]["archive_ids"]
    rows = {old: [(103, 202211), (103, 202212), (200, 202212)], y2023: [(103, 202301)]}

    def search(rid, *, filters, limit, offset, sort, fields):
        assert filters == {"FUND_ID": ["103", "200", "300"]}
        batch = rows[rid][offset:offset + 2]  # השרת מחזיר פחות ממה שביקשנו
        return {"total": len(rows[rid]),
                "records": [{"FUND_ID": f, "REPORT_PERIOD": p, "MONTHLY_YIELD": 1} for f, p in batch]}
    monkeypatch.setattr(cma_api, "_ckan_search", search)
    out = cma_api.fetch_archive("gemel", ["103", "200", "300"])
    assert {f: [r["REPORT_PERIOD"] for r in recs] for f, recs in out.items()} == {
        "103": [202211, 202212, 202301], "200": [202212], "300": []}


def test_no_partial_period_when_a_file_fails(monkeypatch):
    def search(rid, **kw):
        if rid == config.DATASETS["gemel"]["archive_ids"][1]:
            raise RuntimeError("down")
        return {"total": 0, "records": []}
    monkeypatch.setattr(cma_api, "_ckan_search", search)
    with pytest.raises(RuntimeError):
        cma_api.fetch_archive("gemel", ["103"])


@pytest.mark.live
@pytest.mark.parametrize("ds", ["gemel", "pensia"])
def test_live_archive_matches_the_official_five_years(ds):
    """התשואה שאנחנו צוברים משלושת הקבצים = שדה 5 השנים שהרשות מפרסמת."""
    latest = cma_api.latest_period(ds)
    start = f"{int(latest[:4]) - 5}{latest[4:]}"
    start = returns._next_period(start)
    official = {str(r["FUND_ID"]): r["YIELD_TRAILING_5_YRS"] for r in cma_api.fetch_period_records(ds, latest)
                if r.get("YIELD_TRAILING_5_YRS") is not None}
    ids = list(official)[:5]
    archive = cma_api.fetch_archive(ds, ids)
    for f in ids:
        got = returns.return_since(archive[f] + cma_api.fetch_fund_history(ds, f), start)
        assert got == pytest.approx(float(official[f]), abs=0.1), f
