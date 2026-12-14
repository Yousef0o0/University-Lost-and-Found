@echo off
cd /d "%~dp0"
echo Starting University Lost ^& Found Management System...
echo Open your browser at: http://127.0.0.1:5000
echo Press Ctrl+C to stop the server.
echo.
start "" http://127.0.0.1:5000
.\.venv\Scripts\python.exe app.py
pause
