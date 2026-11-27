#!/usr/bin/env bash
set -uo pipefail
PASS=0
FAIL=0

run_test() {
    local name="$1"
    local cmd="$2"
    echo "--- TEST: $name ---"
    if eval "$cmd" > /tmp/proof_${PASS}_${FAIL}.out 2>&1; then
        echo "  PASS: $name"
        PASS=$((PASS+1))
    else
        echo "  FAIL: $name"
        FAIL=$((FAIL+1))
        cat /tmp/proof_${PASS}_${FAIL}.out 2>/dev/null || true
    fi
}

# 1. Compile check
run_test "compile_all" "cd /home/max/Documents/viralforge-ai && python -c 'import app.main'"

# 2. Pytest
run_test "pytest_quick" "cd /home/max/Documents/viralforge-ai && python -m pytest tests/ -x -q --tb=short 2>&1 | tail -5"

# 3. Server health
run_test "server_health" "cd /home/max/Documents/viralforge-ai && timeout 10 python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 & sleep 3 && python -c 'import urllib.request; r = urllib.request.urlopen(\"http://localhost:8001/api/health\", timeout=3); print(\"Health:\", r.read().decode())' 2>&1"

# 4. API styles
run_test "api_styles" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_api_styles.py"

# 5. Offline e2e fixture
run_test "offline_e2e_fixture" "cd /home/max/Documents/viralforge-ai && python3 -c 'import subprocess; from pathlib import Path; test_dir = Path(\"/tmp/maxclipper_test_fixture\"); test_dir.mkdir(exist_ok=True); video_path = test_dir / \"test_input.mp4\"; cmd = [\"ffmpeg\", \"-y\", \"-f\", \"lavfi\", \"-i\", \"color=c=black:s=1080x1920:d=10\", \"-vf\", \"drawtext=text=\\\"Test Caption\\\":fontsize=60:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2\", str(video_path)]; result = subprocess.run(cmd, capture_output=True, text=True); print(f\"Video: rc={result.returncode}\"); from app.captions.aesthetic_caption_engine import generate_aesthetic_captions; words = [{\"word\": \"Test\", \"start\": 0.0, \"end\": 1.0}, {\"word\": \"Caption\", \"start\": 1.0, \"end\": 2.0}]; outputs = generate_aesthetic_captions(words); print(f\"Captions: {len(outputs)} entries\")'"

# 6. Style distinctness
run_test "style_distinctness" "cd /home/max/Documents/viralforge-ai && python3 -c 'import sys; sys.path.insert(0,\".\"); from app.styles.caption_styles import STYLE_DEFINITIONS; texts = []; [texts.append(v.get(\"emphasis_color\",\"\")) for v in STYLE_DEFINITIONS.values()]; uniq = len(set(texts)); print(f\"Distinct: {uniq}/{len(STYLE_DEFINITIONS)}\"); assert uniq == len(STYLE_DEFINITIONS), \"Not distinct!\"; print(\"PASS\")'"

# 7. verify-sync - using a script file
run_test "verify_sync" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_verify_sync.py"

# 8. UI honesty - using a script file
run_test "ui_honesty" "cd /home/max/Documents/viralforge-ai && python3 /tmp/test_ui_honesty.py"

# 9. git status
run_test "git_status" "cd /home/max/Documents/viralforge-ai && git status --short | wc -l | xargs -I{} echo \"changed: {} files\" && git log --oneline | head -5"

# 10. Final summary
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
