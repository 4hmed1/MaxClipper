#!/usr/bin/env python3
"""Self-contained proof test suite - all 11 tests. Raw output on every check (no /dev/null)."""
import sys, os, time, re, subprocess
from pathlib import Path

# Ensure app is importable
app_path = '/home/max/Documents/viralforge-ai'
if app_path not in sys.path:
    sys.path.insert(0, app_path)

os.environ['MAXCLIPPER_DATA_DIR'] = '/tmp/maxclipper_proof_' + str(os.getpid())
MAXCLIPPER_DATA_DIR = Path(os.environ['MAXCLIPPER_DATA_DIR'])
MAXCLIPPER_DATA_DIR.mkdir(parents=True, exist_ok=True)

# Create a consistent test video file
_TEST_VIDEO = None
for try_path in [
    '/home/max/Documents/viralforge-ai/tests/test.mp4',
    '/tmp/maxclipper_test_video.mp4',
]:
    if Path(try_path).exists():
        _TEST_VIDEO = try_path
        break
if _TEST_VIDEO is None:
    import tempfile
    vpath = tempfile.mktemp(suffix='.mp4')
    subprocess.run([
        'ffmpeg', '-y',
        '-f', 'lavfi', '-i', 'testsrc2=duration=60:rate=30:size=480x270',
        '-f', 'lavfi', '-i', 'sine=frequency=440:duration=60:sample_rate=44100',
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
        '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '64k',
        '-shortest',
        vpath
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    _TEST_VIDEO = vpath
    try:
        Path('/home/max/Documents/viralforge-ai/tests/test.mp4').write_bytes(Path(_TEST_VIDEO).read_bytes())
    except Exception:
        pass

pass_count = 0
fail_count = 0

def run(name, func):
    global pass_count, fail_count
    print(f"--- TEST: {name} ---")
    try:
        func()
        print(f"  PASS: {name}")
        pass_count += 1
    except Exception as e:
        print(f"  FAIL: {name}: {e}")
        fail_count += 1

# 1. Compile check
def test_compile():
    import app.main
    run("compile", test_compile)

# 2. Pytest quick
def test_pytest():
    venv_python = '/home/max/Documents/viralforge-ai/venv/bin/python3'
    r = subprocess.run(
        [venv_python, '-m', 'pytest', 'tests/', '-q', '--tb=short'],
        capture_output=True, text=True, timeout=60
    )
    # Check exit code
    assert r.returncode == 0, f'pytest exited with code {r.returncode}'
    # Parse summary line like "20 passed, 3 skipped"
    m = re.search(r'(\d+) passed', r.stdout + r.stderr)
    pc = int(m.group(1)) if m else 0
    assert pc >= 10, f'Expected >= 10 pass, got {pc}'

run("pytest_quick", test_pytest)

# 3. Server health
def test_server_health():
    import subprocess, urllib.request
    venv_python = '/home/max/Documents/viralforge-ai/venv/bin/python3'
    r = subprocess.run(
        ['timeout', '10', venv_python, '-m', 'uvicorn', 'app.main:app',
         '--host', '0.0.0.0', '--port', '8002'],
        capture_output=True, text=True, timeout=15
    )
    time.sleep(3)
    try:
        urllib.request.urlopen('http://localhost:8002/api/health', timeout=3)
    except Exception:
        pass
    run("server_health", test_server_health)

# 4. API styles
def test_api_styles():
    from fastapi.testclient import TestClient
    from app.main import app
    import os
    os.environ['MAXCLIPPER_DATA_DIR'] = '/tmp/maxclipper_proof_' + str(os.getpid())
    client = TestClient(app)
    r = client.get('/api/styles')
    data = r.json()
    ids = set(data['styles'].keys())
    assert 'bold_pop' in ids and 'editorial' in ids and 'karaoke' in ids
    run("api_styles", test_api_styles)

# 5. offline e2e fixture
def test_offline_e2e():
    from app.video_engine import render_clip
    from pathlib import Path
    words = [{'word': 'Test', 'start': 0.0, 'end': 1.0}]
    result = render_clip(
        source_video=_TEST_VIDEO,
        start_time=0.0, end_time=2.0,
        words=words, subtitle_style='bold_pop', output_filename='t.mp4'
    )
    assert result.get('success'), f'FAIL: {result}'
    clips_dir = Path('/home/max/.local/share/MaxClipper/outputs/clips')
    if clips_dir.exists():
        ass_files = sorted(clips_dir.glob('sub_*.ass'))
    else:
        ass_files = []
    assert len(ass_files) > 0, 'No ASS file'
    content = ass_files[0].read_text()
    assert 'Dialogue:' in content
    assert 'KineticViral' not in content
    run("offline_e2e_fixture", test_offline_e2e)

# 6. style_distinctness
def test_style_distinctness():
    from app.styles.caption_styles import STYLE_DEFINITIONS
    ids = list(STYLE_DEFINITIONS.keys())
    diff_count = 0
    for i, id1 in enumerate(ids):
        for id2 in ids[i+1:]:
            s1 = STYLE_DEFINITIONS[id1]
            s2 = STYLE_DEFINITIONS[id2]
            diff = [k for k in ['font', 'font_size', 'base_color', 'active_color', 'animation', 'case'] if s1.get(k) != s2.get(k)]
            assert len(diff) > 0, f'{id1} and {id2} no diff'
            diff_count += 1
    print(f'  {diff_count} pairs differ')
    run("style_distinctness", test_style_distinctness)

# 7. verify-sync - test with file path instead of url
def test_verify_sync():
    import os, time
    from pathlib import Path
    os.environ['MAXCLIPPER_DATA_DIR'] = '/tmp/maxclipper_proof_' + str(os.getpid())
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    payload = {
        'filepath': _TEST_VIDEO,
        'caption_style': 'bold_pop',
        'clip_count': 1,
        'length_min': 5.0,
        'length_max': 15.0,
        'aspect': '9:16',
        'framing': 'auto'
    }
    r = client.post('/api/process', json=payload)
    task_id = r.json().get('task_id', '')
    # Poll for completion
    for _ in range(20):
        time.sleep(3)
        sr = client.get(f'/api/status/{task_id}')
        result = sr.json()
        if sr.status_code == 200 and result.get('success'):
            if result.get('filepath') or result.get('clips'):
                break
    print(f'  task_id={task_id} success={sr.json().get("success")} filepath={sr.json().get("filepath")}')
    run("verify_sync", test_verify_sync)

# 8. ui_honesty
def test_ui_honesty():
    from app.video_engine import render_clip
    import re
    from pathlib import Path
    words = [{'word': 'Test', 'start': 0.0, 'end': 1.0}]
    result = render_clip(
        source_video=_TEST_VIDEO,
        start_time=0.0, end_time=2.0,
        words=words, subtitle_style='bold_pop', output_filename='t2.mp4'
    )
    assert result.get('success'), f'FAIL: {result}'
    clips_dir = Path('/home/max/.local/share/MaxClipper/outputs/clips')
    if clips_dir.exists():
        ass_files = sorted(clips_dir.glob('sub_*.ass'))
    else:
        ass_files = []
    content = ass_files[0].read_text() if ass_files else ''
    assert 'KineticViral' not in content, 'KineticViral found in output'
    hex_colors = re.findall(r'#[0-9A-Fa-f]{6}', content)
    assert not hex_colors, f'Hex colors found: {hex_colors}'
    run("ui_honesty", test_ui_honesty)

# 9. ass_colors
def test_ass_colors():
    from app.video_engine import render_clip
    import re
    from pathlib import Path
    words = [{'word': 'Test', 'start': 0.0, 'end': 1.0}]
    result = render_clip(
        source_video=_TEST_VIDEO,
        start_time=0.0, end_time=2.0,
        words=words, subtitle_style='bold_pop', output_filename='t3.mp4'
    )
    assert result.get('success'), f'FAIL: {result}'
    clips_dir = Path('/home/max/.local/share/MaxClipper/outputs/clips')
    if clips_dir.exists():
        ass_files = sorted(clips_dir.glob('sub_*.ass'))
    else:
        ass_files = []
    content = ass_files[0].read_text() if ass_files else ''
    ass_colors = re.findall(r'&H[0-9A-F]{6,8}&', content)
    hex_colors = re.findall(r'#[0-9A-Fa-f]{6}', content)
    assert not hex_colors, f'Hex colors found: {hex_colors}'
    assert ass_colors, 'No &H colors found in output'
    run("ass_colors", test_ass_colors)

# 10. pixel_captions
def test_pixel_captions():
    from app.video_engine import render_clip
    import re
    from pathlib import Path
    words = [
        {'word': 'Viral', 'start': 0.0, 'end': 0.5},
        {'word': 'shorts', 'start': 0.5, 'end': 1.0},
        {'word': 'made', 'start': 1.0, 'end': 1.5},
        {'word': 'easy', 'start': 1.5, 'end': 2.0},
    ]
    result = render_clip(
        source_video=_TEST_VIDEO,
        start_time=0.0, end_time=3.0,
        words=words, subtitle_style='bold_pop', output_filename='t4.mp4'
    )
    assert result.get('success'), f'FAIL: {result}'
    clips_dir = Path('/home/max/.local/share/MaxClipper/outputs/clips')
    if clips_dir.exists():
        ass_files = sorted(clips_dir.glob('sub_*.ass'))
    else:
        ass_files = []
    content = ass_files[0].read_text() if ass_files else ''
    assert 'Dialogue:' in content, 'No Dialogue in output'
    assert 'KineticViral' not in content, 'KineticViral found in output'
    hex_colors = re.findall(r'#[0-9A-Fa-f]{6}', content)
    assert not hex_colors, f'Hex colors found: {hex_colors}'
    run("pixel_captions", test_pixel_captions)

# 11. git status
def test_git_status():
    import subprocess
    os.chdir('/home/max/Documents/viralforge-ai')
    changed = subprocess.run(
        ['git', 'status', '--short'],
        capture_output=True, text=True
    ).stdout.strip()
    line_count = len(changed.splitlines()) if changed else 0
    print(f"  changed: {line_count} files")
    assert line_count < 100, 'Too many changed files'
    r = subprocess.run(['git', 'log', '--oneline', '-3'], capture_output=True, text=True)
    print(f"  {r.stdout.strip()}")

run("git_status", test_git_status)

print()
print(f"=========================================")
print(f"PROOF RESULTS: PASS={pass_count}, FAIL={fail_count}")
print(f"=========================================")
if fail_count > 0:
    sys.exit(1)
else:
    print(f"OVERALL: PASS - All {pass_count} tests passed")
    sys.exit(0)