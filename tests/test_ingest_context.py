"""
Tests for the tourism parsers in pipeline/ingest_context.py.

Both once dropped a whole year without failing: the spending parser skipped the
preliminary year because BCRD labels it "2026*", and the fiscal parser looked
for one sheet name that BCRD renames as months are added.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.download_context_files import gas_price_urls
from pipeline.ingest_context import load_tourism_spending, load_tourism_fiscal


def _write(path, sheet, rows):
    pd.DataFrame(rows).to_excel(path, sheet_name=sheet, header=False, index=False)
    return str(path)


def _spending_file(tmp_path, rows):
    return _write(tmp_path / "gasto.xlsx", "1993 - 2027", [["PERIODO", "GASTO", "ESTADIA"]] + rows)


def _year(label, value, quarters):
    return [[label, value, 8.0]] + [[f"t{q}", value, 8.0] for q in range(1, quarters + 1)]


class TestTourismSpending:
    def test_preliminary_year_is_read_through_its_last_published_quarter(self, tmp_path):
        path = _spending_file(tmp_path, _year(2025, 170.0, 4) + _year("2026*", 174.0, 3))
        df = load_tourism_spending(path)
        assert df.index.max() == pd.Timestamp("2026-09-01")
        assert df.loc["2026-01-01", "tourism_daily_spend_usd"] == 174.0
        assert df.loc["2025-12-01", "tourism_daily_spend_usd"] == 170.0

    def test_complete_year_covers_all_twelve_months(self, tmp_path):
        df = load_tourism_spending(_spending_file(tmp_path, _year(2024, 168.0, 4) + _year(2025, 170.0, 4)))
        assert df.index.max() == pd.Timestamp("2025-12-01")

    def test_preliminary_year_without_quarters_is_not_dated(self, tmp_path):
        df = load_tourism_spending(_spending_file(tmp_path, _year(2025, 170.0, 4) + _year("2026*", 174.0, 0)))
        assert df.index.max() == pd.Timestamp("2025-12-01")


class TestTourismFiscal:
    @pytest.mark.parametrize("sheet,months", [("Ene-Mar 2026", 3), ("Ene-Jun 2026", 6)])
    def test_monthly_sheet_is_read_whatever_its_name(self, tmp_path, sheet, months):
        names = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio"][:months]
        totals = [1_000_000_000 + i * 1_000_000 for i in range(months)]
        path = _write(tmp_path / "mensual.xlsx", sheet, [
            [None, None] + names + ["Acumulado"],
            [None, "IMPUESTOS"] + totals + [sum(totals)],
            [None, "TOTAL"] + totals + [sum(totals)],
        ])
        df = load_tourism_fiscal(path_hist=str(tmp_path / "absent.xls"), path_monthly=path)
        assert df.index.max() == pd.Timestamp(2026, months, 1), "monthly data must not run into future months"
        assert df["tourism_fiscal_rdm"].tolist() == [t / 1_000_000 for t in totals]


def test_gas_file_name_follows_the_year_with_fallbacks():
    names = [url.rsplit("/", 1)[-1] for url in gas_price_urls(2028)]
    assert names == [f"precios-de-combustibles-2010-{y}.csv" for y in (2028, 2027, 2026)]
