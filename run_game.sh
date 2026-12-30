#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

uv run uvicorn src.main:app --host 127.0.0.1 --port 8000 &
SERVER_PID=$!

cleanup() {
  if kill -0 "$SERVER_PID" 2>/dev/null; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

for _ in $(seq 1 40); do
  if curl -fsS http://localhost:8000/api/state >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done

if command -v google-chrome >/dev/null 2>&1; then
  google-chrome --kiosk --app=http://localhost:8000
elif command -v chromium >/dev/null 2>&1; then
  chromium --kiosk --app=http://localhost:8000
elif command -v chromium-browser >/dev/null 2>&1; then
  chromium-browser --kiosk --app=http://localhost:8000
elif command -v microsoft-edge >/dev/null 2>&1; then
  microsoft-edge --kiosk --app=http://localhost:8000
else
  echo "No Chrome/Chromium/Edge binary found. Open http://localhost:8000 manually."
  wait "$SERVER_PID"
fi
