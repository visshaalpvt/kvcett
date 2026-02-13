"""
=============================================================================
  Burnout & Focus Guardian — FastAPI Backend
=============================================================================
  Purpose : REST API to serve the Burnout Intelligence Engine.

  Endpoints:
    GET /api/status                 -> Health check
    GET /api/scan                   -> Trigger organizational scan
    GET /api/employees              -> List all employees
    GET /api/employee/{user_id}     -> Get full risk analysis for one user
    POST /api/checkin               -> Submit daily check-in (triggers engine)

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List

# Import our engine
from models.database import init_db, insert_checkin, get_connection, get_last_n_days
from engine.metrics import compute_all_metrics
from engine.risk_predictor import run_full_risk_analysis
from run_org_scan import run_scan as run_Scan_logic

app = FastAPI(title="Burnout & Focus Guardian API")

# Ensure DB is ready
init_db()

# Mix-in static files for Frontend
# static/ folder must exist
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/static", StaticFiles(directory=static_dir), name="static")


# ── Pydantic Models ────────────────────────────────────────────────────────

class CheckIn(BaseModel):
    user_id: str
    date: str
    sleep_hours: float
    work_hours: float
    stress_level: int
    # Optional fields with defaults
    sleep_quality: int = 3
    meeting_hours: float = 2.0
    deep_work_hours: float = 2.0
    mood: int = 3
    caffeine_intake: int = 2
    exercise_done: int = 0
    screen_time_after_10pm: int = 1

class AnalysisResponse(BaseModel):
    user_id: str
    risk_score: float
    risk_class: str
    root_cause: str
    recommendation: str
    forecast_prob: float


# ── API Endpoints ──────────────────────────────────────────────────────────

@app.get("/")
def read_root():
    return {"message": "Burnout Guardian API is running. Go to /static/index.html"}

@app.get("/api/status")
def get_status():
    return {"status": "ok", "engine": "active"}

@app.get("/api/scan")
def trigger_scan():
    """Run the organizational scan and return summary stats."""
    # We can invoke the logic from run_org_scan or implement a lighter version here
    # For now, let's just count risk distribution directly from latest data
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT DISTINCT user_id FROM daily_checkins")
    users = [r["user_id"] for r in c.fetchall()]
    conn.close()

    risk_counts = {"High": 0, "Moderate": 0, "Low": 0}
    
    for uid in users:
        report = run_full_risk_analysis(uid)
        if report.get("status") != "no_data":
            risk_counts[report["risk_class"]] += 1
            
    return {
        "total_scanned": len(users),
        "risk_distribution": risk_counts
    }

@app.get("/api/employees")
def list_employees():
    """List all unique employees with their latest risk score."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT DISTINCT user_id FROM daily_checkins")
    users = [r["user_id"] for r in c.fetchall()]
    conn.close()

    results = []
    for uid in users:
        # Lighter query: just get latest checkin
        last = get_last_n_days(uid, 1)
        if last:
            # We assume risk score exists in DB
            r = last[0]
            results.append({
                "user_id": uid,
                "last_checkin": r["checkin_date"],
                "risk_score": r.get("burnout_risk_score", 0),
                "risk_class": "High" if r.get("burnout_risk_score",0)>0.66 else "Moderate" if r.get("burnout_risk_score",0)>0.4 else "Low"
            })
    return results

@app.get("/api/employee/{user_id}")
def get_employee_analysis(user_id: str):
    """Get full deep-dive analysis for one employee."""
    report = run_full_risk_analysis(user_id)
    if report.get("status") == "no_data":
        raise HTTPException(status_code=404, detail="No data found for user")
    return report

@app.post("/api/checkin")
def submit_checkin(data: CheckIn):
    """Submit a daily check-in."""
    raw = data.dict()
    # Map pydantic fields to DB schema keys if needed (e.g. date -> checkin_date)
    raw["checkin_date"] = raw.pop("date") # rename

    # Run engine
    enriched = compute_all_metrics(raw)
    
    # Store
    row_id = insert_checkin(enriched)
    
    # Analyze immediately
    analysis = run_full_risk_analysis(data.user_id)
    
    return {
        "status": "success",
        "id": row_id,
        "immediate_analysis": {
            "risk_score": analysis["risk_score"],
            "risk_class": analysis["risk_class"]
        }
    }

if __name__ == "__main__":
    import uvicorn
    # Clean up port
    uvicorn.run(app, host="127.0.0.1", port=8000)
