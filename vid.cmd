@echo off
rem The one command for making videos. Type: vid
setlocal
set PYTHONUTF8=1
set HF_HUB_DISABLE_XET=1
set HF_HUB_DISABLE_TELEMETRY=1
set HF_HUB_DISABLE_SYMLINKS_WARNING=1
set "HERE=%~dp0"
if not exist "%HERE%.venv\Scripts\python.exe" goto notready
"%HERE%.venv\Scripts\python.exe" "%HERE%scripts\vid.py" %*
exit /b %ERRORLEVEL%

:notready
if /i not "%~1"=="doctor" goto setup
where py >nul 2>nul || goto setup
py -3 "%HERE%scripts\doctor.py"
exit /b %ERRORLEVEL%

:setup
echo The toolkit is not set up yet. Run setup.cmd first.
exit /b 1
