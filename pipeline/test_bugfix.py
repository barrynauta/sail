"""Tests of the bug-fix workflow (pipeline/bugfix.py, steps bug_test, reproduce and bug_fix of run.py).
Run: python3 -m pytest pipeline/test_bugfix.py"""
import json

import bugfix
import run


def report(*scenarios):
    """A behave JSON report with one feature; scenarios: (name, status, tags)."""
    return json.dumps([{"name": "Day view", "elements": [
        {"type": "scenario", "name": n, "status": s, "tags": list(t)} for n, s, t in scenarios]}])


def test_next_reg_id_follows_the_register_and_the_features():
    assert bugfix.next_reg_id("| REG-002 |", "@REG-007") == "REG-008"
    assert bugfix.next_reg_id() == "REG-001"


def test_reg_status_reads_the_tagged_scenario():
    st = bugfix.statuses(report(("jump", "failed", ["regression", "REG-003"]), ("other", "passed", [])))
    assert bugfix.reg_status(st, "REG-003") == "failed"
    assert bugfix.reg_status(st, "REG-009") == "missing"


def test_one_failing_outline_row_fails_the_scenario():
    st = bugfix.statuses(report(("jump", "passed", ["REG-003"]), ("jump", "failed", ["REG-003"])))
    assert bugfix.reg_status(st, "REG-003") == "failed"


def test_fix_proven_needs_red_then_green_and_nothing_broken():
    before = bugfix.statuses(report(("jump", "failed", ["REG-003"]), ("other", "passed", [])))
    after = bugfix.statuses(report(("jump", "passed", ["REG-003"]), ("other", "passed", [])))
    assert bugfix.judge_maps(before, after, "REG-003")["verdict"] == "FIX PROVEN"


def test_a_test_that_passed_on_the_bug_proves_nothing():
    before = bugfix.statuses(report(("jump", "passed", ["REG-003"])))
    after = bugfix.statuses(report(("jump", "passed", ["REG-003"])))
    res = bugfix.judge_maps(before, after, "REG-003")
    assert res["verdict"] == "FIX NOT PROVEN" and "did not fail" in res["why"][0]


def test_a_scenario_broken_by_the_fix_makes_it_unproven():
    before = bugfix.statuses(report(("jump", "failed", ["REG-003"]), ("other", "passed", [])))
    after = bugfix.statuses(report(("jump", "passed", ["REG-003"]), ("other", "failed", [])))
    res = bugfix.judge_maps(before, after, "REG-003")
    assert res["verdict"] == "FIX NOT PROVEN" and res["broke"] == ["Day view: other"]


def test_the_bug_steps_come_before_the_stack_and_seal_the_suite():
    i = run.STEPS.index
    assert i("review") < i("bug_test") < i("reproduce") < i("bug_fix") < i("stack")
    assert "bug_test" in run.SEAL_AFTER and set(run.BUG_STEPS) <= set(run.SEAL_CHECKED)


def test_the_briefs_have_the_new_sections():
    assert "{REG}" in run.brief("40-test-writer.md", "## 41: bug test")
    assert "never see" in run.brief("50-code-writer.md", "## 56: bug fix").lower() or \
        "do not see the test" in run.brief("50-code-writer.md", "## 56: bug fix")
