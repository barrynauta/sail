"""Tests of pinned skills from other repositories (pipeline/skills_pin.py).
Run: python3 -m pytest pipeline/test_skills_pin.py"""
import subprocess

import pytest

import run
import skills_pin


def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "skills-repo"
    (r / "archimate/scripts").mkdir(parents=True)
    (r / "archimate/SKILL.md").write_text("v1")
    (r / "archimate/scripts/check_model.py").write_text("print('ok')")
    (r / "other").mkdir()
    (r / "other/SKILL.md").write_text("not this one")
    git("init", "-q", cwd=r)
    git("-c", "user.email=t@t", "-c", "user.name=t", "add", "-A", cwd=r)
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "v1", cwd=r)
    return r, git("rev-parse", "HEAD", cwd=r)


def cfg(repo_path, commit, path="archimate"):
    return {"skills": {"archimate": {"repo": str(repo_path), "path": path, "commit": commit}}}


def test_fetch_and_verify(tmp_path, repo):
    r, c = repo
    proj = tmp_path / "project"
    d = skills_pin.skill_dir("archimate", root=proj, cfg=cfg(r, c))
    assert (d / "SKILL.md").read_text() == "v1"
    assert (d / "scripts/check_model.py").exists()
    assert not (d.parent / "other").exists()
    assert skills_pin.verify("archimate", skills_pin.pinned(cfg(r, c))["archimate"], proj) == []


def test_changed_copy_stops(tmp_path, repo):
    r, c = repo
    proj = tmp_path / "project"
    d = skills_pin.skill_dir("archimate", root=proj, cfg=cfg(r, c))
    (d / "SKILL.md").write_text("changed by someone")
    (d / "extra.md").write_text("new")
    with pytest.raises(skills_pin.PinError, match="changed SKILL.md"):
        skills_pin.skill_dir("archimate", root=proj, cfg=cfg(r, c))


def test_new_commit_is_fetched(tmp_path, repo):
    r, c1 = repo
    proj = tmp_path / "project"
    skills_pin.skill_dir("archimate", root=proj, cfg=cfg(r, c1))
    (r / "archimate/SKILL.md").write_text("v2")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-am", "v2", cwd=r)
    c2 = git("rev-parse", "HEAD", cwd=r)
    d = skills_pin.skill_dir("archimate", root=proj, cfg=cfg(r, c2))
    assert (d / "SKILL.md").read_text() == "v2"
    # and back: the old pin still resolves to the old content
    d = skills_pin.skill_dir("archimate", root=proj, cfg=cfg(r, c1))
    assert (d / "SKILL.md").read_text() == "v1"


@pytest.mark.parametrize("commit", ["main", "v1.0", "f16b9f0"])
def test_moving_or_short_refs_refused(repo, commit):
    r, _ = repo
    with pytest.raises(skills_pin.PinError, match="full 40-character commit"):
        skills_pin.pinned(cfg(r, commit))


def test_unknown_commit_and_path(tmp_path, repo):
    r, c = repo
    with pytest.raises(skills_pin.PinError):
        skills_pin.fetch("archimate", {"repo": str(r), "path": "archimate", "commit": "0" * 40}, tmp_path)
    with pytest.raises(skills_pin.PinError, match="no folder"):
        skills_pin.fetch("archimate", {"repo": str(r), "path": "bpmn", "commit": c}, tmp_path)
    with pytest.raises(skills_pin.PinError, match="inside the repository"):
        skills_pin.pinned(cfg(r, c, path="../etc"))


def test_engine_seal_covers_pinned_copy(tmp_path, repo, monkeypatch):
    r, c = repo
    proj = tmp_path / "project"
    proj.mkdir()
    conf = cfg(r, c)
    skills_pin.skill_dir("archimate", root=proj, cfg=conf)
    monkeypatch.setattr(run, "ROOT", proj)
    monkeypatch.setattr(skills_pin.project, "CFG", conf)
    files = run.Run.engine_files()
    label = f"skill/archimate@{c[:12]}/SKILL.md"
    assert label in files
    (proj / ".skills/archimate/SKILL.md").write_text("changed during a run")
    assert run.Run.engine_files()[label] != files[label]
