@echo off
cd /d "%~dp0"
set "PYTHON=..\ecocircuit\venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  if not exist ".venv\Scripts\python.exe" (
    echo Preparing EcoCircuit for first use...
    py -3 -m venv .venv
    if errorlevel 1 goto failed
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 goto failed
  )
  set "PYTHON=.venv\Scripts\python.exe"
)
"%PYTHON%" manage.py migrate
if errorlevel 1 goto failed
start "EcoCircuit server" cmd /k ""%PYTHON%" manage.py runserver 127.0.0.1:8001"
timeout /t 3 /nobreak >nul
start "" http://127.0.0.1:8001/
exit /b
:failed
echo Setup did not finish. Keep this window open and share the message above.
pause
