@echo off
echo ========================================================
echo   BURNOUT & FOCUS GUARDIAN -- AUTONOMOUS LAUNCHER
echo ========================================================

echo.
echo [1/3] Ingesting new data from data_input/employees.csv...
call py ingest_bulk_data.py

echo.
echo [2/3] Running Organizational Risk Scan...
call py run_org_scan.py

echo.
echo [3/3] Starting Guardian Server & Dashboard...
echo Open http://127.0.0.1:8000/static/index.html in your browser.
call py app.py
