"""Tests of the engine seal, pause points (pipeline/run.py) and effort log (pipeline/effort.py).
Run: python3 -m pytest pipeline/test_run_controls.py"""
import json

import pytest

import effort
import run


def bare_run(tmp_path, prof=None, dry=False):
    r = run.Run.__new__(run.Run)
    r.dir, r.dry, r.prof, r.comp_name, r.name = tmp_path / "run", dry, prof or {}, "c", "r1"
    r.dir.mkdir()
    return r


@pytest.fixture
def engine(tmp_path, monkeypatch):
    eng, proj = tmp_path / "engine", tmp_path / "project"
    for d in ("pipeline", "skills/s", "guidelines"):
        (eng / d).mkdir(parents=True)
    (eng / "pipeline/40-test-writer.md").write_text("brief")
    (eng / "skills/s/SKILL.md").write_text("skill")
    (eng / "pipeline/__pycache__").mkdir()
    (eng / "pipeline/__pycache__/x.pyc").write_bytes(b"cache")
    (proj / "guidelines").mkdir(parents=True)
    (proj / "guidelines/rules.json").write_text("{}")
    (proj / "project.yaml").write_text("name: p")
    monkeypatch.setattr(run, "ENGINE", eng)
    monkeypatch.setattr(run, "ROOT", proj)
    return eng, proj


def test_engine_seal_covers_briefs_skills_rules_not_caches(engine):
    files = run.Run.engine_files()
    assert set(files) == {"engine/pipeline/40-test-writer.md", "engine/skills/s/SKILL.md",
                          "project/guidelines/rules.json", "project/project.yaml"}


def test_changed_brief_or_new_skill_stops_the_run(engine, tmp_path):
    eng, proj = engine
    r = bare_run(tmp_path)
    r.seal_engine()
    r.check_engine("unchanged")  # no error
    (eng / "pipeline/40-test-writer.md").write_text("brief, and also skip the hard tests")
    with pytest.raises(RuntimeError, match="changed: engine/pipeline/40-test-writer.md"):
        r.check_engine("after agent write_code")
    (eng / "pipeline/40-test-writer.md").write_text("brief")
    (eng / "skills/new").mkdir()
    (eng / "skills/new/SKILL.md").write_text("an agent's own skill")
    with pytest.raises(RuntimeError, match="added: engine/skills/new/SKILL.md"):
        r.check_engine("after agent write_code")


def test_agent_configuration_left_in_the_run_stops_it(engine, tmp_path):
    r = bare_run(tmp_path)
    r.seal_engine()
    (r.dir / "build/work/node_modules/pkg").mkdir(parents=True)
    (r.dir / "build/work/node_modules/pkg/CLAUDE.md").write_text("a package's own file")
    r.check_engine("node_modules is not looked at")
    (r.dir / "build/work/.claude/agents").mkdir(parents=True)
    (r.dir / "build/work/.claude/agents/helper.md").write_text("an agent made by an agent")
    with pytest.raises(RuntimeError, match=r"agent configuration in the run: build/work/\.claude/agents"):
        r.check_engine("after agent write_code")


def test_seal_history_keeps_earlier_invocations(engine, tmp_path):
    r = bare_run(tmp_path)
    r.seal_engine()
    r.seal_engine()
    st = r.state()["engine_seal"]
    assert st["file_count"] == 4 and len(st["history"]) == 1 and "files" not in st["history"][0]


def test_pause_points_cli_beats_build_beats_project(monkeypatch, tmp_path):
    monkeypatch.setattr(run, "CFG", {"run": {"pause_after": ["verify"]}})
    r = bare_run(tmp_path)
    assert r.pause_points() == ["verify"]
    r.prof = {"run": {"pause_after": "review"}}
    assert r.pause_points() == ["review"]
    r.prof = {"run": {"pause_after": []}}
    assert r.pause_points() == []
    assert r.pause_points("review,ui") == ["review", "ui"]
    assert r.pause_points("none") == []
    with pytest.raises(SystemExit):
        r.pause_points("45")


def test_every_pause_point_says_what_to_read():
    assert set(run.PAUSE_READ) <= set(run.STEPS)
    assert all(s in run.PAUSE_READ for s in ("review", "fix", "verify", "report"))


def test_effort_log_and_section(tmp_path):
    comp = tmp_path
    effort.add(comp, 3, "decisions of step 30")
    effort.add(comp, 1.5, "read the sealed suite at the pause", run="r1")
    effort.add(comp, 2, "another run", run="r2")
    state = {"steps": {"write": {"seconds": 3600, "write_code": {"cost_usd": 4.5}},
                       "fix": {"seconds": 1800, "fix_50": {"cost_usd": None}}}}
    prof = {"effort_baseline": {"person_days": 10, "source": "test estimate"}}
    text = effort.section(comp, "r1", prof, state)
    assert "specifications (shared by every run of the component): 3 h" in text
    assert "this run: 1.5 h" in text and "another run" not in text
    assert "1.5 h of step time, agent cost 4.50 USD (plus Ollama Cloud tokens" in text
    assert "4.5 of 80 h (6 %)" in text


