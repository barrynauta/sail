"""Where the project is, and its settings.

The engine (this repository) holds the steps; a project folder holds the data of one
programme: project.yaml, guidelines/, cdm/ and components/<name>/. The scripts find the
project through the environment variable SPEC_FACTORY_PROJECT (set by the project's
`factory` wrapper), or the current directory.

Everything programme-specific (issue key prefix, Jira and GitLab addresses, API
conventions) comes from project.yaml, never from the scripts.
"""
import os
import re
import subprocess
from pathlib import Path

import yaml

ENGINE = Path(__file__).resolve().parent.parent
ROOT = Path(os.environ.get("SPEC_FACTORY_PROJECT", os.getcwd())).resolve()
_cfg_file = ROOT / "project.yaml"
CFG = yaml.safe_load(_cfg_file.read_text(encoding="utf-8")) if _cfg_file.exists() else {}

# Issue key prefix of the stories (project.yaml story_key, for example PROJ for PROJ-123).
# A list is allowed when a component keeps its stories outside the issue tracker under its own
# prefix (for example [PROJ, LOCAL]); the first one is the tracker's.
# Without it, any Jira-style key (upper-case letters and digits, a hyphen, a number) is accepted.
_keys = CFG.get("story_key")
STORY_KEYS = [_keys] if isinstance(_keys, str) else list(_keys or [])
STORY_KEY = STORY_KEYS[0] if STORY_KEYS else None
KEY_PREFIX_RE = ("(?:" + "|".join(map(re.escape, STORY_KEYS)) + ")") if STORY_KEYS else r"[A-Z][A-Z0-9]+"
KEY_RE = rf"\b{KEY_PREFIX_RE}-\d+\b"
STORY_GLOB = f"{STORY_KEY}-*.md" if len(STORY_KEYS) == 1 else "*-*.md"
JIRA_URL = os.environ.get("JIRA_URL", CFG.get("jira_url", "")).rstrip("/")
GITLAB_URL = os.environ.get("GITLAB_URL", CFG.get("gitlab_url", "https://gitlab.com")).rstrip("/")
GITLAB_GROUP = CFG.get("gitlab_group", "")
GITLAB_SKIP = CFG.get("gitlab_skip", [])
# Where step 10 looks for CDM files in each repository (project.yaml cdm_paths). A path whose files
# are all CDMs is listed with all: true; otherwise only file names that look like a CDM count.
CDM_PATHS = CFG.get("cdm_paths", [])
API = CFG.get("api_conventions", {})


def component_dir(name):
    """components/<name>; a name that is a path (for example '.') is taken as is."""
    p = ROOT / "components" / name
    return p if p.is_dir() else (ROOT / name).resolve()


def engine_commit():
    try:
        return subprocess.run(["git", "-C", str(ENGINE), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def engine_ref(script):
    """How a generated file names the script that made it: path in the engine plus its commit."""
    return f"`spec-factory/pipeline/{script}` (engine {engine_commit()})"


# Rule packs (20 Dec 2026): project.yaml `rule_packs` names the packs of engine rules the project takes
# (guidelines/packs.yaml: core, services); without it the packs of the project's SAT. `rules_excluded` drops single
# engine rules, each with a reason ({id: reason}). The project's own rules are never filtered.
RULE_PACKS = CFG.get("rule_packs")
RULES_EXCLUDED = CFG.get("rules_excluded") or {}

# Solution architecture template (20 Dec 2026): project.yaml `sat` (for example dsc) and `channels`
# (for example [web]). Every project must name one; the SAT gives the defaults, such as the rule packs.
# Design: docs/solution-architecture-templates.md; the SATs: sats/.
SAT_ID = CFG.get("sat")
SAT_CHANNELS = CFG.get("channels")


def _sats():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sats"))
    import sat as sats
    return sats


def sat():
    """The project's SAT, resolved with its channels. Stops with a message when project.yaml names none."""
    sats = _sats()
    try:
        return sats.resolve(SAT_ID, SAT_CHANNELS, where=str(ROOT / "project.yaml"))
    except ValueError as e:
        raise SystemExit(str(e))


def sat_briefs(the_sat):
    """{engine brief file name: path of the SAT's own brief} from sat.yaml factory.briefs."""
    sats = _sats()
    return {k: str(sats._expand(v)) for k, v in ((the_sat.get("factory") or {}).get("briefs") or {}).items()}


def sat_step(n, the_sat=None):
    """Whether the project's SAT runs factory step n (sat.yaml factory.steps)."""
    s = the_sat or sat()
    return int(n) in [int(x) for x in (s.get("factory") or {}).get("steps", [])]


def dod(the_sat=None):
    """The project's Definition of Done (engine rule DOD-01): project.yaml `dod`, else its SAT's `dod` list.
    Each item: {id, item, check, who?}; see sats/dsc/sat.yaml for the check values."""
    if CFG.get("dod"):
        return list(CFG["dod"])
    try:
        s = the_sat or sat()
    except SystemExit:
        return []
    return list(s.get("dod") or [])

def skip_unless_sat_step(n, what):
    """For the scripts of one factory step: stop quietly (exit 0) when the SAT does not run that step."""
    s = sat()
    if not sat_step(n, s):
        print(f"SAT {s['id']} ({s['title']}) has no step {n}: {what} skipped")
        raise SystemExit(0)


def load_rules():
    """The engine rules of the project's packs (its SAT's, unless rule_packs is set; minus rules_excluded)
    plus the project's own rules (guidelines/rules.json in the project, from step 11). A project rule
    with the same id wins."""
    import json
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "guidelines"))
    import rule_packs
    rules = {}
    the_sat = sat()
    f = ENGINE / "guidelines/rules.json"
    if f.exists():
        packs_file = ENGINE / "guidelines/packs.yaml"
        cfg = rule_packs.load_packs(packs_file) if packs_file.exists() else rule_packs.load_packs()
        packs = RULE_PACKS if RULE_PACKS is not None else the_sat["rule_packs"]
        kept, _ = rule_packs.select(json.loads(f.read_text(encoding="utf-8")), packs, RULES_EXCLUDED, cfg)
        for r in kept:
            r["origin"] = "engine"
            rules[r["id"]] = r
    for r in _sats().sat_rules(the_sat):  # the SAT's own rules (for example NAT- of the Personal App SAT)
        rules[r["id"]] = r
    f = ROOT / "guidelines/rules.json"
    if f.exists():
        for r in json.loads(f.read_text(encoding="utf-8")):
            r["origin"] = "project"
            rules[r["id"]] = r
    # Extended rules (19 Dec 2026): guidelines/rules-extended-*.json in the project, a dated addition next to the
    # frozen copy of step 11, for what the guidelines leave open and every component decided again (API-X01, the
    # order of checks, was decided four times in two ways). Only rules with status approved count; an extended rule
    # never replaces a rule of the frozen copy with the same id.
    for f in sorted((ROOT / "guidelines").glob("rules-extended-*.json")):
        for r in json.loads(f.read_text(encoding="utf-8")):
            if r.get("status") == "approved" and r["id"] not in rules:
                r["origin"] = f"project-extended ({f.name})"
                rules[r["id"]] = r
    return rules
