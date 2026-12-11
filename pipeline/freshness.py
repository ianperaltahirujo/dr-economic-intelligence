"""
Warn the maintainer when data stops moving.

A source can stop updating (renamed sheet, new file name, changed label) while
every weekly run still succeeds. That froze the headline month for months in
2026 without anyone being told. run_pipeline.py writes what is overdue to
REPORT_PATH; the workflow then runs `python -m pipeline.freshness`, which
emails it to the same recipient as the failure alert. Nothing is sent when
nothing is overdue. This never changes the score.
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd

from pipeline.build_vulnerability import VULNERABILITY_COMPONENTS, INDICATOR_LABELS

REPORT_PATH = "data/processed/stale_data.json"

# Months a series may trail the month of the run before it counts as overdue.
# These reflect each publisher's normal lag.
DEFAULT_MAX_LAG = 3
MAX_LAG = {
    "sb_solvencia_pct": 4,
    "tourism_daily_spend_usd": 7,   # quarterly survey
}
HEADLINE_MAX_LAG = 3

# Context series shown on the page but not scored: results key, column, label, limit.
CONTEXT_SERIES = [
    ("tourism_fiscal", "tourism_fiscal_rdm", "Recaudación fiscal del turismo", 9),
    ("debt_detail", "debt_total_usd_mm", "Deuda pública consolidada", 7),
]

_MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
           "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def _lag(date, as_of) -> int:
    return (as_of.year * 12 + as_of.month) - (date.year * 12 + date.month)


def _describe(label: str, date, limit: int, as_of) -> str | None:
    if date is None or pd.isna(date):
        return f"{label}: sin datos"
    lag = _lag(date, as_of)
    if lag <= limit:
        return None
    return (f"{label}: último dato de {_MONTHS[date.month - 1]} {date.year} "
            f"({lag} meses de atraso, normal hasta {limit})")


def find_stale(results: dict, as_of: pd.Timestamp = None) -> list:
    """One line per overdue item; an empty list means everything is current."""
    as_of = as_of or pd.Timestamp.now()
    found = [_describe("Último mes con puntaje completo", results.get("score_date"), HEADLINE_MAX_LAG, as_of)]

    last_published = results.get("last_published", {})
    for col in VULNERABILITY_COMPONENTS:
        found.append(_describe(INDICATOR_LABELS.get(col, col), last_published.get(col),
                               MAX_LAG.get(col, DEFAULT_MAX_LAG), as_of))

    for key, col, label, limit in CONTEXT_SERIES:
        df = results.get(key)
        last = df[col].last_valid_index() if df is not None and col in df.columns else None
        found.append(_describe(label, last, limit, as_of))

    return [line for line in found if line]


def write_report(results: dict, path: str = REPORT_PATH) -> list:
    stale = find_stale(results)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(stale, ensure_ascii=False, indent=2), encoding="utf-8")
    return stale


def main(path: str = REPORT_PATH) -> int:
    report = Path(path)
    if not report.exists():
        print(f"  Stale-data check: {path} not found; the pipeline did not write it.")
        return 1
    stale = json.loads(report.read_text(encoding="utf-8"))
    if not stale:
        print("  Stale-data check: everything is current.")
        return 0

    from pipeline.ms_graph import send_summary_email
    from pipeline.notify_failure import FAILURE_NOTIFICATION_RECIPIENT

    run_url = os.getenv("GH_RUN_URL", "")
    body = ("El pipeline semanal terminó sin errores, pero estos datos están atrasados:\n\n"
            + "\n".join(f"- {line}" for line in stale)
            + "\n\nSuele significar que una fuente cambió de archivo, de nombre de hoja o de formato."
            + (f"\n\nEjecución: {run_url}" if run_url else ""))
    ok = send_summary_email(
        sender_upn=os.getenv("EMAIL_SENDER_UPN"),
        recipients=[FAILURE_NOTIFICATION_RECIPIENT],
        subject="[AVISO] DR Economic Intelligence: datos atrasados",
        body_text=body,
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
