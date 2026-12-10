#!/bin/bash
set -e
cd "$(dirname "$0")"
python3 backend/configure_api.py
read -r -p "Press Return to close."
