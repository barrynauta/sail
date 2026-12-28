"""The environment of agents and builds, without the credentials of the person who starts the run (23 Dec 2026).

A run inherits the shell it is started from, and a shell often holds API keys and tokens. A build tool may write
its environment to disk: SwiftPM did so in .build/plugins/cache/*-state.json of four Quadrant runs. So agents,
suites, stacks and scripts get the environment without them.

Left out: a variable whose name looks like a credential (TOKEN, SECRET, PASSWORD, an API, access or private key,
...) and one whose value is a URL with a password in it. Kept:
  - for an agent only: what the CLI needs to reach its model (AGENT_KEEP, and the cloud's own when it is used);
  - the names in `security.keep_env` of build.yaml, for a build that needs one (a private package registry);
  - whatever build.yaml sets itself (agents.env, tests.environment): the caller adds it after this.

run.py does this for every step. A build by hand in a run folder (a patch round, a check in a Claude Code session)
goes around run.py, so six runs still had keys on disk on 28 Dec 2026. From the command line:

  python3 pipeline/clean_env.py run -- bash stack.sh up     run one command without the credentials
  python3 pipeline/clean_env.py find <folder> [--delete]    list saved environments that hold one (exit code 1
                                                            when there are any); names only, never values

find looks at SwiftPM's plugin cache only. The files are build output: the next build makes them again.

Limits: it reads names and URLs, so a secret under an innocent name passes. A command that an agent runs can still
see the model credential the CLI itself was given.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

CREDENTIAL = re.compile(r"(^|_)(TOKEN|SECRETS?|PASS|PASSWORD|PASSWD|PASSPHRASE|CREDENTIALS?|PAT|PWD|KEY|APIKEY)(_|$)", re.I)
URL_PASSWORD = re.compile(r"^[a-z][a-z0-9+.-]*://[^/\s:@]*:[^/\s@]+@", re.I)
NOT_CREDENTIALS = {"PWD", "OLDPWD"}
AGENT_KEEP = re.compile(r"^(ANTHROPIC_\w+|CLAUDE_CODE_OAUTH_TOKEN)$")
CLOUD_KEEP = {"CLAUDE_CODE_USE_BEDROCK": re.compile(r"^AWS_\w+$"),
              "CLAUDE_CODE_USE_VERTEX": re.compile(r"^GOOGLE_APPLICATION_CREDENTIALS$")}


def is_credential(name, value=""):
    return name not in NOT_CREDENTIALS and bool(CREDENTIAL.search(name) or URL_PASSWORD.match(value or ""))


def clean(env=None, keep=(), agent=False):
    """A copy of env (default: this process's) without credentials. keep: names the build may see."""
    env = dict(os.environ if env is None else env)
    rx = [AGENT_KEEP] + [r for flag, r in CLOUD_KEEP.items() if env.get(flag) in ("1", "true")] if agent else []
    return {k: v for k, v in env.items()
            if k in keep or not is_credential(k, v) or any(r.match(k) for r in rx)}


def removed(env=None, keep=()):
    """The names (never the values) that a build does not get."""
    env = dict(os.environ if env is None else env)
    return sorted(set(env) - set(clean(env, keep)))


def _environments(node):
    """Every {name: value} of strings in a JSON tree: a saved environment is one of them, wherever it is kept."""
    if isinstance(node, dict):
        yield {k: v for k, v in node.items() if isinstance(v, str)}
    for child in node.values() if isinstance(node, dict) else node if isinstance(node, list) else ():
        yield from _environments(child)


def saved(folder):
    """{file: names} of the plugin caches under folder that hold a credential; None when a file cannot be read."""
    found = {}
    for top, dirs, files in os.walk(folder):
        if not top.endswith(os.path.join("plugins", "cache")):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "checkouts")]
            continue
        dirs[:] = []
        for f in sorted(files):
            if not f.endswith("-state.json"):
                continue
            path = Path(top) / f
            try:
                tree = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                found[path] = None
                continue
            names = sorted({k for env in _environments(tree) for k, v in env.items() if v and is_credential(k, v)})
            if names:
                found[path] = names
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description="Builds without your keys and tokens")
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run", help="run one command without the credentials of this shell")
    r.add_argument("--keep", action="append", default=[], metavar="NAME", help="a variable the build needs")
    r.add_argument("command", nargs=argparse.REMAINDER)
    f = sub.add_parser("find", help="list saved environments that hold a credential")
    f.add_argument("folder", type=Path)
    f.add_argument("--delete", action="store_true", help="delete these files")
    a = ap.parse_args(argv)
    if a.what == "run":
        cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
        if not cmd:
            ap.error("give a command")
        left = removed(keep=a.keep)
        if left:
            print(f"not passed on: {', '.join(left)}", file=sys.stderr)
        sys.stderr.flush()
        try:
            os.execvpe(cmd[0], cmd, clean(keep=a.keep))
        except OSError as e:
            sys.exit(f"{cmd[0]}: {e.strerror}")
    if not a.folder.is_dir():
        ap.error(f"no folder {a.folder}")
    left = 0
    for path, names in saved(a.folder).items():
        if names and a.delete:
            path.unlink()
        else:
            left += 1
        print(f"{'deleted  ' if names and a.delete else ''}{path}: {', '.join(names) if names else 'cannot be read'}")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
