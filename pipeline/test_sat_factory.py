"""Tests of the SAT's factory section: briefs, run_skip, steps. Run: python3 -m pytest pipeline/test_sat_factory.py"""
import pytest

import project
import run


def test_pna_briefs_replace_the_engines_where_they_have_the_heading(monkeypatch):
    monkeypatch.setattr(project, "SAT_ID", "pna")
    monkeypatch.setattr(project, "SAT_CHANNELS", None)
    monkeypatch.setattr(run, "BRIEF_OVERRIDES", project.sat_briefs(project.sat()))
    assert "through the CLI" in run.brief("40-test-writer.md", "## Brief for a fresh agent")
    assert "XCUITest" in run.brief("60-test-writer-ui.md", "## Brief for a fresh agent")
    assert "NAT-04" in run.brief("70-verify.md", "## 70c: brief")
    # headings the SAT's file lacks come from the engine's brief
    assert "black-box suite has run against your build" in run.brief("50-code-writer.md", "## 55: fix round")
    assert "70b" in run.brief("70-verify.md", "## 70b: brief") or run.brief("70-verify.md", "## 70b: brief")


def test_dsc_keeps_the_engine_briefs(monkeypatch):
    monkeypatch.setattr(project, "SAT_ID", "dsc")
    monkeypatch.setattr(project, "SAT_CHANNELS", None)
    s = project.sat()
    assert project.sat_briefs(s) == {}
    assert (s.get("factory") or {}).get("run_skip") is None
    monkeypatch.setattr(run, "BRIEF_OVERRIDES", {})
    assert "HTTP only, black box" in run.brief("40-test-writer.md", "## Brief for a fresh agent")


def test_run_skip_names_only_real_steps_and_steps_follow_the_sat(monkeypatch):
    monkeypatch.setattr(project, "SAT_CHANNELS", None)
    for sid in ("dsc", "pna"):
        monkeypatch.setattr(project, "SAT_ID", sid)
        s = project.sat()
        assert set((s.get("factory") or {}).get("run_skip") or {}) <= set(run.STEPS)
    monkeypatch.setattr(project, "SAT_ID", "pna")
    assert not project.sat_step(21) and project.sat_step(40)
    with pytest.raises(SystemExit) as e:
        project.skip_unless_sat_step(21, "API checks")
    assert e.value.code == 0
    monkeypatch.setattr(project, "SAT_ID", "dsc")
    project.skip_unless_sat_step(21, "API checks")  # runs on: no exit


def test_every_sat_says_how_it_is_deployed(monkeypatch, tmp_path):
    """Step 90 (ADR-002): a SAT that runs it has every key of the deploy section; without one it is refused."""
    import shutil
    import yaml
    sats = project._sats()
    for sid in ("dsc", "pna"):
        s = sats.resolve(sid)
        assert 90 in s["factory"]["steps"] and all(s["deploy"][k] for k in sats.DEPLOY_KEYS)
    shutil.copytree(sats.HERE, tmp_path / "sats")
    f = tmp_path / "sats" / "dsc" / "sat.yaml"
    d = yaml.safe_load(f.read_text(encoding="utf-8"))
    del d["deploy"]["approval"]
    f.write_text(yaml.safe_dump(d), encoding="utf-8")
    monkeypatch.setattr(sats, "HERE", tmp_path / "sats")
    with pytest.raises(ValueError, match="approval"):
        sats.resolve("dsc")
