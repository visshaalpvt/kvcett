"""
=============================================================================
  Burnout & Focus Guardian — Database Layer
=============================================================================
  Purpose : Define the SQLite schema and provide CRUD helpers for storing
            daily check-in records along with computed derived metrics.

  Tables  :
    • daily_checkins — one row per user per day, containing:
        – raw input fields  (sleep_hours, work_hours, mood, …)
        – computed metrics   (sleep_debt_score, overwork_index, …)
        – burnout_risk_score (composite)
        – timestamps

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

import sqlite3
import os
from datetime import date, datetime, timedelta
from typing import Optional


# ---------------------------------------------------------------------------
#  Database path — sits alongside the project root
# ---------------------------------------------------------------------------
DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DB_PATH = os.path.join(DB_DIR, "burnout_guardian.db")


def get_connection() -> sqlite3.Connection:
    """Return a connection to the SQLite database, creating the directory
    and file if they don't exist yet."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # access columns by name
    conn.execute("PRAGMA journal_mode=WAL") # better concurrent reads
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """Create the `daily_checkins` table if it doesn't already exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_checkins (

        -- ── Primary key ──────────────────────────────────────────────
        id                          INTEGER PRIMARY KEY AUTOINCREMENT,

        -- ── Identity ─────────────────────────────────────────────────
        user_id                     TEXT    NOT NULL,
        checkin_date                TEXT    NOT NULL,   -- ISO format YYYY-MM-DD

        -- ── Raw input fields ─────────────────────────────────────────
        sleep_hours                 REAL    NOT NULL CHECK(sleep_hours BETWEEN 4 AND 10),
        sleep_quality               INTEGER NOT NULL CHECK(sleep_quality BETWEEN 1 AND 5),
        work_hours                  REAL    NOT NULL CHECK(work_hours BETWEEN 4 AND 14),
        meeting_hours               REAL    NOT NULL CHECK(meeting_hours BETWEEN 0 AND 8),
        deep_work_hours             REAL    NOT NULL CHECK(deep_work_hours BETWEEN 0 AND 6),
        mood                        INTEGER NOT NULL CHECK(mood BETWEEN 1 AND 5),
        stress_level                INTEGER NOT NULL CHECK(stress_level BETWEEN 1 AND 5),
        caffeine_intake             INTEGER NOT NULL CHECK(caffeine_intake BETWEEN 0 AND 6),
        exercise_done               INTEGER NOT NULL CHECK(exercise_done IN (0, 1)),
        screen_time_after_10pm      INTEGER NOT NULL CHECK(screen_time_after_10pm IN (0, 1)),

        -- ── Computed derived metrics ─────────────────────────────────
        sleep_debt_score            REAL    DEFAULT 0.0,
        overwork_index              REAL    DEFAULT 0.0,
        meeting_overload_ratio      REAL    DEFAULT 0.0,
        focus_fragmentation_score   REAL    DEFAULT 0.0,
        caffeine_overuse_index      REAL    DEFAULT 0.0,
        recovery_deficit_score      REAL    DEFAULT 0.0,

        -- ── Composite burnout risk ───────────────────────────────────
        burnout_risk_score          REAL    DEFAULT 0.0,

        -- ── Timestamps ───────────────────────────────────────────────
        created_at                  TEXT    DEFAULT (datetime('now')),
        updated_at                  TEXT    DEFAULT (datetime('now')),

        -- ── Constraints ──────────────────────────────────────────────
        UNIQUE(user_id, checkin_date)
    );
    """)

    # Index for fast 7-day lookups
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_checkins_user_date
        ON daily_checkins(user_id, checkin_date DESC);
    """)

    conn.commit()
    conn.close()
    print("✅  Database initialized successfully.")


# ---------------------------------------------------------------------------
#  CRUD helpers
# ---------------------------------------------------------------------------

def insert_checkin(data: dict) -> int:
    """Insert a new daily check-in row.  `data` must contain all raw input
    fields plus pre-computed derived metrics.  Returns the new row id."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT OR REPLACE INTO daily_checkins (
        user_id, checkin_date,
        sleep_hours, sleep_quality, work_hours, meeting_hours,
        deep_work_hours, mood, stress_level, caffeine_intake,
        exercise_done, screen_time_after_10pm,
        sleep_debt_score, overwork_index, meeting_overload_ratio,
        focus_fragmentation_score, caffeine_overuse_index,
        recovery_deficit_score, burnout_risk_score,
        updated_at
    ) VALUES (
        :user_id, :checkin_date,
        :sleep_hours, :sleep_quality, :work_hours, :meeting_hours,
        :deep_work_hours, :mood, :stress_level, :caffeine_intake,
        :exercise_done, :screen_time_after_10pm,
        :sleep_debt_score, :overwork_index, :meeting_overload_ratio,
        :focus_fragmentation_score, :caffeine_overuse_index,
        :recovery_deficit_score, :burnout_risk_score,
        datetime('now')
    )""", data)

    row_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return row_id


def get_checkin(user_id: str, checkin_date: str) -> Optional[dict]:
    """Retrieve a single check-in for a user on a given date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM daily_checkins WHERE user_id = ? AND checkin_date = ?",
        (user_id, checkin_date),
    )
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_last_n_days(user_id: str, n: int = 7) -> list[dict]:
    """Return the last `n` check-in records for a user, ordered by date
    descending (most recent first)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT * FROM daily_checkins
           WHERE user_id = ?
           ORDER BY checkin_date DESC
           LIMIT ?""",
        (user_id, n),
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def delete_checkin(user_id: str, checkin_date: str) -> bool:
    """Delete a check-in.  Returns True if a row was actually removed."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM daily_checkins WHERE user_id = ? AND checkin_date = ?",
        (user_id, checkin_date),
    )
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted
