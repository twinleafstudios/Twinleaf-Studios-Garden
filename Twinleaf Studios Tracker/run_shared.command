#!/bin/bash
set -e

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -r requirements.txt >/dev/null

IP_ADDR=$(ipconfig getifaddr en0 2>/dev/null || true)
if [ -z "$IP_ADDR" ]; then
  IP_ADDR=$(ipconfig getifaddr en1 2>/dev/null || true)
fi

PORT=8501

echo "Starting Twinleaf Tracker (shared mode)..."
if [ -n "$IP_ADDR" ]; then
  echo "Share this URL on your network: http://$IP_ADDR:$PORT"
else
  echo "Could not auto-detect your LAN IP."
  echo "App still running on port $PORT; check System Settings > Network for your IP."
fi

exec streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true