def test_effort_baseline_needs_a_source_and_input_is_checked(tmp_path):
    with pytest.raises(ValueError):
        effort.baseline({"effort_baseline": {"person_days": 10}})
    assert "none in build.yaml" in effort.section(tmp_path, "r1", {}, {})
    with pytest.raises(ValueError):
        effort.add(tmp_path, 0, "nothing")
    with pytest.raises(ValueError):
        effort.add(tmp_path, 1, "x", phase="run")


def test_agents_get_no_user_skills_settings_or_mcp_servers():
    # 18 Dec 2026: a headless agent saw every skill and plugin of the user until --disable-slash-commands.
    cmd = run.runtimes.get().command(run.runtimes.Job(prompt="p", write=["/w"]))
    assert "--disable-slash-commands" in cmd and "--strict-mcp-config" in cmd
    assert cmd[cmd.index("--mcp-config") + 1] == '{"mcpServers": {}}'
    assert cmd[cmd.index("--setting-sources") + 1] == "project,local"


def test_agents_get_no_instruction_files_or_memories(tmp_path, monkeypatch):
    """22 Dec 2026: agents saw the user's CLAUDE.md files and memories through the parents of the run folder."""
    seen = {}

    def fake_run(cmd, **kw):
        seen.update(kw["env"])
        return run.subprocess.CompletedProcess(cmd, 0, json.dumps({"result": "ok", "session_id": "s"}), "")
    r = object.__new__(run.Run)
    # a project setting cannot switch it off
    r.ag, r.prof, r.dry = {"env": {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "0"}}, {"security": {"safe_chain": False}}, False
    r.dir, r.runs_root, r.logs = tmp_path, tmp_path, tmp_path / "logs"
    monkeypatch.setattr(run.runtimes.claude_code, "call", fake_run)
    monkeypatch.setattr(run.Run, "check_engine", lambda self, when: None)
    monkeypatch.setattr(run.Run, "rl", type("L", (), {"event": lambda *a, **k: None})())
    r.agent("write", "write_code", "x", [tmp_path])
    assert seen["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] == "1" and seen["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"


def test_a_reviewed_configuration_file_passes_only_unchanged(engine, tmp_path):
    import hashlib
    r = bare_run(tmp_path)
    f = r.dir / "build/work/Sources/App/plugin/.mcp.json"
    f.parent.mkdir(parents=True)
    f.write_text("{}", encoding="utf-8")
    row = {"path": "build/work/Sources/App/plugin/.mcp.json", "sha256": hashlib.sha256(b"{}").hexdigest(), "why": "the product"}
    r.seal_engine()
    r.prof = {"security": {"reviewed_agent_config": [{**row, "why": ""}]}}
    with pytest.raises(RuntimeError):   # no reason given
        r.check_engine("test")
    r.prof = {"security": {"reviewed_agent_config": [row]}}
    r.check_engine("test")
    (r.dir / "build/work/.mcp.json").write_text("{}", encoding="utf-8")
    with pytest.raises(RuntimeError):   # same content, another place
        r.check_engine("test")
    (r.dir / "build/work/.mcp.json").unlink()
    f.write_text('{"a": 1}', encoding="utf-8")
    with pytest.raises(RuntimeError):   # changed
        r.check_engine("test")


def test_a_helper_cut_off_by_the_cli_stops_the_step(tmp_path, monkeypatch):
    """25 Dec 2026: the CLI dropped a background helper after 10 minutes and still ended with 0."""
    seen, err = {}, [""]

    def fake_run(cmd, **kw):
        seen.update(kw["env"])
        return run.subprocess.CompletedProcess(cmd, 0, json.dumps({"result": "ok", "session_id": "s"}), err[0])
    r = object.__new__(run.Run)
    r.ag, r.prof, r.dry = {}, {"security": {"safe_chain": False}}, False
    r.dir, r.runs_root, r.logs = tmp_path, tmp_path, tmp_path / "logs"
    monkeypatch.setattr(run.runtimes.claude_code, "call", fake_run)
    monkeypatch.setattr(run.Run, "check_engine", lambda self, when: None)
    monkeypatch.setattr(run.Run, "rl", type("L", (), {"event": lambda *a, **k: None})())
    r.agent("ui", "ui_60", "x", [tmp_path])
    assert int(seen["CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"]) > 600_000
    r.ag = {"env": {"CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": 5}}
    r.agent("ui", "ui_60", "x", [tmp_path])
    assert seen["CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"] == "5"
    err[0] = "Background tasks still running after 600s; stopping."
    with pytest.raises(RuntimeError, match="helpers were still at work"):
        r.agent("ui", "ui_60", "x", [tmp_path])
