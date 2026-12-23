"""The environment of agents and builds, without the credentials of the person who starts the run (23 Dec 2026).

A run inherits the shell it is started from, and a shell often holds API keys and tokens. A build tool may write
its environment to disk: SwiftPM did so in .build/plugins/cache/*-state.json of four Quadrant runs. So agents,
suites, stacks and scripts get the environment without them.

Left out: a variable whose name looks like a credential (TOKEN, SECRET, PASSWORD, an API, access or private key,
...) and one whose value is a URL with a password in it. Kept:
  - for an agent only: what the CLI needs to reach its model (AGENT_KEEP, and the cloud's own when it is used);
  - the names in `security.keep_env` of build.yaml, for a build that needs one (a private package registry);
  - whatever build.yaml sets itself (agents.env, tests.environment): the caller adds it after this.

Limits: it reads names and URLs, so a secret under an innocent name passes. A command that an agent runs can still
see the model credential the CLI itself was given.
"""
import os
import re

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
