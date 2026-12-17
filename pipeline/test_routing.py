"""Tests of the model routing (pipeline/routing.py). Run: python3 -m pytest pipeline/test_routing.py"""
import ai_risk
import routing

R = routing.load_rules()


def test_label_beats_role_beats_tier_beats_default():
    ag = {"model": "sonnet", "tiers": {"standard": "haiku"}, "roles": {"tests_api": {"model": "opus"}},
          "models": {"write_tests": "fable"}}
    assert routing.resolve("write_tests", ag, R)[1:] == ("fable", "agents.models.write_tests")
    del ag["models"]
    assert routing.resolve("write_tests", ag, R)[1:] == ("opus", "agents.roles.tests_api")
    assert routing.resolve("ui_60", ag, R)[1:] == ("haiku", "agents.tiers.standard")
    assert routing.resolve("write_code", ag, R)[1:] == ("sonnet", "agents.model")


def test_resumed_call_uses_model_key():
    ag = {"model": "sonnet", "roles": {"tests_api": {"model": "opus"}}}
    assert routing.resolve("fix_45b", ag, R, model_key="write_tests")[:2] == ("tests_api", "opus")


def test_no_routing_choice_changes_nothing():
    ag = {"model": "sonnet"}
    assert all(m == "sonnet" for m in routing.label_models(ag, R).values())


def test_same_family_is_a_problem():
    mode, problems = routing.independence({"model": "sonnet"}, R)
    assert mode == "warn" and any("tests_api and code_backend" in p for p in problems)


def test_other_family_passes():
    ag = {"model": "sonnet", "roles": {"tests_api": {"model": "mistral-medium"}, "tests_ui": {"model": "mistral-medium"},
                                       "review_suite": {"model": "sonnet"}, "review_design": {"model": "devstral-2"}}}
    assert routing.independence(ag, R)[1] == []


def test_families_strip_ollama_prefix():
    assert routing.family("ollama/devstral-small-2", R) == "mistral"
    assert routing.family("ollama-cloud/deepseek-v3:cloud", R) == "deepseek"


def test_ai_risk_sees_routed_models():
    prof = {"ai_risk": {"ai_act_tier": "minimal", "data_level": 1, "rationale": "public", "confirmed_by": "x",
                        "account": "corporate"},
            "agents": {"roles": {"review_suite": {"model": "mistral-medium"}}}}
    ok, err, _, s = ai_risk.check(prof, env={})
    assert ok, err
    assert "ai-at-ec-mistral" in s["providers"]


def test_model_provider():
    assert ai_risk.model_provider("mistral-medium", {}, env={}) == "ai-at-ec-mistral"
    assert ai_risk.model_provider("sonnet", {}, env={}) == "anthropic-api"
    assert ai_risk.model_provider("ollama/qwen3", {}, env={}) == "ollama-local"


def test_ui_writer_has_own_role_but_keeps_old_model_key():
    ag = {"model": "sonnet", "models": {"write_tests": "opus"}}
    assert routing.resolve("ui_60", ag, R, model_key="write_tests")[:2] == ("tests_ui", "opus")
    ag = {"model": "sonnet", "roles": {"tests_ui": {"model": "mistral-medium"}}}
    assert routing.resolve("ui_60", ag, R, model_key="write_tests")[:2] == ("tests_ui", "mistral-medium")


def test_split_ui_writer_has_its_own_role():
    rules = routing.load_rules()
    ag = {"model": "opus", "roles": {"code_ui": {"model": "sonnet"}}}
    assert routing.resolve("write_ui", ag, rules)[:2] == ("code_ui", "sonnet")
    assert routing.resolve("fix_55_ui", ag, rules, model_key="write_ui")[:2] == ("code_ui", "sonnet")
    assert routing.resolve("write_code", ag, rules)[:2] == ("code_backend", "opus")
