"""
DR Economic Intelligence - Weekly HTML Report Generator
Produces a professional Spanish-language website from pipeline results.
Output: docs/index.html (served by GitHub Pages)

Design: a "lab results" report sheet, navy on white, with a dark theme
Typography: Reckless (headings) + Haffer (everything else), served from docs/fonts/
Styles and interactions live in pipeline/templates/ and are inlined into the page.
Audience: La Sociedad management (non-technical)
Language: Spanish throughout

This module only builds the presentation layer. Every figure shown is read
straight from the pipeline result DataFrames, so the report always reflects
the latest scoring run without any manual editing.
"""

import sys
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.build_vulnerability import (
    VULNERABILITY_COMPONENTS,
    INDICATOR_LABELS,
    HIGH_STRESS_THRESHOLD,
    MODERATE_STRESS_THRESHOLD,
    classify_indicator,
    gas_mom_for,
    LEVEL_THRESHOLDS,
    GAS_MOM_THRESHOLD_DOP,
)

# ── Page assets ──────────────────────────────────────────────
HERO_VIDEO_SRC = "assets/hero-bg.mp4"
HERO_VIDEO_DARK_SRC = "assets/hero_bg_dark.mp4"
TEMPLATE_DIR = Path(__file__).parent / "templates"

# ── Spanish content ────────────────────────────────────────────────────────────

INDICATOR_DESCRIPTIONS_ES = {
    "remesas_usd_mm": (
        "Remesas familiares",
        "Transferencias de dinero enviadas desde el exterior hacia la República Dominicana. "
        "Una caída sostenida indica menor ingreso de divisas y presión sobre el consumo interno."
    ),
    "ipc_yoy_pct": (
        "Inflación interanual",
        "Variación porcentual del nivel de precios respecto al mismo mes del año anterior. "
        "Valores por encima del 6% indican presión inflacionaria significativa."
    ),
    "dop_usd": (
        "Tasa de cambio DOP/USD",
        "Pesos dominicanos por cada dólar estadounidense. "
        "Una depreciación acelerada del peso encarece las importaciones y presiona la inflación."
    ),
    "reserves_usd_mm": (
        "Reservas internacionales (brutas)",
        "Reservas brutas en moneda extranjera del Banco Central (puede diferir de las RIN publicadas por el BCRD, "
        "que excluyen asignaciones de DEG y posición en el FMI). "
        "Constituyen el colchón de seguridad ante choques externos. Valores bajos reducen la capacidad de respuesta."
    ),
    "imae_index": (
        "Actividad económica (IMAE)",
        "Índice Mensual de Actividad Económica. Mide el pulso de la economía dominicana incluyendo turismo, "
        "manufactura y servicios. Una caída sostenida anticipa contracción económica."
    ),
    "sb_morosidad_pct": (
        "Morosidad bancaria",
        "Porcentaje de préstamos en mora sobre la cartera total del sistema bancario. "
        "Un aumento indica deterioro en la capacidad de pago de hogares y empresas."
    ),
    "sb_solvencia_pct": (
        "Solvencia bancaria",
        "Índice de adecuación de capital del sistema bancario. "
        "Refleja la capacidad del sistema financiero de absorber pérdidas. Valores altos son positivos."
    ),
    "UNRATE": (
        "Desempleo en EE.UU.",
        "Tasa de desempleo en los Estados Unidos. Un alza sostenida reduce los ingresos de la diáspora dominicana "
        "y presiona a la baja las remesas hacia el país."
    ),
    "UMCSENT": (
        "Confianza del consumidor en EE.UU.",
        "Índice de confianza del consumidor estadounidense (Universidad de Michigan). "
        "Una caída anticipa menor gasto en turismo hacia el Caribe, incluyendo la República Dominicana."
    ),
    "sb_tasa_activa_pct": (
        "Tasa de interés activa (bancos múltiples)",
        "Tasa de interés promedio ponderada de los préstamos del sistema de bancos múltiples "
        "(Superintendencia de Bancos). Puede diferir de la tasa promedio del sistema publicada por el BCRD, "
        "que incluye asociaciones de ahorros, cooperativas y otras entidades. "
        "Un alza sostenida encarece el crédito y presiona la capacidad de pago de hogares y empresas."
    ),
    "gas_premium_dop": (
        "Gasolina Premium (DOP)",
        "Precio de venta al público de la gasolina premium fijado semanalmente por el MICM. "
        "Al ser un precio administrado se mantiene estable y sube en escalones; alzas sostenidas "
        "encarecen el transporte y presionan los precios de la canasta básica."
    ),
    "tourism_daily_spend_usd": (
        "Gasto Turístico Diario (USD)",
        "Gasto promedio diario por visitante según la encuesta de gasto turístico del BCRD. "
        "La encuesta se publica con varios meses de rezago, por lo que los meses recientes pueden "
        "mostrarse como avance estimado. Una caída sostenida reduce el ingreso de divisas del país."
    ),
}

STATUS_TEXT_ES = {
    "HIGH":     ("ESTRÉS ALTO",    "El índice supera el umbral de alerta. Múltiples indicadores muestran presión simultánea."),
    "MODERATE": ("ESTRÉS MODERADO","Condiciones por encima del promedio histórico. Se recomienda seguimiento cercano."),
    "LOW":      ("CONDICIONES NORMALES", "Los indicadores se encuentran dentro de rangos históricos normales."),
}

MONTHS_ES = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
    5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
    9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"
}


# ── Template briefing generator ────────────────────────────────────────────────

