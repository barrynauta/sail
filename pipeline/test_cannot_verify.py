"""Tests of the CANNOT VERIFY outcome of acceptance.py (25 Dec 2026).
Run: python3 -m pytest pipeline/test_cannot_verify.py"""
import acceptance

BLOCK = ["regressions", "server_errors", "criteria"]
S = {"criteria_live": 255, "criteria_with_a_scenario": 255, "criteria_all_passing": 254}


def res(fuzz=(None, "no fuzz result")):
    return {"regressions": (True, "0 of 0"), "server_errors": fuzz, "criteria": (True, "254 of 255")}


def test_a_missing_blocking_result_is_a_reason():
    why = acceptance.unverifiable(res(), BLOCK, S, 50)
    assert why and "server_errors" in why[0]


def test_a_step_the_sat_skips_is_not_applicable():
    # Werf run 2c: the pna SAT skips fuzz on purpose, so "no fuzz result" is no reason
    assert acceptance.unverifiable(res(), BLOCK, S, 50, skipped={"fuzz"}) == []


def test_too_few_tested_criteria_is_a_reason():
    s = {"criteria_live": 100, "criteria_with_a_scenario": 40, "criteria_all_passing": 40}
    why = acceptance.unverifiable(res((True, "0 server errors")), BLOCK, s, 50)
    assert len(why) == 1 and "40 of 100" in why[0]


def test_no_live_criteria_is_a_reason():
    why = acceptance.unverifiable(res((True, "0")), BLOCK, {}, 50)
    assert why == ["no live criteria to judge"]


def test_a_failed_blocking_check_wins():
    assert acceptance.verdict_of(["criteria"], ["x"], True) == "NOT GOOD ENOUGH"


def test_cannot_verify_decides_only_when_the_cycle_says_so():
    assert acceptance.verdict_of([], ["x"], False) == "GOOD ENOUGH"
    assert acceptance.verdict_of([], ["x"], True) == "CANNOT VERIFY"
    assert acceptance.verdict_of([], [], True) == "GOOD ENOUGH"


def test_the_default_bar_keeps_the_current_cycle():
    assert acceptance.DEFAULTS["cannot_verify"] is False
