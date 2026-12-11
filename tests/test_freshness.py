"""Tests for the stale-data warning. No network access or API keys needed."""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.build_vulnerability import VULNERABILITY_COMPONENTS
from pipeline.freshness import find_stale, main as freshness_main

AS_OF = pd.Timestamp("2026-12-14")


def _results(score_month="2026-11-01", **overrides):
    last = {col: pd.Timestamp("2026-11-01") for col in VULNERABILITY_COMPONENTS}
    last.update({col: pd.Timestamp(value) for col, value in overrides.items()})
    index = pd.DatetimeIndex(["2026-09-01"])
    return {
        "score_date": pd.Timestamp(score_month),
        "last_published": last,
        "tourism_fiscal": pd.DataFrame({"tourism_fiscal_rdm": [1364.0]}, index=index),
        "debt_detail": pd.DataFrame({"debt_total_usd_mm": [82098.0]}, index=index),
    }


class TestStaleData:
    def test_current_data_raises_nothing(self):
        results = _results(tourism_daily_spend_usd="2026-09-01", sb_solvencia_pct="2026-09-01")
        assert find_stale(results, AS_OF) == []

    def test_frozen_headline_month_is_reported(self):
        stale = find_stale(_results(score_month="2026-06-01"), AS_OF)
        assert len(stale) == 1 and "junio 2026" in stale[0]

    def test_frozen_indicator_and_missing_context_are_reported(self):
        results = _results(gas_premium_dop="2026-05-01")
        results["debt_detail"] = pd.DataFrame()
        stale = " | ".join(find_stale(results, AS_OF))
        assert "mayo 2026" in stale and "Deuda pública consolidada: sin datos" in stale

    def test_nothing_is_sent_when_nothing_is_overdue(self, tmp_path):
        report = tmp_path / "stale.json"
        report.write_text(json.dumps([]), encoding="utf-8")
        assert freshness_main(str(report)) == 0

    def test_missing_report_fails_loudly(self, tmp_path):
        assert freshness_main(str(tmp_path / "absent.json")) == 1
