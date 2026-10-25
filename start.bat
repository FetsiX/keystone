@echo off
rem Keystone launcher: installs the two libraries, sets up the encrypted
rem history the first time, then opens the app in your browser.
cd /d "%~dp0"
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (
  echo Python 3.9 or newer is needed. Get it from https://www.python.org/downloads/ and run this again.
  pause
  exit /b 1
)
echo Checking libraries...
%PY% -m pip install --quiet --disable-pip-version-check -r requirements.txt
if not exist "data\password_history.enc.csv" (
  echo First run: encrypting the password-history dataset...
  %PY% setup_data.py || (pause & exit /b 1)
)
%PY% app.py
pause
