"""UI tries for a test writer in a sandbox (1 Jan 2027).

A writer tries its UI scenarios in a throwaway virtual Mac (ui_vm.py). In the sandbox of agents.writer_sandbox it can
start none, and letting it out would open the code it tests. So it asks: pipeline/shims/ui-try packs the suite into
tests/ui-tries/, and while that agent runs, a thread of the engine runs the try and gives the results back.

The engine has no sandbox and the writer can change everything in its own folder at any moment, also what the engine is
about to open. Therefore:
  - the engine opens ui-tries/ once, before the agent starts, and reaches files in it only through that handle, by a
    plain name, never through a link. A folder that is swapped later changes nothing;
  - it takes only a list of arguments for behave and the packed suite, both limited in size. The paths, the image and
    the environment come from its own copy of build.yaml;
  - it unpacks in logs/, which no agent can reach, and sends back plain files only.
What the suite does inside the virtual Mac is as free as before: it can read the built app there, not its source.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

import ui_vm

BOX = "ui-tries"
CLIENT = Path(__file__).resolve().parent / "shims/ui-try"
ASK = re.compile(r"([0-9a-f]{32})\.ask")
MB = 1024 * 1024
MAX_ASK, MAX_PACKED, MAX_UNPACKED, MAX_FILES = 64 * 1024, 200 * MB, 1000 * MB, 20000
POLL = 0.5


def command(run_dir):
    """What the brief tells the writer to run. The Python is the one the sandbox lets it read."""
    return f"{Path(sys.base_prefix) / 'bin/python3'} -I {CLIENT} {Path(run_dir) / 'tests'}"


class Tries:
    """with Tries(run_dir, env, cfg, place): the agent runs, its tries are served. place: a folder no agent reaches."""

    def __init__(self, run_dir, env, cfg, place, log=print, event=lambda **kw: None):
        self.run_dir, self.env, self.cfg, self.log, self.event = Path(run_dir), env, cfg, log, event
        self.place, self.cancel, self.name = Path(place), threading.Event(), None
        self.thread = threading.Thread(target=self.serve, daemon=True)

    def __enter__(self):
        box = self.run_dir / "tests" / BOX
        if box.is_symlink():
            box.unlink()
        shutil.rmtree(box, ignore_errors=True)
        box.mkdir()
        self.fd = os.open(box, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.write("open", b"")
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.cancel.set()
        self.remove("open")
        if self.name:     # a try nobody waits for any more
            subprocess.run(["tart", "stop", self.name], capture_output=True, timeout=120)
        self.thread.join(timeout=300)
        for n in os.listdir(self.fd):
            self.remove(n)
        os.close(self.fd)
        try:
            os.rmdir(self.run_dir / "tests" / BOX)     # only when it is empty and still a folder
        except OSError:
            pass
        shutil.rmtree(self.place, ignore_errors=True)

    # ---------- files in the folder of the writer: by name, through the handle, no links ----------
    def read(self, name, limit, to=None):
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=self.fd)
        with os.fdopen(fd, "rb") as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                raise ValueError(f"{name} is not a plain file")
            data, left = [], limit
            while chunk := f.read(min(MB, left + 1)):
                left -= len(chunk)
                if left < 0:
                    raise ValueError(f"{name} is larger than {limit} bytes")
                to.write(chunk) if to else data.append(chunk)
        return b"".join(data)

    def write(self, name, data):
        """A new file under a name that is free; data: bytes or an open file."""
        self.remove(name)
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=self.fd)
        with os.fdopen(fd, "wb") as f:
            f.write(data) if isinstance(data, bytes) else shutil.copyfileobj(data, f)

    def remove(self, name):
        try:
            os.unlink(name, dir_fd=self.fd)
        except OSError:
            pass

    # ---------- the tries ----------
    def serve(self):
        while not self.cancel.wait(POLL):
            for m in filter(None, map(ASK.fullmatch, sorted(os.listdir(self.fd)))):
                if self.cancel.is_set():
                    return
                self.answer(m[1])

    def answer(self, key):
        t0, lines, args = time.time(), [], None
        shutil.rmtree(self.place, ignore_errors=True)
        try:
            self.place.mkdir(parents=True)
            args = json.loads(self.read(f"{key}.ask", MAX_ASK))
            if not isinstance(args, list) or not all(isinstance(a, str) and "\0" not in a for a in args):
                raise ValueError("the arguments are not a list of texts")
            work = self.place / "work"
            self.unpack(key, work)
            self.name = f"sail-try-{key[:12]}"

            def log(line):
                self.log(line)
                if not line.startswith("  $ "):     # the commands of the engine are of no use to the writer
                    lines.append(line)
            r = ui_vm.run_ui(self.run_dir, self.env, self.cfg, log=log, behave_args=args or None, work=work,
                             name=self.name, cancel=self.cancel)
            code = 0 if r.returncode in (0, 1) else r.returncode
            self.pack(work / "reports", f"{key}.reports")
        except (Exception, SystemExit) as e:  # noqa: BLE001  a try that fails is an answer, not the end of the run
            code = 2
            lines.append(f"ui-try: {type(e).__name__}: {str(e)[:500]}")
            self.log(lines[-1])
        finally:
            self.name = None
        self.remove(f"{key}.ask")
        self.remove(f"{key}.suite")
        # Complete before it is seen: the writer waits for the name of the answer.
        self.write(f"{key}.half", json.dumps({"exit": code, "output": "\n".join(lines)}).encode())
        os.rename(f"{key}.half", f"{key}.answer", src_dir_fd=self.fd, dst_dir_fd=self.fd)
        self.event(args=args, rc=code, seconds=round(time.time() - t0))

    def unpack(self, key, work):
        packed = self.place / "suite.tar.gz"
        with open(packed, "wb") as f:
            self.read(f"{key}.suite", MAX_PACKED, to=f)
        size = count = 0
        with tarfile.open(packed) as tar:
            members = []
            for m in tar:      # one by one: a small file can say that it unpacks to a very large one
                size, count = size + m.size, count + 1
                if size > MAX_UNPACKED or count > MAX_FILES:
                    raise ValueError("the suite is too large")
                members.append(m)
            tar.extractall(work, members=members, filter="data")

    def pack(self, reports, name):
        out = self.place / "reports.tar"
        with tarfile.open(out, "w") as tar:
            for f in sorted(reports.rglob("*")) if reports.is_dir() and not reports.is_symlink() else []:
                if f.is_file() and not f.is_symlink():
                    tar.add(f, str(f.relative_to(reports)), recursive=False)
        if out.stat().st_size > MAX_UNPACKED:
            raise ValueError("the reports are too large")
        with open(out, "rb") as f:
            self.write(name, f)
