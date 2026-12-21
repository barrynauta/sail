#!/usr/bin/env python3
"""One session at a time per process: a lock file the orchestrating session takes before it runs a step.

Two sessions that run the loop of the same process at once overwrite each other's reviews, verifications
and questions (Focus app v2, 21 Dec 2026: two round 2 validations in one folder). The session that runs
this skill takes the lock before part 1 (generate) or part 3 (validate) of a step, keeps it through the
carry, and releases it at the end. Agents it launches do not take it.

The lock is <process>/.lifecycle.lock (JSON: holder, step, what, since, host, pid). Keep it out of version
control (.gitignore). A lock older than --stale-hours (default 6) counts as abandoned and may be taken;
--force takes any lock and says whose it was.

Commands:
  take     take the lock; exit 3 when another holder has it (prints who, what and since)
  release  release it; only the holder (or --force)
  status   print the lock, or "free"

Examples:
  python3 lock.py take path/to/process --holder "session d6e0be29" --what "step 1 round 2"
  python3 lock.py status path/to/process
  python3 lock.py release path/to/process --holder "session d6e0be29"
"""
import argparse
import datetime as dt
import json
import os
import socket
import sys
from pathlib import Path

NAME = ".lifecycle.lock"


def now():
    return dt.datetime.now(dt.timezone.utc).astimezone()


def read(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def age_hours(lock):
    try:
        return (now() - dt.datetime.fromisoformat(lock["since"])).total_seconds() / 3600
    except (KeyError, ValueError, TypeError):
        return float("inf")


def describe(lock):
    return f"{lock.get('holder')} ({lock.get('what') or 'no description'}) since {lock.get('since')}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["take", "release", "status"])
    ap.add_argument("root", nargs="?", default=".", help="process folder (default: the current folder)")
    ap.add_argument("--holder", help="who takes or releases it, for example the session id (needed for take and release)")
    ap.add_argument("--what", default="", help="what the holder runs, for example 'step 1 round 2'")
    ap.add_argument("--stale-hours", type=float, default=6.0, help="a lock older than this counts as abandoned")
    ap.add_argument("--force", action="store_true", help="take or release any lock")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    if not root.is_dir():
        sys.exit(f"not a folder: {root}")
    p = root / NAME
    lock = read(p) if p.exists() else None

    def out(status, code, **extra):
        res = {"status": status, "lock": lock, **extra}
        print(json.dumps(res, indent=2) if a.json else
              status + (f": {describe(lock)}" if lock and status != "taken" else "") +
              (f" ({extra['note']})" if extra.get("note") else ""))
        return code

    if a.command == "status":
        sys.exit(out("held" if lock else "free", 0))
    if not a.holder:
        sys.exit("--holder is needed for take and release")
    if a.command == "take":
        note = None
        if lock and lock.get("holder") != a.holder:
            if age_hours(lock) >= a.stale_hours:
                note = f"took over an abandoned lock: {describe(lock)}"
            elif a.force:
                note = f"forced, was {describe(lock)}"
            else:
                sys.exit(out("held by another", 3))
        lock = {"holder": a.holder, "what": a.what, "since": now().isoformat(timespec="seconds"),
                "host": socket.gethostname(), "pid": os.getppid()}
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, p)
        sys.exit(out("taken", 0, note=note))
    # release
    if not lock:
        sys.exit(out("free", 0))
    if lock.get("holder") != a.holder and not a.force:
        sys.exit(out("held by another", 3))
    p.unlink()
    lock = None
    sys.exit(out("released", 0))


if __name__ == "__main__":
    main()
