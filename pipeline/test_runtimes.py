"""Tests of pipeline/runtimes and of its use in run.py. Run: python3 -m pytest pipeline/test_runtimes.py"""
import json
import subprocess
import tarfile
import time
from pathlib import Path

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
    monkeypatch.setattr(claude_code, "call", fake)
    monkeypatch.setattr(run.conformance, "status", lambda *a: "not tested")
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


def test_a_reader_gets_a_sandbox_and_no_tool_that_changes(cli, a_run):
    own = a_run.dir / "tests"
    own.mkdir()
    a_run.ag = {"read_paths": ["/opt/py"]}
    _, rec = a_run.agent("review", "review_45a", "p", [own], reads_only=True)
    s = json.loads(cli.cmd[cli.cmd.index("--settings") + 1])
    box, rules = s["sandbox"], s["permissions"]
    assert box["enabled"] and box["failIfUnavailable"] and box["allowUnsandboxedCommands"] is False
    assert rules["blockReadsOutsideWorkingDirectories"] is True and f"Edit(/{own}/**)" in rules["deny"]
    assert str(own) in box["filesystem"]["denyWrite"] and "/opt/py" in box["filesystem"]["allowRead"]
    assert str(a_run.dir / "build") in box["filesystem"]["denyRead"] and str(a_run.logs) in box["filesystem"]["denyRead"]
    assert box["network"] == {"allowedDomains": [], "strictAllowlist": True}
    assert cli.cmd[cli.cmd.index("--tools") + 1] == "Bash,Read,Glob,Grep,Agent" and "Edit" not in cli.cmd
    assert rec["sandbox"] is True and cli.kw["cwd"] == own and cli.kw["timeout"] == 8 * 3600
    assert not Path(cli.kw["env"]["CLAUDE_CODE_TMPDIR"]).exists()   # its own temporary folder, gone afterwards


def test_the_sandbox_hides_keys_by_name(monkeypatch):
    job = runtimes.Job(prompt="p", read=["/w"], strict=True, base_env={"ANTHROPIC_API_KEY": "x", "HOME": "/h"})
    assert claude_code.sandbox(job)["credentials"]["envVars"] == [{"name": "ANTHROPIC_API_KEY", "mode": "deny"}]


def test_a_project_can_switch_the_sandbox_off_and_a_writer_has_none(cli, a_run):
    a_run.ag = {"sandbox": False}
    assert a_run.agent("review", "review_45a", "p", [a_run.dir], reads_only=True)[1]["sandbox"] is False
    a_run.ag = {}
    assert a_run.agent("write", "write_code", "p", [a_run.dir])[1]["sandbox"] is False
    assert "sandbox" not in json.loads(cli.cmd[cli.cmd.index("--settings") + 1]) and "--tools" not in cli.cmd


@pytest.mark.parametrize("fields, error", [
    ({"api_error_status": 404, "api_error_type": "not_found_error"}, "model"), ({"api_error": "no_credential"}, "login"),
    ({"api_error_status": 429}, "limit"), ({"api_error_status": 500}, "failed")])
def test_the_kind_of_error(cli, fields, error):
    cli.out = json.dumps({**ANSWER, "is_error": True, **fields})
    assert runtimes.get().start(runtimes.Job(prompt="p", write=["/w"])).error == error


def test_over_its_time_an_agent_stops_with_what_it_started(tmp_path):
    pid = tmp_path / "pid"
    with pytest.raises(subprocess.TimeoutExpired):
        runtimes.call(["/bin/sh", "-c", f"(sleep 60 & echo $! > {pid}; wait); true"], cwd=tmp_path, env={"PATH": "/bin:/usr/bin"}, timeout=1)
    for _ in range(50):
        if subprocess.run(["ps", "-p", pid.read_text().strip()], capture_output=True).returncode:
            return
        time.sleep(0.05)
    pytest.fail("the helper still runs")


def test_the_report_writer_gets_a_copy_of_the_state_for_as_long_as_it_works(a_run, monkeypatch):
    (a_run.dir / "report").mkdir()
    (a_run.dir / "RUN.json").write_text('{"steps": {}}', encoding="utf-8")
    seen = []

    def agent(*a, **kw):
        seen.append((a_run.dir / "report/RUN.json").read_text(encoding="utf-8"))
        return "short", {}
    monkeypatch.setattr(a_run, "agent", agent, raising=False)
    with pytest.raises(RuntimeError, match="gave no report"):
        a_run.s_report()
    assert seen == ['{"steps": {}}'] and not (a_run.dir / "report/RUN.json").exists()


