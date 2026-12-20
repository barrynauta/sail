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
    r = run(tmp_path, "sat: dsc\nrules:\n  packs: [core]\n  exclude: {NFR-09: set by APP rules}\n  own: [own.json]\n")
    assert r.returncode == 0, r.stderr
    rules = {x["id"]: x for x in json.loads((tmp_path / "RULES.json").read_text())}
    assert "APP-01" in rules and "DDD-01" in rules
    assert "NFR-09" not in rules and "MACH-01" not in rules and "BLG-api-scope" not in rules
    assert "NFR-09: set by APP rules" in (tmp_path / "RULES.md").read_text()


def test_no_rules_section_takes_the_sats_packs(tmp_path):
    r = run(tmp_path, "sat: dsc\n")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["packs"] == ["core", "services"]


def test_no_sat_stops(tmp_path):
    r = run(tmp_path, "process: x\n")
    assert r.returncode != 0 and "names no SAT" in r.stderr


def test_sat_md_lists_steps_channels_and_nfrs(tmp_path):
    (tmp_path / "lifecycle.yaml").write_text("sat: dsc\nchannels: [web]\n")
    r = subprocess.run([sys.executable, str(SCRIPT.parent / "sat.py"), str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    md = (tmp_path / "SAT.md").read_text()
    assert "Data Space Component SAT" in md and "writer-04-ux-ui.md" in md and "WCAG 2.1 level AA" in md
    assert (tmp_path / "RULES.md").exists()


def test_a_wrong_choice_stops(tmp_path):
    r = run(tmp_path, "sat: dsc\nrules:\n  packs: [native]\n")
    assert r.returncode != 0 and "unknown rule pack" in r.stderr


def test_personal_app_sat(tmp_path):
    (tmp_path / "lifecycle.yaml").write_text("sat: pna\nchannels: [macos, cli]\n")
    r = subprocess.run([sys.executable, str(SCRIPT.parent / "sat.py"), str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    md = (tmp_path / "SAT.md").read_text()
    assert "Personal App SAT" in md and "sats/pna/agents/writer-02-architecture.md" in md and "data integrity" in md
    assert "channels/macos/reviewer-ux.md" in md and "channels/cli/writer-04.md" in md
    rules = {x["id"] for x in json.loads((tmp_path / "RULES.json").read_text())}
    assert "NAT-15" in rules and "MACH-01" not in rules


def test_a_channel_the_sat_does_not_allow_stops(tmp_path):
    (tmp_path / "lifecycle.yaml").write_text("sat: pna\nchannels: [web]\n")
    r = subprocess.run([sys.executable, str(SCRIPT.parent / "sat.py"), str(tmp_path)], capture_output=True, text=True)
    assert r.returncode != 0 and "not part of SAT pna" in r.stderr
