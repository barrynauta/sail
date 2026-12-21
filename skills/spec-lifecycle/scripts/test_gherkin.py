"""Tests of gherkin.py and the story sentence check (BDD-01 to BDD-04).
Run: python3 -m pytest skills/spec-lifecycle/scripts/test_gherkin.py"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "gherkin.py"
TEMPLATE = HERE.parent / "templates/03-story.md"


def process(tmp_path, story_text=None):
    (tmp_path / "lifecycle.yaml").write_text("prefixes:\n  story: LOAN\n")
    stories = tmp_path / "03-stories"
    stories.mkdir()
    if story_text is None:
        shutil.copy(TEMPLATE, stories / "LOAN-1.md")
    else:
        (stories / "LOAN-1.md").write_text(story_text)
    return tmp_path


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"], capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def codes(out):
    return {f["code"] for f in out["findings"] if f["level"] == "ERROR"}


def test_writes_one_feature_per_story_with_one_scenario_per_criterion(tmp_path):
    p = process(tmp_path)
    rc, out = run(p)
    assert rc == 0, out
    text = (p / "03-stories/features/LOAN-1.feature").read_text()
    assert "Feature: LOAN-1 " in text
    assert "  As a member,\n  I want to borrow an item that is available,\n  so that I can take it home" in text
    assert text.count("  Scenario: ") == 5
    assert "@AC_LOAN-1_AC1 @main" in text and "@AC_LOAN-1_AC3 @corner" in text
    assert "**" not in text
    assert run(p, "--check")[0] == 0


def test_hand_edited_feature_is_stale(tmp_path):
    p = process(tmp_path)
    run(p)
    f = p / "03-stories/features/LOAN-1.feature"
    f.write_text(f.read_text().replace("201 Created", "200 OK"))
    rc, out = run(p, "--check")
    assert rc == 1 and "GH-STALE" in codes(out)


def test_missing_benefit_gives_no_feature(tmp_path):
    text = TEMPLATE.read_text().replace("**so that** I can take it home for the loan period.", "")
    p = process(tmp_path, text)
    rc, out = run(p)
    assert rc == 1 and "GH-FORM" in codes(out)
    assert not (p / "03-stories/features/LOAN-1.feature").exists()
    cc = subprocess.run([sys.executable, str(HERE / "check_criteria.py"), str(p), "--json"], capture_output=True, text=True)
    assert "ST-FORM" in {f["code"] for f in json.loads(cc.stdout)["findings"]}


def test_compare_finds_dropped_and_changed_scenarios(tmp_path):
    p = process(tmp_path)
    run(p)
    spec = p / "03-stories/features"
    suite = tmp_path / "suite"
    suite.mkdir()
    text = (spec / "LOAN-1.feature").read_text()
    (suite / "same.feature").write_text(text)
    assert run("--specified", spec, "--compare", suite)[0] == 0
    changed = text.replace("I receive 401 Unauthorized", "I receive 403 Forbidden")
    dropped = "\n".join(ln for ln in changed.splitlines() if "@AC_LOAN-1_AC5" not in ln) + "\n"
    (suite / "same.feature").write_text(dropped)
    rc, out = run("--specified", spec, "--compare", suite)
    assert rc == 1 and {"GH-CHANGED", "GH-DROPPED"} <= codes(out)
    rc, out = run(p, "--compare", suite)
    assert rc == 1 and {"GH-CHANGED", "GH-DROPPED"} <= codes(out)


def test_suite_may_add_tags_and_scenarios(tmp_path):
    p = process(tmp_path)
    run(p)
    spec = p / "03-stories/features"
    suite = tmp_path / "suite"
    suite.mkdir()
    text = (spec / "LOAN-1.feature").read_text().replace("@AC_LOAN-1_AC4 @corner", "@AC_LOAN-1_AC4 @corner @negative @OWA-API2")
    (suite / "specified.feature").write_text(text)
    (suite / "extra.feature").write_text("Feature: extra\n\n  @negative\n  Scenario: abuse\n    Given a\n    When b\n    Then c\n")
    assert run("--specified", spec, "--compare", suite)[0] == 0
