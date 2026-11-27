#!/usr/bin/env bash
set -uo pipefail
PASS=0
FAIL=0

source /home/max/Documents/viralforge-ai/venv/bin/activate

run_test() {
    local name="$1"
    local cmd="$2"
    echo "--- TEST: $name ---"
    # Use 'source venv/bin/activate && cmd' inline
    if eval "source /home/max/Documents/viralforge-ai/venv/bin/activate && $cmd" > /tmp/proof_${PASS}_${FAIL}.out 2>&1; then
        echo "  PASS: $name"
        PASS=$((PASS+1))
    else
        echo "  FAIL: $name"
        FAIL=$((FAIL+1))
        cat /tmp/proof_${PASS}_${FAIL}.out 2>/dev/null || true
    fi
}

export MAXCLIPPER_DATA_DIR=/tmp/maxclipper_proof_$$
mkdir -p "$MAXCLIPPER_DATA_DIR"

# 1. Compile check
run_test "compile_all" "cd /home/max/Documents/viralforge-ai && python -c 'import app.main'"

# 2. Pytest
run_test "pytest_quick" "cd /home/max/Documents/viralforge-ai && python -m pytest tests/ -x -q --tb=short 2>&1 | tail -5"

# 3. Server health
run_test "server_health" "cd /home/max/Documents/viralforge-ai && timeout 10 python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 & sleep 3 && python -c 'import urllib.request; r = urllib.request.urlopen(\"http://localhost:8001/api/health\", timeout=3); print(\"Health:\", r.read().decode())' 2>&1"

# 4. API styles
run_test "api_styles" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_api_styles.py"

# 5. Offline e2e fixture
run_test "offline_e2e_fixture" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_offline_e2e.py"

# 6. Style distinctness
run_test "style_distinctness" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_style_distinctness.py"

# 7. verify-sync
run_test "verify_sync" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_verify_sync.py"

# 8. ui_honesty
run_test "ui_honesty" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_ui_honesty.py"

# 9. ASS color check (no #hex colors)
run_test "ass_colors" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_ass_colors.py"

# 10. Pixel caption test (render with/without captions, compare pixels)
run_test "pixel_captions" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_pixel_captions.py"

# 11. git status
run_test "git_status" "cd /home/max/Documents/viralforge-ai && git status --short | wc -l | xargs -I{} echo \"changed: {} files\" && git log --oneline | head -5"

# 12. Final summary
echo ""
echo "========================================="
echo "PROOF RESULTS"
echo "========================================="
echo "PASS: $PASS"
echo "FAIL: $FAIL"
echo "========================================="
if [ "$FAIL" -gt 0 ]; then
    echo "OVERALL: FAIL - $FAIL test(s) failed, $PASS passed"
    exit 1
else
    echo "OVERALL: PASS - All $PASS tests passed"
    exit 0
fi