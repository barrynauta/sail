"""Tests of rules.py. Run: python3 -m pytest skills/spec-lifecycle/scripts/test_rules.py"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "rules.py"


def run(proc, lifecycle):
    (proc / "lifecycle.yaml").write_text(lifecycle)
    return subprocess.run([sys.executable, str(SCRIPT), str(proc), "--json"], capture_output=True, text=True)


def test_core_pack_with_own_rules_and_an_exclusion(tmp_path):
    (tmp_path / "own.json").write_text(json.dumps([{"id": "APP-01", "rule": "native", "level": "MUST"}]))
    r = run(tmp_path, "rules:\n  packs: [core]\n  exclude: {NFR-09: set by APP rules}\n  own: [own.json]\n")
    assert r.returncode == 0, r.stderr
    rules = {x["id"]: x for x in json.loads((tmp_path / "RULES.json").read_text())}
    assert "APP-01" in rules and "DDD-01" in rules
    assert "NFR-09" not in rules and "MACH-01" not in rules and "BLG-api-scope" not in rules
    assert "NFR-09: set by APP rules" in (tmp_path / "RULES.md").read_text()


def test_no_rules_section_keeps_every_engine_rule(tmp_path):
    r = run(tmp_path, "process: x\n")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["packs"] == ["core", "services"]


def test_a_wrong_choice_stops(tmp_path):
    r = run(tmp_path, "rules:\n  packs: [native]\n")
    assert r.returncode != 0 and "unknown rule pack" in r.stderr