def generate_briefing(results: dict, scored: pd.DataFrame) -> str:
    score      = results.get("current_score", 0)
    score_date = results.get("score_date")
    alerts     = results.get("alerts", pd.DataFrame())

    if score_date:
        date_str = f"{MONTHS_ES[score_date.month]} de {score_date.year}"
    else:
        date_str = "el período más reciente"

    paragraphs = []

    if score >= HIGH_STRESS_THRESHOLD:
        opening = (
            f"El Índice de Vulnerabilidad Económica de la República Dominicana registró "
            f"<strong>{score:.1f} puntos</strong> en {date_str}, superando el umbral de alerta de "
            f"{HIGH_STRESS_THRESHOLD} puntos. Este nivel refleja presiones simultáneas en múltiples "
            f"frentes que merecen atención prioritaria."
        )
    elif score >= MODERATE_STRESS_THRESHOLD:
        opening = (
            f"El Índice de Vulnerabilidad Económica de la República Dominicana se situó en "
            f"<strong>{score:.1f} puntos</strong> en {date_str}, indicando condiciones de estrés "
            f"moderado. Varios indicadores se encuentran por encima de sus promedios históricos recientes, "
            f"aunque sin alcanzar niveles de alarma."
        )
    else:
        opening = (
            f"El Índice de Vulnerabilidad Económica de la República Dominicana se ubicó en "
            f"<strong>{score:.1f} puntos</strong> en {date_str}, dentro de rangos históricos normales. "
            f"Los principales indicadores macroeconómicos y financieros muestran estabilidad relativa."
        )
    paragraphs.append(opening)

    drivers = []
    if not alerts.empty:
        stress_alerts = alerts[alerts["is_stress"] == True]
        for _, alert in stress_alerts.iterrows():
            col = alert["indicator"]
            val = alert["value"]
            if col == "ipc_yoy_pct":
                drivers.append(f"la inflación interanual se mantiene en <strong>{val:.1f}%</strong>, por encima del promedio de los últimos cinco años")
            elif col == "dop_usd":
                drivers.append(f"el tipo de cambio alcanzó <strong>{val:.2f} DOP/USD</strong>, reflejando presión depreciatoria sobre el peso dominicano")
            elif col == "remesas_usd_mm":
                drivers.append(f"las remesas familiares totalizaron <strong>USD {val:.0f} millones</strong>, por debajo de su tendencia reciente")
            elif col == "sb_morosidad_pct":
                drivers.append(f"la morosidad bancaria se ubicó en <strong>{val:.2f}%</strong>, señalando deterioro en la calidad de la cartera de crédito")
            elif col == "UNRATE":
                drivers.append(f"el desempleo en EE.UU. subió a <strong>{val:.1f}%</strong>, lo que podría reducir el flujo de remesas hacia el país")
            elif col == "UMCSENT":
                drivers.append(f"la confianza del consumidor estadounidense cayó a <strong>{val:.1f} puntos</strong>, anticipando posible reducción en el turismo hacia la región")
            elif col == "reserves_usd_mm":
                drivers.append(f"las reservas internacionales se situaron en <strong>USD {val:,.0f} millones</strong>, por debajo de niveles óptimos")
            elif col == "imae_index":
                drivers.append(f"la actividad económica (IMAE) se ubicó en <strong>{val:.1f} puntos</strong>, por debajo de su tendencia reciente")
            elif col == "sb_solvencia_pct":
                drivers.append(f"la solvencia bancaria bajó a <strong>{val:.2f}%</strong>, por debajo de su promedio reciente")
            elif col == "sb_tasa_activa_pct":
                drivers.append(f"la tasa activa se ubicó en <strong>{val:.2f}%</strong>, por encima de su promedio reciente")
            elif col == "gas_premium_dop":
                drivers.append(f"la gasolina premium se ubicó en <strong>{val:.1f} DOP por galón</strong>, con un nivel o cambio fuera de lo habitual")
            elif col == "tourism_daily_spend_usd":
                drivers.append(f"el gasto diario por turista se ubicó en <strong>USD {val:.1f}</strong>, por debajo de su promedio reciente")
            else:
                drivers.append(f"{INDICATOR_LABELS.get(col, col)} está en alerta (valor: <strong>{val:.2f}</strong>)")

    flagged = set(alerts["indicator"]) if not alerts.empty else set()
    if drivers:
        paragraphs.append("Los principales factores que explican este resultado son: " + "; ".join(drivers) + ".")
    elif flagged:
        noun = "indicador se mantiene" if len(flagged) == 1 else "indicadores se mantienen"
        paragraphs.append(f"Ningún indicador está en alerta en este período, aunque {len(flagged)} {noun} en vigilancia.")
    else:
        paragraphs.append("No se identificaron indicadores fuera de sus rangos históricos normales durante este período. La economía dominicana muestra resiliencia ante el entorno internacional.")

    # Same month as the score and the table, and never an indicator that is flagged.
    if score_date in scored.index:
        recent = scored.loc[[score_date], [c for c in VULNERABILITY_COMPONENTS if c in scored.columns and c not in flagged]]
    else:
        recent = pd.DataFrame()
    if not recent.empty:
        context_parts = []
        if "remesas_usd_mm" in recent.columns and pd.notna(recent["remesas_usd_mm"].iloc[0]):
            context_parts.append(f"las remesas se mantienen en USD {recent['remesas_usd_mm'].iloc[0]:.0f} millones mensuales")
        if "sb_morosidad_pct" in recent.columns and pd.notna(recent["sb_morosidad_pct"].iloc[0]):
            mor_val = recent["sb_morosidad_pct"].iloc[0]
            if mor_val < 2.5:
                context_parts.append(f"la morosidad bancaria permanece contenida en {mor_val:.2f}%")
        if "sb_solvencia_pct" in recent.columns and pd.notna(recent["sb_solvencia_pct"].iloc[0]):
            sol_val = recent["sb_solvencia_pct"].iloc[0]
            if sol_val > 15:
                context_parts.append(f"el sistema bancario mantiene sólidos niveles de capitalización ({sol_val:.1f}%)")
        if context_parts:
            paragraphs.append("Entre los factores de estabilidad destacan que " + " y ".join(context_parts) + ".")

    paragraphs.append("Este informe es generado automáticamente cada semana por el sistema de inteligencia económica de La Sociedad a partir de fuentes oficiales: Banco Central de la República Dominicana (BCRD), Superintendencia de Bancos (SB) y la Reserva Federal de EE.UU. (FRED).")

    return "</p><p>".join(f"{p}" for p in paragraphs)


# ── Chart data builder ─────────────────────────────────────────────────────────

MIN_ESTIMATE_COMPONENTS = 2  # at least this many indicators must be present;
                              # a single indicator can swing the renormalized
                              # score to 0 or 100 on its own, which is not a
                              # meaningful reading, just division by a tiny
                              # weight. Two or more indicators means the
                              # score reflects at least some averaging.


