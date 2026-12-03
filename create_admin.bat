@echo off
cd /d "%~dp0"
set "PYTHON=..\ecocircuit\venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  echo Start run_local.bat once first so the project environment is ready.
  pause
  exit /b 1
)
"%PYTHON%" manage.py createsuperuser
pause
