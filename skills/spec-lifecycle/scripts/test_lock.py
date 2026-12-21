"""Tests of lock.py. Run: python3 -m pytest skills/spec-lifecycle/scripts/test_lock.py"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "lock.py"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


def test_second_session_is_refused_until_release(tmp_path):
    assert run("take", tmp_path, "--holder", "A", "--what", "step 1 round 2").returncode == 0
    r = run("take", tmp_path, "--holder", "B")
    assert r.returncode == 3 and "A (step 1 round 2)" in r.stdout
    assert run("release", tmp_path, "--holder", "B").returncode == 3
    assert run("release", tmp_path, "--holder", "A").returncode == 0
    assert run("take", tmp_path, "--holder", "B").returncode == 0


def test_same_holder_may_take_again(tmp_path):
    assert run("take", tmp_path, "--holder", "A").returncode == 0
    assert run("take", tmp_path, "--holder", "A", "--what", "carry").returncode == 0


def test_abandoned_lock_can_be_taken(tmp_path):
    (tmp_path / ".lifecycle.lock").write_text(json.dumps({"holder": "A", "since": "2026-01-01T00:00:00+00:00"}))
    r = run("take", tmp_path, "--holder", "B")
    assert r.returncode == 0 and "abandoned" in r.stdout


def test_force_and_status(tmp_path):
    run("take", tmp_path, "--holder", "A")
    assert "held" in run("status", tmp_path).stdout
    assert run("take", tmp_path, "--holder", "B", "--force").returncode == 0
    assert json.loads(run("status", tmp_path, "--json").stdout)["lock"]["holder"] == "B"
