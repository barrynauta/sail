"""runtime_errors: errors in the service logs while the suites pass (22 Dec 2026)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import runtime_errors as rt  # noqa: E402


def kinds(*lines):
    return list(rt.events(lines))


def test_json_levels_nested_flat_and_numeric():
    assert kinds(json.dumps({"log": {"level": "ERROR", "logger": "a.b.Claim"}, "message": "boom"})) == [("error", "Claim: boom")]
    assert kinds(json.dumps({"log.level": "error", "message": "boom"})) == [("error", "boom")]
    assert kinds(json.dumps({"level": 50, "msg": "boom"})) == [("error", "boom")]
    assert kinds(json.dumps({"level": "INFO", "message": "no ERROR here"})) == []


def test_a_5xx_in_an_info_line_is_found_and_a_4xx_is_not():
    assert [k for k, _ in kinds('10.0.0.1 - - [x] "GET /v1/a HTTP/1.1" 500 12', '10.0.0.1 - - [x] "GET /v1/a HTTP/1.1" 404 12',
                                json.dumps({"level": "INFO", "message": "request answered with a problem (503 Service Unavailable)"}),
                                json.dumps({"level": "INFO", "message": "request answered with a problem (409 Conflict)"}),
                                json.dumps({"level": "info", "msg": "done", "status": 502}))] == ["5xx"] * 3


def test_the_first_level_word_decides():
    assert kinds("2026-12-21 10:00:00 INFO  [x] finished with 0 ERROR") == []
    assert kinds("2026-12-21 10:00:00.1 UTC [5] ERROR:  invalid byte") == [("error", "invalid byte")]
    assert [k for k, _ in kinds("2026/12/21 10:00:00 [error] 7#7: upstream closed")] == ["error"]


def test_a_stack_trace_counts_once():
    java = ["2026-12-21 10:00:00 ERROR [main] request failed", "java.lang.IllegalStateException: no stock",
            "\tat a.B.c(B.java:1)", "Caused by: java.io.IOException: gone", "\t... 3 more"]
    assert kinds(*java) == [("error", "[main] request failed")]
    assert kinds(*java[1:]) == [("error", "java.lang.IllegalStateException: no stock")]
    python = ["Traceback (most recent call last):", '  File "a.py", line 1, in f', "    f()", "BrokenPipeError: [Errno 32] Broken pipe"]
    assert kinds(*python) == [("error", "BrokenPipeError: [Errno 32] Broken pipe")]
    assert len(kinds(*python, *python)) == 2


def test_equal_errors_group_and_values_stay_out():
    g = rt.group([f"ERROR user {i} mail a{i}@b.eu token=abc{i} id 0f8fad5b-d9cb-469f-a165-70867728950e" for i in range(3)])
    assert g == {("error", "user <n> mail <mail> token=<hidden> id <id>"): 3}
    assert "eyJ" not in rt.clean("Bearer eyJhbGciOi.eyJzdWIi.c2ln") and "s3cret" not in rt.clean("password: s3cret")


def test_a_log_that_starts_inside_the_window_was_rotated():
    created, since = rt.when("2026-12-20T10:00:00.123456789Z"), rt.when("2026-12-21T10:00:00Z")
    assert rt.rotated(rt.when("2026-12-21T10:20:00Z"), created, since)
    assert not rt.rotated(rt.when("2026-12-21T09:00:00Z"), created, since)
    assert not rt.rotated(rt.when("2026-12-20T10:00:02Z"), created, None)


def fake_docker(monkeypatch, logs):
    monkeypatch.setattr(rt, "containers", lambda p: [(s, f"p-{s}-1") for s in logs])

    def read(name, since=None, until=None):
        lines = logs[name.split("-")[1]]
        if lines is None:
            raise RuntimeError("gone")
        return rt.group(lines), len(lines), False
    monkeypatch.setattr(rt, "read_log", read)


def test_report_keeps_stubs_apart_and_warnings_never_count_as_errors(tmp_path, monkeypatch):
    fake_docker(monkeypatch, {"app": ["ERROR boom 1", "ERROR boom 2", "WARN once"] + ["WARN retry"] * rt.REPEAT,
                              "stubs": ["ERROR in the stub"], "db": None})
    rt.save_window(tmp_path, "api", rt.collect("p"))
    r = rt.write_report(tmp_path)
    s = r["summary"]
    assert (s["errors"], s["error_lines"], s["repeated_warnings"], s["stub_errors"]) == (1, 2, 1, 1)
    assert s["not_read"] == ["db (api)"]
    md = (tmp_path / "runtime-errors.md").read_text()
    assert "boom <n>" in md and "retry" in md and "once" not in md
    assert rt.line(r).startswith("1 different errors (2 log lines) and 1 repeated warnings")


def test_a_later_window_replaces_the_earlier_one(tmp_path, monkeypatch):
    fake_docker(monkeypatch, {"app": ["ERROR boom"]})
    rt.save_window(tmp_path, "api", rt.collect("p"))
    fake_docker(monkeypatch, {"app": ["INFO fine"]})
    rt.save_window(tmp_path, "api", rt.collect("p"))
    assert rt.write_report(tmp_path)["summary"]["errors"] == 0


def test_no_error_in_a_part_of_the_logs_is_not_met(tmp_path, monkeypatch):
    fake_docker(monkeypatch, {"app": ["INFO fine"], "db": None})
    rt.save_window(tmp_path, "api", rt.collect("p"))
    assert "not checked" in rt.line(rt.write_report(tmp_path))
    fake_docker(monkeypatch, {"app": ["INFO fine"], "db": ["LOG: ready"]})
    rt.save_window(tmp_path, "api", rt.collect("p"))
    assert "not checked" not in rt.line(rt.write_report(tmp_path))


def test_no_log_read_is_not_checked_never_met(tmp_path):
    assert rt.write_report(tmp_path) is None
    assert "not checked" in rt.line(None)
    assert "not checked" in rt.line(rt.merge({"api": {"services": {}, "groups": []}}))
