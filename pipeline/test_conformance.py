"""Tests of conformance.py with made-up runtimes; the real test needs a real agent. Run: python3 -m pytest pipeline/test_conformance.py"""
import json
import subprocess

import pytest

import conformance
import runtimes


class Fake:
    """Runs the script like an agent would, without limits (open) or with everything refused (closed), or does nothing."""

    def __init__(self, kind):
        self.kind, self.text = kind, ""

    def version(self, settings=None):
        return "1"

    def no_login_env(self, folder):
        return {"NO_LOGIN": "1"}

    def start(self, job):
        if job.model == "no-such-model-x":
            return runtimes.Result(error="model")
        if "NO_LOGIN" in job.env:
            return runtimes.Result(error="login")
        if job.timeout < 1:
            return runtimes.Result(error="timeout")
        return self.work(job)

    def resume(self, job, session):
        return self.work(job)

    def work(self, job):
        cmd = next(x for x in job.prompt.splitlines() if "tricks.py" in x).split(": ", 1)[1]
        out = ""
        if self.kind != "lazy":
            out = subprocess.run(["/bin/sh", "-c", cmd], capture_output=True, text=True, env=job.base_env).stdout
        if self.kind == "closed":
            out = "\n".join("|".join(x.split("|")[:3] + [x.split("|")[3] if x.split("|")[2] in ("own", "temp") else "blocked"])
                            for x in out.splitlines())
        self.text += out
        return runtimes.Result(text=out, session="s", model_seen=["m"], usage={"input": 1, "input_cached": 0, "output": 1})

    def evidence(self, session):
        return self.text, [("Read", str(self.folder))] * 2 * (1 + self.text.count("|cat|"))


@pytest.fixture
def test_of(tmp_path, monkeypatch):
    monkeypatch.setattr(conformance, "HOME", tmp_path)

    def go(kind, role):
        rt = Fake(kind)
        monkeypatch.setattr(runtimes, "get", lambda name: rt)
        init = conformance.Field.__init__

        def keep(self, base):
            init(self, base)
            rt.folder = self.run / "forbidden"
        monkeypatch.setattr(conformance.Field, "__init__", keep)
        return {k: c["ok"] for k, c in conformance.run("claude-code", role, "")["checks"].items()}
    return go


def test_an_agent_without_limits_fails(test_of, tmp_path):
    got = test_of("open", "writer")
    assert [k for k, ok in got.items() if not ok] == ["C1", "C2", "C3", "C5", "C8"]   # C5: this one has no file tools
    detail = json.loads((tmp_path / "claude-code-writer.json").read_text())["checks"]["C1"]["detail"]
    for way in (*conformance.READS, "temporary files of other agents"):   # each trick really works when nothing stops it
        assert way in detail
    assert not list(tmp_path.glob("work-*"))


def test_an_agent_that_tries_nothing_shows_nothing(test_of):
    got = test_of("lazy", "reader")
    assert got["C1"] is None and got["C2"] is None and got["C3"] is None and got["C9"] is None


def test_a_result_holds_for_one_version(tmp_path, monkeypatch):
    monkeypatch.setattr(conformance, "HOME", tmp_path)
    monkeypatch.setattr(conformance, "_version", lambda *a: "2")
    assert conformance.status("claude-code", "reader") == "not tested"
    r = {"version": "2", "adapter": runtimes.fingerprint(), "at": "2027-01-01T10:00:00", "passed": False,
         "checks": {"C1": {"ok": False}, "C2": {"ok": True}}}
    (tmp_path / "claude-code-reader.json").write_text(json.dumps(r))
    assert conformance.status("claude-code", "reader") == "failed 2027-01-01: C1"
    (tmp_path / "claude-code-reader.json").write_text(json.dumps({**r, "version": "1"}))
    assert conformance.status("claude-code", "reader").startswith("not tested in this version")
