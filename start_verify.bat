@echo off
REM Start TrueVow VERIFY Service
REM Port: 8004 — Blockchain certificate timestamping (OpenTimestamps)
echo Starting VERIFY Service on port 8004...
cd /d "%~dp0"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8004 --reload
