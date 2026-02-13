"""
=============================================================================
  Burnout & Focus Guardian — Synthetic Data Generator
=============================================================================
  Generates a realistic dataset of 200 employees with varied risk profiles
  to demonstrate the full power of the Burnout Intelligence Engine.

  Profiles:
  - 20% High Risk (Sleep Debt, Overwork, Stress)
  - 30% Moderate Risk (Meeting Overload, Focus Issues)
  - 50% Low Risk (Healthy patterns)

  Output: data_input/employees.csv
=============================================================================
"""

import csv
import random
import os
from datetime import date

OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_input", "employees.csv")

def generate():
    print(f"Generating 200 employee records in {OUTPUT_FILE}...")
    
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        # Header
        writer.writerow(["user_id", "date", "sleep_hours", "work_hours", "stress_level", 
                        "meeting_hours", "deep_work_hours", "mood", "caffeine_intake", 
                        "exercise_done", "screen_time_after_10pm"])
        
        today = date.today()
        
        for i in range(1, 201):
            uid = f"EMP_{i:03d}"
            
            # Determine Profile
            rand = random.random()
            
            if rand < 0.2: 
                # HIGH RISK (Burnout Spiral)
                sleep = random.uniform(4.0, 5.5) # Min 4.0
                work = random.uniform(10.0, 13.9) # Max 14.0
                stress = random.randint(4, 5)
                meetings = random.uniform(4.0, 7.0)
                deep = random.uniform(0.0, 1.5)
                mood = random.randint(1, 2)
                caffeine = random.randint(4, 6) # Max 6
                exercise = 0
                screen = 1
            elif rand < 0.5:
                # MODERATE RISK (Stressed but stable-ish)
                sleep = random.uniform(5.5, 7.0)
                work = random.uniform(8.5, 10.0)
                stress = random.randint(3, 4)
                meetings = random.uniform(3.0, 5.0)
                deep = random.uniform(1.5, 3.0)
                mood = random.randint(2, 3)
                caffeine = random.randint(2, 4)
                exercise = random.choice([0, 1])
                screen = 1
            else:
                # LOW RISK (Healthy)
                sleep = random.uniform(7.0, 9.0)
                work = random.uniform(6.0, 9.0)
                stress = random.randint(1, 2)
                meetings = random.uniform(1.0, 3.0)
                deep = random.uniform(3.0, 6.0)
                mood = random.randint(4, 5)
                caffeine = random.randint(1, 2)
                exercise = 1
                screen = 0
            
            writer.writerow([
                uid, today, 
                f"{sleep:.1f}", f"{work:.1f}", stress,
                f"{meetings:.1f}", f"{deep:.1f}", mood, caffeine,
                exercise, screen
            ])
            
    print("✅ Done. 200 records generated.")

if __name__ == "__main__":
    generate()
