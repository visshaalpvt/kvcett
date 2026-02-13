"""
=============================================================================
  Burnout & Focus Guardian — 7-Day Trend Analyser
=============================================================================
  Purpose : Retrieve the last 7 days of check-in data for a user and
            compute trend indicators that reveal whether they are
            improving, stable, or deteriorating over the past week.

  Trends computed:
    • Per-metric 7-day average
    • Per-metric direction (improving ↗ / stable → / worsening ↘)
    • Overall burnout risk trend
    • Contextual alerts (e.g. "Sleep debt rising 3 days in a row")

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

from __future__ import annotations

from typing import Optional
from models.database import get_last_n_days


# ---------------------------------------------------------------------------
#  Metric keys that we track trends for
# ---------------------------------------------------------------------------
TRACKED_METRICS = [
    "sleep_debt_score",
    "overwork_index",
    "meeting_overload_ratio",
    "focus_fragmentation_score",
    "caffeine_overuse_index",
    "recovery_deficit_score",
    "burnout_risk_score",
]

# Human-readable labels
METRIC_LABELS = {
    "sleep_debt_score":          "Sleep Debt",
    "overwork_index":            "Overwork",
    "meeting_overload_ratio":    "Meeting Overload",
    "focus_fragmentation_score": "Focus Fragmentation",
    "caffeine_overuse_index":    "Caffeine Overuse",
    "recovery_deficit_score":    "Recovery Deficit",
    "burnout_risk_score":        "Burnout Risk",
}


# ---------------------------------------------------------------------------
#  Trend direction helpers
# ---------------------------------------------------------------------------

def _direction(values: list[float]) -> str:
    """Determine the trend direction from a list of metric values
    ordered **chronologically** (oldest → newest).

    Returns one of: '↗ worsening', '→ stable', '↘ improving'.
    (Higher scores = worse, so an uptrend is BAD.)
    """
    if len(values) < 2:
        return "→ stable (insufficient data)"

    # Simple linear slope via first-half vs second-half average
    mid = len(values) // 2
    first_half_avg = sum(values[:mid]) / max(len(values[:mid]), 1)
    second_half_avg = sum(values[mid:]) / max(len(values[mid:]), 1)
    delta = second_half_avg - first_half_avg

    if delta > 0.05:
        return "↗ worsening"
    elif delta < -0.05:
        return "↘ improving"
    else:
        return "→ stable"


def _consecutive_rise(values: list[float]) -> int:
    """Count how many consecutive days the metric has been rising
    (newest end of the list)."""
    streak = 0
    for i in range(len(values) - 1, 0, -1):
        if values[i] > values[i - 1] + 0.01:
            streak += 1
        else:
            break
    return streak


# ---------------------------------------------------------------------------
#  Main trend analysis function
# ---------------------------------------------------------------------------

def analyse_trends(user_id: str, days: int = 7) -> dict:
    """
    Analyse the last `days` check-ins for a user and return a structured
    trend report.

    Returns
    -------
    dict with keys:
        data_points  : int — number of days with data
        daily_records: list[dict] — raw + computed records (oldest → newest)
        metrics      : dict[str, MetricTrend] — per-metric analysis
        alerts       : list[str] — contextual warnings
        summary      : str — one-line overall assessment

    Each MetricTrend contains:
        label, values, average, latest, direction
    """
    records = get_last_n_days(user_id, n=days)

    # Records come newest-first; reverse to chronological order
    records = list(reversed(records))

    result: dict = {
        "data_points":   len(records),
        "daily_records": records,
        "metrics":       {},
        "alerts":        [],
        "summary":       "",
    }

    if not records:
        result["summary"] = "No check-in data available yet."
        return result

    # ── Per-metric analysis ───────────────────────────────────────
    for key in TRACKED_METRICS:
        values = [r[key] for r in records]
        avg = sum(values) / len(values)
        latest = values[-1]
        direction = _direction(values)
        streak = _consecutive_rise(values)

        result["metrics"][key] = {
            "label":     METRIC_LABELS.get(key, key),
            "values":    values,
            "average":   round(avg, 4),
            "latest":    latest,
            "direction": direction,
        }

        # Generate contextual alerts
        if streak >= 3:
            result["alerts"].append(
                f"⚠️  {METRIC_LABELS[key]} has been rising for "
                f"{streak} consecutive days."
            )
        if latest >= 0.75:
            result["alerts"].append(
                f"🔴  {METRIC_LABELS[key]} is critically high "
                f"({latest:.0%})."
            )
        elif latest >= 0.50:
            result["alerts"].append(
                f"🟡  {METRIC_LABELS[key]} is elevated ({latest:.0%})."
            )

    # ── Overall summary ───────────────────────────────────────────
    burnout_avg = result["metrics"]["burnout_risk_score"]["average"]
    burnout_dir = result["metrics"]["burnout_risk_score"]["direction"]

    if burnout_avg >= 0.65:
        result["summary"] = (
            f"🚨 HIGH BURNOUT RISK — 7-day average is {burnout_avg:.0%} "
            f"and {burnout_dir}. Immediate intervention recommended."
        )
    elif burnout_avg >= 0.40:
        result["summary"] = (
            f"⚠️ MODERATE BURNOUT RISK — 7-day average is {burnout_avg:.0%} "
            f"and {burnout_dir}. Monitor closely."
        )
    else:
        result["summary"] = (
            f"✅ LOW BURNOUT RISK — 7-day average is {burnout_avg:.0%} "
            f"and {burnout_dir}. Keep up the good habits!"
        )

    return result


# ---------------------------------------------------------------------------
#  Pretty-print utility (for CLI / demo use)
# ---------------------------------------------------------------------------

def print_trend_report(report: dict) -> None:
    """Print a human-readable trend report to the console."""
    print("\n" + "═" * 64)
    print("  📊  BURNOUT & FOCUS GUARDIAN — 7-DAY TREND REPORT")
    print("═" * 64)
    print(f"  Data points: {report['data_points']} day(s)\n")

    for key, m in report["metrics"].items():
        bar = "█" * int(m["latest"] * 20) + "░" * (20 - int(m["latest"] * 20))
        print(f"  {m['label']:.<30s} {m['latest']:5.0%}  [{bar}]  {m['direction']}")
        print(f"  {'':30s} avg: {m['average']:.0%}   vals: {[round(v,2) for v in m['values']]}")
        print()

    if report["alerts"]:
        print("  ─── Alerts ───────────────────────────────────────")
        for alert in report["alerts"]:
            print(f"    {alert}")
        print()

    print(f"  {report['summary']}")
    print("═" * 64 + "\n")
