"""Tests of the run scope (build.yaml scope.stories, 21 Dec 2026).
Run: python3 -m pytest pipeline/test_run_scope.py"""
import verify


def write(tmp_path, text):
    (tmp_path / "build.yaml").write_text(text, encoding="utf-8")
    return tmp_path


def test_ids_from_text_up_to_the_first_semicolon(tmp_path):
    c = write(tmp_path, 'scope:\n  stories: "the 2 core stories: US-05, US-16; the [macOS] stories US-01 wait"\n')
    assert verify.run_scope(c)[0] == {"US-05", "US-16"}


def test_ids_from_a_list(tmp_path):
    c = write(tmp_path, "scope:\n  stories: [US-05, SR-12]\n")
    assert verify.run_scope(c)[0] == {"US-05", "SR-12"}


def test_no_scope_means_the_whole_spec(tmp_path):
    assert verify.run_scope(write(tmp_path, "component: x\n"))[0] == set()
    assert verify.run_scope(write(tmp_path, "scope:\n  run: run 1\n"))[0] == set()


def test_left_out_criteria(tmp_path):
    c = write(tmp_path, "scope:\n  stories: [US-05]\n  left_out:\n    - {criteria: [US-05/AC3, US-05 AC4], reason: later phase}\n")
    assert verify.run_scope(c) == ({"US-05"}, {"US-05/AC3", "US-05/AC4"})
