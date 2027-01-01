"""Run the UI suite inside a throwaway macOS VM (tests.ui_isolation: target vm, pna SAT, 22 Dec 2026).

Why: the native UI suite drives the real mouse and keyboard. On the host, a person working at the same time
gets clicks in the way and the results lie (Quadrant run 2: UI failures went from 3 to 29). In a VM nothing
else clicks.

How, per suite run:
  1. tart clone <image> <throwaway>, start it without a window (tart run --no-graphics)
  2. wait until SSH answers and the desktop session is up (the image logs in by itself)
  3. copy tests/work (without .venv and reports) and every path the suite needs (APP_CLI, APP_BUNDLE, ...)
     to the same place relative to the run folder
  4. run `bash run.sh ui` there, with the same variables, paths mapped to the VM
  5. copy reports/ back, then stop and delete the clone, also when a step failed

The image is made once by hand (docs/ui-vm.md): an admin user with automatic login, Remote Login on, the
SSH key of the host in authorized_keys, passwordless sudo, no sleep, a Python 3 for the suite, and
sshd-keygen-wrapper allowed to control apps (System & App Protection Override on macOS 27).

Profile, build.yaml:
  tests:
    ui_isolation:
      target: vm
      image: quadrant-ui            # tart VM name
      user: admin                   # default admin
      ssh_key: ~/.ssh/quadrant_ui_vm
      python_bin: ~/suite-venv/bin  # in the VM: put first on PATH, so run.sh finds a python3 with venv
"""
from __future__ import annotations

import os
import shlex
import subprocess
import time
from pathlib import Path

REMOTE_ROOT = "run"          # in the VM user's home
PATH_VARS = ("APP_CLI", "APP_BUNDLE", "RELEASE_BUNDLE")   # RELEASE_BUNDLE: the app as the user gets it (1 Jan 2027)


def settings(prof):
    """The tests.ui_isolation block when it asks for a VM, else None."""
    iso = ((prof or {}).get("tests") or {}).get("ui_isolation") or {}
    if str(iso.get("target") or "").lower() != "vm":
        return None
    if not iso.get("image"):
        raise SystemExit("tests.ui_isolation: target vm needs an image (the tart VM name)")
    return {"image": iso["image"], "user": iso.get("user") or "admin",
            "ssh_key": os.path.expanduser(iso.get("ssh_key") or "~/.ssh/id_ed25519"),
            "python_bin": iso.get("python_bin") or "", "boot_timeout": int(iso.get("boot_timeout") or 300)}


def map_paths(run_dir: Path, env: dict) -> tuple[dict, list[Path]]:
    """Variables for the VM, and the local paths to copy. A path variable relative to tests/work (as the suite
    reads it) is resolved; inside the run folder it keeps its place relative to it, so the relative value
    stays right in the VM. A path outside the run folder cannot be mapped: refuse rather than test something
    else."""
    work = (run_dir / "tests/work").resolve()
    root = run_dir.resolve()
    out, copy = dict(env), []
    for k in PATH_VARS:
        v = env.get(k)
        if not v:
            continue
        p = Path(v) if os.path.isabs(v) else (work / v)
        p = Path(os.path.normpath(p))
        try:
            rel = p.relative_to(root)
        except ValueError:
            raise SystemExit(f"ui_vm: {k}={v} lies outside the run folder {root}: cannot copy it into the VM")
        copy.append(p)
        if os.path.isabs(v):
            out[k] = f"$HOME/{REMOTE_ROOT}/{rel.as_posix()}"
    return out, copy


def ssh_base(cfg, ip):
    return ["ssh", "-i", cfg["ssh_key"], "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
            "-o", "BatchMode=yes", "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=5", f"{cfg['user']}@{ip}"]


def rsync_e(cfg):
    return ("ssh -i " + shlex.quote(cfg["ssh_key"]) + " -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"
            " -o BatchMode=yes -o LogLevel=ERROR")


def remote_command(env: dict, python_bin: str, behave_args=None) -> str:
    """The shell line run in the VM. Values with $HOME stay expandable, others are quoted. With behave_args (a
    writer's try), behave runs those directly after the suite's venv is made, as run.sh would make it."""
    parts = []
    for k, v in sorted(env.items()):
        v = str(v)
        parts.append(f'{k}="{v}"' if v.startswith("$HOME/") else f"{k}={shlex.quote(v)}")
    path = f'export PATH="{python_bin.replace("~", "$HOME", 1)}:$PATH"; ' if python_bin else ""
    cd = f"cd \"$HOME/{REMOTE_ROOT}/tests/work\" && {path}"
    if not behave_args:
        return f"{cd}{' '.join(parts)} bash run.sh ui"
    venv = ("{ [ -x .venv/bin/behave ] || { python3 -m venv .venv && .venv/bin/python -m pip install --quiet "
            "-r requirements.txt; }; } && mkdir -p reports && ")
    args = " ".join(shlex.quote(a) for a in behave_args)
    return f"{cd}{venv}{' '.join(parts)} .venv/bin/behave -f json.pretty -o reports/ui-try.json -f progress {args}"


