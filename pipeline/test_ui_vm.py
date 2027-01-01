"""ui_vm.py: settings, path mapping and the command run in the VM (no VM needed)."""
from pathlib import Path

import pytest

import ui_vm


def test_settings_only_for_vm():
    assert ui_vm.settings({}) is None
    assert ui_vm.settings({"tests": {"ui_isolation": {"target": "host"}}}) is None
    cfg = ui_vm.settings({"tests": {"ui_isolation": {"target": "VM", "image": "img"}}})
    assert cfg["image"] == "img" and cfg["user"] == "admin"


def test_settings_vm_needs_image():
    with pytest.raises(SystemExit):
        ui_vm.settings({"tests": {"ui_isolation": {"target": "vm"}}})


def test_map_paths_relative_kept_and_copied(tmp_path):
    (tmp_path / "tests/work").mkdir(parents=True)
    env = {"APP_BUNDLE": "../../build/work/build/Q.app", "OTHER": "x"}
    out, copy = ui_vm.map_paths(tmp_path, env)
    assert out == env
    assert copy == [tmp_path.resolve() / "build/work/build/Q.app"]


def test_map_paths_absolute_inside_mapped(tmp_path):
    (tmp_path / "tests/work").mkdir(parents=True)
    out, _ = ui_vm.map_paths(tmp_path, {"APP_CLI": str(tmp_path / "build/focus")})
    assert out["APP_CLI"] == "$HOME/run/build/focus"


def test_map_paths_outside_refused(tmp_path):
    (tmp_path / "tests/work").mkdir(parents=True)
    with pytest.raises(SystemExit):
        ui_vm.map_paths(tmp_path, {"APP_CLI": "/usr/bin/true"})


def test_remote_command_quotes():
    cmd = ui_vm.remote_command({"APP_CLI": "$HOME/run/b/focus", "X": "a b"}, "~/venv/bin")
    assert 'PATH="$HOME/venv/bin:$PATH"' in cmd
    assert 'APP_CLI="$HOME/run/b/focus"' in cmd and "X='a b'" in cmd
    assert cmd.endswith("bash run.sh ui")


def test_remote_command_try_runs_behave_with_args():
    cmd = ui_vm.remote_command({}, "", ["--tags", "@AC_US-15_AC2"])
    assert ".venv/bin/behave" in cmd and "--tags @AC_US-15_AC2" in cmd and "run.sh" not in cmd
    assert "reports/ui-try.json" in cmd


def test_main_needs_vm_profile(tmp_path):
    (tmp_path / "tests/input").mkdir(parents=True)
    (tmp_path / "tests/input/build.yaml").write_text("tests: {}\n")
    with pytest.raises(SystemExit):
        ui_vm.main([str(tmp_path)])


def test_the_release_app_goes_into_the_vm_too(tmp_path):
    _, copy = ui_vm.map_paths(tmp_path, {"APP_BUNDLE": "../../build/T.app", "RELEASE_BUNDLE": "../../build/K.app"})
    assert [p.name for p in copy] == ["T.app", "K.app"]


def test_a_vm_that_does_not_stay_up_is_reported_at_once():
    gone = type("P", (), {"poll": lambda self: 1})()
    with pytest.raises(RuntimeError, match="did not stay up"):
        ui_vm.wait_ready({"boot_timeout": 300}, "x", print, gone)
