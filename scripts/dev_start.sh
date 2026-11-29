#!/usr/bin/env bash
# Start MaxClipper on port 3000 (localhost only, NO --reload).
set -uo pipefail

cd /home/max/Documents/viralforge-ai

# Kill anything already on port 3000 so we can bind cleanly.
if command -v fuser >/dev/null 2>&1; then
  fuser -k 3000/tcp 2>/dev/null || true
elif command -v lsof >/dev/null 2>&1; then
  lsof -ti tcp:3000 | xargs -r kill 2>/dev/null || true
fi

# Deno must be on PATH per MASTER_GRAPH N0 spec.
export PATH="$HOME/.deno/bin:$PATH"

# Run uvicorn directly on 127.0.0.1:3000 without --reload so running jobs are not killed.
source venv/bin/activate
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 3000 &
sleep 3
echo "Server started on http://127.0.0.1:3000"
