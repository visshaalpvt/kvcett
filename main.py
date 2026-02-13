"""
=============================================================================
  Burnout & Focus Guardian — Main Runner / Demo
=============================================================================
  Purpose : End-to-end demonstration of the Data & Intelligence Engine.

  What it does:
    1.  Initialises the SQLite database
    2.  Inserts 7 days of simulated check-in data for a demo user
    3.  Computes all derived metrics for each day
    4.  Stores everything in the database
    5.  Runs 7-day trend analysis and prints the report

  Run:
    python main.py

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

import sys
import os
from datetime import date, timedelta

# Ensure project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.database import init_db, insert_checkin, get_last_n_days
from engine.metrics import compute_all_metrics
from engine.trends import analyse_trends, print_trend_report


# ---------------------------------------------------------------------------
#  7 days of simulated check-in data (Mon → Sun)
# ---------------------------------------------------------------------------
#  This data tells a story: the user starts the week fairly well but
#  gradually slides into overwork and poor recovery by the weekend.

DEMO_USER_ID = "user_demo_001"

SIMULATED_WEEK = [
    {
        # Day 1 (Mon) — Good start
        "sleep_hours": 7.5,  "sleep_quality": 4,
        "work_hours": 8.0,   "meeting_hours": 2.0,  "deep_work_hours": 4.0,
        "mood": 4,           "stress_level": 2,
        "caffeine_intake": 2,
        "exercise_done": 1,  "screen_time_after_10pm": 0,
    },
    {
        # Day 2 (Tue) — Slightly more meetings
        "sleep_hours": 7.0,  "sleep_quality": 4,
        "work_hours": 8.5,   "meeting_hours": 3.0,  "deep_work_hours": 3.5,
        "mood": 4,           "stress_level": 2,
        "caffeine_intake": 2,
        "exercise_done": 1,  "screen_time_after_10pm": 0,
    },
    {
        # Day 3 (Wed) — Late night, more coffee
        "sleep_hours": 6.5,  "sleep_quality": 3,
        "work_hours": 9.0,   "meeting_hours": 4.0,  "deep_work_hours": 2.5,
        "mood": 3,           "stress_level": 3,
        "caffeine_intake": 3,
        "exercise_done": 1,  "screen_time_after_10pm": 1,
    },
    {
        # Day 4 (Thu) — Overwork begins
        "sleep_hours": 6.0,  "sleep_quality": 3,
        "work_hours": 10.0,  "meeting_hours": 5.0,  "deep_work_hours": 2.0,
        "mood": 3,           "stress_level": 4,
        "caffeine_intake": 4,
        "exercise_done": 0,  "screen_time_after_10pm": 1,
    },
    {
        # Day 5 (Fri) — Crunch day
        "sleep_hours": 5.5,  "sleep_quality": 2,
        "work_hours": 11.0,  "meeting_hours": 5.5,  "deep_work_hours": 1.5,
        "mood": 2,           "stress_level": 4,
        "caffeine_intake": 5,
        "exercise_done": 0,  "screen_time_after_10pm": 1,
    },
    {
        # Day 6 (Sat) — "Catching up" on weekend
        "sleep_hours": 5.0,  "sleep_quality": 2,
        "work_hours": 10.5,  "meeting_hours": 2.0,  "deep_work_hours": 3.0,
        "mood": 2,           "stress_level": 5,
        "caffeine_intake": 5,
        "exercise_done": 0,  "screen_time_after_10pm": 1,
    },
    {
        # Day 7 (Sun) — Burnout territory
        "sleep_hours": 4.5,  "sleep_quality": 1,
        "work_hours": 12.0,  "meeting_hours": 3.0,  "deep_work_hours": 1.0,
        "mood": 1,           "stress_level": 5,
        "caffeine_intake": 6,
        "exercise_done": 0,  "screen_time_after_10pm": 1,
    },
]


def run_demo():
    """Execute the full Data & Intelligence Engine demo."""

    print("\n" + "═" * 64)
    print("  🛡️  BURNOUT & FOCUS GUARDIAN — Data & Intelligence Engine")
    print("═" * 64)

    # ── Step 1: Initialise database ───────────────────────────────
    print("\n📦  Step 1 — Initialising database …")
    init_db()

    # ── Step 2: Process and store 7 days of check-ins ─────────────
    print("\n📝  Step 2 — Processing 7-day simulated check-ins …\n")

    today = date.today()
    for i, raw_data in enumerate(SIMULATED_WEEK):
        checkin_date = (today - timedelta(days=6 - i)).isoformat()

        # Add identity fields
        raw_data["user_id"] = DEMO_USER_ID
        raw_data["checkin_date"] = checkin_date

        # Compute all derived metrics
        enriched = compute_all_metrics(raw_data)

        # Pretty-print daily summary
        day_label = (today - timedelta(days=6 - i)).strftime("%a %b %d")
        print(f"  Day {i+1} ({day_label})")
        print(f"    Sleep: {enriched['sleep_hours']}h (Q:{enriched['sleep_quality']})  |  "
              f"Work: {enriched['work_hours']}h  |  "
              f"Meetings: {enriched['meeting_hours']}h  |  "
              f"Deep Work: {enriched['deep_work_hours']}h")
        print(f"    Mood: {enriched['mood']}  |  Stress: {enriched['stress_level']}  |  "
              f"Caffeine: {enriched['caffeine_intake']} cups  |  "
              f"Exercise: {'✅' if enriched['exercise_done'] else '❌'}  |  "
              f"Late Screen: {'📱' if enriched['screen_time_after_10pm'] else '—'}")
        print(f"    ┌─ Derived Metrics ────────────────────────────────────┐")
        print(f"    │  Sleep Debt:      {enriched['sleep_debt_score']:5.1%}   "
              f"Overwork:       {enriched['overwork_index']:5.1%}    │")
        print(f"    │  Meeting Load:    {enriched['meeting_overload_ratio']:5.1%}   "
              f"Focus Frag:     {enriched['focus_fragmentation_score']:5.1%}    │")
        print(f"    │  Caffeine:        {enriched['caffeine_overuse_index']:5.1%}   "
              f"Recovery Def:   {enriched['recovery_deficit_score']:5.1%}    │")
        print(f"    │  ─────────────────────────────────────────────────── │")
        print(f"    │  🔥 BURNOUT RISK:  {enriched['burnout_risk_score']:5.1%}                          │")
        print(f"    └─────────────────────────────────────────────────────┘")
        print()

        # Store in database
        insert_checkin(enriched)

    print("  ✅  All 7 days processed and stored.\n")

    # ── Step 3: Run 7-day trend analysis ──────────────────────────
    print("📈  Step 3 — Running 7-day trend analysis …")
    report = analyse_trends(DEMO_USER_ID, days=7)
    print_trend_report(report)

    # ── Step 4: Verify stored data ────────────────────────────────
    stored = get_last_n_days(DEMO_USER_ID, n=7)
    print(f"  💾  Verified: {len(stored)} records stored in database.\n")


if __name__ == "__main__":
    run_demo()
