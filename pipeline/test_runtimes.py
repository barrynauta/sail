"""Tests of pipeline/runtimes and of its use in run.py. Run: python3 -m pytest pipeline/test_runtimes.py"""
import json
import subprocess
import tarfile

import pytest

import run
import runtimes
from runtimes import claude_code

ANSWER = {"result": "done", "session_id": "s1", "total_cost_usd": 0.5, "num_turns": 3, "is_error": False,
          "usage": {"input_tokens": 2, "cache_creation_input_tokens": 50, "cache_read_input_tokens": 100, "output_tokens": 4},
          "modelUsage": {"claude-opus-x": {}, "claude-haiku-x": {}}}


@pytest.fixture
def cli(monkeypatch):
    """A made-up command line: says what it is told to say, and keeps how it was called."""
    c = type("Cli", (), {"out": json.dumps(ANSWER), "err": "", "rc": 0, "cmd": None, "kw": None})()

    def fake(cmd, **kw):
        c.cmd, c.kw = cmd, kw
        return subprocess.CompletedProcess(cmd, c.rc, c.out, c.err)
    monkeypatch.setattr(subprocess, "run", fake)
    return c


@pytest.fixture
def a_run(tmp_path, monkeypatch):
    monkeypatch.setenv("SPEC_FACTORY_HELDOUT", str(tmp_path / "none"))
    r = object.__new__(run.Run)
    r.ag, r.prof, r.dry = {}, {"security": {"safe_chain": False}}, False
    r.dir, r.runs_root, r.logs = tmp_path / "r", tmp_path / "none", tmp_path / "r/logs"
    r.dir.mkdir()
    monkeypatch.setattr(run.routing, "resolve", lambda *a: ("role", r.ag.get("model", ""), "test"))
    monkeypatch.setattr(run.Run, "check_engine", lambda self, when: None)
    return r


def test_the_command_line_of_claude_code():
    job = runtimes.Job(prompt="do it", write=["/r/tests", "/r/x"], model="sonnet", deny=["/r/build"], sealed=["/engine"],
                       budget_usd=5, settings={"permission_mode": "plan", "allowed_tools": ["Read"]})
    deny = [f"{t}(//r/build/**)" for t in ("Read", "Edit", "Write", "Glob", "Grep")] + ["Edit(//engine/**)", "Write(//engine/**)"]
    assert claude_code.command(job, "s1") == [
        "claude", "-p", "do it", "--output-format", "json", "--permission-mode", "plan", "--allowedTools", "Read",
        "--settings", json.dumps({"disableAllHooks": True, "permissions": {"deny": deny}}),
        "--strict-mcp-config", "--mcp-config", '{"mcpServers": {}}', "--disable-slash-commands",
        "--setting-sources", "project,local", "--add-dir", "/r/tests", "--add-dir", "/r/x",
        "--model", "sonnet", "--max-budget-usd", "5", "--resume", "s1"]
    plain = claude_code.command(runtimes.Job(prompt="p", write=["/w"]))
    assert not {"--model", "--max-budget-usd", "--resume"} & set(plain)


def test_the_answer_in_neutral_words(cli):
    res = runtimes.get().start(runtimes.Job(prompt="p", write=["/w"]))
    assert (res.text, res.session, res.turns, res.error) == ("done", "s1", 3, None)
    assert res.usage == {"input": 152, "input_cached": 100, "output": 4}   # all input, and the cached part of it
    assert res.model_seen == ["claude-haiku-x", "claude-opus-x"]
    assert cli.kw["cwd"] == "/w"


@pytest.mark.parametrize("out, err, rc, error", [
    ("no json", "boom", 1, "no_answer"),
    (json.dumps(ANSWER), claude_code.BG_CUT + " after 600s", 0, "incomplete"),
    (json.dumps({**ANSWER, "is_error": True}), "", 0, "failed"),
    (json.dumps(ANSWER), "", 1, "failed")])
def test_an_error_is_never_an_answer(cli, a_run, out, err, rc, error):
    cli.out, cli.err, cli.rc = out, err, rc
    assert runtimes.get().start(runtimes.Job(prompt="p", write=["/w"])).error == error
    with pytest.raises(RuntimeError, match="agent write_code"):
        a_run.agent("write", "write_code", "p", [a_run.dir])


def test_the_record_says_what_ran(cli, a_run):
    _, rec = a_run.agent("write", "write_code", "p", [a_run.dir], resume="s0")
    assert cli.cmd[-2:] == ["--resume", "s0"]
    assert rec["model"] == "default" and rec["usage"] == ANSWER["usage"] and rec["cost_usd"] == 0.5   # as before
    assert rec["runtime"] == "claude-code" and rec["model_seen"] == ["claude-haiku-x", "claude-opus-x"]
    assert rec["tokens"]["input"] == 152 and rec["cost_basis"] == "estimate at API prices"


@pytest.mark.parametrize("model, cost, basis", [("ollama/x", 0.0, "local"), ("ollama-cloud/x:cloud", None, "unknown")])
def test_a_model_of_ollama_has_no_made_up_cost_and_no_budget(cli, a_run, model, cost, basis):
    a_run.ag = {"model": model, "max_budget_usd": 5}
    _, rec = a_run.agent("write", "write_code", "p", [a_run.dir])
    assert (rec["cost_usd"], rec["cost_basis"]) == (cost, basis)
    assert "--max-budget-usd" not in cli.cmd and cli.cmd[cli.cmd.index("--model") + 1] == model.split("/")[1]


def test_an_unknown_runtime_is_refused():
    with pytest.raises(ValueError, match="claude-code"):
        runtimes.get("nope")


def test_the_suite_is_kept_as_the_reviewer_saw_it(a_run):
    work = a_run.dir / "tests/work"
    (work / "reports").mkdir(parents=True)
    (work / "a.feature").write_text("first", encoding="utf-8")
    (work / "reports/x.json").write_text("{}", encoding="utf-8")
    a_run.keep_suite()
    a_run.keep_suite()   # the same suite: one copy
    (work / "a.feature").write_text("repaired", encoding="utf-8")
    kept = list((a_run.dir / "tests").glob("suite-as-reviewed-*"))
    assert len(kept) == 1 and a_run.state()["steps"]["review"]["suite_reviewed"] == kept[0].name
    with tarfile.open(kept[0]) as t:
        assert t.getnames() == ["a.feature"] and t.extractfile("a.feature").read() == b"first"
    a_run.keep_suite()   # a review started again on a changed suite keeps both
    assert len(list((a_run.dir / "tests").glob("suite-as-reviewed-*"))) == 2
