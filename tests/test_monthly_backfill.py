"""Tests for writing the monthly reports a headline jump would otherwise skip."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.monthly_report_state import months_needing_report


def _scored(provisional=()):
    index = pd.date_range("2026-01-01", "2026-11-01", freq="MS")
    return pd.DataFrame({
        "vulnerability_score": 49.0,
        "is_provisional": [d.strftime("%Y-%m") in provisional for d in index],
    }, index=index)


class TestMonthlyBackfill:
    def test_months_skipped_by_a_jump_are_all_reported(self):
        state = {"months": {"2026-05": {"is_provisional": True}, "2026-06": {"is_provisional": True}}}
        months = months_needing_report(state, _scored(provisional=("2026-10", "2026-11")), pd.Timestamp("2026-11-01"))
        # May and June are included because they are no longer provisional.
        assert [d.month for d in months] == [5, 6, 7, 8, 9, 10, 11]

    def test_up_to_date_state_reports_nothing(self):
        state = {"months": {"2026-11": {"is_provisional": False}}}
        assert months_needing_report(state, _scored(), pd.Timestamp("2026-11-01")) == []

    def test_no_history_reports_only_the_latest_month(self):
        months = months_needing_report({"months": {}}, _scored(), pd.Timestamp("2026-11-01"))
        assert months == [pd.Timestamp("2026-11-01")]
