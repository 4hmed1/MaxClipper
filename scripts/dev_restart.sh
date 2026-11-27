#!/usr/bin/env bash
# Kill any existing process on port 3000
fuser -k 3000/tcp 2>/dev/null || true
# Start with Python venv
cd /home/max/Documents/viralforge-ai
source venv/bin/activate
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 3000 &
sleep 3
echo "Server started on http://localhost:3000"
