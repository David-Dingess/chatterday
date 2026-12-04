@echo off
rem Opens the shared Browser's own Chrome profile on this PC, to sign in to things by hand.
rem (Google will not sign in from the Browser inside the app: scripts\browser-signin.ps1 says why.)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\browser-signin.ps1"
pause
