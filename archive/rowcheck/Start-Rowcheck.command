#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x backend/.venv/bin/python ]; then python3 -m venv backend/.venv; fi
if ! backend/.venv/bin/python -c 'import flask,pydantic_settings,httpx' 2>/dev/null; then
  backend/.venv/bin/python -m pip install -r backend/requirements.txt
fi
cd frontend
if [ ! -f node_modules/vite/bin/vite.js ]; then npm ci; fi
npm run build
cd ..
backend/.venv/bin/python backend/launch_lab.py

