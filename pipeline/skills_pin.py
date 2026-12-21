#!/usr/bin/env python3
"""Skills from outside the engine, pinned at a commit (21 Dec 2026).

A project can use a skill that lives in another repository, so it can swap it for another one
(an ArchiMate skill for a BPMN skill, for example) without changing the engine. project.yaml names it:

  skills:
    archimate:
      repo: https://github.com/barrynauta/claude-code-skills.git
      path: archimate                 # the skill's folder in that repository
      commit: f16b9f0a0e96f46c8e5d0a6cbdd468f42a62648f   # the full commit; a branch or tag is refused

The engine fetches exactly that commit into <project>/.skills/<name>/ and writes PIN.json next to it:
the repository, the path, the commit and a SHA-256 per file. Every use checks the copy against
PIN.json, so a changed file stops the step instead of changing what it does. ./factory run puts the
copies in the engine seal, so no agent can change one during a run either (agents may not write in the
project folder at all). To move to a newer version of the skill, change the commit in project.yaml:
the next use fetches it.

Run: ./factory skills_pin            fetch what is missing, check every copy, list them
     ./factory skills_pin --check    check only, fetch nothing (exit 1 on a problem)
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import project

FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
FOLDER = ".skills"


class PinError(RuntimeError):
    pass


def pinned(cfg=None):
    """The skills project.yaml pins, checked: {name: {repo, path, commit}}."""
    cfg = project.CFG if cfg is None else cfg
    out = {}
    for name, s in (cfg.get("skills") or {}).items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(name)):
            raise PinError(f"skills.{name}: a name is lower case letters, digits and hyphens")
        if not isinstance(s, dict) or not all(s.get(k) for k in ("repo", "path", "commit")):
            raise PinError(f"skills.{name}: needs repo, path and commit")
        if not FULL_SHA.match(str(s["commit"])):
            raise PinError(f"skills.{name}: commit must be a full 40-character commit, not a branch, tag or short id "
                           f"(got {s['commit']!r}), so the pin cannot move")
        if Path(s["path"]).is_absolute() or ".." in Path(s["path"]).parts:
            raise PinError(f"skills.{name}: path must be a folder inside the repository")
        out[name] = {"repo": str(s["repo"]), "path": str(s["path"]).strip("/"), "commit": str(s["commit"])}
    return out


def _root(root=None):
    return Path(root) if root else project.ROOT


def _hashes(folder):
    return {str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(folder.rglob("*")) if f.is_file() and f.name != "PIN.json"
            and "__pycache__" not in f.parts and f.suffix != ".pyc"}


def _git(*args, cwd=None):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise PinError(f"git {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()[-400:]}")
    return r.stdout


def fetch(name, pin, root=None):
    """Fetch the pinned commit and put the skill's folder in <project>/.skills/<name>/."""
    dest = _root(root) / FOLDER / name
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        _git("init", "-q", "--bare", str(repo))
        try:  # most hosts serve a single commit by its id
            _git("fetch", "-q", "--depth", "1", pin["repo"], pin["commit"], cwd=repo)
        except PinError:
            _git("fetch", "-q", pin["repo"], "+refs/heads/*:refs/pin/*", "+refs/tags/*:refs/tags/*", cwd=repo)
        if _git("cat-file", "-t", pin["commit"], cwd=repo).strip() != "commit":
            raise PinError(f"skills.{name}: {pin['commit']} is not a commit of {pin['repo']}")
        tree = _git("ls-tree", "-d", pin["commit"], pin["path"], cwd=repo).strip()
        if not tree:
            raise PinError(f"skills.{name}: no folder {pin['path']} at {pin['commit'][:12]} in {pin['repo']}")
        out = Path(t) / "out"
        out.mkdir()
        tar = subprocess.run(["git", "archive", pin["commit"], pin["path"]], cwd=repo, capture_output=True)
        if tar.returncode != 0:
            raise PinError(f"skills.{name}: git archive failed")
        subprocess.run(["tar", "-x", "-C", str(out)], input=tar.stdout, check=True)
        src = out / pin["path"]
        if dest.exists():
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dest)
    (dest / "PIN.json").write_text(json.dumps({**pin, "files": _hashes(dest)}, indent=1) + "\n", encoding="utf-8")
    return dest


def verify(name, pin, root=None):
    """Problems with the copy of a pinned skill; an empty list when it matches its pin."""
    dest = _root(root) / FOLDER / name
    pf = dest / "PIN.json"
    if not pf.is_file():
        return [f"{name}: not fetched"]
    rec = json.loads(pf.read_text(encoding="utf-8"))
    probs = [f"{name}: {k} is {rec.get(k)!r} in the copy, {pin[k]!r} in project.yaml"
             for k in ("repo", "path", "commit") if rec.get(k) != pin[k]]
    if probs:
        return probs
    cur, old = _hashes(dest), rec.get("files") or {}
    probs += [f"{name}: changed {k}" for k in sorted(cur.keys() & old.keys()) if cur[k] != old[k]]
    probs += [f"{name}: added {k}" for k in sorted(cur.keys() - old.keys())]
    probs += [f"{name}: removed {k}" for k in sorted(old.keys() - cur.keys())]
    return probs


def skill_dir(name, root=None, cfg=None, fetch_missing=True):
    """The checked copy of a pinned skill. A copy for another commit is fetched again; a changed copy stops."""
    pins = pinned(cfg)
    if name not in pins:
        raise PinError(f"skill {name} is not pinned in project.yaml (skills.{name})")
    probs = verify(name, pins[name], root)
    stale = probs and all(p.endswith("not fetched") or " in the copy, " in p for p in probs)
    if stale and fetch_missing:
        fetch(name, pins[name], root)
        probs = verify(name, pins[name], root)
    if probs:
        raise PinError("pinned skill does not match its pin:\n  " + "\n  ".join(probs)
                       + f"\nDelete {_root(root) / FOLDER / name} to fetch it again, or find out who changed it.")
    return _root(root) / FOLDER / name


def ensure_all(root=None, cfg=None):
    """Fetch and check every pinned skill; returns {name: folder}."""
    return {n: skill_dir(n, root, cfg) for n in pinned(cfg)}


def seal_bases(root=None, cfg=None):
    """(folder, label) per pinned copy, for the engine seal."""
    try:
        pins = pinned(cfg)
    except PinError:
        return []
    out = []
    for n, p in pins.items():
        d = _root(root) / FOLDER / n
        if d.is_dir():
            out.append((d, f"skill/{n}@{p['commit'][:12]}"))
    return out


def main(argv):
    try:
        pins = pinned()
    except PinError as e:
        print(e)
        return 1
    if not pins:
        print("no skills pinned in project.yaml (skills:)")
        return 0
    bad = 0
    for n, p in pins.items():
        if "--check" in argv:
            probs = verify(n, p)
        else:
            try:
                skill_dir(n)
                probs = []
            except PinError as e:
                probs = [str(e)]
        bad += bool(probs)
        print(f"{n}: {p['repo']} {p['path']} @ {p['commit'][:12]}: " + ("ok" if not probs else "; ".join(probs)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
