#!/bin/bash
set -e

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -r requirements.txt >/dev/null

echo "Starting Twinleaf Tracker (local only)..."
echo "Open: http://localhost:8501"
exec streamlit run app.py --server.headless true
