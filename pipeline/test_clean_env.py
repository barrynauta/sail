"""Tests of clean_env.py and of its use in run.py. Run: python3 -m pytest pipeline/test_clean_env.py"""
import json
import os
import subprocess
import sys

import clean_env
import run

SHELL = {"PATH": "/bin", "HOME": "/h", "PWD": "/w", "OLDPWD": "/o", "SSH_AUTH_SOCK": "/s", "KEYBOARD": "us",
         "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "32000", "NOTION_TOKEN": "x", "GEMINI_API_KEY": "x", "JIRA_PAT": "x",
         "DB_PASSWORD": "x", "AWS_SECRET_ACCESS_KEY": "x", "AWS_REGION": "eu-west-1", "ANTHROPIC_API_KEY": "x",
         "CLAUDE_CODE_OAUTH_TOKEN": "x", "CLAUDE_CODE_MESSAGING_TOKEN": "x",
         "GOOGLE_APPLICATION_CREDENTIALS": "/k.json", "DATABASE_URL": "postgres://me:pw@db/x",
         "DOCS_URL": "https://example.org/a:b@c"}
PLAIN = {"PATH", "HOME", "PWD", "OLDPWD", "SSH_AUTH_SOCK", "KEYBOARD", "CLAUDE_CODE_MAX_OUTPUT_TOKENS", "AWS_REGION",
         "DOCS_URL"}


def test_a_build_gets_no_credentials():
    assert set(clean_env.clean(SHELL)) == PLAIN


def test_an_agent_keeps_only_what_reaches_its_model():
    model = {"ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"}
    assert set(clean_env.clean(SHELL, agent=True)) == PLAIN | model
    bedrock = {**SHELL, "CLAUDE_CODE_USE_BEDROCK": "1"}
    assert set(clean_env.clean(bedrock, agent=True)) == PLAIN | model | {"CLAUDE_CODE_USE_BEDROCK", "AWS_SECRET_ACCESS_KEY"}


def test_a_project_can_keep_one_and_the_rest_is_named_without_values():
    assert "NOTION_TOKEN" in clean_env.clean(SHELL, keep=["NOTION_TOKEN"])
    names = clean_env.removed(SHELL, keep=["NOTION_TOKEN"])
    assert "GEMINI_API_KEY" in names and "NOTION_TOKEN" not in names


def bare(tmp_path, monkeypatch, prof=None):
    for k, v in SHELL.items():
        if k not in ("PATH", "HOME", "PWD", "OLDPWD"):
            monkeypatch.setenv(k, v)
    r = run.Run.__new__(run.Run)
    r.dir, r.dry, r.prof, r.ag = tmp_path, False, prof or {}, {"env": {"MY_TOKEN": "set"}}
    r.logs, r.runs_root = tmp_path / "logs", tmp_path / "runs"
    return r


def test_commands_of_a_run_do_not_see_them(tmp_path, monkeypatch):
    r = bare(tmp_path, monkeypatch, {"security": {"keep_env": ["JIRA_PAT"]}})
    out = r.sh([sys.executable, "-c", "import os, json; print(json.dumps(sorted(os.environ)))"], env={"TEST_PASSWORD": "t"})
    seen = set(json.loads(out.stdout))
    assert {"JIRA_PAT", "TEST_PASSWORD"} <= seen
    assert not {"NOTION_TOKEN", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "DATABASE_URL"} & seen


def test_an_agent_call_does_not_get_them(tmp_path, monkeypatch):
    r = bare(tmp_path, monkeypatch, {"security": {"safe_chain": False}})
    seen = {}

    def fake(cmd, **kw):
        seen.update(kw["env"])
        return subprocess.CompletedProcess(cmd, 0, json.dumps({"result": "ok"}), "")
    monkeypatch.setattr(run.runtimes.claude_code, "call", fake)
    monkeypatch.setattr(run.routing, "resolve", lambda *a: ("role", "sonnet", "test"))
    monkeypatch.setattr(r, "check_engine", lambda *a: None, raising=False)
    r.agent("write", "write_code", "p", [tmp_path])
    assert seen["ANTHROPIC_API_KEY"] == "x" and seen["MY_TOKEN"] == "set"
    assert not {"NOTION_TOKEN", "GEMINI_API_KEY", "CLAUDE_CODE_MESSAGING_TOKEN"} & set(seen)


def tool(*args, env=None):
    return subprocess.run([sys.executable, clean_env.__file__, *map(str, args)], capture_output=True, text=True, env=env)


def test_a_hand_build_runs_without_them():
    shell = {**os.environ, "NOTION_TOKEN": "sesame", "JIRA_PAT": "pat"}
    show = [sys.executable, "-c", "import os, sys; print(sorted(k for k in os.environ if k in ('NOTION_TOKEN', 'JIRA_PAT'))); sys.exit(7)"]
    r = tool("run", "--keep", "JIRA_PAT", "--", *show, env=shell)
    assert r.returncode == 7 and r.stdout.strip() == "['JIRA_PAT']"
    assert "NOTION_TOKEN" in r.stderr and "sesame" not in r.stderr
    assert tool("run", "--", "no-such-command-here", env=shell).returncode == 1
    assert tool("run").returncode == 2


def test_find_names_saved_credentials_and_deletes_only_those(tmp_path):
    cache = tmp_path / "run/build/work/.build/plugins/cache"
    cache.mkdir(parents=True)
    bad, good, odd = cache / "A-state.json", cache / "B-state.json", cache / "C-state.json"
    bad.write_text(json.dumps({"commandLine": ["x"], "environment": {"HOME": "/h", "NOTION_TOKEN": "sesame"}}))
    good.write_text(json.dumps({"environment": {"HOME": "/h", "PWD": "/w", "NOTION_TOKEN": ""}}))
    odd.write_text("not json")
    r = tool("find", tmp_path)
    assert r.returncode == 1 and "A-state.json: NOTION_TOKEN" in r.stdout and "B-state" not in r.stdout
    assert "C-state.json: cannot be read" in r.stdout and "sesame" not in r.stdout + r.stderr
    odd.unlink()
    assert tool("find", tmp_path, "--delete").returncode == 0
    assert not bad.exists() and good.exists()
    assert tool("find", tmp_path).returncode == 0
    assert tool("find", tmp_path / "nowhere").returncode == 2