def _renormalized_estimate(row: pd.Series) -> tuple[float, float, int] | None:
    """
    Display-only partial-coverage score for the historical chart, used only
    for months before full 12-indicator coverage exists. Sums
    weighted_score across whichever components have both a value and a
    z-score that month, then divides by the sum of weights actually in
    play (not 1.0), keeping the result on a 0-100 scale. This number is
    never written back into the scored DataFrame's vulnerability_score
    and never feeds any other output; it exists solely to give the
    "Historial completo del índice" chart a longer visual run, clearly
    marked as estimated.

    Renormalizing over a tiny available-weight subset is structurally
    unstable: with only 1 indicator present, that single indicator
    determines the entire renormalized score, since dividing its
    weighted_score by its own weight just returns its raw contribution
    (0 to 1) directly as the score. Confirmed on real data: a single
    indicator hitting a level-threshold override produced a 100/100
    reading driven by one input, with zero averaging from anything else.
    Requiring at least MIN_ESTIMATE_COMPONENTS indicators ensures the
    score reflects more than one input's behavior, even though the
    weighting across those few indicators is still renormalized (and
    therefore still more volatile than a full 12-indicator reading).

    Returns (score, weight_available, n_components_available) or None if
    fewer than MIN_ESTIMATE_COMPONENTS indicators are available that month.
    """
    total_weighted = 0.0
    total_weight_available = 0.0
    n_available = 0
    for col, (weight, direction) in VULNERABILITY_COMPONENTS.items():
        z_col = f"{col}_zscore"
        if z_col in row.index and not pd.isna(row.get(z_col)) and not pd.isna(row.get(col)):
            classification = classify_indicator(col, row[col], row[z_col])
            total_weighted += classification["weighted_score"]
            total_weight_available += weight
            n_available += 1
    if n_available < MIN_ESTIMATE_COMPONENTS:
        return None
    score = total_weighted / total_weight_available
    return score, total_weight_available, n_available


def build_chart_data(scored: pd.DataFrame, current_estimate: dict = None) -> str:
    """
    Build the history-chart series in a single chronological pass, so the
    line is never torn open by a month that merely lacks ONE indicator.

    Each month is classified on its own:
      * REAL (solid): has a full 12-indicator vulnerability_score. If that
        score rode a forward-filled tourism value it is still real, just
        flagged provisional so the UI dashes it ("Avance Estimado").
      * ESTIMATED (dashed, lighter): no full-coverage score, but at least
        MIN_ESTIMATE_COMPONENTS indicators are present that month. Shows the
        renormalized partial estimate, tagged with how many indicators it
        used. This now covers BOTH deep history (before all 12 series begin)
        AND any later month where a single source lagged.
      * SKIPPED: fewer than MIN_ESTIMATE_COMPONENTS indicators present.

    The previous version estimated ONLY months strictly before the first
    real score, then dropped every later month without full coverage. A
    single missing indicator therefore punched a hole in the line: dop_usd
    absent in Ago 2019, imae_index absent across 2022, UNRATE absent in
    Oct 2025 each erased an otherwise-11-of-12 month. Estimates here stay
    display-only: never written to vulnerability_score, never fed to any
    other output, always labeled with their real coverage count.

    The in-progress month is the exception: when `current_estimate` is given,
    its point shows the headline's own estimate so the two never disagree, and
    its coverage count is the number of indicators with data for that month.
    """
    scored = scored.sort_index()
    has_score_col = "vulnerability_score" in scored.columns
    has_prov_col = "is_provisional" in scored.columns
    full_n = len(VULNERABILITY_COMPONENTS)

    labels, values, colors, provisional, estimated, coverage_n, point_alpha = [], [], [], [], [], [], []

    # Confidence scaling for estimated points: a month with full available
    # weight renders close to solid opacity; a sparse month renders much
    # lighter, so visual weight tracks how much of the index was actually
    # available rather than asserting equal confidence everywhere. Floor
    # kept above 0 so even the thinnest months remain visible.
    MIN_ALPHA, MAX_ALPHA = 0.25, 0.85

    for idx in scored.index:
        row = scored.loc[idx]
        label = f"{MONTHS_ES[idx.month].capitalize()} {idx.year}"
        score_val = row["vulnerability_score"] if has_score_col else None

        # ── Full-coverage real point ──────────────────────────────────────
        if score_val is not None and pd.notna(score_val):
            v = round(float(score_val), 1)
            labels.append(label)
            values.append(v)
            if v >= HIGH_STRESS_THRESHOLD:
                colors.append("rgba(206,17,38,0.8)")
            elif v >= MODERATE_STRESS_THRESHOLD:
                colors.append("rgba(0,45,98,0.6)")
            else:
                colors.append("rgba(0,45,98,0.3)")
            provisional.append(bool(row["is_provisional"]) if has_prov_col else False)
            estimated.append(False)
            coverage_n.append(full_n)
            point_alpha.append(1.0)
            continue

        # ── Partial-coverage estimated point (display-only) ───────────────
        est = _renormalized_estimate(row)
        if est is None:
            continue  # fewer than MIN_ESTIMATE_COMPONENTS indicators -- skip
        score, weight_available, n_available = est
        v = round(score, 1)
        alpha = MIN_ALPHA + (MAX_ALPHA - MIN_ALPHA) * min(1.0, weight_available)
        labels.append(label)
        values.append(v)
        if v >= HIGH_STRESS_THRESHOLD:
            colors.append(f"rgba(206,17,38,{alpha:.2f})")
        elif v >= MODERATE_STRESS_THRESHOLD:
            colors.append(f"rgba(0,45,98,{alpha:.2f})")
        else:
            colors.append(f"rgba(0,45,98,{alpha*0.6:.2f})")
        provisional.append(False)
        estimated.append(True)
        coverage_n.append(n_available)
        point_alpha.append(round(alpha, 2))

    current = None
    if current_estimate is not None:
        date = current_estimate["date"]
        label = f"{MONTHS_ES[date.month].capitalize()} {date.year}"
        v = round(float(current_estimate["averaged_score"]), 1)
        color = ("rgba(206,17,38,0.8)" if v >= HIGH_STRESS_THRESHOLD else
                 "rgba(0,45,98,0.6)" if v >= MODERATE_STRESS_THRESHOLD else "rgba(0,45,98,0.3)")
        point = (v, color, False, True, current_estimate["components_real"], MAX_ALPHA)
        series = (values, colors, provisional, estimated, coverage_n, point_alpha)
        if label not in labels:
            current = len(labels)
            labels.append(label)
            for column, item in zip(series, point):
                column.append(item)
        elif estimated[labels.index(label)]:   # a confirmed score is never replaced
            current = labels.index(label)
            for column, item in zip(series, point):
                column[current] = item

    return json.dumps({
        "current": current,
        "labels": labels,
        "values": values,
        "colors": colors,
        "provisional": provisional,
        "estimated": estimated,
        "coverageN": coverage_n,
        "pointAlpha": point_alpha,
    })


# ── Context Cards Builder ──────────────────────────────────────────────────────

