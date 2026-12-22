"""verify.py reads only the suite's own result files."""
import verify


def test_own_results_ignores_other_json(tmp_path):
    for n in ("ui-try.json", "ui.previous-round.json", "dry-run.json", "ui.json", "api.json"):
        (tmp_path / n).write_text("[]")
    assert [p.name for p in verify.own_results(tmp_path)] == ["api.json", "ui.json"]


def test_own_results_missing_folder(tmp_path):
    assert verify.own_results(tmp_path / "rerun") == []


def test_criteria_bar_uses_exact_share():
    import acceptance
    met, detail = acceptance.criteria_check({"criteria_with_a_scenario": 629, "criteria_all_passing": 566,
                                             "criteria_live": 629}, 90)
    assert not met and "90.0 %" in detail
    assert acceptance.criteria_check({"criteria_with_a_scenario": 10, "criteria_all_passing": 9}, 90)[0]