def test_only_a_real_python_is_opened_for_a_dry_run(tmp_path):
    py = tmp_path / "py"
    (py / "bin").mkdir(parents=True)
    (py / "bin/python3").write_text("", encoding="utf-8")
    (tmp_path / "private/bin").mkdir(parents=True)
    for name, home in ((".venv", py / "bin"), (".venv-x", tmp_path / "private/bin"), (".venv-y", tmp_path)):
        (tmp_path / "tests/work" / name).mkdir(parents=True)
        (tmp_path / "tests/work" / name / "pyvenv.cfg").write_text(f"home = {home}\nversion = 3\n", encoding="utf-8")
    assert run.python_homes([tmp_path / "tests"]) == []        # no lib/python3*: not an installation
    (py / "lib/python3.13").mkdir(parents=True)
    assert run.python_homes([tmp_path / "tests"]) == [py.resolve()]


def test_a_writer_gets_the_sandbox_a_project_asks_for(cli, a_run, tmp_path):
    a_run.ag = {"writer_sandbox": {"kits": ["swift"], "domains": ["example.org"], "env": {"SIGN": "-"}, "programs": [str(tmp_path), "/no/such"]}}
    _, rec = a_run.agent("write", "write_code", "p", [a_run.dir])
    s = json.loads(cli.cmd[cli.cmd.index("--settings") + 1])
    box = s["sandbox"]
    assert rec["sandbox"] is True and box["enabled"] and box["network"]["allowedDomains"] == ["example.org"]
    assert box["network"]["allowMachLookup"] == ["com.apple.FileCoordination"]
    assert str(a_run.dir) not in box["filesystem"]["denyWrite"] and "Edit" in cli.cmd   # it still writes in its own folder
    assert str(tmp_path) in box["filesystem"]["allowRead"] and "/no/such" not in box["filesystem"]["allowRead"]
    assert cli.kw["env"]["SIGN"] == "-" and cli.kw["env"]["PATH"].startswith(str(run.PIPE / "shims"))
    # A reviewer gets nothing of it.
    a_run.agent("review", "review_45a", "p", [a_run.dir], reads_only=True)
    box = json.loads(cli.cmd[cli.cmd.index("--settings") + 1])["sandbox"]
    assert box["network"] == {"allowedDomains": [], "strictAllowlist": True} and "SIGN" not in cli.kw["env"]


@pytest.mark.parametrize("wrong", [{"kits": ["cobol"]}, {"domain": ["x"]}])
def test_a_mistake_in_the_writer_sandbox_stops_the_run(wrong):
    with pytest.raises(ValueError, match="unknown"):
        run.writer_kit({"writer_sandbox": wrong})


def test_the_swift_shim_switches_off_only_the_inner_sandbox():
    text = (run.PIPE / "shims/swift").read_text(encoding="utf-8").replace("/usr/bin/swift", "echo")
    say = lambda *a: subprocess.run(["/bin/sh", "-c", text, "swift", *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    assert say("build", "--product", "a b") == "build --disable-sandbox --product a b"
    assert say("--version") == "--version"


@pytest.mark.parametrize("own, box, served", [("tests", ["swift"], True), ("build", ["swift"], False), ("tests", None, False)])
def test_only_a_test_writer_in_the_sandbox_gets_its_ui_tries_run(cli, a_run, monkeypatch, own, box, served):
    a_run.prof["tests"] = {"ui_isolation": {"target": "vm", "image": "i"}, "environment": {"APP_CLI": "x"}}
    a_run.ag = {"writer_sandbox": {"kits": box}} if box else {}
    (a_run.dir / own).mkdir()
    was_open = []
    fake = claude_code.call
    monkeypatch.setattr(claude_code, "call", lambda cmd, **kw: (was_open.append((a_run.dir / "tests/ui-tries/open").exists()), fake(cmd, **kw))[1])
    a_run.agent("ui", "ui_60", "p", [a_run.dir / own])
    assert was_open == [served]