def get_sparkline_data(df, col, n=24):
    if df is None or df.empty or col not in df.columns:
        return "[]"
    vals = df[col].dropna().tail(n).tolist()
    return json.dumps([round(v, 2) for v in vals])


def _sparkline(df, col: str, label: str, n: int = 24) -> str:
    """Inline SVG trend line, so it also shows in print and without JavaScript."""
    values = json.loads(get_sparkline_data(df, col, n))
    if not values:
        return ""
    low, high = min(values), max(values)
    points = []
    for i, v in enumerate(values):
        x = 2 + i * 126 / max(1, len(values) - 1)
        y = 15 if high == low else 27 - (v - low) * 24 / (high - low)
        points.append((f"{x:.1f}", f"{y:.1f}"))
    path = " ".join(f"{x},{y}" for x, y in points)
    last_x, last_y = points[-1]
    return (f'<svg class="spark" viewBox="0 0 130 30" role="img" aria-label="Tendencia de {label}">'
            f'<polyline points="{path}"/><circle cx="{last_x}" cy="{last_y}" r="2.6"/></svg>')


def _month_year(date) -> str:
    return f"{MONTHS_ES[date.month].lower()} {date.year}"


def _context_line(label: str, value: str, spark: str = "", when: str = "") -> str:
    dated = f"<small>{when}</small>" if when else ""
    return f'<div class="line"><span>{label}{dated}</span><span class="val">{value}</span>{spark}</div>'


def _context_group(title: str, lines: list, stats: list, desc: str) -> str:
    stat_html = "".join(f"<span>{name}</span><b>{value}</b>" for name, value in stats)
    return (f'<div class="group"><h3>{title}</h3><div>{"".join(lines)}</div>'
            f'<details><summary>Ver detalle</summary><div class="stats">{stat_html}</div><p>{desc}</p></details></div>')


def build_context_cards(results: dict) -> str:
    groups = []
    gas            = results.get("gas", pd.DataFrame())
    tourism_spend  = results.get("tourism_spend", pd.DataFrame())
    tourism_fiscal = results.get("tourism_fiscal", pd.DataFrame())
    debt           = results.get("debt_detail", pd.DataFrame())

    # 1. Combustibles
    if not gas.empty:
        recent_gas = gas.dropna(subset=["gas_premium_dop"]).tail(13)
        if not recent_gas.empty:
            val_prem   = recent_gas["gas_premium_dop"].iloc[-1]
            val_reg    = recent_gas["gas_regular_dop"].iloc[-1]
            prem_delta = val_prem - recent_gas["gas_premium_dop"].iloc[-2] if len(recent_gas) >= 2 else 0
            reg_delta  = val_reg  - recent_gas["gas_regular_dop"].iloc[-2]  if len(recent_gas) >= 2 else 0
            prem_12m   = recent_gas["gas_premium_dop"].tail(12).mean()
            groups.append(_context_group(
                "Precios Combustibles (DOP)",
                [_context_line("Gasolina Premium", f"{val_prem:.1f}", _sparkline(gas, "gas_premium_dop", "Gasolina Premium"), when=_month_year(recent_gas.index[-1])),
                 _context_line("Gasolina Regular", f"{val_reg:.1f}", _sparkline(gas, "gas_regular_dop", "Gasolina Regular"), when=_month_year(recent_gas.index[-1]))],
                [("Var. mes anterior (Premium)", f"{prem_delta:+.1f} DOP"),
                 ("Var. mes anterior (Regular)", f"{reg_delta:+.1f} DOP"),
                 ("Promedio 12 meses (Premium)", f"{prem_12m:.1f} DOP")],
                "Precios de referencia fijados por el MICM. Impactan directamente los costos de transporte y logística, incidiendo transversalmente en los precios de la canasta básica y la inflación general."))

    # 2. Deuda Pública
    if not debt.empty:
        recent_debt = debt.dropna(subset=["debt_total_usd_mm"]).tail(6)
        if not recent_debt.empty:
            val_total   = recent_debt["debt_total_usd_mm"].iloc[-1]
            val_ext     = recent_debt["debt_external_usd_mm"].iloc[-1]
            val_int     = recent_debt["debt_internal_usd_mm"].iloc[-1]
            val_pct_gdp = recent_debt["debt_total_pct_gdp"].iloc[-1] * 100
            groups.append(_context_group(
                "Deuda Pública Consolidada",
                [_context_line("Total (USD mm)", f"${val_total:,.0f}M", _sparkline(debt, "debt_total_usd_mm", "deuda total", n=20), when=f"a {_month_year(recent_debt.index[-1])}"),
                 _context_line("Deuda Externa (USD mm)", f"${val_ext:,.0f}M", _sparkline(debt, "debt_external_usd_mm", "deuda externa", n=20), when=f"a {_month_year(recent_debt.index[-1])}")],
                [("Deuda Interna Neta", f"${val_int:,.0f}M"), ("Como % del PIB", f"{val_pct_gdp:.1f}%")],
                "Deuda consolidada del sector público dominicano. La deuda externa representa el principal componente y genera exposición al riesgo cambiario. Fuente: BCRD (trimestral)."))

    # 3. Turismo. No trend lines, by request: these lines showed no movement.
    if not tourism_spend.empty or not tourism_fiscal.empty:
        lines, stats = [], []
        if not tourism_spend.empty:
            recent_spend = tourism_spend.dropna(subset=["tourism_daily_spend_usd"]).tail(13)
            if not recent_spend.empty:
                val_spend   = recent_spend["tourism_daily_spend_usd"].iloc[-1]
                spend_delta = val_spend - recent_spend["tourism_daily_spend_usd"].iloc[-2] if len(recent_spend) >= 2 else 0
                end = recent_spend.index[-1]
                spend_when = f"promedio {end.year}" + ("" if end.month == 12 else f", hasta {MONTHS_ES[end.month].lower()}")
                lines.append(_context_line("Gasto Diario Promedio", f"${val_spend:.1f} USD", when=spend_when))
                stats.append(("Var. periodo anterior (Gasto USD)", f"{spend_delta:+.1f} USD"))
        if not tourism_fiscal.empty:
            recent_fisc = tourism_fiscal.dropna(subset=["tourism_fiscal_rdm"]).tail(13)
            if not recent_fisc.empty:
                val_fisc = recent_fisc["tourism_fiscal_rdm"].iloc[-1]
                fisc_12m = recent_fisc["tourism_fiscal_rdm"].tail(12).mean()
                lines.append(_context_line("Recaudación Fiscal", f"DOP {val_fisc:,.0f}M",
                                           when=f"a {_month_year(recent_fisc.index[-1])}"))
                stats.append(("Promedio 12 meses (Recaudación)", f"DOP {fisc_12m:,.0f}M"))
        if lines:
            groups.append(_context_group(
                "Sector Turismo", lines, stats,
                "El turismo es una de las principales fuentes de divisas de la República Dominicana. Su dinamismo estabiliza el tipo de cambio, aporta liquidez al sistema financiero nacional e impulsa industrias conectadas."))

    return "\n".join(groups)


