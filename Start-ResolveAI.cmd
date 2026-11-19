@echo off
setlocal
cd /d "%~dp0"
if not exist "backend\.venv\Scripts\python.exe" (
  py -3 -m venv backend\.venv || goto :failed
)
backend\.venv\Scripts\python.exe -c "import fastapi,uvicorn,pydantic_settings,httpx,multipart,numpy" >nul 2>&1
if errorlevel 1 (
  backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-lab.txt || goto :failed
)
pushd frontend
if not exist node_modules\vite\bin\vite.js (
  call npm ci || goto :failed
)
call npm run build || goto :failed
popd
backend\.venv\Scripts\python.exe backend\launch_lab.py
if errorlevel 1 goto :failed
exit /b 0
:failed
echo ResolveAI could not start. The error is shown above.
pause
exit /b 1
