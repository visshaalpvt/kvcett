"""
=============================================================================
  Burnout & Focus Guardian — Derived Metrics Engine
=============================================================================
  Purpose : Compute six intelligent derived metrics from raw daily check-in
            data, plus a composite burnout risk score.

  Each metric is normalised to a 0.0 – 1.0 scale so they can be compared
  side-by-side and aggregated into a single burnout risk score.

  ┌──────────────────────────────┬────────────────────────────────────────────┐
  │  Metric                      │  What it captures                         │
  ├──────────────────────────────┼────────────────────────────────────────────┤
  │ sleep_debt_score             │ Chronic under-sleeping (< 7 h)            │
  │ overwork_index               │ Working beyond sustainable hours (> 9 h)  │
  │ meeting_overload_ratio       │ Proportion of work spent in meetings      │
  │ focus_fragmentation_score    │ Inability to do deep work                 │
  │ caffeine_overuse_index       │ Excess stimulant reliance (> 3 cups)      │
  │ recovery_deficit_score       │ Poor sleep + no exercise + late screens   │
  └──────────────────────────────┴────────────────────────────────────────────┘

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
#  Individual metric formulas
# ---------------------------------------------------------------------------

def compute_sleep_debt_score(sleep_hours: float, sleep_quality: int) -> float:
    """
    ╔══════════════════════════════════════════════════════════════════╗
    ║  SLEEP DEBT SCORE                                              ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  Ideal threshold : 7 hours                                     ║
    ║  Formula         : base_debt = (7 - sleep_hours) / 3           ║
    ║                    quality_penalty = (5 - sleep_quality) / 4    ║
    ║                    score = 0.6 × base_debt + 0.4 × quality     ║
    ║  Range           : 0.0 (well-rested) → 1.0 (severe debt)      ║
    ╚══════════════════════════════════════════════════════════════════╝

    Why?
    - Under 7 h sleep increases cognitive impairment proportionally.
    - Sleep quality matters: 7 h of broken sleep ≠ 7 h of deep sleep.
    - We blend quantity (60 %) and quality (40 %) into one score.
    """
    # Quantity debt: 0 when ≥ 7 h, up to 1.0 when ≤ 4 h
    base_debt = max(0.0, (7.0 - sleep_hours) / 3.0)

    # Quality penalty: 0 when quality = 5, up to 1.0 when quality = 1
    quality_penalty = (5 - sleep_quality) / 4.0

    score = 0.6 * base_debt + 0.4 * quality_penalty
    return round(min(1.0, max(0.0, score)), 4)


def compute_overwork_index(work_hours: float) -> float:
    """
    ╔══════════════════════════════════════════════════════════════════╗
    ║  OVERWORK INDEX                                                ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  Sustainable cap : 9 hours / day                               ║
    ║  Formula         : (work_hours - 9) / 5                        ║
    ║  Range           : 0.0 (normal) → 1.0 (14-hour day)           ║
    ╚══════════════════════════════════════════════════════════════════╝

    Why?
    - Research shows that productivity drops sharply after 9 h.
    - Each extra hour carries increasing burnout risk.
    """
    if work_hours <= 9:
        return 0.0
    score = (work_hours - 9.0) / 5.0   # 5 h headroom (9→14)
    return round(min(1.0, max(0.0, score)), 4)


def compute_meeting_overload_ratio(meeting_hours: float,
                                    work_hours: float) -> float:
    """
    ╔══════════════════════════════════════════════════════════════════╗
    ║  MEETING OVERLOAD RATIO                                        ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  Formula : meeting_hours / work_hours                          ║
    ║  Range   : 0.0 (no meetings) → 1.0 (all meetings)             ║
    ╚══════════════════════════════════════════════════════════════════╝

    Why?
    - When > 50 % of the day is meetings, makers lose creative output.
    - This ratio directly reflects the squeeze on available focus time.
    """
    if work_hours <= 0:
        return 0.0
    ratio = meeting_hours / work_hours
    return round(min(1.0, max(0.0, ratio)), 4)


def compute_focus_fragmentation_score(deep_work_hours: float,
                                       meeting_hours: float) -> float:
    """
    ╔══════════════════════════════════════════════════════════════════╗
    ║  FOCUS FRAGMENTATION SCORE                                     ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  Ideal deep work : ≥ 4 hours / day                             ║
    ║  Formula :                                                     ║
    ║    deep_deficit  = (4 - deep_work_hours) / 4          (0-1)    ║
    ║    meeting_load  = meeting_hours / 8                  (0-1)    ║
    ║    score = 0.5 × deep_deficit + 0.5 × meeting_load            ║
    ╚══════════════════════════════════════════════════════════════════╝

    Why?
    - Deep work is the engine of meaningful output.
    - Too many meetings fragment attention even if total hours look OK.
    - We weight both equally — losing deep work AND having meetings
      compound each other.
    """
    deep_deficit = max(0.0, (4.0 - deep_work_hours) / 4.0)
    meeting_load = min(1.0, meeting_hours / 8.0)
    score = 0.5 * deep_deficit + 0.5 * meeting_load
    return round(min(1.0, max(0.0, score)), 4)


def compute_caffeine_overuse_index(caffeine_intake: int) -> float:
    """
    ╔══════════════════════════════════════════════════════════════════╗
    ║  CAFFEINE OVERUSE INDEX                                        ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  Safe threshold : 3 cups / day                                 ║
    ║  Formula        : (caffeine_intake - 3) / 3                    ║
    ║  Range          : 0.0 (moderate) → 1.0 (6 cups)               ║
    ╚══════════════════════════════════════════════════════════════════╝

    Why?
    - Up to 3 cups is widely considered safe (≈ 400 mg).
    - Beyond that, cortisol spikes, sleep latency increases,
      and the user may be masking fatigue instead of addressing it.
    """
    if caffeine_intake <= 3:
        return 0.0
    score = (caffeine_intake - 3) / 3.0
    return round(min(1.0, max(0.0, score)), 4)


def compute_recovery_deficit_score(sleep_debt_score: float,
                                    exercise_done: bool,
                                    screen_time_after_10pm: bool) -> float:
    """
    ╔══════════════════════════════════════════════════════════════════╗
    ║  RECOVERY DEFICIT SCORE                                        ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  Components (equal weight):                                    ║
    ║    1. sleep_debt_score           (0.0 – 1.0)                   ║
    ║    2. no_exercise penalty        (0 or 1)                      ║
    ║    3. late_screen_time penalty   (0 or 1)                      ║
    ║  Formula :                                                     ║
    ║    score = (sleep_debt + no_exercise + late_screen) / 3        ║
    ╚══════════════════════════════════════════════════════════════════╝

    Why?
    - Recovery is multi-dimensional: sleep, physical activity, and
      winding-down habits all contribute.
    - A person with poor sleep + no exercise + late screen time has
      virtually zero recovery capacity.
    """
    no_exercise = 0.0 if exercise_done else 1.0
    late_screen = 1.0 if screen_time_after_10pm else 0.0
    score = (sleep_debt_score + no_exercise + late_screen) / 3.0
    return round(min(1.0, max(0.0, score)), 4)


# ---------------------------------------------------------------------------
#  Composite burnout risk score
# ---------------------------------------------------------------------------

def compute_burnout_risk_score(
    sleep_debt_score: float,
    overwork_index: float,
    meeting_overload_ratio: float,
    focus_fragmentation_score: float,
    caffeine_overuse_index: float,
    recovery_deficit_score: float,
    mood: int,
    stress_level: int,
) -> float:
    """
    ╔══════════════════════════════════════════════════════════════════╗
    ║  COMPOSITE BURNOUT RISK SCORE                                  ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  Weighted sum of all derived metrics + mood/stress modifiers.  ║
    ║                                                                ║
    ║  Weights:                                                      ║
    ║    sleep_debt_score            × 0.20   (20 %)                 ║
    ║    overwork_index              × 0.15   (15 %)                 ║
    ║    meeting_overload_ratio      × 0.10   (10 %)                 ║
    ║    focus_fragmentation_score   × 0.15   (15 %)                 ║
    ║    caffeine_overuse_index      × 0.05   ( 5 %)                 ║
    ║    recovery_deficit_score      × 0.15   (15 %)                 ║
    ║    mood_penalty                × 0.10   (10 %)                 ║
    ║    stress_penalty              × 0.10   (10 %)                 ║
    ║                                           ────                 ║
    ║                                  Total = 100 %                 ║
    ║  Range : 0.0 (thriving) → 1.0 (critical burnout risk)         ║
    ╚══════════════════════════════════════════════════════════════════╝
    """
    mood_penalty = (5 - mood) / 4.0           # 0 when mood=5, 1 when mood=1
    stress_penalty = (stress_level - 1) / 4.0 # 0 when stress=1, 1 when stress=5

    score = (
        0.20 * sleep_debt_score
      + 0.15 * overwork_index
      + 0.10 * meeting_overload_ratio
      + 0.15 * focus_fragmentation_score
      + 0.05 * caffeine_overuse_index
      + 0.15 * recovery_deficit_score
      + 0.10 * mood_penalty
      + 0.10 * stress_penalty
    )
    return round(min(1.0, max(0.0, score)), 4)


# ---------------------------------------------------------------------------
#  Convenience: compute everything from raw inputs
# ---------------------------------------------------------------------------

def compute_all_metrics(raw: dict) -> dict:
    """
    Accept a dict of raw check-in fields, compute all derived metrics,
    and return a **new** dict that merges raw fields + computed metrics.

    Expected keys in `raw`:
        sleep_hours, sleep_quality, work_hours, meeting_hours,
        deep_work_hours, mood, stress_level, caffeine_intake,
        exercise_done, screen_time_after_10pm
    """
    sleep_debt = compute_sleep_debt_score(raw["sleep_hours"],
                                          raw["sleep_quality"])
    overwork = compute_overwork_index(raw["work_hours"])
    meeting_ratio = compute_meeting_overload_ratio(raw["meeting_hours"],
                                                    raw["work_hours"])
    focus_frag = compute_focus_fragmentation_score(raw["deep_work_hours"],
                                                    raw["meeting_hours"])
    caffeine = compute_caffeine_overuse_index(raw["caffeine_intake"])
    recovery = compute_recovery_deficit_score(sleep_debt,
                                              bool(raw["exercise_done"]),
                                              bool(raw["screen_time_after_10pm"]))
    burnout = compute_burnout_risk_score(
        sleep_debt, overwork, meeting_ratio,
        focus_frag, caffeine, recovery,
        raw["mood"], raw["stress_level"],
    )

    return {
        **raw,
        "sleep_debt_score":          sleep_debt,
        "overwork_index":            overwork,
        "meeting_overload_ratio":    meeting_ratio,
        "focus_fragmentation_score": focus_frag,
        "caffeine_overuse_index":    caffeine,
        "recovery_deficit_score":    recovery,
        "burnout_risk_score":        burnout,
    }
