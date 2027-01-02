"""Tests of the run status view (pipeline/status.py). Run: python3 -m pytest pipeline/test_status.py"""
import datetime
import fcntl
import json

import pytest

import run
import status

NOW = datetime.datetime(2026, 12, 24, 12, 0, 0)


def make_run(root, name, steps, **extra):
    d = root / name
    d.mkdir(parents=True)
    data = {"component": "c", "build_profile": {"agents": {"max_budget_usd": 60}}, "steps": steps, **extra}
    (d / "RUN.json").write_text(json.dumps(data), encoding="utf-8")
    return d


def agent(cost, secs=60, model="sonnet"):
    return {"model": model, "cost_usd": cost, "seconds": secs, "is_error": False}


def test_steps_follow_run_py():
    assert status.STEPS == run.STEPS


def test_finished_run_counts_cost_and_lists_no_steps_to_come(tmp_path):
    steps = {s: {"status": "done", "start": "2026-12-24T10:00:00", "end": "2026-12-24T11:00:00", "seconds": 1}
             for s in run.STEPS}
    steps["write"]["write_code"] = agent(10.0)
    s = status.summarise(make_run(tmp_path, "p-c-r1", steps), now=NOW, held=False)
    assert s["state"] == "finished"
    assert s["cost_usd"] == 10.0
    assert [x for x in s["steps"] if x["status"] == "to come"] == []
    assert s["wall_seconds"] == 3600


def test_running_step_gets_time_so_far_and_later_steps_to_come(tmp_path):
    steps = {"prepare": {"status": "done"}, "write": {"status": "running", "start": "2026-12-24T11:30:00"}}
    s = status.summarise(make_run(tmp_path, "p-c-r2", steps), now=NOW, held=True)
    assert s["state"] == "running"
    w = next(x for x in s["steps"] if x["name"] == "write")
    assert w["seconds"] == 1800
    assert [x["name"] for x in s["steps"] if x["status"] == "to come"][0] == "review"
    assert s["wall_seconds"] == 1800


def test_running_mark_without_the_lock_is_stopped(tmp_path):
    steps = {"prepare": {"status": "done"}, "write": {"status": "running", "start": "2026-12-24T11:30:00"}}
    assert status.summarise(make_run(tmp_path, "p-c-r3", steps), now=NOW, held=False)["state"] == "stopped"


def test_failed_and_paused(tmp_path):
    failed = {"prepare": {"status": "done"}, "write": {"status": "failed"}}
    assert status.summarise(make_run(tmp_path, "p-c-f", failed), now=NOW, held=False)["state"] == "failed"
    paused = {"prepare": {"status": "done"}, "write": {"status": "done"}}
    s = status.summarise(make_run(tmp_path, "p-c-p", paused, pauses=[{"after": "write", "at": "x"}]),
                         now=NOW, held=False)
    assert (s["state"], s["paused_after"]) == ("paused", "write")


def test_cost_from_base_is_kept_apart_and_never_warns(tmp_path):
    steps = {"write": {"status": "done", "from_baseline": "p-c-r0", "write_code": agent(59.0)},
             "suite": {"status": "done", "start": "2026-12-24T11:00:00", "end": "2026-12-24T11:01:00"}}
    s = status.summarise(make_run(tmp_path, "p-c-r4", steps), now=NOW, held=False)
    assert (s["cost_usd"], s["cost_from_base_usd"], s["extends"]) == (0.0, 59.0, "p-c-r0")
    assert s["warnings"] == []
    assert s["steps"][0]["status"] == "from base"


def test_warns_near_the_agent_limit_and_over_an_approved_amount(tmp_path):
    steps = {"repair": {"status": "done", "by": "operator: approved by the owner, at most 20 USD",
                        "repair_55op": agent(57.48)}}
    s = status.summarise(make_run(tmp_path, "p-c-r5", steps), now=NOW, held=False)
    assert len(s["warnings"]) == 2
    assert "96%" in s["warnings"][0] and "at most 20" in s["warnings"][1]


