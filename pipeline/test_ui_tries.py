"""UI tries of a writer in a sandbox: the real request program against the real engine side, without a virtual Mac."""
import io
import json
import os
import subprocess
import tarfile
import threading
import time

import pytest

import ui_tries
import ui_vm

KEY = "a" * 32


@pytest.fixture
def vm(monkeypatch):
    """A made-up virtual Mac: keeps how it was called, and leaves a report."""
    v = type("Vm", (), {"calls": [], "rc": 0, "do": None})()

    def fake(run_dir, env, cfg, log, behave_args, work, name, cancel):
        v.calls.append({"args": behave_args, "env": env, "files": sorted(str(p.relative_to(work)) for p in work.rglob("*"))})
        (work / "reports").mkdir()
        (work / "reports/ui-try.json").write_text("[]")
        (work / "reports/link").symlink_to("/etc/hosts")
        log("  $ ssh secret-of-the-engine")
        log("1 scenario passed")
        if v.do:
            v.do(work, cancel)
        return subprocess.CompletedProcess([], v.rc)
    monkeypatch.setattr(ui_vm, "run_ui", fake)
    monkeypatch.setattr(ui_tries, "POLL", 0.01)
    return v


@pytest.fixture
def box(tmp_path):
    work = tmp_path / "r/tests/work"
    (work / "features").mkdir(parents=True)
    (work / "features/a.feature").write_text("Feature: a")
    (work / ".venv").mkdir()
    (work / ".venv/big").write_text("x")
    (tmp_path / "r/build").mkdir()
    (tmp_path / "r/build/code.swift").write_text("the code")
    return tmp_path / "r"


def tries(run, **kw):
    return ui_tries.Tries(run, {"APP_CLI": "x"}, {"image": "i"}, run / "logs/ui-tries", log=lambda s: None, **kw)


def ask(run, *args):
    return subprocess.run([*ui_tries.command(run).split(), *args], capture_output=True, text=True, timeout=30)


def answer(run, key=KEY):
    f = run / "tests/ui-tries" / f"{key}.answer"
    t0 = time.time()
    while not f.exists():
        assert time.time() - t0 < 10, "no answer"
        time.sleep(0.01)
    return json.loads(f.read_text())


def suite(run, *members):
    with tarfile.open(run / f"tests/ui-tries/{KEY}.suite", "w:gz") as tar:
        for name, kind, value in members:
            m = tarfile.TarInfo(name)
            m.type = kind
            if kind == tarfile.REGTYPE:
                m.size = len(value)
                tar.addfile(m, io.BytesIO(value))
            else:
                m.linkname = value
                tar.addfile(m)


def request(run, text='["x"]'):
    (run / "tests/ui-tries/part").write_text(text)
    os.rename(run / "tests/ui-tries/part", run / f"tests/ui-tries/{KEY}.ask")


def test_a_try_runs_and_its_results_come_back(vm, box):
    seen = []
    with tries(box, event=lambda **kw: seen.append(kw)):
        r = ask(box, "--tags", "@AC_US-1_AC2; rm -rf /")
        vm.rc = 255
        again = ask(box)
    assert (r.returncode, r.stdout.strip()) == (0, "1 scenario passed"), r.stderr
    assert vm.calls[0] == {"args": ["--tags", "@AC_US-1_AC2; rm -rf /"], "env": {"APP_CLI": "x"}, "files": ["features", "features/a.feature"]}
    assert vm.calls[1]["args"] is None and again.returncode == 255
    assert [p.name for p in (box / "tests/work/reports").iterdir()] == ["ui-try.json"]     # no link of the virtual Mac
    assert not (box / "tests/ui-tries").exists() and not (box / "logs/ui-tries").exists()
    assert [s["rc"] for s in seen] == [0, 255]
    assert "takes no tries now" in ask(box).stderr


def test_a_link_in_place_of_the_suite_opens_nothing(vm, box):
    (box / "tests/work").rename(box / "tests/old")
    (box / "tests/work").symlink_to(box / "build")
    with tries(box):
        r = ask(box)
    assert r.returncode == 2 and not vm.calls


@pytest.mark.parametrize("what", ["ask", "suite"])
def test_the_engine_follows_no_link_to_a_file(vm, box, what):
    (box / "secret").write_text('["secret words"]')
    with tries(box):
        suite(box, ("a", tarfile.REGTYPE, b"x"))
        if what == "suite":
            (box / f"tests/ui-tries/{KEY}.suite").unlink()
            (box / f"tests/ui-tries/{KEY}.suite").symlink_to(box / "secret")
            request(box)
        else:
            (box / f"tests/ui-tries/{KEY}.ask").symlink_to(box / "secret")
        out = answer(box)
    assert out["exit"] == 2 and "secret words" not in out["output"] and not vm.calls


@pytest.mark.parametrize("member", [("../out", tarfile.REGTYPE, b"x"), ("/tmp/sail-out", tarfile.SYMTYPE, "/etc/hosts"),
                                    ("l", tarfile.SYMTYPE, "../../../build"), ("l", tarfile.LNKTYPE, "../../build/code.swift"),
                                    ("p", tarfile.FIFOTYPE, "")])
def test_a_suite_cannot_reach_outside_its_place(vm, box, member):
    with tries(box):
        suite(box, member)
        request(box)
        assert answer(box)["exit"] == 2
    assert not vm.calls and not (box / "logs/out").exists()


@pytest.mark.parametrize("text", ['{"a": 1}', "[1]", "no json", '["a\\u0000b"]', "[" + " " * 70000 + "]"])
def test_a_wrong_request_is_answered(vm, box, text):
    with tries(box):
        suite(box, ("a", tarfile.REGTYPE, b"x"))
        request(box, text)
        assert answer(box)["exit"] == 2
    assert not vm.calls


def test_a_pipe_does_not_hang_the_engine(vm, box):
    with tries(box):
        os.mkfifo(box / f"tests/ui-tries/{KEY}.ask")
        assert answer(box)["exit"] == 2


def test_a_suite_that_unpacks_to_too_much_is_refused(vm, box, monkeypatch):
    monkeypatch.setattr(ui_tries, "MAX_UNPACKED", 100)
    with tries(box):
        suite(box, ("a", tarfile.REGTYPE, b"0" * 200))
        request(box)
        assert "too large" in answer(box)["output"]
    assert not vm.calls


def test_a_swapped_folder_gets_nothing_of_the_engine(vm, box):
    """The writer puts a link to the code in place of the folder while a try runs."""
    def swap(work, cancel):
        (box / "tests/ui-tries").rename(box / "tests/moved")
        (box / "tests/ui-tries").symlink_to(box / "build")
    vm.do = swap
    with tries(box):
        suite(box, ("a", tarfile.REGTYPE, b"x"))
        request(box)
        t0 = time.time()
        while not (box / f"tests/moved/{KEY}.answer").exists():
            assert time.time() - t0 < 10
            time.sleep(0.01)
    assert [p.name for p in (box / "build").iterdir()] == ["code.swift"]


def test_a_try_nobody_waits_for_is_stopped(vm, box, monkeypatch):
    stopped, started = [], threading.Event()
    real = subprocess.run
    monkeypatch.setattr(ui_tries.subprocess, "run", lambda cmd, **kw: stopped.append(cmd) if cmd[0] == "tart" else real(cmd, **kw))
    vm.do = lambda work, cancel: (started.set(), cancel.wait(10))
    with tries(box):
        suite(box, ("a", tarfile.REGTYPE, b"x"))
        request(box)
        assert started.wait(10)
    assert stopped == [["tart", "stop", f"sail-try-{KEY[:12]}"]]
