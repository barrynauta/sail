"""Tests of the AI risk check (pipeline/ai_risk.py). Run: python3 -m pytest pipeline/test_ai_risk.py"""
import ai_risk

BASE = {"ai_act_tier": "minimal", "data_level": 1, "rationale": "public specs", "confirmed_by": "a person", "account": "corporate"}


def run(ai=None, agents=None, env=None):
    prof = {"agents": agents or {}}
    if ai is not None:
        prof["ai_risk"] = ai
    ok, err, warn, _ = ai_risk.check(prof, env=env or {})
    return ok, err, warn


def test_public_on_anthropic_passes():
    assert run(BASE)[0]


def test_missing_block_fails():
    ok, err, _ = run(None)
    assert not ok and "no ai_risk in the governance layer" in err[0]


def test_internal_data_refuses_external_provider():
    ok, err, _ = run({**BASE, "data_level": 2})
    assert not ok and any("not allowed at data level 2" in e for e in err)


def test_internal_data_on_bedrock_eu_passes():
    assert run({**BASE, "data_level": 2}, env={"CLAUDE_CODE_USE_BEDROCK": "1"})[0]


def test_level_3_only_ec_internal():
    ok, err, _ = run({**BASE, "data_level": 3}, agents={"provider": "ollama-local"})
    assert not ok
    assert not run({**BASE, "data_level": 3}, agents={"provider": "gpt-at-ec"})[0]   # GPT@EC: cleared up to CU
    assert run({**BASE, "data_level": 3}, agents={"provider": "ai-at-ec-mistral"})[0]


def test_level_4_always_fails():
    ok, err, _ = run({**BASE, "data_level": 4}, agents={"provider": "ai-at-ec-mistral"})
    assert not ok and any("data_level 4" in e for e in err)


def test_prohibited_and_unconfirmed_high_risk_fail():
    assert not run({**BASE, "ai_act_tier": "prohibited"})[0]
    assert not run({**BASE, "ai_act_tier": "high-risk", "confirmed_by": ""})[0]
    assert run({**BASE, "ai_act_tier": "high-risk"})[0]


def test_unknown_model_fails():
    ok, err, _ = run(BASE, agents={"models": {"write_code": "some-other-model"}})
    assert not ok and "not in the allow-list models" in err[0]


def test_web_tools_refused_above_level_1():
    ok, err, _ = run({**BASE, "data_level": 2}, agents={"provider": "gpt-at-ec", "allowed_tools": ["Read", "WebFetch"]})
    assert not ok and any("WebFetch" in e for e in err)


def test_personal_account_fails():
    assert not run({**BASE, "account": "personal"})[0]


def test_acknowledgement_line():
    line = ai_risk.acknowledgement(["sonnet", "default"], year=2026)
    assert line == "© European Union 2026. Some content was created using Claude Code (Anthropic, models sonnet)."


def _with_governance(gov, ai, agents=None, env=None):
    saved = ai_risk.governance
    ai_risk.governance = lambda: (gov, "governance/ai-risk.yaml")
    try:
        return run(ai, agents, env)
    finally:
        ai_risk.governance = saved


def test_governance_value_is_inherited():
    ok, err, _ = _with_governance(BASE, None)
    assert ok, err


def test_component_may_tighten_governance():
    ok, err, _ = _with_governance(BASE, {"data_level": 2}, env={"CLAUDE_CODE_USE_BEDROCK": "1"})
    assert ok, err


def test_component_may_not_loosen_governance():
    ok, err, _ = _with_governance({**BASE, "data_level": 2}, {"data_level": 1})
    assert not ok and any("looser" in e for e in err)


PERSONAL = {"work": "personal", "ai_act_tier": "minimal", "private_data": False, "rationale": "my own app", "confirmed_by": "a person"}


def test_personal_work_passes_on_a_personal_account_without_exception():
    for acct in ({}, {"account": "personal"}):
        ok, err, warn = run({**PERSONAL, **acct})
        assert ok, err
        assert not any("account" in w or "CNECT" in w for w in warn)


def test_no_type_of_work_means_commission():
    ok, err, _ = run({**BASE, "account": "personal"})
    assert not ok and any("CNECT" in e for e in err)


def test_personal_work_must_say_whether_there_is_private_data():
    ai = {k: v for k, v in PERSONAL.items() if k != "private_data"}
    ok, err, _ = run(ai)
    assert not ok and any("private_data" in e for e in err)


def test_personal_private_data_only_on_a_local_model():
    ai = {**PERSONAL, "private_data": True}
    assert not run(ai)[0]
    ok, err, _ = run(ai, agents={"provider": "ollama-local"})
    assert ok, err
    assert not run(ai, agents={"provider": "ollama-local", "allowed_tools": ["WebSearch"]})[0]


def test_commission_material_is_not_personal_work():
    for level in (2, 3, 4):
        ok, err, _ = run({**PERSONAL, "data_level": level}, agents={"provider": "ollama-local"})
        assert not ok and any("Commission work" in e for e in err)
    assert run({**PERSONAL, "data_level": 1})[0]


def test_personal_work_keeps_the_other_checks():
    assert not run({**PERSONAL, "ai_act_tier": "prohibited"})[0]
    assert not run({**PERSONAL, "ai_act_tier": "high-risk", "confirmed_by": ""})[0]
    assert not run({**PERSONAL, "rationale": ""})[0]
    assert not run(PERSONAL, agents={"model": "some-other-model"})[0]


def test_unknown_type_of_work_fails():
    ok, err, _ = run({**BASE, "work": "hobby"})
    assert not ok and any("work 'hobby'" in e for e in err)


def test_component_cannot_change_the_type_of_work():
    ok, err, _ = _with_governance({**BASE, "account": "personal"}, {"work": "personal", "private_data": False})
    assert not ok and any("only the governance layer" in e for e in err) and any("CNECT" in e for e in err)


def test_component_may_not_loosen_private_data():
    ok, err, _ = _with_governance({**PERSONAL, "private_data": True}, {"private_data": False}, agents={"provider": "ollama-local"})
    assert not ok and any("looser" in e for e in err)


def test_personal_acknowledgement_does_not_name_the_european_union():
    line = ai_risk.acknowledgement(["sonnet"], year=2026, work="personal")
    assert line == "Some content was created using Claude Code (Anthropic, models sonnet)."