def test_lock_held_by_another_process_counts_as_running(tmp_path):
    d = make_run(tmp_path, "p-c-r6", {"prepare": {"status": "done"}})
    with open(f"{d}.lock", "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        f.write("pid 1, started now\n")
        f.flush()
        held, text = status.lock_state(d)
    assert held and text.startswith("pid 1")
    assert status.lock_state(d)[0] is False


def test_find_run_by_part_and_ambiguity(tmp_path):
    make_run(tmp_path, "a-x-run2b", {})
    make_run(tmp_path, "b-y-run2b", {})
    make_run(tmp_path, "b-y-run3", {})
    assert status.find_run("run3", tmp_path).name == "b-y-run3"
    with pytest.raises(SystemExit):
        status.find_run("run2b", tmp_path)


def test_finish_line_reads_acceptance_and_verification(tmp_path):
    d = make_run(tmp_path, "p-c-r7", {})
    (d / "report").mkdir()
    (d / "report" / "acceptance.json").write_text(json.dumps({"verdict": "GOOD ENOUGH"}))
    (d / "report" / "verification.json").write_text(json.dumps(
        {"summary": {"criteria_all_passing": 9, "criteria_with_a_scenario": 10, "scenarios": 5}}))
    f = status.finish_line(d)
    assert f == {"verdict": "GOOD ENOUGH", "criteria_all_passing": 9, "criteria_with_a_scenario": 10, "scenarios": 5}
    assert "9 of 10" in status.render(status.summarise(d, now=NOW, held=False))


def test_a_step_without_its_own_times_shows_its_agents_time(tmp_path):
    steps = {"repair": {"status": "done", "repair_55op": agent(5.0, secs=2092)}}
    s = status.summarise(make_run(tmp_path, "p-c-r8", steps), now=NOW, held=False)
    assert s["steps"][0]["seconds"] == 2092


def test_says_what_follows_with_expectations_from_the_base_run(tmp_path):
    make_run(tmp_path, "p-c-r0", {"ui": {"status": "done", "seconds": 600, "agent_60": agent(3.0)},
                                  "fix": {"status": "done", "seconds": 300}})
    steps = {"suite": {"status": "done", "from_baseline": "p-c-r0"},
             "repair": {"status": "done", "by": "operator: O1 to O5, at most 20 USD", "r": agent(5.0)}}
    d = make_run(tmp_path, "p-c-r9", steps, run="r9", build_profile={"scope": {"run": "run 9 = the app"}})
    s = status.summarise(d, now=NOW, held=False)
    ui = next(x for x in s["steps"] if x["name"] == "ui")
    assert (ui["expected_seconds"], ui["expected_cost_usd"]) == (600, 3.0)
    assert s["still_to_come"]["expected_seconds"] == 900 and s["still_to_come"]["judged_by"] == "p-c-r0"
    assert s["continue_with"] == "./factory run c r9 --from ui"
    assert s["operator_notes"] == ["repair: operator: O1 to O5, at most 20 USD"]
    text = status.render(s)
    assert "run 9 = the app" in text and "Next: ui" in text and "Continue with" in text


def test_lifecycle_steps_phase_and_spend(tmp_path):
    proj = tmp_path / "proj"
    (proj / "factory").mkdir(parents=True)
    (proj / "lifecycle.yaml").write_text("process: P\n")
    (proj / "validation").mkdir()
    (proj / "validation" / "approvals.json").write_text(json.dumps(
        {"01": {"by": "B", "date": "2026-12-23"}, "02": {"by": "B", "date": "2026-12-23"}}))
    (proj / "validation" / "03-r1").mkdir()
    (proj / "02-architecture").mkdir()
    (proj / "02-architecture" / "ARCHITECTURE.md").write_text(
        "## 8.1 Build order\n\n| Phase | What | Done when |\n|---|---|---|\n"
        "| 0 Trial | x | tests have a result |\n| 1 File manager | y | used for a day |\n| 2 Claude | z | a plan |\n")
    runs = tmp_path / "runs"
    make_run(runs, "p-c-r0", {"write": {"status": "done", "write_code": agent(10.0)}})
    steps = {"prepare": {"status": "done"}, "write": {"status": "done", "w": agent(2.0)},
             "review": {"status": "running", "start": "2026-12-24T11:59:00"}}
    d = make_run(runs, "p-c-r1", steps, run="r1", project_root=str(proj / "factory"),
                 build_profile={"scope": {"run": "run 1 = phase 1, the app"}})
    s = status.summarise(d, now=NOW, held=True)
    lc = s["lifecycle"]
    assert [x["status"] for x in lc["steps"]] == ["approved", "approved", "in validation", "not started",
                                                 "in a run", "in progress", "not started", "not started"]
    assert lc["phase"] == {"n": 1, "name": "File manager", "done_when": "used for a day"}
    assert lc["phase_count"] == 2
    assert s["component_so_far"] == {"runs": 2, "cost_usd": 12.0, "agent_seconds": 120}
    text = status.render(s)
    assert "Build phase 1 of 2: File manager" in text and "To finish phase 1" in text
    assert "step 7 Documentation" in text and "step 8 Deployment" in text
    assert "Phases 2 to 2 have no runs yet" in text


def test_no_lifecycle_without_a_lifecycle_folder(tmp_path):
    d = make_run(tmp_path, "p-c-r1", {"prepare": {"status": "done"}})
    assert status.summarise(d, now=NOW, held=False)["lifecycle"] is None


def full(write, ui, start):
    return {"write": {"status": "done", "start": start, "seconds": write}, "ui": {"status": "done", "seconds": ui},
            "fix": {"status": "done", "seconds": 400}, "export": {"status": "done", "seconds": 0}}


def test_a_build_is_judged_by_the_last_full_build_not_by_a_repair_run(tmp_path):
    make_run(tmp_path, "p-c-r1", full(100, 10, "2026-12-22T10:00:00"))
    make_run(tmp_path, "p-c-r2", full(9000, 7200, "2026-12-23T10:00:00"))
    repair = full(9000, None, "2026-12-23T10:00:00")
    repair["write"]["from_baseline"] = "p-c-r2"
    make_run(tmp_path, "p-c-r2b", repair)
    make_run(tmp_path, "p-c-other", full(1, 1, "2026-12-23T20:00:00"), component="other")
    steps = {"prepare": {"status": "done", "by": "extend.py"},
             "write": {"status": "done", "start": "2026-12-24T08:00:00", "seconds": 60},
             "ui": {"status": "running", "start": "2026-12-24T11:30:00"}}
    s = status.summarise(make_run(tmp_path, "p-c-r3", steps, extend={"from": "p-c-r2b"}), now=NOW, held=True)
    assert s["still_to_come"]["judged_by"] == "p-c-r2" and s["extends"] == "p-c-r2b"
    assert s["still_to_come"]["expected_seconds"] == (7200 - 1800) + 400


def test_a_repair_run_is_still_judged_by_its_base(tmp_path):
    make_run(tmp_path, "p-c-r2", full(9000, 7200, "2026-12-23T10:00:00"))
    base = full(9000, 50, "2026-12-23T10:00:00")
    base["write"]["from_baseline"] = "p-c-r2"
    make_run(tmp_path, "p-c-r2b", base)
    steps = {"write": {"status": "done", "from_baseline": "p-c-r2b", "start": "2026-12-23T10:00:00"}}
    s = status.summarise(make_run(tmp_path, "p-c-r2c", steps), now=NOW, held=False)
    assert s["still_to_come"]["judged_by"] == "p-c-r2b"
