"""The command lines that can run an agent, one file per runtime (1 Jan 2027).

run.py decides what an agent gets: brief, model, folders, rules. A runtime knows how one command line is told that,
and how its answer is read. It offers two functions, and both return a Result:

  start(job)             one headless call
  resume(job, session)   the same, in an earlier session of this runtime

There is one runtime now, Claude Code. A runtime that cannot do what a Job asks must refuse it, never ignore it.
"""
import importlib
from dataclasses import dataclass, field

DEFAULT = "claude-code"
RUNTIMES = {"claude-code": "claude_code"}


@dataclass
class Job:
    """What the engine asks of a runtime."""
    prompt: str
    write: list                # folders the agent may use; it starts in the first one
    model: str = ""            # the name the command line knows; empty: its own default
    deny: list = field(default_factory=list)       # folders it may not read, change or search
    sealed: list = field(default_factory=list)     # folders it may read and not change
    base_env: dict = field(default_factory=dict)   # the cleaned environment of this shell (clean_env.py)
    env: dict = field(default_factory=dict)        # what the project and the engine add to it
    budget_usd: float = 0      # limit for this call; 0: none
    settings: dict = field(default_factory=dict)   # the agents section of the project: command, allowed_tools, ...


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
    error: str | None = None       # no_answer, incomplete (helpers cut off) or failed
    detail: str = ""               # the end of what it said about the error


def get(name=DEFAULT):
    """The module of a runtime."""
    if name not in RUNTIMES:
        raise ValueError(f"unknown runtime '{name}' (known: {', '.join(sorted(RUNTIMES))})")
    return importlib.import_module(f"{__name__}.{RUNTIMES[name]}")

