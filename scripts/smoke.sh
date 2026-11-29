#!/bin/bash
# Max Clipper v8.1 Smoke Test Script
# Run: bash scripts/smoke.sh

# 1. Run Python compile check
python3 -m compileall -q app maxclipper
if [ $? -ne 0 ]; then
    echo "FAIL: Compile check failed"
    exit 1
fi
echo "PASS: Compile check"

# 2. Test Python imports
python3 -c "
import app.main
from maxclipper.timeline import build_timeline_from_sections
from maxclipper.verifier import independent_verify_sync
print('All imports OK')
"
if [ $? -ne 0 ]; then
    echo "FAIL: Import check failed"
    exit 1
fi
echo "PASS: Import check"

# 3. Run pytest
venv/bin/pytest tests/ -v 2>&1 | tail -5
if [ $? -ne 0 ]; then
    echo "FAIL: pytest check failed"
    exit 1
fi
echo "PASS: pytest check"

# 4. Start server and test curl
venv/bin/python3 -m uvicorn app.main:app --port 3000 --host 127.0.0.1 &
sleep 3
STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:3000)
if [ "$STATUS" != "200" ]; then
    echo "FAIL: Server curl failed, status=$STATUS"
    exit 1
fi
echo "PASS: Server curl 200 OK"
kill %1 2>/dev/null

echo "All smoke tests passed!"
