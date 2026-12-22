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