# ── Indicator classification & cards ────────────────────────────────────────────

def count_indicator_statuses(scored: pd.DataFrame, score_date=None):
    """Count indicators in each status band by calling classify_indicator(),
    the project's single source of truth, so this can never disagree with the
    cards, the alerts, or the Excel sheets.

    When score_date is given (the same date build_alerts() scores off of),
    every indicator is read from that one row instead of each column's own
    latest available month -- otherwise a component with fresher data than
    the rest (e.g. UNRATE) can classify differently here than in the alerts
    list, which is always pinned to score_date."""
    stress = watch = normal = 0
    for col in VULNERABILITY_COMPONENTS:
        zscore_col = f"{col}_zscore"
        if col not in scored.columns:
            continue
        if score_date is not None and score_date in scored.index:
            row = scored.loc[score_date]
            if col not in row or zscore_col not in row or pd.isna(row[col]) or pd.isna(row[zscore_col]):
                continue
            value, zscore, as_of = row[col], row[zscore_col], score_date
        else:
            recent = scored[[col, zscore_col]].dropna().tail(1)
            if recent.empty:
                continue
            value, zscore, as_of = recent[col].iloc[0], recent[zscore_col].iloc[0], recent.index[0]
        mom = gas_mom_for(scored, as_of) if col == "gas_premium_dop" else None
        classification = classify_indicator(col, value, zscore, mom_delta=mom)
        if classification["is_stress"]:
            stress += 1
        elif classification["is_watch"]:
            watch += 1
        else:
            normal += 1
    return stress, watch, normal


def alert_sentence(col: str, value: float, zscore: float, classification: dict, mom=None) -> str:
    """Why an indicator is flagged. Uses the real comparison window (see
    compute_zscores) and names the fixed limit when that is what triggered."""
    years = "5 años" if col in ("ipc_yoy_pct", "dop_usd") else "3 años"
    direction = "por encima" if zscore > 0 else "por debajo"
    text = (f"{abs(zscore):.1f} desviaciones estándar {direction} de su promedio de {years} "
            f"(valor actual: {value:.2f})")
    if not classification["force_level"]:
        return text
    if col in LEVEL_THRESHOLDS:
        rule = LEVEL_THRESHOLDS[col]
        side = "más" if rule["direction"] == "over" else "menos"
        return f"{text}. En alerta por límite fijo: {rule['threshold']:g} o {side}."
    return (f"{text}. En alerta por límite fijo: cambió {mom:+.1f} DOP en un mes "
            f"(límite: {GAS_MOM_THRESHOLD_DOP:g} DOP).")


def build_indicator_cards(scored: pd.DataFrame, score_date=None) -> str:
    """Table rows for the indicator panel: flagged first, then by weight."""
    rows = []
    for col, (weight, direction) in VULNERABILITY_COMPONENTS.items():
        zscore_col = f"{col}_zscore"
        if col not in scored.columns: continue
        if score_date is not None and score_date in scored.index:
            row = scored.loc[score_date]
            if col not in row or zscore_col not in row or pd.isna(row[col]) or pd.isna(row[zscore_col]):
                continue
            value, zscore, as_of = row[col], row[zscore_col], score_date
        else:
            recent = scored[[col, zscore_col]].dropna().tail(1)
            if recent.empty: continue
            value, zscore, as_of = recent[col].iloc[0], recent[zscore_col].iloc[0], recent.index[0]
        es_label, es_desc = INDICATOR_DESCRIPTIONS_ES.get(col, (INDICATOR_LABELS.get(col, col), ""))
        mom = gas_mom_for(scored, as_of) if col == "gas_premium_dop" else None
        classification = classify_indicator(col, value, zscore, mom_delta=mom)
        is_stress, is_watch = classification["is_stress"], classification["is_watch"]
        if is_stress:   status_label, data_status = "ALERTA",     "stress"
        elif is_watch:  status_label, data_status = "VIGILANCIA", "watch"
        else:           status_label, data_status = "NORMAL",     "normal"
        if col in ["remesas_usd_mm", "reserves_usd_mm"]: value_str = f"USD {value:,.0f}M"
        elif col == "dop_usd": value_str = f"{value:.2f}"
        elif col in ["ipc_yoy_pct","sb_morosidad_pct","sb_solvencia_pct","UNRATE"]: value_str = f"{value:.2f}%"
        elif col == "UMCSENT": value_str = f"{value:.1f}"
        else: value_str = f"{value:.2f}"
        position = classification["contribution"] * 100
        col_history = scored.loc[:as_of, col].dropna().tail(3)
        if len(col_history) < 2:
            move = '<span class="move">Sin dato previo</span>'
        else:
            delta = col_history.iloc[-1] - col_history.iloc[-2]
            if delta == 0:
                move = '<span class="move">&#8211; sin cambio</span>'
            else:
                favorable = (delta > 0) == (direction == "negative")
                move = (f'<span class="move {"good" if favorable else "bad"}">{"&#8593;" if delta > 0 else "&#8595;"} '
                        f'{"favorable" if favorable else "desfavorable"}</span>')
        why = (f'<span class="why">{alert_sentence(col, value, zscore, classification, mom)}</span>'
               if is_stress or is_watch else "")
        rank = 0 if is_stress else (1 if is_watch else 2)
        rows.append((rank, -weight, f"""
        <tr class="row indicator-card {data_status}" data-status="{data_status}">
            <td class="name"><button type="button" aria-expanded="false" aria-controls="d-{col}">{es_label}</button>{why}</td>
            <td class="num val">{value_str}</td>
            <td>{move}</td>
            <td class="flagcell"><span class="flag {data_status}">{status_label}</span></td>
            <td class="stripcell"><div class="strip" role="img" aria-label="Posición {position:.0f} de 100 en presión"><span class="pos" style="width:{position:.1f}%"></span></div></td>
            <td class="num z">{zscore:+.2f}</td>
            <td class="num w">{weight*100:.0f}%</td>
        </tr>
        <tr class="detail" id="d-{col}" hidden><td colspan="7"><p>{es_desc}</p></td></tr>"""))
    return "\n".join(html for _, _, html in sorted(rows, key=lambda r: (r[0], r[1])))