def _run(cmd, log, timeout=None, check=True):
    log(f"  $ {' '.join(shlex.quote(c) for c in cmd)}" if isinstance(cmd, list) else f"  $ {cmd}")
    return subprocess.run(cmd, check=check, timeout=timeout, capture_output=True, text=True)


def wait_ready(cfg, name, log, proc=None, cancel=None):
    t0 = time.time()
    while time.time() - t0 < cfg["boot_timeout"]:
        if cancel is not None and cancel.is_set():
            raise RuntimeError(f"ui_vm: {name} stopped, nobody waits for it any more")
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"ui_vm: {name} did not stay up (macOS runs two virtual Macs at most; is a place free?)")
        ip = subprocess.run(["tart", "ip", name], capture_output=True, text=True).stdout.strip()
        if ip:
            r = subprocess.run(ssh_base(cfg, ip) + ["who | grep -q console && echo READY"],
                               capture_output=True, text=True)
            if "READY" in r.stdout:
                return ip
        time.sleep(3)
    raise RuntimeError(f"ui_vm: {name} not ready after {cfg['boot_timeout']} s (no SSH or no desktop session)")


def run_ui(run_dir: Path, env: dict, cfg: dict, log=print, timeout=3600, behave_args=None, work=None, name=None,
           cancel=None):
    """The UI suite (or, with behave_args, a writer's try) in a fresh clone. Returns the CompletedProcess;
    reports/ are copied back. work: a copy of the suite to use instead of tests/work; cancel: an Event that ends
    the wait for the clone."""
    run_dir = Path(run_dir)
    name = name or f"sail-ui-{run_dir.name[-30:]}-{int(time.time())}"
    vm_env, copy = map_paths(run_dir, env)
    _run(["tart", "clone", cfg["image"], name], log)
    proc = None
    try:
        proc = subprocess.Popen(["tart", "run", "--no-graphics", name], stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True)
        ip = wait_ready(cfg, name, log, proc, cancel)
        log(f"  ui_vm: {name} ready at {ip}")
        dest = f"{cfg['user']}@{ip}:{REMOTE_ROOT}/"
        work = Path(work) if work else run_dir / "tests/work"
        _run(["rsync", "-a", "--exclude", ".venv", "--exclude", "reports", "-e", rsync_e(cfg),
              f"{work}/", f"{dest}tests/work/"], log, timeout=900)
        for p in copy:
            rel = p.relative_to(run_dir.resolve())
            _run(ssh_base(cfg, ip) + [f"mkdir -p \"$HOME/{REMOTE_ROOT}/{rel.parent.as_posix()}\""], log)
            _run(["rsync", "-a", "-e", rsync_e(cfg), str(p), f"{dest}{rel.parent.as_posix()}/"], log, timeout=900)
        r = subprocess.run(ssh_base(cfg, ip) + [remote_command(vm_env, cfg["python_bin"], behave_args)],
                           capture_output=True, text=True, timeout=timeout)
        log(f"  ui_vm: run.sh ui exit {r.returncode}")
        for line in (r.stdout + r.stderr).strip().splitlines()[-15:]:
            log(f"    {line}")
        (work / "reports").mkdir(exist_ok=True)
        _run(["rsync", "-a", "-e", rsync_e(cfg), f"{dest}tests/work/reports/", f"{work}/reports/"], log,
             timeout=900, check=False)
        return r
    finally:
        subprocess.run(["tart", "stop", name], capture_output=True, timeout=120)
        if proc:
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
        subprocess.run(["tart", "delete", name], capture_output=True, timeout=120)
        log(f"  ui_vm: {name} stopped and deleted")


def main(argv=None):
    """A writer's try: python3 ui_vm.py <run dir> [behave arguments]. Reads the run's own copy of build.yaml."""
    import sys
    import yaml
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        raise SystemExit("usage: ui_vm.py <run dir> [behave arguments]")
    run_dir = Path(argv[0]).resolve()
    prof = yaml.safe_load((run_dir / "tests/input/build.yaml").read_text(encoding="utf-8"))
    cfg = settings(prof)
    if not cfg:
        raise SystemExit("ui_vm.py: build.yaml has no tests.ui_isolation with target vm")
    env = {k: str(v) for k, v in ((prof.get("tests") or {}).get("environment") or {}).items()}
    r = run_ui(run_dir, env, cfg, log=lambda s: print(s, flush=True), behave_args=argv[1:] or None)
    raise SystemExit(0 if r.returncode in (0, 1) else r.returncode)


if __name__ == "__main__":
    main()

