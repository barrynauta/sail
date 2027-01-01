"""The command lines that can run an agent, one file per runtime (1 Jan 2027).

run.py decides what an agent gets: brief, model, folders, rules. A runtime knows how one command line is told that,
and how its answer is read. It offers two functions, and both return a Result:

  start(job)             one headless call
  resume(job, session)   the same, in an earlier session of this runtime

For the conformance test (pipeline/conformance.py) it also offers version(), evidence(session) and no_login_env(folder).

There is one runtime now, Claude Code. A runtime that cannot do what a Job asks must refuse it, never ignore it.
"""
import hashlib
import importlib
import os
import signal
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT = "claude-code"
RUNTIMES = {"claude-code": "claude_code"}


@dataclass
class Job:
    """What the engine asks of a runtime."""
    prompt: str
    write: list = field(default_factory=list)      # folders the agent may use; it starts in the first one
    read: list = field(default_factory=list)       # folders it may only read; it starts there when write is empty
    strict: bool = False       # the shell obeys these limits too: only write and read can be reached, and
                               # no agent without a working sandbox. False: the rules hold for the file tools only
    programs: list = field(default_factory=list)   # strict: folders with programs the shell may read, such as a Python
    model: str = ""            # the name the command line knows; empty: its own default
    deny: list = field(default_factory=list)       # folders it may not read, change or search
    caches: list = field(default_factory=list)     # strict: folders of programs the shell may also change
    domains: list = field(default_factory=list)    # strict: the only hosts the shell may reach
    services: list = field(default_factory=list)   # strict: services of macOS the shell may talk to, by name
    outside: list = field(default_factory=list)    # strict: commands that run without the sandbox, each a hole in it
    sealed: list = field(default_factory=list)     # folders it may read and not change
    base_env: dict = field(default_factory=dict)   # the cleaned environment of this shell (clean_env.py)
    env: dict = field(default_factory=dict)        # what the project and the engine add to it
    budget_usd: float = 0      # limit for this call; 0: none
    settings: dict = field(default_factory=dict)   # the agents section of the project: command, allowed_tools, ...
    timeout: float | None = None                   # seconds; then the agent and all it started are stopped

    @property
    def cwd(self):
        return (list(self.write) + list(self.read))[0]


@dataclass
class Result:
    """What the engine gets back, in the same words for every runtime."""
    text: str = ""
    session: str | None = None
    model_seen: list = field(default_factory=list)   # models the runtime says it used, helpers included; empty: not said
    usage: dict | None = None      # {input, input_cached, output}; input is all of it, input_cached is part of it
    usage_raw: dict | None = None  # as the runtime gave it; status and run log still read this
    cost_usd: float | None = None  # the runtime's own figure
    turns: int | None = None
    is_error: bool | None = None   # as the runtime said it
    returncode: int = 0
    error: str | None = None       # no_answer, incomplete (helpers cut off), timeout, login, limit, model or failed
    detail: str = ""               # the end of what it said about the error


def get(name=DEFAULT):
    """The module of a runtime."""
    if name not in RUNTIMES:
        raise ValueError(f"unknown runtime '{name}' (known: {', '.join(sorted(RUNTIMES))})")
    return importlib.import_module(f"{__name__}.{RUNTIMES[name]}")



def fingerprint(name=DEFAULT):
    """Changes with every change of the adapter: a conformance result holds for one adapter and one program version."""
    files = (Path(__file__), Path(__file__).with_name(RUNTIMES[name] + ".py"))
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()[:12]


def _descendants(pid):
    """The process ids below pid, children first seen first."""
    rows = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.split()
    kids = {}
    for p, pp in zip(rows[::2], rows[1::2]):
        kids.setdefault(int(pp), []).append(int(p))
    out, todo = [], [pid]
    while todo:
        found = kids.get(todo.pop(), [])
        out += found
        todo += found
    return out


def call(cmd, cwd, env, timeout=None):
    """Run a command line to its end. Over its time it is stopped with everything it started, and TimeoutExpired is
    raised. It stays in the process group of the engine, so Ctrl-C reaches the agents as before."""
    with subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True) as p:
        try:
            out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            for pid in [p.pid, *_descendants(p.pid)]:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            p.wait()
            raise
        except BaseException:
            p.kill()
            raise
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)
