"""
=============================================================================
  Burnout & Focus Guardian — Action & Recovery Engine
=============================================================================
  Purpose : Generate personalized one-tap recovery plans based on the
            user's specific root cause and risk intensity.

  Features:
    • Intelligent Action Selection (mapped to root causes)
    • Intensity Scaling (Light / Moderate / Aggressive)
    • Guardian Mode (strict constraints for high-risk days)
    • Post-intervention monitoring logic

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

from __future__ import annotations

# ───────────────────────────────────────────────────────────────────────────
#  ACTION LIBRARY
#  Organized by Root Cause -> Intensity Level
# ───────────────────────────────────────────────────────────────────────────

ACTION_LIBRARY = {
    "Sleep Debt": {
        "Low": [
            "Set a 'wind-down' alarm for 10:30 PM tonight.",
            "Avoid caffeine after 2:00 PM today.",
            "Read a physical book for 20 minutes before bed.",
        ],
        "Moderate": [
            "Strict screens-off policy at 10:00 PM.",
            "Take a 20-minute power nap (before 3 PM).",
            "Use a warm shower or bath to lower body temp before sleep.",
        ],
        "High": [
            "ACTIVATE GUARDIAN SLEEP PROTOCOL: Phone in another room.",
            "Cancel all non-essential evening plans.",
            "Blackout curtains + cool room temperature (18°C/65°F).",
        ],
    },
    "Overwork": {
        "Low": [
            "Identify 2 low-priority tasks to defer to tomorrow.",
            "Take a 5-minute stretch break every hour.",
            " Leave work exactly on time today.",
        ],
        "Moderate": [
            "Hard stop at 6:00 PM — no exceptions.",
            "Delegate or decline one meeting to free up an hour.",
            "Work in 50/10 Pomodoro cycles to prevent fatigue.",
        ],
        "High": [
            "ACTIVATE GUARDIAN CAP: Maximum 8 hours work today.",
            "Auto-reply: 'I am heads-down on critical tasks'.",
            "Cancel all non-critical meetings for the rest of the day.",
        ],
    },
    "Meeting Overload": {
        "Low": [
            "Decline meetings without an agenda.",
            "Propose moving one meeting to an email update.",
            "Block a 1-hour focus window on your calendar.",
        ],
        "Moderate": [
            "Decline all meetings where you are optional.",
            "Block a 2-hour deep work tunnel.",
            "Stand during meetings to keep them short.",
        ],
        "High": [
            "ACTIVATE MEETING FREEZE: Decline everything non-urgent.",
            "Batch all remaining communication into a 30-min window.",
            "Work offline for 3 hours straight.",
        ],
    },
    "Focus Fragmentation": {
        "Low": [
            "Turn off phone notifications for 2 hours.",
            "Close all browser tabs not related to the current task.",
            "Use noise-canceling headphones.",
        ],
        "Moderate": [
            "Put phone in 'Do Not Disturb' mode for half the day.",
            "Work in full-screen mode only.",
            "Commit to 'Single Tasking' — one objective at a time.",
        ],
        "High": [
            "ACTIVATE MONK MODE: internet off for core tasks.",
            "Isolate yourself physically (quiet room/library).",
            "No email checking until 11:00 AM.",
        ],
    },
    "Caffeine Dependence": {
        "Low": [
            "Drink one glass of water before every coffee.",
            "Switch your last cup to decaf or herbal tea.",
            "Delay first coffee 90 mins after waking.",
        ],
        "Moderate": [
            "Limit intake to 2 cups maximum today.",
            "Replace afternoon coffee with a 10-min walk.",
            "No caffeine after 12:00 PM.",
        ],
        "High": [
            "ACTIVATE DETOX: Zero caffeine today (or 1 cup max if tapering).",
            "Drink 3 liters of water.",
            "Use cold water splashes for energy boosts instead.",
        ],
    },
    "Emotional Fatigue": {
        "Low": [
            "Write down 3 things you finished today.",
            "Call a friend or family member for a 5-min chat.",
            "Listen to your favorite upbeat playlist.",
        ],
        "Moderate": [
            "Take a 30-minute walk outside in nature/sunlight.",
            "Journal your stress: 'What is the worst case? Is it real?'",
            "End the workday 30 minutes early for self-care.",
        ],
        "High": [
            "ACTIVATE MENTAL RESET: Complete disconnect this evening.",
            "Meditation or breathwork (4-7-8 breathing) for 15 mins.",
            "Do absolutely nothing productive for 1 hour.",
        ],
    }
}

# Mapping raw metric keys (from risk engine) to Action Library keys
ROOT_CAUSE_MAPPING = {
    "sleep_debt_score":          "Sleep Debt",
    "overwork_index":            "Overwork",
    "meeting_overload_ratio":    "Meeting Overload",
    "focus_fragmentation_score": "Focus Fragmentation",
    "caffeine_overuse_index":    "Caffeine Dependence",
    "stress_penalty":            "Emotional Fatigue",
    "recovery_deficit_score":    "Sleep Debt", # Fallback to sleep/recovery
    "mood_boost":                "Emotional Fatigue",
}


def _generate_guardian_config(root_cause: str) -> dict:
    """
    Generate the 'Activate Guardian Mode' configuration.
    Sets hard constraints for the next day.
    """
    config = {
        "mode_name": "GUARDIAN MODE ACTIVE",
        "description": "Strict recovery protocols enabled.",
        "sleep_min_hours": 8.0,
        "work_max_hours": 8.0,
        "meeting_max_hours": 2.0,
        "deep_work_min_hours": 2.0,
        "screens_off_time": "22:00",
        "caffeine_limit": 2,
    }

    # Tailor based on root cause
    if root_cause == "Sleep Debt":
        config["sleep_min_hours"] = 9.0
        config["screens_off_time"] = "21:00"
        config["description"] = "Maximum sleep priority enabled."
    elif root_cause == "Overwork":
        config["work_max_hours"] = 6.0 # Strict cap
        config["description"] = "Work hard cap enabled."
    elif root_cause == "Meeting Overload":
        config["meeting_max_hours"] = 0.0 # Meeting freeze
        config["description"] = "No-meeting day enforced."
    elif root_cause == "Caffeine Dependence":
        config["caffeine_limit"] = 0
        config["description"] = "Caffeine detox protocol enabled."

    return config


# ───────────────────────────────────────────────────────────────────────────
#  GENERATION LOGIC
# ───────────────────────────────────────────────────────────────────────────

def generate_recovery_plan(
    risk_score: float,
    root_cause_key: str,
    acceleration_detected: bool,
) -> dict:
    """
    Generate a personalized recovery plan.
    """
    # 1. Determine Intensity
    #   Light: 41-65
    #   Moderate: 66-80
    #   Aggressive: >80 OR acceleration
    
    if risk_score > 80 or acceleration_detected:
        intensity = "High"
    elif risk_score >= 66:
        intensity = "Moderate"
    elif risk_score >= 41:
        intensity = "Low"
    else:
        # < 41 is healthy. Provide maintenance tips (Low intensity)
        intensity = "Low"

    # 2. Map Root Cause
    # The root_cause_key comes from the risk engine (e.g., 'sleep_debt_score')
    readable_cause = ROOT_CAUSE_MAPPING.get(root_cause_key, "Overwork")

    # 3. Retrieve Actions
    actions = ACTION_LIBRARY.get(readable_cause, {}).get(intensity, [])
    
    # Fallback if cause not found
    if not actions:
        actions = ["Take a break.", "Sleep more.", "Drink water."]

    # 4. Generate Guardian Mode (if High Intensity)
    guardian_mode = None
    if intensity == "High":
        guardian_mode = _generate_guardian_config(readable_cause)

    return {
        "status": "generated",
        "risk_context": {
            "score": risk_score,
            "intensity_level": intensity,  # Low/Moderate/High
            "root_cause": readable_cause,
            "acceleration": acceleration_detected
        },
        "suggested_actions": actions,
        "guardian_mode": guardian_mode,
        "monitoring_plan": f"Check risk score tomorrow. If > {risk_score:.1f}, escalate intervention."
    }
