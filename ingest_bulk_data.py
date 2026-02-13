"""
=============================================================================
  Burnout & Focus Guardian — Bulk Data Ingester (Optimized)
=============================================================================
  Purpose : Ingest a CSV file of employee data (200+ rows) into the
            Burnout Guardian database efficiently.

  Usage   : 
    1. Place your CSV file in the 'data_input/' folder.
    2. Name it 'employees.csv'.
    3. Run: python ingest_bulk_data.py

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

import csv
import os
import sqlite3
from datetime import date as dt_date
from models.database import init_db, get_connection
from engine.metrics import compute_all_metrics

# Default values for missing columns
DEFAULTS = {
    "sleep_quality": 3,
    "meeting_hours": 2.0,
    "deep_work_hours": 2.0,
    "mood": 3,
    "caffeine_intake": 2,
    "exercise_done": 0,
    "screen_time_after_10pm": 1
}

FIELD_MAP = {
    "EmployeeID": "user_id",
    "Date": "checkin_date",
    "SleepHours": "sleep_hours",
    "WorkHours": "work_hours",
    "Stress": "stress_level",
    "Meetings": "meeting_hours",
    "DeepWork": "deep_work_hours",
    "Mood": "mood",
    "Caffeine": "caffeine_intake",
    "Exercise": "exercise_done",
    "LateScreen": "screen_time_after_10pm"
}

def clean_bool(val):
    if str(val).lower() in ['yes', 'true', '1', 'y']: return 1
    return 0

def clean_float(val, default=0.0):
    try: return float(val)
    except: return default

def clean_int(val, default=0):
    try: return int(float(val))
    except: return default

def ingest_csv(file_path):
    print(f"\n📂 Opening {file_path} ...")
    
    if not os.path.exists(file_path):
        print(f"❌ Error: File not found at {file_path}")
        return

    # 1. Parse & Compute (In Memory)
    records_to_insert = []
    
    with open(file_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                data = {}
                uid = row.get("user_id") or row.get("EmployeeID") or "Unknown"
                if uid == "Unknown": continue
                
                d_str = row.get("date") or row.get("Date") or str(dt_date.today())
                
                data["user_id"] = uid
                data["checkin_date"] = d_str
                data["sleep_hours"] = clean_float(row.get("sleep_hours") or row.get("SleepHours"), 7.0)
                data["work_hours"]  = clean_float(row.get("work_hours")  or row.get("WorkHours"), 8.0)
                data["stress_level"] = clean_int(row.get("stress_level") or row.get("Stress"), 3)
                
                for k, v in DEFAULTS.items():
                    csv_key = None
                    for fk, fv in FIELD_MAP.items():
                        if fv == k and fk in row:
                            csv_key = fk
                            break
                    if csv_key:
                        if k in ["exercise_done", "screen_time_after_10pm"]:
                            data[k] = clean_bool(row[csv_key])
                        else:
                            data[k] = clean_float(row[csv_key])
                    else:
                        if k not in data:
                            data[k] = v

                # Intelligence Engine
                enriched = compute_all_metrics(data)
                
                # Add timestamp
                enriched["updated_at"] = str(dt_date.today()) # simplified
                
                records_to_insert.append(enriched)

            except Exception as e:
                print(f"Skipping bad row: {e}")

    print(f"   Computed metrics for {len(records_to_insert)} records.")
    
    # 2. Batch Insert
    init_db() # Ensure table exists
    conn = get_connection()
    cursor = conn.cursor()
    
    # SQL Query matches models/database.py insert_checkin
    sql = """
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
    )
    """
    
    try:
        cursor.executemany(sql, records_to_insert)
        conn.commit()
        print(f"✅ Batch Insert Successful. {cursor.rowcount} rows affected.")
    except Exception as e:
        print(f"❌ Database Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data_input", "employees.csv")
    ingest_csv(csv_path)