# ── Full HTML ──────────────────────────────────────────────────────────────────

def build_html(results: dict) -> str:
    scored          = results.get("scored", pd.DataFrame())
    confirmed_score = results.get("current_score", 0) or 0
    confirmed_date  = results.get("score_date")

    # The hero shows the current in-progress calendar month (averaged from
    # this month's weekly pipeline runs) when one is available, falling
    # back to the last fully-confirmed month exactly as before this
    # feature existed if it isn't. See current_month_tracker.py /
    # build_vulnerability.estimate_current_month() for why this is
    # explicitly separate from the strict historical score.
    current_estimate = results.get("current_month_estimate")
    if current_estimate is not None:
        score          = current_estimate["averaged_score"]
        score_date     = current_estimate["date"]
        week_of_month  = current_estimate["week_of_month"]
        weeks_recorded = current_estimate["weeks_recorded"]
    else:
        score          = confirmed_score
        score_date     = confirmed_date
        week_of_month  = None
        weeks_recorded = 0

    # Trend: a genuine week-over-week comparison once this month has at
    # least two recorded weekly snapshots. On the first week of a new
    # month's estimate there is no prior week yet, so compare against the
    # last confirmed month instead -- and say so explicitly, rather than
    # mislabeling a vs-last-month comparison as "vs semana anterior".
    # Without an active estimate, fall back to the original month-over-
    # month comparison against confirmed history, unchanged.
    delta = None
    compare_label = "vs semana anterior"
    if current_estimate is not None:
        if weeks_recorded >= 2 and current_estimate.get("prior_week_score") is not None:
            delta = current_estimate["this_week_score"] - current_estimate["prior_week_score"]
        elif confirmed_date is not None:
            delta = current_estimate["this_week_score"] - confirmed_score
            compare_label = f"vs {MONTHS_ES[confirmed_date.month].capitalize()} confirmado"
    else:
        score_history = scored["vulnerability_score"].dropna().tail(2)
        if len(score_history) >= 2:
            delta = score - score_history.iloc[-2]
            compare_label = f"vs {MONTHS_ES[score_history.index[-2].month]}"

    if delta is None:
        trend_class, trend_text = "trend-neutral", "Dato base"
    elif delta > 0.05:
        trend_class, trend_text = "trend-bad", f"+{delta:.1f} pts {compare_label}"
    elif delta < -0.05:
        trend_class, trend_text = "trend-good", f"{delta:.1f} pts {compare_label}"
    else:
        trend_class, trend_text = "trend-neutral", f"Sin cambios {compare_label}"

    is_provisional = False
    if current_estimate is None and score_date is not None and "is_provisional" in scored.columns and score_date in scored.index:
        is_provisional = bool(scored.loc[score_date, "is_provisional"])

    status_key = "HIGH" if score >= HIGH_STRESS_THRESHOLD else ("MODERATE" if score >= MODERATE_STRESS_THRESHOLD else "LOW")
    status_desc = STATUS_TEXT_ES[status_key][1]
    status_name = {"HIGH": "Estrés alto", "MODERATE": "Estrés moderado", "LOW": "Condiciones normales"}[status_key]
    status_short = {"HIGH": "Alerta", "MODERATE": "Moderado", "LOW": "Normal"}[status_key]
    date_str = f"{MONTHS_ES[score_date.month].capitalize()} de {score_date.year}" if score_date else ""
    week_label = f" &middot; Semana {week_of_month}" if week_of_month else ""
    pin = max(0.0, min(100.0, float(score)))

    confirmed_str = (f"{MONTHS_ES[confirmed_date.month].capitalize()} de {confirmed_date.year}"
                     if confirmed_date is not None else "")

    briefing      = generate_briefing(results, scored)
    chart_data    = build_chart_data(scored, current_estimate).replace("<", "\\u003c")
    context_cards = build_context_cards(results)
    rows          = build_indicator_cards(scored, score_date=confirmed_date)

    stress_n, watch_n, normal_n = count_indicator_statuses(scored, score_date=confirmed_date)
    total_n = stress_n + watch_n + normal_n
    n_components = len(VULNERABILITY_COMPONENTS)

    # Headline sentence. A current-month estimate says so instead of quoting
    # alert counts, which belong to the last confirmed month.
    period = f"{date_str}{week_label}"
    if is_provisional:
        period += " &middot; Avance Estimado"
    elif current_estimate is not None:
        period += " &middot; Estimación"
    if current_estimate is not None:
        headline = f"{status_name} en {date_str.lower()}, según la estimación del mes en curso."
    else:
        words = ["ningún", "un", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce"]
        noun = "indicador" if stress_n <= 1 else "indicadores"
        headline = f"{status_name}, con {words[stress_n]} {noun} en alerta."

    trend_html = f'<span class="trend {trend_class}">{trend_text}</span>'
    if current_estimate is not None and confirmed_date is not None:
        trend_html += f" &middot; Confirmado {confirmed_str} &middot; {confirmed_score:.1f}/100"

    # The "Avance Estimado" and current-month disclosures are never dropped.
    notes = []
    if is_provisional:
        notes.append('<p class="note">* Gasto turístico proyectado. Se actualizará al publicarse el dato oficial del BCRD.</p>')
    if current_estimate is not None:
        notes.append('<p class="note">Estimación del mes en curso &mdash; promedio de las lecturas semanales registradas.</p>')

    table_when = f"Cifras de {confirmed_str.lower()}"
    if current_estimate is not None:
        table_when += ", el último mes confirmado."
    elif is_provisional:
        table_when += ", Avance Estimado."
    else:
        table_when += "."

    estimate_gap = (" El punto del mes en curso es la misma estimación de la portada."
                    if current_estimate is not None else "")

    hot = ' class="hot"' if stress_n else ""
    tally = "".join(
        f'<button type="button" data-jump="{key}"{css_class}><b>{n}</b> {label}</button>'
        for key, css_class, n, label in (("stress", hot, stress_n, "en alerta"), ("watch", "", watch_n, "en vigilancia"),
                                         ("normal", "", normal_n, "normales")))
    filters = "".join(
        f'<button type="button" data-filter="{key}" aria-pressed="{"true" if key == "all" else "false"}">{label} ({n})</button>'
        for key, label, n in (("all", "Todos", total_n), ("stress", "Alerta", stress_n), ("watch", "Vigilancia", watch_n), ("normal", "Normal", normal_n)))

    context_section = ""
    if context_cards:
        context_section = f"""
  <section class="sec" id="contexto">
    <div class="sec-head"><div><h2>Contexto Macroeconómico</h2><p class="when">Indicadores de apoyo que enriquecen la lectura del índice sin formar parte de su cálculo.</p></div></div>
    <div class="ctx">{context_cards}</div>
  </section>"""
    context_nav = '<a href="#contexto">Contexto</a>' if context_section else ""

    ipc_limit = LEVEL_THRESHOLDS["ipc_yoy_pct"]["threshold"]
    dop_limit = LEVEL_THRESHOLDS["dop_usd"]["threshold"]
    sentiment_limit = LEVEL_THRESHOLDS["UMCSENT"]["threshold"]

    styles = (TEMPLATE_DIR / "dashboard.css").read_text(encoding="utf-8")
    script = (TEMPLATE_DIR / "dashboard.js").read_text(encoding="utf-8")

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Informe semanal de vulnerabilidad económica de la República Dominicana — La Sociedad.">
<meta name="theme-color" content="#002D62">
<meta name="color-scheme" content="light dark">
<link rel="icon" type="image/png" href="https://cdn.prod.website-files.com/66019da45405261eac2c08e8/660d5e71b70a59f15069d753_Favicon-berlinblue.png">
<title>Economic Intelligence &#8212; La Sociedad</title>
<meta property="og:type" content="website">
<meta property="og:site_name" content="La Sociedad">
<meta property="og:title" content="DR Economic Intelligence · Índice de Vulnerabilidad Económica">
<meta property="og:description" content="Informe semanal automatizado de vulnerabilidad económica de la República Dominicana a partir de fuentes oficiales: BCRD, SB y FRED.">
<meta property="og:url" content="https://economic-intelligence.lasociedad.com.do/">
<meta property="og:locale" content="es_DO">
<meta name="twitter:card" content="summary">
<script>(function(){{try{{if(localStorage.getItem('dr-ei-theme')==='dark')document.documentElement.setAttribute('data-theme','dark');}}catch(e){{}}}})();</script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js" integrity="sha384-e6nUZLBkQ86NJ6TVVKAeSaK8jWa3NhkYWZFomE39AvDbQWeie9PlQqM3pmYW5d1g" crossorigin="anonymous"></script>
<script src="https://cdn.jsdelivr.net/npm/hammerjs@2.0.8/hammer.min.js" integrity="sha384-Cs3dgUx6+jDxxuqHvVH8Onpyj2LF1gKZurLDlhqzuJmUqVYMJ0THTWpxK5Z086Zm" crossorigin="anonymous"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-zoom@2.0.1/dist/chartjs-plugin-zoom.min.js" integrity="sha384-zPzbVRXfR492Sd5D+HydTYCxxgHAfgVO8KERbLlpeH5unsmbAEXrscGUUqLZG9BM" crossorigin="anonymous"></script>
<style>
{styles}</style>
<noscript><style>
.theme, .filters, .ranges, .up, .readout, .chart-box, .keys, .hint {{ display: none !important; }}
.name button::after {{ display: none; }}
tr.detail[hidden] {{ display: table-row !important; }}
@media screen and (max-width: 880px) {{ tr.detail[hidden] {{ display: block !important; }} }}
</style></noscript>
</head>
<body>
<a class="skip" href="#resultado">Saltar al contenido</a>

<header class="report-head" id="top">
  <div class="head-bg" aria-hidden="true">
    <video class="v-light" muted loop playsinline preload="none" src="{HERO_VIDEO_SRC}"></video>
    <video class="v-dark" muted loop playsinline preload="none" src="{HERO_VIDEO_DARK_SRC}"></video>
  </div>
  <div class="wrap">
    <a class="logo" href="https://www.lasociedad.com.do/" target="_blank" rel="noopener" aria-label="Sitio web de La Sociedad"></a>
    <dl class="fields">
      <div><dt>Informe</dt><dd>Vulnerabilidad económica, República Dominicana</dd></div>
      <div><dt>Período</dt><dd>{period}</dd></div>
    </dl>
  </div>
</header>

<div class="tabs">
  <div class="wrap">
    <nav id="nav" aria-label="Secciones del informe">
      <a href="#resultado">Resultado</a>
      <a href="#indicadores">Indicadores</a>
      <a href="#analisis">Análisis</a>
      <a href="#historial">Historial</a>
      {context_nav}
      <a href="#clima">Clima Social</a>
    </nav>
    <span class="mini" id="mini">{score:.1f} / 100 &middot; {status_short}</span>
    <button type="button" class="theme" id="theme" aria-label="Cambiar tema">
      <svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7z"/></svg>
      <svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.4M12 19.1v2.4M2.5 12h2.4M19.1 12h2.4M5.3 5.3 7 7M17 17l1.7 1.7M5.3 18.7 7 17M17 7l1.7-1.7"/></svg>
    </button>
  </div>
</div>

<main class="wrap">
  <section class="result" id="resultado">
    <div>
      <p class="kicker">Índice de Vulnerabilidad Económica</p>
      <h1><span class="score">{score:.1f} de 100.</span>{headline}</h1>
      <p class="explain">Mide la presión sobre la economía dominicana: más alto es peor. El punto neutro es 50, con los indicadores en su promedio de los últimos 3 a 5 años.</p>
      <p>{status_desc}</p>
      <p>{trend_html}</p>
      {"".join(notes)}
    </div>
    <div>
      <div class="ruler">
        <span class="pin-label" style="left:{pin:.1f}%">{score:.1f}</span>
        <div class="bar" role="img" aria-label="Puntuación {score:.1f} de 100">
          <span style="width:{MODERATE_STRESS_THRESHOLD:.1f}%;background:var(--band-normal)"></span><span style="width:{HIGH_STRESS_THRESHOLD - MODERATE_STRESS_THRESHOLD:.1f}%;background:var(--band-watch)"></span><span style="width:{100 - HIGH_STRESS_THRESHOLD:.1f}%;background:var(--band-alert)"></span>
        </div>
        <span class="pin" style="left:{pin:.1f}%"></span>
        <div class="scale"><span style="left:0">0 &middot; Normal</span><span style="right:{98.8 - MODERATE_STRESS_THRESHOLD:.1f}%">{MODERATE_STRESS_THRESHOLD:.1f}</span><span style="left:{HIGH_STRESS_THRESHOLD:.1f}%">{HIGH_STRESS_THRESHOLD:.1f} &middot; Alerta</span><span style="right:0">100</span></div>
        <div class="ends"><span>&#8592; Menos presión</span><span>Más presión &#8594;</span></div>
      </div>
      <div class="tally" id="tally" role="group" aria-label="Resumen de indicadores">{tally}</div>
    </div>
  </section>

  <section class="sec" id="indicadores">
    <div class="sec-head">
      <div><h2>Panel de indicadores</h2><p class="when">{table_when}</p></div>
      <div class="filters" id="filters" role="group" aria-label="Filtrar indicadores por estado">{filters}</div>
    </div>
    <table class="results">
      <thead><tr>
        <th scope="col">Indicador</th><th scope="col" class="num">Resultado</th><th scope="col">Frente al mes anterior</th>
        <th scope="col">Marca</th><th scope="col">Frente a su promedio (a la derecha, más presión)</th>
        <th scope="col" class="num">Z-score</th><th scope="col" class="num">Peso</th>
      </tr></thead>
      <tbody id="rows">{rows}</tbody>
    </table>
    <p class="empty" id="empty" hidden></p>
    <div class="legend">
      <p><b>Alerta.</b> Supera 1.5 desviaciones estándar de su promedio reciente en dirección de estrés, o cruza un límite fijo.</p>
      <p><b>Vigilancia.</b> Supera 0.75 desviaciones estándar en dirección de estrés, sin llegar a alerta. Requiere seguimiento.</p>
      <p><b>Normal.</b> Dentro de su rango habitual reciente. No representa riesgo inmediato.</p>
      <p class="wide"><b>Límites fijos.</b> También marcan alerta, sin importar su historia: inflación desde {ipc_limit:g}%, tasa de cambio desde {dop_limit:g}, confianza del consumidor de EE.UU. en {sentiment_limit:g} o menos, y un cambio de {GAS_MOM_THRESHOLD_DOP:g} DOP o más en un mes, al alza o a la baja, en la gasolina premium. En esos casos el indicador cuenta como presión máxima.</p>
      <p class="wide"><b>Gasto turístico:</b> es el promedio anual que publica el BCRD. El del año en curso es preliminar, puede revisarse y solo cubre los trimestres publicados. Los meses posteriores repiten la última cifra, hasta seis meses, y se marcan como Avance Estimado.</p>
      <p class="wide"><b>Z-score:</b> desviaciones estándar respecto al promedio reciente, que es el de los últimos 3 años (5 para inflación y tasa de cambio). La línea central de cada barra señala ese promedio. <b>Peso:</b> contribución porcentual del indicador al índice total.</p>
    </div>
  </section>

  <section class="sec" id="analisis">
    <div class="sec-head"><h2>Análisis semanal</h2></div>
    <div class="prose"><p>{briefing}</p></div>
  </section>

  <section class="sec" id="historial">
    <div class="sec-head">
      <div><h2>Historial completo del índice</h2></div>
      <div class="ranges" role="group" aria-label="Período del gráfico">
        <button type="button" data-range="12" aria-pressed="false">12 meses</button><button type="button" data-range="24" aria-pressed="false">24 meses</button><button type="button" data-range="36" aria-pressed="true">36 meses</button><button type="button" data-range="0" aria-pressed="false">Todo</button>
      </div>
    </div>
    <p class="readout" id="readout" aria-live="polite"></p>
    <noscript><p class="note">Active JavaScript para ver el gráfico del historial.</p></noscript>
    <div class="chart-box"><canvas id="chart" tabindex="0" role="img" aria-label="Historial mensual del índice, escala 0 a 100, con umbral de alerta en {HIGH_STRESS_THRESHOLD}. Use las flechas para recorrer los meses." data-moderate="{MODERATE_STRESS_THRESHOLD}" data-high="{HIGH_STRESS_THRESHOLD}" data-components="{n_components}"></canvas></div>
    <div class="keys"><span><i></i>Cifra completa</span><span><i class="prov"></i>Avance Estimado</span><span><i class="est"></i>Índice estimado (menos de {n_components} indicadores)</span></div>
    <p class="hint">Desplácese sobre el gráfico para acercar. Arrastre para moverse. Doble clic para restablecer.{estimate_gap}</p>
  </section>
{context_section}
</main>

<section class="wrap sec more" id="clima">
  <div class="sec-head"><h2>Más de La Sociedad</h2></div>
  <a class="clima" href="clima-social.html">
    <div class="txt">
      <strong>Clima Social Dominicano</strong>
      <span>The Trust Gap: confianza institucional, economía cotidiana y percepción ciudadana de la República Dominicana. Basado en 800 entrevistas realizadas en julio de 2026.</span>
      <span>Informe · Ola 8 · Julio 2026 · n=800 · Levantamiento julio 2026 · LS Consulting / La Sociedad</span>
    </div>
    <span class="go" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg></span>
  </a>
</section>

<footer>
  <div class="wrap foot">
    <a class="logo" href="https://www.lasociedad.com.do/" target="_blank" rel="noopener" aria-label="Sitio web de La Sociedad"></a>
    <p class="s1"><b>Fuentes:</b> Banco Central de la República Dominicana (BCRD)</p>
    <p class="legal"><a href="https://github.com/ianperaltahirujo/dr-economic-intelligence" target="_blank" rel="noopener">Ver código fuente</a> · Copyright &copy; 2026 La Sociedad SRL</p>
    <p class="s2">Superintendencia de Bancos (SB) · Reserva Federal de EE.UU. (FRED)</p>
  </div>
</footer>
<button type="button" class="up" id="up" aria-label="Volver arriba" title="Volver arriba"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 21V4M5 11l7-7 7 7"/></svg></button>

<script type="application/json" id="chart-data">{chart_data}</script>
<script>
{script}</script>
</body>
</html>"""


def write_site(results: dict, output_path: str = "docs/index.html") -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    html = build_html(results)
    path.write_text(html, encoding="utf-8")
    size_kb = path.stat().st_size / 1024
    print(f"  Site written: {path} ({size_kb:.1f} KB)")
    return path


if __name__ == "__main__":
    from pipeline.build_vulnerability import run_vulnerability_pipeline
    print("Running pipeline...\n")
    results = run_vulnerability_pipeline()
    output  = write_site(results)
    print(f"\nOpen: {output.resolve()}")