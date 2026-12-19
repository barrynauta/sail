"""Tests of health.py on a small process folder. Run: python3 -m pytest skills/spec-lifecycle/scripts/test_health.py"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

README = """# Demo

| Folder | Step | Who writes | Approver | Status | Counts |
|---|---|---|---|---|---|
| [01-requirements](01-requirements/REQUIREMENTS.md) | 1 Requirements | people | owner | approved | |
| [02-architecture](02-architecture/ARCHITECTURE.md) | 2 Architecture | AI | architect | draft | |
"""
REQS = """# Requirements

| Id | Requirement | Source | Class |
|---|---|---|---|
| LIB-R01 | A member can borrow a book. | BP01 | public |
| LIB-R02 | A loan lasts 21 days. | review | internal |
| LIB-R03 | A member can renew once. | owner | dictated 19 Dec 2026 |
"""
QUESTIONS = """# Questions

| # | Question | Proposed answer | Why | Level | Affects | Approver |
|---|---|---|---|---|---|---|
| A1 | Renew when reserved? | No. | Priority. | contract | LIB-R03 | |
| A2 | One loan period? | Yes. | Simple. | l1 | LIB-R02 | architect, 19 Dec 2026 |
"""
CFG = "prefixes: {requirement: LIB-R, story: LOAN}\nquestion_letters: [Q, A, S, C, U, V, O]\nblocking_questions: [A1]\n"


def make(tmp):
    (tmp / "01-requirements").mkdir()
    (tmp / "01-requirements/REQUIREMENTS.md").write_text(REQS)
    (tmp / "02-architecture").mkdir()
    (tmp / "02-architecture/ARCHITECTURE.md").write_text("# Architecture\n\nOne service.\n")
    (tmp / "02-architecture/QUESTIONS.md").write_text(QUESTIONS)
    (tmp / "03-stories").mkdir()
    (tmp / "03-stories/.gitkeep").write_text("")
    (tmp / "README.md").write_text(README)
    (tmp / "lifecycle.yaml").write_text(CFG)
    return tmp


def run(tmp, *extra):
    p = subprocess.run([sys.executable, str(HERE / "health.py"), str(tmp), *extra], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout


def steps(tmp):
    return {s["step"][0]: s for s in json.loads(run(tmp, "--json"))["steps"]}


def test_signals_are_separate_and_say_not_measured(tmp_path):
    s = steps(make(tmp_path))
    assert s["1"]["decided"]["status"] == "approved"
    assert s["1"]["grounded"] == {"public": 1, "internal": 1, "dictated": 1}
    assert s["2"]["decided"]["open"] == 1 and s["2"]["decided"]["answered"] == 1
    assert s["2"]["decided"]["blocking open"] == ["A1"]
    assert s["2"]["validated"] == {"rounds": 0}
    assert s["2"]["current"].startswith("not measured")
    assert s["3"]["form"] == "empty"
    assert s["4"]["form"] == "not measured"


def test_validation_round_is_counted(tmp_path):
    t = make(tmp_path)
    (t / "validation/02-r1").mkdir(parents=True)
    (t / "validation/02-r1/VERIFIED.md").write_text("# Verified\n")
    v = steps(t)["2"]["validated"]
    assert v["rounds"] == 1 and v["verified"] and v["last"] == "02-r1"


def test_approval_goes_stale_when_an_earlier_step_changes(tmp_path):
    t = make(tmp_path)
    run(t, "--approve", "02", "--by", "architect")
    c = steps(t)["2"]["current"]
    assert not c["changed since approval"] and not c["earlier step changed"]
    (t / "01-requirements/REQUIREMENTS.md").write_text(REQS + "| LIB-R04 | A fine is charged. | BP01 | public |\n")
    c = steps(t)["2"]["current"]
    assert c["earlier step changed"] and not c["changed since approval"]
    assert "stale" in run(t)
