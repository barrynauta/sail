"""Tests of the model benchmark (pipeline/benchmark.py). Run: python3 -m pytest pipeline/test_benchmark.py"""
import datetime
import json

import pytest

import benchmark


def test_cloud_contender_refused_when_local_only():
    with pytest.raises(SystemExit):
        benchmark.check_local({"local_only": True}, "x", {"provider": "ollama-cloud"})
    benchmark.check_local({"local_only": True}, "x", {"provider": "ollama-local"})
    benchmark.check_local({"local_only": False}, "x", {"provider": "anthropic"})


def test_suite_copy_leaves_results_and_virtualenvs_out(tmp_path):
    src = tmp_path / "src"
    for d in ("features", "reports", ".venv", ".venv-ui", "node_modules"):
        (src / d).mkdir(parents=True)
        (src / d / "f").write_text("x")
    benchmark.copy_suite(src, tmp_path / "dst")
    assert sorted(p.name for p in (tmp_path / "dst").iterdir()) == ["features"]


def test_due_takes_the_oldest_contender(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "runs_root", lambda: tmp_path)
    monkeypatch.setattr(benchmark, "CFG", {"name": "P"})
    cfg = {"exam": {"component": "c", "tests_from": "r7"}, "contenders": {"a": "a.yaml", "b": "b.yaml"}, "every_days": 30}
    old = (datetime.datetime.now() - datetime.timedelta(days=40)).isoformat(timespec="minutes")
    new = datetime.datetime.now().isoformat(timespec="minutes")
    for c, at in (("a", new), ("b", old)):
        d = tmp_path / f"p-c-bench-{c}-1"
        d.mkdir()
        (d / "RUN.json").write_text(json.dumps({"benchmark": {"contender": c, "started": at}}))
    assert benchmark.due(cfg) == "b"
    (tmp_path / "p-c-bench-b-1/RUN.json").write_text(json.dumps({"benchmark": {"contender": "b", "started": new}}))
    assert benchmark.due(cfg) is None


def test_row_counts_only_the_code_writer_cost(tmp_path):
    d = tmp_path / "p-c-bench-a-1"
    (d / "report").mkdir(parents=True)
    (d / "RUN.json").write_text(json.dumps({"benchmark": {"tests_from": "r7", "contender": "a", "role": "write_code"},
        "steps": {"write": {"seconds": 3600, "write_tests": {"cost_usd": 9, "model": "sonnet"},
                            "write_code": {"cost_usd": 0.0, "model": "ollama/q"}},
                  "fix": {"seconds": 1800, "fix_55": {"cost_usd": 0.0}}}}))
    (d / "report/acceptance.json").write_text(json.dumps({"verdict": "NOT GOOD ENOUGH", "checks": {"criteria": {
        "detail": "150 of 208 live criteria with a scenario pass"}}}))
    r = benchmark.row_for(d, "c", "r7")
    assert (r["code_by"], r["criteria"], r["cost_usd"], r["hours"]) == ("ollama/q", "150 of 208", 0.0, 1.5)
    assert benchmark.row_for(d, "c", "other-exam") is None
