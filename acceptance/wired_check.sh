#!/usr/bin/env bash
# Fails if caption code is dead or the legacy path is still live.
cd "$(dirname "$0")/.." || exit 2
fail=0
for stray in app/audio_processor.py app/niche_classifier.py app/word_stacking.py app/color_theory.py app/motion_presets.py app/sfx_matrix.py app/pipeline_integration.py app/styles/niche_classifier.py app/styles/color_theory.py; do
  [ -e "$stray" ] && { echo "STRAY MODULE (move into app/captionkit): $stray"; fail=1; }
done
if [ -n "$(git ls-files 'app/captionkit/*.py' | grep -v __init__)" ]; then
  grep -q "captionkit" app/video_engine.py || { echo "render_clip does not use captionkit"; fail=1; }
fi
for f in $(git ls-files 'app/captionkit/*.py' | grep -v __init__); do
  m=$(basename "$f" .py)
  n=$(grep -rlE "(import|from)[^#]*\b$m\b" app maxclipper --include=*.py | grep -v "^$f$" | grep -v "/tests/" | wc -l)
  [ "$n" -eq 0 ] && { echo "DEAD (no importer): $f"; fail=1; }
done
grep -rn "KineticViral" app --include=*.py | grep -v __pycache__ && { echo "legacy KineticViral still present"; fail=1; }
[ $fail -eq 0 ] && echo "WIRED OK" || { echo "WIRED CHECK FAILED"; exit 1; }
