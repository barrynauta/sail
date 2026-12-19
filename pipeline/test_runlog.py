"""Tests of the run log (pipeline/runlog.py) and its hooks in run.py. Run: python3 -m pytest pipeline/test_runlog.py"""
import json
import sys

import run
import runlog


def bare_run(tmp_path):
    r = run.Run.__new__(run.Run)
    r.dir, r.dry, r.prof, r.comp_name, r.name = tmp_path / "run", False, {}, "c", "r1"
    r.dir.mkdir()
    return r


def kinds(d):
    return [e["kind"] for e in runlog.load(d)]


def test_events_before_the_folder_exists_are_kept(tmp_path):
    log = runlog.RunLog(tmp_path / "new")
    log.event("run", step="", steps=["prepare"])
    assert not (tmp_path / "new").exists()
    (tmp_path / "new").mkdir()
    log.event("step", step="prepare", status="done")
    assert kinds(tmp_path / "new") == ["run", "step"]


def test_a_step_logs_health_commands_results_and_renders(tmp_path):
    r = bare_run(tmp_path)
    r.mark("suite", status="running")
    r.sh([sys.executable, "-c", "print('ok')"])
    r.sh([sys.executable, "-c", "import sys; print('boom'); sys.exit(3)"], check=False)
    rep = r.dir / "tests/work/reports"
    rep.mkdir(parents=True)
    (rep / "api.json").write_text(json.dumps([{"elements": [{"type": "scenario", "status": "passed"},
                                                            {"type": "scenario", "status": "failed"}]}]))
    (r.dir / "report").mkdir(exist_ok=True)
    (r.dir / "report/checks.json").write_text(json.dumps({
        "interfaces": {"ok": True, "line": "not checked: nothing read"}, "stack": {"ok": False, "line": "2 rows not met"}}))
    r.mark("suite", status="done")
    ev = runlog.load(r.dir)
    assert [e["kind"] for e in ev] == ["step", "health", "command", "command", "result", "result", "health", "step"]
    cmds = [e for e in ev if e["kind"] == "command"]
    assert cmds[0]["rc"] == 0 and cmds[0]["tail"] is None
    assert cmds[1]["rc"] == 3 and "boom" in cmds[1]["tail"]
    res = {e["file"]: e.get("summary") for e in ev if e["kind"] == "result"}
    assert res["tests/work/reports/api.json"] == {"scenarios": 2, "passed": 1, "failed": 1}
    assert res["report/checks.json"]["interfaces"].startswith("not measured")
    assert res["report/checks.json"]["stack"].startswith("NOT met")
    md = (r.dir / runlog.MD).read_text()
    assert "## suite" in md and "exit 3" in md and "not measured" in md
    only = runlog.to_md(ev, failures=True)
    assert "exit 3" in only and "exit 0" not in only


def test_failed_step_is_in_the_summary(tmp_path):
    r = bare_run(tmp_path)
    r.mark("stack", status="running")
    r.mark("stack", status="failed", error="port 8590 in use")
    md = runlog.to_md(runlog.load(r.dir))
    assert "❌ failed" in md and "port 8590 in use" in md


def test_health_without_docker_project_still_reports_disk(tmp_path):
    h = runlog.health(tmp_path, None, "abcdef1234567890")
    assert h["engine_seal"] == "abcdef123456" and "services" not in h and h["disk_free_gb"] is not None
