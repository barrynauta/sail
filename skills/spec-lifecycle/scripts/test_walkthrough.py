"""Tests of walkthrough.py through check_ids.py, health.py and sat.py.
Run: python3 -m pytest skills/spec-lifecycle/scripts/test_walkthrough.py"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITS = "# Situations\n\n| Id | The moment |\n|---|---|\n| SIT-1 | On the train. |\n| SIT-2 | Sunday. |\n"
FLOWS = ("# Requirements\n\n| Id | Step |\n|---|---|\n| FLOW.01 | Keep a link (SIT-1) |\n"
         "| FLOW.02 | Pick an article |\n| FLOW.03 | Clean up, no situation: upkeep |\n| FLOW.04 | Find it (SIT-9) |\n")
WALK = ("# Walkthrough\n\nSecond look: {}\n\n| # | Situation | What happened | Touches | Proposal | Decision |\n"
        "|---|---|---|---|---|---|\n| H1 | SIT-1 | Hesitated. | none | Leave it. | {} |\n")


def make(tmp, sat="pna", extra=""):
    (tmp / "01-requirements").mkdir()
    (tmp / "01-requirements/REQUIREMENTS.md").write_text(FLOWS)
    (tmp / "lifecycle.yaml").write_text(f"sat: {sat}\nprefixes: {{requirement: APP-R, process_step: FLOW, story: US}}\n{extra}")
    return tmp


def run(script, tmp, *a):
    return subprocess.run([sys.executable, str(HERE / script), str(tmp), *a], capture_output=True, text=True)


def codes(tmp):
    return [(x["code"], x["msg"].split()[0]) for x in json.loads(run("check_ids.py", tmp, "--json").stdout)["findings"]
            if "SIT" in x["code"]]


def test_flows_name_a_known_situation(tmp_path):
    make(tmp_path)
    (tmp_path / "01-requirements/SITUATIONS.md").write_text(SITS)
    assert sorted(codes(tmp_path)) == [("FLOW-SIT", "FLOW.02"), ("SIT-UNRES", "SIT-9"), ("SIT-UNUSED", "SIT-2:")]


def test_an_older_process_gets_one_warning_and_another_sat_none(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    assert [c for c, _ in codes(make(tmp_path / "a"))] == ["SIT-NONE"]
    assert codes(make(tmp_path / "b", sat="dsc")) == []


def test_step_1_is_not_approved_before_the_walkthrough_is_done(tmp_path):
    make(tmp_path)
    ok = ("--approve", "01", "--by", "owner")
    w = tmp_path / "01-requirements/WALKTHROUGH.md"
    p = run("health.py", tmp_path, *ok)
    assert p.returncode == 3 and "not done" in p.stderr and not (tmp_path / "validation").exists()
    w.write_text(WALK.format("<date>", ""))
    p = run("health.py", tmp_path, *ok)
    assert p.returncode == 3 and "second look" in p.stderr and "H1 has no decision" in p.stderr
    w.write_text(WALK.format("23 Dec 2026", "23 Dec 2026: leave it"))
    assert run("health.py", tmp_path, *ok).returncode == 0


def test_a_reason_skips_it_and_other_steps_and_sats_are_free(tmp_path):
    for name, sat, extra, nn in (("a", "pna", 'walkthrough_skipped: "no user yet"\n', "01"), ("b", "pna", "", "02"),
                                 ("c", "dsc", "", "01")):
        (tmp_path / name).mkdir()
        assert run("health.py", make(tmp_path / name, sat, extra), "--approve", nn, "--by", "x").returncode == 0


def test_sat_md_names_the_walkthrough_only_for_the_personal_app(tmp_path):
    for name, sat, ch, there in (("a", "pna", "macos", True), ("b", "dsc", "web", False)):
        (tmp_path / name).mkdir()
        make(tmp_path / name, sat, f"channels: [{ch}]\n")
        p = run("sat.py", tmp_path / name)
        assert p.returncode == 0, p.stderr
        assert ("closes with a walkthrough" in (tmp_path / name / "SAT.md").read_text()) is there
