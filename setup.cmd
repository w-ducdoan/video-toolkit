@echo off
rem Sets up the toolkit on this computer. Safe to run again. It asks before installing any program.
rem   setup.cmd               the normal setup
rem   setup.cmd -Vietnamese   also adds the Vietnamese voices
rem   setup.cmd -Install      installs missing programs without asking
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
exit /b %ERRORLEVEL%
