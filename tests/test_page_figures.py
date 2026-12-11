"""Tests for page figures that previously disagreed with each other."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.build_vulnerability import VULNERABILITY_COMPONENTS
from pipeline.write_html import build_chart_data, generate_briefing


class TestBriefing:
    def _briefing(self, alerts):
        date = pd.Timestamp("2026-11-01")
        scored = pd.DataFrame({col: [10.0, 99.0] for col in VULNERABILITY_COMPONENTS},
                              index=[date, pd.Timestamp("2026-12-01")])
        scored["remesas_usd_mm"] = [1100.0, 555.0]
        results = {"current_score": 48.6, "score_date": date, "alerts": pd.DataFrame(alerts)}
        return generate_briefing(results, scored)

    def test_every_alert_is_named(self):
        text = self._briefing([{"indicator": "gas_premium_dop", "value": 358.0, "is_stress": True}])
        assert "gasolina premium" in text and "No se identificaron" not in text

    def test_figures_come_from_the_scored_month(self):
        text = self._briefing([])
        assert "USD 1100 millones" in text and "555" not in text

    def test_flagged_indicator_is_not_called_a_stability_factor(self):
        text = self._briefing([{"indicator": "remesas_usd_mm", "value": 1100.0, "is_stress": False}])
        assert "las remesas se mantienen" not in text and "vigilancia" in text


def test_chart_current_month_matches_the_headline_estimate():
    scored = pd.DataFrame({col: [np.nan] for col in VULNERABILITY_COMPONENTS}, index=[pd.Timestamp("2026-11-01")])
    scored["vulnerability_score"] = 48.6
    estimate = {"date": pd.Timestamp("2026-12-01"), "averaged_score": 51.23, "components_real": 3}
    data = json.loads(build_chart_data(scored, estimate))
    assert data["current"] == 1
    assert (data["values"][1], data["estimated"][1], data["coverageN"][1]) == (51.2, True, 3)
    assert len({len(data[k]) for k in ("labels", "values", "colors", "provisional", "estimated", "coverageN", "pointAlpha")}) == 1
