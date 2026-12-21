"""Tests of the size measure (engine rule PRIN-04, 21 Dec 2026).
Run: python3 -m pytest pipeline/test_check_size.py"""
import json
import sys

import check_size


def make_run(tmp_path, with_verification=True):
    run = tmp_path / "run"
    w = run / "build/work"
    (w / "Sources/Core").mkdir(parents=True)
    (w / "Tests/CoreTests").mkdir(parents=True)
    (w / ".build/debug").mkdir(parents=True)
    (w / "Sources/Core/A.swift").write_text("// comment\nimport Foundation\n\nstruct A {\n  let x = 1\n}\n")
    (w / "Sources/Core/B.swift").write_text("/* block\n * more\n */\nenum B { case one }\n")
    (w / "Tests/CoreTests/ATests.swift").write_text("import XCTest\nfinal class ATests: XCTestCase {}\n")
    (w / ".build/debug/Gen.swift").write_text("let generated = 1\n" * 50)
    (w / "README.md").write_text("not code\n")
    feats = run / "build/input/specs/stories/features"
    feats.mkdir(parents=True)
    (feats / "US-01.feature").write_text("@AC_US-01_AC1 @main\nScenario: a\n@AC_US-01_AC2\nScenario: b\n")
    if with_verification:
        (run / "report").mkdir(parents=True)
        (run / "report/verification.json").write_text(json.dumps({"summary": {"criteria_with_a_scenario": 1}}))
    return run


def test_counts_own_code_without_tests_comments_and_generated_output(tmp_path):
    m = check_size.measure(make_run(tmp_path))
    assert m["own_files"] == 2 and m["own_lines"] == 5  # A: import, struct, let, }; B: enum
    assert m["test_files"] == 1 and m["test_lines"] == 2
    assert m["criteria"] == 1 and m["lines_per_criterion"] == 5.0


def test_without_verification_the_criteria_come_from_the_feature_tags(tmp_path):
    m = check_size.measure(make_run(tmp_path, with_verification=False))
    assert m["criteria"] == 2 and m["lines_per_criterion"] == 2.5


def test_exit_6_above_the_target_and_0_without_one(tmp_path, monkeypatch, capsys):
    run = make_run(tmp_path)
    monkeypatch.setattr(sys, "argv", ["check_size.py", "comp", str(run)])
    monkeypatch.setattr(check_size, "target", lambda comp: 4)
    assert check_size.main() == 6
    assert json.loads((run / "report/size.json").read_text())["ok"] is False
    monkeypatch.setattr(check_size, "target", lambda comp: None)
    assert check_size.main() == 0
    assert "not checked" in capsys.readouterr().out.splitlines()[-1]
