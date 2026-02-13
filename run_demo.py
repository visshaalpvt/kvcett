"""
Burnout & Focus Guardian - Demo Runner (ASCII-safe for Windows)
"""
import sys
import os

# Force UTF-8 output
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import date, timedelta
from models.database import init_db, insert_checkin, get_last_n_days
from engine.metrics import compute_all_metrics
from engine.trends import analyse_trends

DEMO_USER_ID = "user_demo_001"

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
    {"sleep_hours": 5.0, "sleep_quality": 2, "work_hours": 10.5, "meeting_hours": 2.0,
     "deep_work_hours": 3.0, "mood": 2, "stress_level": 5, "caffeine_intake": 5,
     "exercise_done": 0, "screen_time_after_10pm": 1},
    {"sleep_hours": 4.5, "sleep_quality": 1, "work_hours": 12.0, "meeting_hours": 3.0,
     "deep_work_hours": 1.0, "mood": 1, "stress_level": 5, "caffeine_intake": 6,
     "exercise_done": 0, "screen_time_after_10pm": 1},
]

def run():
    print("")
    print("=" * 70)
    print("  BURNOUT & FOCUS GUARDIAN - Data & Intelligence Engine")
    print("=" * 70)

    # Step 1
    print("\n[Step 1] Initialising database ...")
    init_db()

    # Step 2
    print("\n[Step 2] Processing 7-day simulated check-ins ...\n")
    today = date.today()

    for i, raw_data in enumerate(SIMULATED_WEEK):
        checkin_date = (today - timedelta(days=6 - i)).isoformat()
        raw_data["user_id"] = DEMO_USER_ID
        raw_data["checkin_date"] = checkin_date

        enriched = compute_all_metrics(raw_data)

        day_label = (today - timedelta(days=6 - i)).strftime("%a %b %d")
        print(f"  Day {i+1} ({day_label})")
        print(f"    Sleep: {enriched['sleep_hours']}h (Q:{enriched['sleep_quality']})"
              f"  |  Work: {enriched['work_hours']}h"
              f"  |  Meetings: {enriched['meeting_hours']}h"
              f"  |  Deep Work: {enriched['deep_work_hours']}h")
        print(f"    Mood: {enriched['mood']}"
              f"  |  Stress: {enriched['stress_level']}"
              f"  |  Caffeine: {enriched['caffeine_intake']} cups"
              f"  |  Exercise: {'Yes' if enriched['exercise_done'] else 'No'}"
              f"  |  Late Screen: {'Yes' if enriched['screen_time_after_10pm'] else 'No'}")
        print(f"    +-- Derived Metrics -----------------------------------------+")
        print(f"    |  Sleep Debt:      {enriched['sleep_debt_score']:5.1%}"
              f"   Overwork:       {enriched['overwork_index']:5.1%}    |")
        print(f"    |  Meeting Load:    {enriched['meeting_overload_ratio']:5.1%}"
              f"   Focus Frag:     {enriched['focus_fragmentation_score']:5.1%}    |")
        print(f"    |  Caffeine:        {enriched['caffeine_overuse_index']:5.1%}"
              f"   Recovery Def:   {enriched['recovery_deficit_score']:5.1%}    |")
        print(f"    |---------------------------------------------------|")
        print(f"    |  >>> BURNOUT RISK:  {enriched['burnout_risk_score']:5.1%}                          |")
        print(f"    +---------------------------------------------------+")
        print()

        insert_checkin(enriched)

    print("  [OK] All 7 days processed and stored.\n")

    # Step 3 - Trend analysis
    print("[Step 3] Running 7-day trend analysis ...\n")
    report = analyse_trends(DEMO_USER_ID, days=7)

    print("=" * 70)
    print("  7-DAY TREND REPORT")
    print("=" * 70)
    print(f"  Data points: {report['data_points']} day(s)\n")

    LABELS = {
        "sleep_debt_score": "Sleep Debt",
        "overwork_index": "Overwork",
        "meeting_overload_ratio": "Meeting Overload",
        "focus_fragmentation_score": "Focus Fragmentation",
        "caffeine_overuse_index": "Caffeine Overuse",
        "recovery_deficit_score": "Recovery Deficit",
        "burnout_risk_score": "Burnout Risk",
    }

    for key, m in report["metrics"].items():
        filled = int(m["latest"] * 20)
        bar = "#" * filled + "." * (20 - filled)
        print(f"  {m['label']:<30s} {m['latest']:5.0%}  [{bar}]  {m['direction']}")
        print(f"  {'':30s} avg: {m['average']:.0%}   vals: {[round(v,2) for v in m['values']]}")
        print()

    if report["alerts"]:
        print("  --- Alerts ---------------------------------------------------")
        for alert in report["alerts"]:
            # Strip emoji for Windows safety
            clean = alert.encode("ascii", "replace").decode("ascii")
            print(f"    {clean}")
        print()

    # Summary (strip emoji)
    summary = report["summary"].encode("ascii", "replace").decode("ascii")
    print(f"  {summary}")
    print("=" * 70)

    # Step 4
    stored = get_last_n_days(DEMO_USER_ID, n=7)
    print(f"\n  [DB] Verified: {len(stored)} records stored in database.\n")

if __name__ == "__main__":
    run()
