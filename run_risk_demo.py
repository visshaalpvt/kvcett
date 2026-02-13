"""
=============================================================================
  Burnout & Focus Guardian — Risk Prediction Engine Demo
=============================================================================
  Demonstrates the full risk prediction pipeline:
    1. Uses existing 7-day check-in data (or generates it)
    2. Computes risk score (0-100) with factor breakdown
    3. Detects burnout acceleration patterns
    4. Forecasts 7-day collapse probability via linear regression
    5. Identifies primary root causes with recommendations

  Run:  py run_risk_demo.py
=============================================================================
"""

import sys
import os

# Force UTF-8 output for Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import date, timedelta
from models.database import init_db, insert_checkin, get_last_n_days
from engine.metrics import compute_all_metrics
from engine.risk_predictor import (
    run_full_risk_analysis,
    print_risk_analysis,
    compute_risk_score_100,
    detect_acceleration,
    forecast_collapse,
    identify_root_causes,
)

DEMO_USER_ID = "user_demo_001"

# ---------------------------------------------------------------------------
#  Simulated 7-day data (same burnout-progression story from the Data Engine)
# ---------------------------------------------------------------------------
SIMULATED_WEEK = [
    {"sleep_hours": 7.5, "sleep_quality": 4, "work_hours": 8.0, "meeting_hours": 2.0,
     "deep_work_hours": 4.0, "mood": 4, "stress_level": 2, "caffeine_intake": 2,
     "exercise_done": 1, "screen_time_after_10pm": 0},
    {"sleep_hours": 7.0, "sleep_quality": 4, "work_hours": 8.5, "meeting_hours": 3.0,
     "deep_work_hours": 3.5, "mood": 4, "stress_level": 2, "caffeine_intake": 2,
     "exercise_done": 1, "screen_time_after_10pm": 0},
    {"sleep_hours": 6.5, "sleep_quality": 3, "work_hours": 9.0, "meeting_hours": 4.0,
     "deep_work_hours": 2.5, "mood": 3, "stress_level": 3, "caffeine_intake": 3,
     "exercise_done": 1, "screen_time_after_10pm": 1},
    {"sleep_hours": 6.0, "sleep_quality": 3, "work_hours": 10.0, "meeting_hours": 5.0,
     "deep_work_hours": 2.0, "mood": 3, "stress_level": 4, "caffeine_intake": 4,
     "exercise_done": 0, "screen_time_after_10pm": 1},
    {"sleep_hours": 5.5, "sleep_quality": 2, "work_hours": 11.0, "meeting_hours": 5.5,
     "deep_work_hours": 1.5, "mood": 2, "stress_level": 4, "caffeine_intake": 5,
     "exercise_done": 0, "screen_time_after_10pm": 1},
    {"sleep_hours": 5.0, "sleep_quality": 2, "work_hours": 11.5, "meeting_hours": 2.0,
     "deep_work_hours": 3.0, "mood": 2, "stress_level": 5, "caffeine_intake": 5,
     "exercise_done": 0, "screen_time_after_10pm": 1},
    {"sleep_hours": 4.5, "sleep_quality": 1, "work_hours": 12.0, "meeting_hours": 3.0,
     "deep_work_hours": 1.0, "mood": 1, "stress_level": 5, "caffeine_intake": 6,
     "exercise_done": 0, "screen_time_after_10pm": 1},
]


def ensure_data():
    """Make sure 7 days of data exist in the database."""
    init_db()

    existing = get_last_n_days(DEMO_USER_ID, n=7)
    if len(existing) >= 7:
        print(f"  [OK] Found {len(existing)} existing records for {DEMO_USER_ID}.")
        return

    print("  [..] Inserting 7-day simulated data ...")
    today = date.today()
    for i, raw_data in enumerate(SIMULATED_WEEK):
        checkin_date = (today - timedelta(days=6 - i)).isoformat()
        raw_data["user_id"] = DEMO_USER_ID
        raw_data["checkin_date"] = checkin_date
        enriched = compute_all_metrics(raw_data)
        insert_checkin(enriched)
    print(f"  [OK] Inserted 7 records.")


def run():
    print("")
    print("=" * 72)
    print("  BURNOUT & FOCUS GUARDIAN -- Risk Prediction Engine Demo")
    print("=" * 72)

    # Step 1: Ensure data
    print("\n[Step 1] Ensuring check-in data exists ...")
    ensure_data()

    # Step 2: Run full risk analysis
    print("\n[Step 2] Running full risk analysis pipeline ...")
    report = run_full_risk_analysis(DEMO_USER_ID)

    # Step 3: Print the full report
    print_risk_analysis(report)

    # Step 4: Demonstrate individual component outputs
    print("\n" + "=" * 72)
    print("  INDIVIDUAL COMPONENT OUTPUTS (for API integration)")
    print("=" * 72)

    print(f"\n  risk_score:           {report['risk_score']}")
    print(f"  risk_class:           {report['risk_class']}")
    print(f"  acceleration:         {report['acceleration']['acceleration_detected']}")
    print(f"  acceleration_rate:    {report['acceleration']['acceleration_rate']}")
    print(f"  collapse_probability: {report['forecast']['collapse_probability']}")
    print(f"  trend_direction:      {report['forecast']['trend_direction']}")

    print(f"\n  Top root cause:       {report['root_causes'][0]['label']}")
    print(f"  Recommendation:       {report['root_causes'][0]['recommendation']}")

    print(f"\n  Forecast (next 7 days):")
    for i, pred in enumerate(report["forecast"]["predicted_scores"], start=1):
        print(f"    Day +{i}: {round(pred*100, 1)}%")

    print("\n" + "=" * 72)
    print("  [DONE] Risk Prediction Engine demo complete.")
    print("=" * 72)


if __name__ == "__main__":
    run()
