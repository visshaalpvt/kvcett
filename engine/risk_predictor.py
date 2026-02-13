"""
=============================================================================
  Burnout & Focus Guardian — Risk Prediction & Analysis Engine
=============================================================================
  Purpose : Compute a 0-100 burnout risk score, detect acceleration
            patterns, forecast collapse probability via linear regression,
            and identify the primary root cause of burnout risk.

  ┌──────────────────────────────────────────────────────────────────────────┐
  │  Module Components                                                      │
  │  ──────────────────                                                     │
  │  1. BurnoutRiskScorer      – weighted 0-100 risk scoring model          │
  │  2. RiskClassifier         – Low / Moderate / High classification       │
  │  3. AccelerationDetector   – 3-day consecutive worsening detector       │
  │  4. CollapseForecaster     – 7-day linear regression + 5-7 day forecast │
  │  5. RootCauseAnalyser      – identifies top contributing factor(s)      │
  │  6. FullRiskAnalysis       – orchestrates all of the above              │
  └──────────────────────────────────────────────────────────────────────────┘

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

from __future__ import annotations

import math
from typing import Optional
from models.database import get_last_n_days


# ═══════════════════════════════════════════════════════════════════════════
#  CONSTANTS & CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════

# ---------------------------------------------------------------------------
#  Weight configuration for the burnout risk scoring formula
#  All weights sum to 1.0 — the formula produces a 0.0-1.0 value,
#  then scaled to 0-100 for human readability.
# ---------------------------------------------------------------------------
RISK_WEIGHTS = {
    "sleep_debt_score":          0.20,  # 20% — sleep is the #1 burnout driver
    "overwork_index":            0.18,  # 18% — chronic overwork is a strong signal
    "recovery_deficit_score":    0.17,  # 17% — poor recovery accelerates collapse
    "stress_penalty":            0.15,  # 15% — self-reported stress is highly valid
    "meeting_overload_ratio":    0.10,  # 10% — excessive meetings drain energy
    "focus_fragmentation_score": 0.08,  # 8%  — fragmented focus erodes engagement
    "caffeine_overuse_index":    0.05,  # 5%  — stimulant dependency is a red flag
    "mood_boost":               -0.07,  # -7% — good mood is protective (negative weight)
}
# net sum = 0.20+0.18+0.17+0.15+0.10+0.08+0.05+0.07 = 1.00

# Risk classification thresholds (0-100 scale)
RISK_THRESHOLDS = {
    "low":      (0,  40),   # 0-40  : manageable
    "moderate": (41, 65),   # 41-65 : needs attention
    "high":     (66, 100),  # 66-100: intervention required
}

# Human-readable labels for root cause reporting
FACTOR_LABELS = {
    "sleep_debt_score":          "Sleep Debt (insufficient / poor sleep)",
    "overwork_index":            "Overwork (excessive work hours)",
    "recovery_deficit_score":    "Recovery Deficit (no exercise, late screens)",
    "stress_penalty":            "High Stress Level",
    "meeting_overload_ratio":    "Meeting Overload (too many meetings)",
    "focus_fragmentation_score": "Focus Fragmentation (low deep work)",
    "caffeine_overuse_index":    "Caffeine Dependency (masking fatigue)",
    "mood_boost":                "Low Mood",
}


# ═══════════════════════════════════════════════════════════════════════════
#  1. BURNOUT RISK SCORER (0-100)
# ═══════════════════════════════════════════════════════════════════════════

def compute_risk_score_100(
    sleep_debt_score: float,
    overwork_index: float,
    meeting_overload_ratio: float,
    focus_fragmentation_score: float,
    caffeine_overuse_index: float,
    stress_level: int,
    mood: int,
    recovery_deficit_score: float,
) -> dict:
    """
    ╔══════════════════════════════════════════════════════════════════════╗
    ║  BURNOUT RISK SCORING FORMULA  (0 – 100 scale)                    ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║                                                                    ║
    ║  Risk = (w1 x sleep_debt)                                         ║
    ║       + (w2 x overwork)                                           ║
    ║       + (w3 x recovery_deficit)                                   ║
    ║       + (w4 x stress_penalty)                                     ║
    ║       + (w5 x meeting_overload)                                   ║
    ║       + (w6 x focus_fragmentation)                                ║
    ║       + (w7 x caffeine_overuse)                                   ║
    ║       - (w8 x mood_boost)          <-- protective factor          ║
    ║                                                                    ║
    ║  Each input is already normalised to 0.0-1.0.                     ║
    ║  stress_penalty and mood_boost are derived from raw 1-5 values.   ║
    ║  Final score is clamped to [0, 100].                              ║
    ╚══════════════════════════════════════════════════════════════════════╝

    Returns a dict with:
        risk_score       : float (0-100)
        risk_class       : str ("Low" / "Moderate" / "High")
        factor_breakdown : dict mapping each factor to its weighted
                           contribution (useful for root cause analysis)
    """

    # ── Transform raw mood/stress to 0-1 penalty/boost ────────────
    #  stress_penalty : 0.0 when stress=1 (relaxed) → 1.0 when stress=5
    #  mood_boost     : 0.0 when mood=1 (terrible)  → 1.0 when mood=5
    stress_penalty = (stress_level - 1) / 4.0
    mood_boost     = (mood - 1) / 4.0   # higher mood = more protective

    # ── Build factor values dict ──────────────────────────────────
    factor_values = {
        "sleep_debt_score":          sleep_debt_score,
        "overwork_index":            overwork_index,
        "recovery_deficit_score":    recovery_deficit_score,
        "stress_penalty":            stress_penalty,
        "meeting_overload_ratio":    meeting_overload_ratio,
        "focus_fragmentation_score": focus_fragmentation_score,
        "caffeine_overuse_index":    caffeine_overuse_index,
        "mood_boost":                mood_boost,
    }

    # ── Compute weighted contributions ────────────────────────────
    factor_contributions = {}
    raw_score = 0.0

    for factor, value in factor_values.items():
        weight = RISK_WEIGHTS[factor]
        contribution = weight * value
        raw_score += contribution
        # Store absolute contribution for root cause analysis
        factor_contributions[factor] = {
            "value":        round(value, 4),
            "weight":       weight,
            "contribution": round(abs(contribution), 4),
            "label":        FACTOR_LABELS[factor],
            "is_protective": weight < 0,
        }

    # ── Scale to 0-100 and clamp ──────────────────────────────────
    risk_score = round(max(0.0, min(100.0, raw_score * 100.0)), 1)

    # ── Classify ──────────────────────────────────────────────────
    risk_class = classify_risk(risk_score)

    return {
        "risk_score":        risk_score,
        "risk_class":        risk_class,
        "factor_breakdown":  factor_contributions,
    }


# ═══════════════════════════════════════════════════════════════════════════
#  2. RISK CLASSIFICATION
# ═══════════════════════════════════════════════════════════════════════════

def classify_risk(score: float) -> str:
    """
    ╔══════════════════════════════════════════════════════════════════════╗
    ║  RISK CLASSIFICATION                                              ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║   0 – 40   →  "Low"       (green zone, sustainable)              ║
    ║  41 – 65   →  "Moderate"  (yellow zone, needs attention)         ║
    ║  66 – 100  →  "High"      (red zone, intervention required)      ║
    ╚══════════════════════════════════════════════════════════════════════╝
    """
    if score <= 40:
        return "Low"
    elif score <= 65:
        return "Moderate"
    else:
        return "High"


def get_risk_emoji(risk_class: str) -> str:
    """Return a status indicator for the risk class."""
    return {"Low": "[OK]", "Moderate": "[!!]", "High": "[XX]"}.get(risk_class, "[??]")


# ═══════════════════════════════════════════════════════════════════════════
#  3. BURNOUT ACCELERATION DETECTION
# ═══════════════════════════════════════════════════════════════════════════

def detect_acceleration(records: list[dict]) -> dict:
    """
    ╔══════════════════════════════════════════════════════════════════════╗
    ║  BURNOUT ACCELERATION DETECTOR                                    ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║                                                                    ║
    ║  Acceleration = TRUE when ALL of these hold simultaneously:       ║
    ║                                                                    ║
    ║  1. Risk score has been INCREASING for >= 3 consecutive days      ║
    ║  2. Sleep hours have been DECREASING for >= 3 consecutive days    ║
    ║  3. Work hours have been INCREASING for >= 3 consecutive days     ║
    ║                                                                    ║
    ║  This triple-condition catches the dangerous "spiral":            ║
    ║    more work → less sleep → higher risk → even more work → ...   ║
    ║                                                                    ║
    ║  We also compute:                                                 ║
    ║  - acceleration_rate : average daily increase in risk score       ║
    ║  - days_to_critical  : estimated days until score hits 66 (High)  ║
    ╚══════════════════════════════════════════════════════════════════════╝

    Parameters
    ----------
    records : list[dict]
        Check-in records in **chronological** order (oldest first).
        Must contain at least 'burnout_risk_score', 'sleep_hours',
        and 'work_hours' keys.

    Returns
    -------
    dict with:
        acceleration_detected : bool
        risk_streak           : int (consecutive days risk rising)
        sleep_streak          : int (consecutive days sleep dropping)
        work_streak           : int (consecutive days work rising)
        acceleration_rate     : float (avg daily risk increase, 0-100 scale)
        days_to_critical      : Optional[int] (estimated days to reach 66)
        details               : str (human-readable explanation)
    """

    if len(records) < 3:
        return {
            "acceleration_detected": False,
            "risk_streak":           0,
            "sleep_streak":          0,
            "work_streak":           0,
            "acceleration_rate":     0.0,
            "days_to_critical":      None,
            "details":               "Insufficient data (need >= 3 days).",
        }

    # ── Count consecutive rising/falling streaks from the END ─────
    risk_scores  = [r["burnout_risk_score"] for r in records]
    sleep_values = [r["sleep_hours"] for r in records]
    work_values  = [r["work_hours"] for r in records]

    risk_streak  = _count_consecutive_rising(risk_scores)
    sleep_streak = _count_consecutive_falling(sleep_values)
    work_streak  = _count_consecutive_rising(work_values)

    acceleration = (risk_streak >= 3 and sleep_streak >= 3 and work_streak >= 3)

    # ── Compute acceleration rate ─────────────────────────────────
    # Use the last 3+ days of risk scores to find average daily change
    lookback = max(3, risk_streak) if risk_streak >= 3 else 3
    recent_risks = risk_scores[-lookback:]
    daily_changes = [
        (recent_risks[i] - recent_risks[i - 1]) * 100
        for i in range(1, len(recent_risks))
    ]
    acceleration_rate = round(sum(daily_changes) / len(daily_changes), 2) if daily_changes else 0.0

    # ── Estimate days to critical (66 threshold) ──────────────────
    days_to_critical = None
    current_risk = risk_scores[-1] * 100  # convert to 0-100
    if acceleration_rate > 0 and current_risk < 66:
        days_to_critical = math.ceil((66 - current_risk) / acceleration_rate)
    elif current_risk >= 66:
        days_to_critical = 0  # already critical

    # ── Human-readable details ────────────────────────────────────
    if acceleration:
        details = (
            f"ACCELERATION DETECTED: Risk has risen {risk_streak} days in a row "
            f"(+{acceleration_rate:.1f}/day), sleep has dropped {sleep_streak} consecutive "
            f"days, and work hours have risen {work_streak} consecutive days. "
            f"This is a dangerous burnout spiral pattern."
        )
        if days_to_critical is not None and days_to_critical > 0:
            details += f" At this rate, critical burnout risk (66+) is estimated in {days_to_critical} day(s)."
    else:
        details = "No acceleration pattern detected."
        if risk_streak >= 2:
            details += f" (Note: risk has been rising for {risk_streak} day(s) — watch closely.)"

    return {
        "acceleration_detected": acceleration,
        "risk_streak":           risk_streak,
        "sleep_streak":          sleep_streak,
        "work_streak":           work_streak,
        "acceleration_rate":     acceleration_rate,
        "days_to_critical":      days_to_critical,
        "details":               details,
    }


def _count_consecutive_rising(values: list[float]) -> int:
    """Count consecutive days the value has been RISING, working backwards
    from the most recent entry."""
    streak = 0
    for i in range(len(values) - 1, 0, -1):
        if values[i] > values[i - 1] + 0.001:  # small epsilon for float
            streak += 1
        else:
            break
    return streak


def _count_consecutive_falling(values: list[float]) -> int:
    """Count consecutive days the value has been FALLING, working backwards
    from the most recent entry."""
    streak = 0
    for i in range(len(values) - 1, 0, -1):
        if values[i] < values[i - 1] - 0.001:
            streak += 1
        else:
            break
    return streak


# ═══════════════════════════════════════════════════════════════════════════
#  4. COLLAPSE FORECASTER (Linear Regression)
# ═══════════════════════════════════════════════════════════════════════════

def forecast_collapse(records: list[dict], forecast_days: int = 7) -> dict:
    """
    ╔══════════════════════════════════════════════════════════════════════╗
    ║  7-DAY COLLAPSE FORECASTER                                        ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║                                                                    ║
    ║  Uses simple linear regression on the last 7 days of burnout      ║
    ║  risk scores to predict the next 5-7 days.                        ║
    ║                                                                    ║
    ║  Method:                                                          ║
    ║    - X = day index (0, 1, 2, ..., n-1)                            ║
    ║    - Y = burnout_risk_score (0.0-1.0)                             ║
    ║    - Fit:  Y = slope * X + intercept                              ║
    ║    - Predict Y for X = n, n+1, ..., n+forecast_days-1             ║
    ║                                                                    ║
    ║  Collapse Probability:                                            ║
    ║    = max predicted risk score over forecast window, clamped 0-1   ║
    ║    Interpretation:                                                ║
    ║      0.0-0.3  : low chance of collapse                            ║
    ║      0.3-0.6  : moderate chance                                   ║
    ║      0.6-1.0  : high chance — imminent burnout collapse           ║
    ╚══════════════════════════════════════════════════════════════════════╝

    Parameters
    ----------
    records : list[dict]
        Check-in records in **chronological** order (oldest first).
    forecast_days : int
        Number of days to forecast ahead (default 7).

    Returns
    -------
    dict with:
        slope              : float (daily risk change rate)
        intercept          : float
        r_squared          : float (goodness of fit, 0-1)
        predicted_scores   : list[float] (forecasted risk for each future day)
        collapse_probability : float (0.0-1.0)
        peak_risk_day      : int (which forecast day has the highest risk)
        trend_direction    : str ("rising", "stable", "declining")
        details            : str
    """

    if len(records) < 3:
        return {
            "slope":                0.0,
            "intercept":            0.0,
            "r_squared":            0.0,
            "predicted_scores":     [],
            "collapse_probability": 0.0,
            "peak_risk_day":        0,
            "trend_direction":      "unknown",
            "details":              "Insufficient data (need >= 3 days).",
        }

    # ── Extract risk scores ───────────────────────────────────────
    risk_scores = [r["burnout_risk_score"] for r in records]
    n = len(risk_scores)

    # ── Simple Linear Regression (OLS) ────────────────────────────
    # Using the normal equations to avoid external dependencies.
    # X = [0, 1, 2, ..., n-1],  Y = risk_scores
    x_vals = list(range(n))
    slope, intercept = _linear_regression(x_vals, risk_scores)

    # ── R-squared (coefficient of determination) ──────────────────
    y_mean = sum(risk_scores) / n
    ss_tot = sum((y - y_mean) ** 2 for y in risk_scores)
    ss_res = sum((y - (slope * x + intercept)) ** 2 for x, y in zip(x_vals, risk_scores))
    r_squared = round(1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0, 4)

    # ── Forecast next `forecast_days` days ────────────────────────
    predicted = []
    for day_offset in range(1, forecast_days + 1):
        future_x = n - 1 + day_offset
        pred_y = slope * future_x + intercept
        predicted.append(round(max(0.0, min(1.0, pred_y)), 4))

    # ── Collapse probability ──────────────────────────────────────
    # = highest predicted risk in the forecast window
    collapse_probability = round(max(predicted) if predicted else 0.0, 4)

    # ── Peak risk day ─────────────────────────────────────────────
    peak_risk_day = (predicted.index(max(predicted)) + 1) if predicted else 0

    # ── Trend direction ───────────────────────────────────────────
    if slope > 0.01:
        trend_direction = "rising"
    elif slope < -0.01:
        trend_direction = "declining"
    else:
        trend_direction = "stable"

    # ── Human-readable summary ────────────────────────────────────
    current_risk_100 = round(risk_scores[-1] * 100, 1)
    peak_pred_100 = round(collapse_probability * 100, 1)

    if collapse_probability >= 0.66:
        severity = "CRITICAL"
        advice = "Immediate intervention required to prevent burnout collapse."
    elif collapse_probability >= 0.40:
        severity = "ELEVATED"
        advice = "Proactive measures recommended — reduce workload and improve recovery."
    else:
        severity = "MANAGEABLE"
        advice = "Continue current habits; no immediate action required."

    details = (
        f"Linear regression on {n} data points: Y = {slope:.4f}*X + {intercept:.4f} "
        f"(R^2 = {r_squared:.3f}). "
        f"Current risk: {current_risk_100}%. "
        f"Forecast peak: {peak_pred_100}% on day +{peak_risk_day}. "
        f"Trend: {trend_direction}. "
        f"Severity: {severity}. {advice}"
    )

    return {
        "slope":                round(slope, 6),
        "intercept":            round(intercept, 4),
        "r_squared":            r_squared,
        "predicted_scores":     predicted,
        "collapse_probability": collapse_probability,
        "peak_risk_day":        peak_risk_day,
        "trend_direction":      trend_direction,
        "details":              details,
    }


def _linear_regression(x: list[float], y: list[float]) -> tuple[float, float]:
    """
    Simple Ordinary Least Squares (OLS) linear regression.

    Returns (slope, intercept) for the best-fit line Y = slope*X + intercept.

    Implemented from scratch — no external dependencies (NumPy, scipy, etc).
    Uses the closed-form normal equations:
        slope     = (n*sum(xy) - sum(x)*sum(y)) / (n*sum(x^2) - sum(x)^2)
        intercept = (sum(y) - slope*sum(x)) / n
    """
    n = len(x)
    if n == 0:
        return 0.0, 0.0

    sum_x  = sum(x)
    sum_y  = sum(y)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y))
    sum_x2 = sum(xi ** 2 for xi in x)

    denominator = n * sum_x2 - sum_x ** 2
    if denominator == 0:
        return 0.0, sum_y / n if n > 0 else 0.0

    slope     = (n * sum_xy - sum_x * sum_y) / denominator
    intercept = (sum_y - slope * sum_x) / n
    return slope, intercept


# ═══════════════════════════════════════════════════════════════════════════
#  5. ROOT CAUSE ANALYSER
# ═══════════════════════════════════════════════════════════════════════════

def identify_root_causes(factor_breakdown: dict, top_n: int = 3) -> list[dict]:
    """
    ╔══════════════════════════════════════════════════════════════════════╗
    ║  ROOT CAUSE ANALYSER                                              ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║  Rank all contributing factors by their weighted contribution     ║
    ║  and return the top N root causes.                                ║
    ║                                                                    ║
    ║  For each factor we report:                                       ║
    ║    - rank (1 = highest contributor)                                ║
    ║    - label (human-readable name)                                  ║
    ║    - raw value (0.0-1.0)                                          ║
    ║    - contribution (weighted impact on final score)                ║
    ║    - percentage (how much of total risk this factor accounts for) ║
    ║    - recommendation (specific actionable advice)                  ║
    ╚══════════════════════════════════════════════════════════════════════╝
    """

    # Filter out protective factors for root cause ranking
    risk_factors = {
        k: v for k, v in factor_breakdown.items()
        if not v.get("is_protective", False)
    }

    # Sort by contribution (descending)
    ranked = sorted(
        risk_factors.items(),
        key=lambda item: item[1]["contribution"],
        reverse=True,
    )

    total_contribution = sum(v["contribution"] for v in risk_factors.values())

    results = []
    for rank, (key, data) in enumerate(ranked[:top_n], start=1):
        pct = round((data["contribution"] / total_contribution * 100) if total_contribution > 0 else 0, 1)
        results.append({
            "rank":           rank,
            "factor":         key,
            "label":          data["label"],
            "value":          data["value"],
            "contribution":   data["contribution"],
            "percentage":     pct,
            "recommendation": _get_recommendation(key, data["value"]),
        })

    return results


def _get_recommendation(factor: str, value: float) -> str:
    """Return contextual, actionable advice based on the factor and its severity."""

    recommendations = {
        "sleep_debt_score": {
            "mild":   "Try to get at least 7 hours of sleep tonight. Avoid screens 1 hour before bed.",
            "severe": "Your sleep deficit is critical. Prioritise 8+ hours tonight. Consider a power nap. Avoid caffeine after 2 PM.",
        },
        "overwork_index": {
            "mild":   "You're working slightly over sustainable limits. Try to wrap up by your target end time.",
            "severe": "You're significantly overworking. Set a hard stop time and delegate where possible. Overwork has diminishing returns.",
        },
        "recovery_deficit_score": {
            "mild":   "Add a short walk or stretching session. Reduce screen time after 10 PM.",
            "severe": "Your recovery capacity is critically low. Exercise, proper sleep, and screen-free evenings are non-negotiable.",
        },
        "stress_penalty": {
            "mild":   "Practice 5 minutes of deep breathing or mindfulness between tasks.",
            "severe": "Your stress is at dangerous levels. Take a break now. Consider talking to someone. Box breathing: 4-4-4-4.",
        },
        "meeting_overload_ratio": {
            "mild":   "Block 2 hours of uninterrupted focus time on your calendar tomorrow.",
            "severe": "More than half your day is meetings. Audit and decline non-essential meetings. Protect your maker time.",
        },
        "focus_fragmentation_score": {
            "mild":   "Try batching meetings into one half of the day to create focus blocks.",
            "severe": "Your deep work time is critically low. Block 3-4 hours of uninterrupted focus. Turn off notifications.",
        },
        "caffeine_overuse_index": {
            "mild":   "You're relying on caffeine more than usual. Try replacing afternoon coffee with water or herbal tea.",
            "severe": "High caffeine intake signals you're masking fatigue. Address the root tiredness instead of consuming more stimulants.",
        },
    }

    severity = "severe" if value >= 0.6 else "mild"
    return recommendations.get(factor, {}).get(severity, "Monitor this metric and take corrective action.")


# ═══════════════════════════════════════════════════════════════════════════
#  6. FULL RISK ANALYSIS (Orchestrator)
# ═══════════════════════════════════════════════════════════════════════════

def run_full_risk_analysis(user_id: str) -> dict:
    """
    ╔══════════════════════════════════════════════════════════════════════╗
    ║  FULL RISK ANALYSIS PIPELINE                                      ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║  Orchestrates all 5 components:                                   ║
    ║    1. Fetch last 7 days of data                                   ║
    ║    2. Compute today's risk score (0-100)                          ║
    ║    3. Classify risk level                                         ║
    ║    4. Detect acceleration patterns                                ║
    ║    5. Forecast 7-day collapse probability                         ║
    ║    6. Identify primary root cause(s)                              ║
    ╚══════════════════════════════════════════════════════════════════════╝
    """

    # ── Fetch data ────────────────────────────────────────────────
    records = get_last_n_days(user_id, n=7)
    records = list(reversed(records))  # chronological order

    if not records:
        return {
            "status":  "no_data",
            "message": "No check-in data found. Complete a daily check-in first.",
        }

    latest = records[-1]

    # ── 1. Risk Score (0-100) ─────────────────────────────────────
    risk_result = compute_risk_score_100(
        sleep_debt_score=latest["sleep_debt_score"],
        overwork_index=latest["overwork_index"],
        meeting_overload_ratio=latest["meeting_overload_ratio"],
        focus_fragmentation_score=latest["focus_fragmentation_score"],
        caffeine_overuse_index=latest["caffeine_overuse_index"],
        stress_level=latest["stress_level"],
        mood=latest["mood"],
        recovery_deficit_score=latest["recovery_deficit_score"],
    )

    # ── 2. Acceleration Detection ─────────────────────────────────
    acceleration = detect_acceleration(records)

    # ── 3. Collapse Forecast ──────────────────────────────────────
    forecast = forecast_collapse(records, forecast_days=7)

    # ── 4. Root Cause Analysis ────────────────────────────────────
    root_causes = identify_root_causes(risk_result["factor_breakdown"], top_n=3)

    # ── 5. Assemble final report ──────────────────────────────────
    return {
        "status":         "complete",
        "user_id":        user_id,
        "date":           latest["checkin_date"],
        "data_points":    len(records),

        # Risk Assessment
        "risk_score":     risk_result["risk_score"],
        "risk_class":     risk_result["risk_class"],
        "risk_indicator": get_risk_emoji(risk_result["risk_class"]),
        "factor_breakdown": risk_result["factor_breakdown"],

        # Acceleration
        "acceleration":   acceleration,

        # Forecast
        "forecast":       forecast,

        # Root Causes
        "root_causes":    root_causes,
    }


# ═══════════════════════════════════════════════════════════════════════════
#  PRETTY PRINTER (CLI / Demo)
# ═══════════════════════════════════════════════════════════════════════════

def print_risk_analysis(report: dict) -> None:
    """Print a comprehensive, human-readable risk analysis report."""

    if report.get("status") == "no_data":
        print(f"\n  {report['message']}")
        return

    print("")
    print("=" * 72)
    print("  BURNOUT & FOCUS GUARDIAN -- RISK PREDICTION & ANALYSIS REPORT")
    print("=" * 72)
    print(f"  User: {report['user_id']}  |  Date: {report['date']}  |  Data: {report['data_points']} day(s)")

    # ── Risk Score ────────────────────────────────────────────────
    score = report["risk_score"]
    risk_class = report["risk_class"]
    indicator = report["risk_indicator"]
    bar_len = int(score / 100 * 40)
    bar = "#" * bar_len + "." * (40 - bar_len)

    print("")
    print("  --- BURNOUT RISK SCORE ---")
    print(f"  {indicator}  {score}/100  ({risk_class})")
    print(f"  [{bar}]")

    # ── Factor Breakdown ──────────────────────────────────────────
    print("")
    print("  --- FACTOR BREAKDOWN ---")
    print(f"  {'Factor':<40s} {'Value':>6s}  {'Weight':>7s}  {'Impact':>7s}")
    print(f"  {'-'*40} {'-'*6}  {'-'*7}  {'-'*7}")
    for key, data in report["factor_breakdown"].items():
        prefix = "(-)" if data["is_protective"] else "(+)"
        print(f"  {prefix} {data['label']:<37s} {data['value']:5.0%}  "
              f"{data['weight']:>+6.0%}  {data['contribution']:6.1%}")

    # ── Root Causes ───────────────────────────────────────────────
    print("")
    print("  --- TOP ROOT CAUSES ---")
    for rc in report["root_causes"]:
        print(f"  #{rc['rank']}  {rc['label']}")
        print(f"      Value: {rc['value']:.0%}  |  Impact: {rc['percentage']}% of total risk")
        print(f"      >> {rc['recommendation']}")
        print()

    # ── Acceleration ──────────────────────────────────────────────
    accel = report["acceleration"]
    print("  --- ACCELERATION DETECTION ---")
    status = "YES - DETECTED" if accel["acceleration_detected"] else "No"
    print(f"  Acceleration: {status}")
    print(f"  Risk rising streak:  {accel['risk_streak']} day(s)")
    print(f"  Sleep falling streak: {accel['sleep_streak']} day(s)")
    print(f"  Work rising streak:  {accel['work_streak']} day(s)")
    if accel["acceleration_rate"] != 0:
        print(f"  Acceleration rate:   {accel['acceleration_rate']:+.1f} points/day")
    if accel["days_to_critical"] is not None:
        if accel["days_to_critical"] == 0:
            print(f"  Days to critical:    ALREADY CRITICAL")
        else:
            print(f"  Days to critical:    ~{accel['days_to_critical']} day(s)")
    print(f"  Detail: {accel['details']}")

    # ── Forecast ──────────────────────────────────────────────────
    fc = report["forecast"]
    print("")
    print("  --- 7-DAY COLLAPSE FORECAST ---")
    print(f"  Model: Y = {fc['slope']:.4f}*X + {fc['intercept']:.4f}  (R^2 = {fc['r_squared']:.3f})")
    print(f"  Trend: {fc['trend_direction']}")
    print(f"  Collapse probability: {fc['collapse_probability']:.0%}")
    print(f"  Forecast window:")
    for i, pred in enumerate(fc["predicted_scores"], start=1):
        pred_100 = round(pred * 100, 1)
        bar_f = "#" * int(pred * 20) + "." * (20 - int(pred * 20))
        marker = " <<< PEAK" if i == fc["peak_risk_day"] else ""
        print(f"    Day +{i}: {pred_100:5.1f}%  [{bar_f}]{marker}")
    print(f"  {fc['details']}")

    print("")
    print("=" * 72)
