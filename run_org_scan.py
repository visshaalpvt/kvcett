"""
=============================================================================
  Burnout & Focus Guardian — Autonomous Organizational Scan
=============================================================================
  Purpose : Scan the entire employee database (200+ users), run the AI
            Risk Engine on each person, and generate an aggregated
            Leadership Report identifying high-risk clusters.

  Outputs :
    1. leadership_report.txt (Summary stats)
    2. at_risk_employees.csv (Actionable list for HR/Managers)

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

import os
import csv
from datetime import date
from models.database import get_connection, get_last_n_days
from engine.risk_predictor import run_full_risk_analysis

def run_scan():
    print("=" * 70)
    print("  🔥 AUTONOMOUS ORGANIZATIONAL SCAN (AI ENGINE)")
    print("=" * 70)

    # 1. Get List of Unique Users
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT DISTINCT user_id FROM daily_checkins")
    
    users = [r["user_id"] for r in c.fetchall()]
    conn.close()
    
    print(f"  [Scan] Found {len(users)} unique employees to analyze.")
    
    # 2. Iterate and Analyze Each User
    
    risk_stats = {
        "High": 0,
        "Moderate": 0,
        "Low": 0,
        "Critical_Spiral": 0
    }
    
    high_risk_list = []
    
    for uid in users:
        # Run full analysis (Risk + Trend + Root Cause)
        report = run_full_risk_analysis(uid)
        
        if report.get("status") == "no_data":
            continue
            
        risk_class = report["risk_class"]
        risk_score = report["risk_score"]
        accel = report["acceleration"]["acceleration_detected"]
        
        # Stats
        risk_stats[risk_class] += 1
        if accel:
            risk_stats["Critical_Spiral"] += 1
            
        # Flag High Risk Employees
        if risk_class == "High" or accel:
            cause = report["root_causes"][0]["label"]
            high_risk_list.append({
                "User": uid,
                "RiskScore": risk_score,
                "Class": risk_class,
                "Spiral": "Yes" if accel else "No",
                "RootCause": cause,
                "ForecastProbability": f"{report['forecast']['collapse_probability']:.0%}"
            })

    # 3. Generate Reports
    
    # -- A. Leadership Report (Summary) --
    
    report_lines = [
        "==================================================",
        "  LEADERSHIP RISK REPORT",
        f"  Date: {date.today()}",
        f"  Total Scanned: {len(users)}",
        "==================================================",
        "",
        "  RISK DISTRIBUTION:",
        f"  🔴 High Risk:      {risk_stats['High']} employees ({risk_stats['High']/len(users):.1%})",
        f"  🟡 Moderate Risk:  {risk_stats['Moderate']} employees ({risk_stats['Moderate']/len(users):.1%})",
        f"  🟢 Low Risk:       {risk_stats['Low']} employees ({risk_stats['Low']/len(users):.1%})",
        "",
        f"  ⚠️ CRITICAL SPIRALS DETECTED: {risk_stats['Critical_Spiral']}",
        "     (Employees showing accelerating burnout patterns)",
        "",
        "  Top 5 High-Risk Employees:",
    ]
    
    # Sort by risk score descending
    sorted_risk = sorted(high_risk_list, key=lambda x: x["RiskScore"], reverse=True)
    
    for i, emp in enumerate(sorted_risk[:5], 1):
        report_lines.append(f"  {i}. {emp['User']} (Score: {emp['RiskScore']}) - Cause: {emp['RootCause']}")

    report_path = "leadership_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
        
    print(f"\n  [Report] Summary generated: {report_path}")

    # -- B. CSV Export (Action List) --
    
    csv_path = "at_risk_employees.csv"
    if sorted_risk:
        keys = sorted_risk[0].keys()
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(sorted_risk)
            
        print(f"  [Export] Detailed CSV list generated: {csv_path}")
    else:
        print("  [Export] No high-risk employees found to export.")

    print("\n  ✅ Scan Complete.")


if __name__ == "__main__":
    run_scan()
