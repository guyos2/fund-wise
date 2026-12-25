"""רענון ה-snapshot של הענן: אילו חודשים נמשכים, ומה קורה כשהמקור מחזיר חודש ריק."""
import os
import sys
from types import SimpleNamespace

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from backend import snapshot_build as sb  # noqa: E402


class FakeClient:
    """מספיק מ-supabase-py כדי להריץ build: select על snapshot_meta ו-upsert."""
    def __init__(self, stored):
        self.stored, self.months, self.meta = stored, set(), {}

    def table(self, name):
        self._t = name
        return self

    def select(self, *_):
        self._op = "select"
        return self

    def eq(self, _col, ds):
        self._ds = ds
        return self

    def upsert(self, rows):
        self._op = "upsert"
        if self._t == "fund_monthly":
            self.months |= {(r["dataset"], r["period"]) for r in rows}
        else:
            self.meta[rows["dataset"]] = rows["latest_period"]
        return self

    def execute(self):
        data = [{"latest_period": self.stored}] if self._op == "select" and self.stored else []
        return SimpleNamespace(data=data)


@pytest.fixture
def source(monkeypatch):
    empty = set()
    monkeypatch.setattr(sb.cma_api, "latest_period", lambda ds: "202611")
    monkeypatch.setattr(sb.cma_api, "data_updated_at", lambda ds: None)
    monkeypatch.setattr(sb.cma_api, "fetch_period_records", lambda ds, p: [] if p in empty else [
        {"FUND_ID": "1", "REPORT_PERIOD": p, "MONTHLY_YIELD": "1.5"}])
    return empty


def test_missed_months_are_filled():
    # הרענון האחרון נעצר בספטמבר ופורסם נובמבר: אוקטובר חייב להיכלל
    assert sb.periods_to_load("202609", "202611") == ["202607", "202608", "202609", "202610", "202611"]


def test_no_news_rechecks_recent_months_across_year_boundary():
    assert sb.periods_to_load("202601", "202601") == ["202511", "202512", "202601"]


def test_first_run_and_backfill_load_everything():
    everything = sb._month_range(sb.START_PERIOD, "202611")
    assert sb.periods_to_load(None, "202611") == everything
    assert sb.periods_to_load("202611", "202611", backfill=True) == everything


def test_never_before_first_period():
    assert sb.periods_to_load("202401", "202402") == ["202401", "202402"]


def test_build_writes_months_then_meta(source):
    c = FakeClient("202609")
    sb.build(False, client=c)
    assert ("gemel", "202610") in c.months and ("pensia", "202611") in c.months
    assert c.meta == {"gemel": "202611", "pensia": "202611"}


def test_empty_month_fails_and_keeps_previous_meta(source):
    source.add("202611")
    c = FakeClient("202609")
    with pytest.raises(RuntimeError):
        sb.build(False, client=c)
    assert c.meta == {}
