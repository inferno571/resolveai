@echo off
cd /d "%~dp0"
py -3 backend\configure_api.py
pause
