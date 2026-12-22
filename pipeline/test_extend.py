"""Tests of extend.py and the extension and macOS UI parts of run.py (22 Dec 2026).
Run: python3 -m pytest pipeline/test_extend.py"""
import pytest

import extend
import run


def make_run(root, files):
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


def test_copy_work_takes_code_and_suite_but_not_the_results(tmp_path):
    base = make_run(tmp_path / "base", {"build/work/Sources/a.swift": "x", "tests/work/features/a.feature": "f",
                                        "tests/work/reports/api.json": "[]", "tests/work/steps/reports/keep.py": "k"})
    new = tmp_path / "new"
    (new / "build/work").mkdir(parents=True)
    (new / "tests/work").mkdir(parents=True)
    extend.copy_work(base, new)
    assert (new / "build/work/Sources/a.swift").read_text() == "x"
    assert (new / "tests/work/features/a.feature").exists()
    assert not (new / "tests/work/reports").exists()            # the base run's results never count for the new run
    assert (new / "tests/work/steps/reports/keep.py").exists()  # only the top reports folder is left out


def test_copy_work_refuses_a_work_folder_with_content(tmp_path):
    base = make_run(tmp_path / "base", {"build/work/a": "x", "tests/work/b": "y"})
    new = make_run(tmp_path / "new", {"build/work/old": "z"})
    with pytest.raises(SystemExit):
        extend.copy_work(base, new)


def test_frozen_parts():
    assert extend.frozen_parts({"scope": {"frozen": "the CLI"}}) == ["the CLI"]
    assert extend.frozen_parts({"scope": {"frozen": ["core", "CLI"]}}) == ["core", "CLI"]
    assert extend.frozen_parts({}) == []


def test_extend_note_names_the_base_and_the_frozen_parts():
    r = run.Run.__new__(run.Run)
    ext = {"from": "q-run1c", "verdict_of_base": "GOOD ENOUGH", "frozen": ["the focus CLI"]}
    code = r.extend_note("write_code", ext)
    assert "q-run1c" in code and "the focus CLI" in code and "EXTEND-NOTES.md" in code
    assert "Keep its scenarios" in r.extend_note("write_tests", ext)


def test_ui_brief_web_by_default_and_native_on_request(tmp_path):
    r = run.Run.__new__(run.Run)
    r.dir, r.dry = tmp_path, False
    r.prof = {"tests": {}}
    assert "Playwright" in r.ui_brief()
    r.prof = {"tests": {"ui_driver": "macos-ax"}}
    b = r.ui_brief()
    assert "macax.py" in b and "Playwright" not in b
    assert (tmp_path / "tests/work/support/macax.py").exists()
