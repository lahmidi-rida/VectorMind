@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, multipart, sklearn, pypdf" 2>nul
if errorlevel 1 ".venv\Scripts\python.exe" -m pip install -r requirements-web.txt
if errorlevel 1 goto fail
echo Open http://127.0.0.1:8765
".venv\Scripts\python.exe" -m uvicorn api:app --host 127.0.0.1 --port 8765
:fail
pause
