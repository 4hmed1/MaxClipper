#!/usr/bin/env bash
# Self-contained proof test suite - uses venv python3 directly
set -uo pipefail

cd /home/max/Documents/viralforge-ai

export MAXCLIPPER_DATA_DIR=/tmp/maxclipper_proof_$$
mkdir -p "$MAXCLIPPER_DATA_DIR"

echo "========================================="
echo "PROOF TEST SUITE"
echo "========================================="
echo ""

# Run the Python test suite using the venv python directly
# The venv python3 already has all packages installed
./venv/bin/python3 scripts/proof_test.py

RESULT=$?

echo ""
echo "========================================="
if [ $RESULT -eq 0 ]; then
    echo "OVERALL: PASS - All tests passed"
else
    echo "OVERALL: FAIL - Some tests failed"
fi
echo "========================================="

exit $RESULT