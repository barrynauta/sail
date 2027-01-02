"""Shared helpers for the spec-lifecycle check scripts. Python 3 standard library; PyYAML when present.

Not run on its own. The scripts next to it import it: check_ids.py, check_criteria.py, check_files.py, counts.py.

Settings come from lifecycle.yaml in the process folder (template: ../templates/lifecycle.yaml).
Command line flags override them, so the scripts also run on a folder without a lifecycle.yaml.
"""
import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml  # PyYAML, optional
except ImportError:  # pragma: no cover
    yaml = None

DEFAULTS = {
    "root": ".",
    "prefixes": {
        "requirement": "REQ",
        "process_step": "BP",
        "decision": "AD",
        "story": "STORY",
        "interface": "I",
    },
    "question_letters": ["A", "S", "C", "U", "V", "F", "O"],
    "folders": {
        "requirements": "01-requirements",
        "architecture": "02-architecture",
        "stories": "03-stories",
        "ux": "04-ux-ui",
        "code": "05-code",
        "testing": "06-testing",
        "documentation": "07-documentation",
        "deployment": "08-deployment",
        "validation": "validation",
    },
    "api": {"error_media_type": "application/problem+json", "generic_codes": []},
    "coverage_exceptions": {},
    "ignore_dirs": [".git", "node_modules", "__pycache__", ".venv", "venv"],
}

TEXT_SUFFIXES = {".md", ".markdown", ".txt", ".yaml", ".yml", ".json", ".xml", ".py", ".svg", ".html",
                 ".csv", ".feature", ".sh", ".mmd", ".puml"}


# ---------------------------------------------------------------- configuration

def base_parser(description):
    p = argparse.ArgumentParser(description=description,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", nargs="?", help="process folder (default: the folder of lifecycle.yaml, else the current folder)")
    p.add_argument("--config", help="path to lifecycle.yaml (default: <root>/lifecycle.yaml when it exists)")
    p.add_argument("--req", help="requirement id prefix, for example LIB-R (ids LIB-R01)")
    p.add_argument("--step", help="process step id prefix, for example BP-LIB (ids BP-LIB.01)")
    p.add_argument("--decision", help="decision id prefix, for example AD (ids AD-01)")
    p.add_argument("--story", help="story key prefix, for example LOAN (keys LOAN-1)")
    p.add_argument("--interface", help="interface id prefix, for example I (ids I1); empty string to switch off")
    p.add_argument("--stories-folder", help="folder with the story files, relative to root")
    p.add_argument("--json", action="store_true", help="print the result as JSON")
    return p


def _merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


def load_config(args):
    cfg_path = Path(args.config).expanduser() if args.config else None
    root = Path(args.root).expanduser() if args.root else None
    if cfg_path is None:
        cand = (root or Path.cwd()) / "lifecycle.yaml"
        cfg_path = cand if cand.exists() else None
    data = {}
    if cfg_path:
        text = cfg_path.read_text(encoding="utf-8")
        if yaml is None:
            print(f"note: PyYAML is not installed, so {cfg_path} is not read; using the defaults and the flags",
                  file=sys.stderr)
        else:
            data = yaml.safe_load(text) or {}
    cfg = _merge(DEFAULTS, data)
    if root is None:
        base = cfg_path.parent if cfg_path else Path.cwd()
        root = (base / cfg.get("root", ".")).resolve()
    cfg["root"] = root.resolve()
    for flag, key in (("req", "requirement"), ("step", "process_step"), ("decision", "decision"),
                      ("story", "story"), ("interface", "interface")):
        v = getattr(args, flag, None)
        if v is not None:
            cfg["prefixes"][key] = v
    if getattr(args, "stories_folder", None):
        cfg["folders"]["stories"] = args.stories_folder
    if not cfg["root"].is_dir():
        sys.exit(f"not a folder: {cfg['root']}")
    return cfg


def folder(cfg, name):
    return cfg["root"] / cfg["folders"].get(name, name)


# ---------------------------------------------------------------- files

def walk(path, cfg, suffixes=None):
    path = Path(path)
    if not path.exists():
        return []
    ignore = set(cfg.get("ignore_dirs", []))
    out = []
    for p in sorted(path.rglob("*")):
        if any(part in ignore for part in p.relative_to(path).parts):
            continue
        if p.is_file() and (suffixes is None or p.suffix.lower() in suffixes):
            out.append(p)
    return out


def read(p):
    try:
        return Path(p).read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def rel(cfg, p):
    try:
        return str(Path(p).relative_to(cfg["root"]))
    except ValueError:
        return str(p)


# ---------------------------------------------------------------- ids

def id_regex(prefix):
    """Ids made of a prefix, an optional - or . and a number, with an optional .n part.

    OB-R01 (prefix OB-R), BP-OB.01 (BP-OB), AD-01 (AD), LOAN-1 (LOAN), I5 (I).
    """
    if not prefix:
        return None
    return re.compile(r"(?<![\w-])" + re.escape(prefix) + r"[-.]?(\d+)(?:\.(\d+))?(?![\w-])")


def norm(prefix, m):
    """A canonical form, so LIB-R1 and LIB-R01 are the same id."""
    tail = str(int(m.group(1)))
    if m.group(2) is not None:
        tail += "." + str(int(m.group(2)))
    return f"{prefix}#{tail}"


def find_ids(text, prefix):
    rx = id_regex(prefix)
    if rx is None:
        return []
    return [(norm(prefix, m), m.group(0)) for m in rx.finditer(text)]


def definition_id(line, prefix):
    """The id a line defines: first cell of a table row, start of a heading, or start of a list item."""
    rx = id_regex(prefix)
    if rx is None:
        return None
    s = line.strip()
    m = re.match(r"^\|\s*([^|]*?)\s*\|", s)
    if m:
        cell = m.group(1).strip("*` ")
        mm = rx.match(cell)
        return (norm(prefix, mm), mm.group(0)) if mm and mm.end() == len(cell) else None
    m = re.match(r"^(#{1,6}\s+|[-*]\s+)\**`?(.*)$", s)
    if m:
        mm = rx.match(m.group(2))
        if mm:
            return norm(prefix, mm), mm.group(0)
    return None


TRACES = re.compile(r"^\s*[-*]?\s*\**\s*Traces to\s*:?\s*\**\s*:?\s*(.*)$", re.I)
CAMEL = re.compile(r"(?<![\w/{.-])([a-z][a-z0-9]*(?:[A-Z][a-z0-9]*)+)(?![\w}-])")


def split_cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", row)]


def tables(text):
    """Yield (header cells, [(line number, cells)]) for each markdown table."""
    lines = text.splitlines()
    i = 0
    while i < len(lines) - 1:
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            header = split_cells(lines[i])
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append((j + 1, split_cells(lines[j])))
                j += 1
            yield header, rows
            i = j
        else:
            i += 1


# ---------------------------------------------------------------- stories and criteria

AC_HEAD = re.compile(r"^AC\s*(\d+)\b\s*(?:\(([^)]*)\))?")
CLAUSE = re.compile(r"^\s*(?:[-*]\s+)?(?:#{1,6}\s*)?\**\s*(given|when|then|and|but)\b\s*\**\s*[:,]?\s*(.*?)\s*\\?\s*$", re.I)
# The story sentence (templates/03-story.md): "**As a** <role>,", "**I want** <goal>,", "**so that** <benefit>."
FORM = {"as_a": re.compile(r"^\s*\**\s*As an?\b\s*\**\s*(.*?)\s*$", re.I),
        "i_want": re.compile(r"^\s*\**\s*I want\b\s*\**\s*(.*?)\s*$", re.I),
        "so_that": re.compile(r"^\s*\**\s*so that\b\s*\**\s*(.*?)\s*$", re.I)}
# "Needs: US-12, US-36" under a criterion: it needs a later story to run (V3 of Quadrant); gherkin.py tags it
NEEDS = re.compile(r"^\s*[-*]?\s*\**\s*Needs\s*\**\s*:\s*\**\s*(.*?)\s*$", re.I)
MARKER = re.compile(r"^\s*#*\s*\**\s*Acceptance Criteria\s*:?\s*\**\s*:?\s*\\?\s*$", re.I)


def story_files(cfg):
    prefix = cfg["prefixes"]["story"]
    rx = re.compile(r"^" + re.escape(prefix) + r"-(\d+)\.md$")
    out = []
    for p in walk(folder(cfg, "stories"), cfg, {".md"}):
        m = rx.match(p.name)
        if m:
            out.append((f"{prefix}-{m.group(1)}", p))  # keep the digits as written (US-01 stays US-01)
    return sorted(out, key=lambda kp: int(kp[0].rsplit("-", 1)[1]))


def parse_story(key, path):
    """Story-level traces and criteria of one story file."""
    text = read(path) or ""
    lines = text.splitlines()
    story = {"key": key, "file": path, "title": "", "traces": [], "trace_lines": [], "criteria": [],
             "priority": None, "independent_test": None, "stray_clauses": [],
             "as_a": None, "i_want": None, "so_that": None}
    marker = next((i for i, ln in enumerate(lines) if MARKER.match(ln)), None)
    for i, ln in enumerate(lines):
        if i == 0 and ln.startswith("#"):
            story["title"] = ln.lstrip("# ").strip()
        m = re.match(r"^\s*[-*]?\s*\**\s*Priority\s*:?\s*\**\s*:?\s*(P\d)", ln, re.I)
        if m:
            story["priority"] = m.group(1).upper()
        if marker is None or i < marker:
            for k, rx in FORM.items():
                fm = rx.match(ln)
                if fm and story[k] is None and fm.group(1).strip(" ,.*"):
                    story[k] = fm.group(1).rstrip().rstrip(",").rstrip(".").strip()
        if re.match(r"^\s*[-*]?\s*\**\s*Independent test\s*:?", ln, re.I):
            story["independent_test"] = ln.split(":", 1)[-1].strip(" *")
    cur = None
    for i, ln in enumerate(lines):
        before_marker = marker is not None and i < marker
        head = AC_HEAD.match(ln.replace("*", "").strip().lstrip("#").strip())
        if head and not before_marker:
            mark = (head.group(2) or "").strip().lower() or None
            legacy = bool(re.match(r"^\s*\*\*AC\s*\d+\*\*\s*\(", ln))
            cur = {"n": int(head.group(1)), "id": f"{key}/AC{head.group(1)}", "line": i + 1, "mark": mark,
                   "traces": [], "trace_lines": [], "clauses": [], "legacy_markup": legacy, "text": "", "needs": []}
            story["criteria"].append(cur)
            continue
        tm = TRACES.match(ln)
        if tm:
            if cur is None:
                story["traces"].append(tm.group(1))
                story["trace_lines"].append(i + 1)
            else:
                cur["traces"].append(tm.group(1))
                cur["trace_lines"].append(i + 1)
            continue
        nm = NEEDS.match(ln)
        if nm and cur is not None and not before_marker:
            cur["needs"] += [k for k in re.findall(r"[A-Za-z][A-Za-z0-9]*-\d+", nm.group(1))]
            continue
        if before_marker:
            continue
        cm = CLAUSE.match(ln)
        if cm and cm.group(2):
            kw = cm.group(1).capitalize()
            raw = ln.strip()
            if cur is None:
                story["stray_clauses"].append(i + 1)
                continue
            if raw.startswith("#") or raw.endswith("\\"):
                cur["legacy_markup"] = True
            cur["clauses"].append((kw, cm.group(2), i + 1))
            cur["text"] += " " + cm.group(2)
    return story


def all_stories(cfg):
    return [parse_story(k, p) for k, p in story_files(cfg)]


# ---------------------------------------------------------------- OpenAPI

def load_structured(path):
    """(data, error) for a YAML or JSON file. YAML needs PyYAML; without it YAML files are skipped."""
    text = read(path)
    if text is None:
        return None, "not readable as UTF-8"
    try:
        if path.suffix.lower() == ".json":
            return json.loads(text), None
        if yaml is None:
            return None, "skipped: PyYAML not installed"
        docs = list(yaml.safe_load_all(text))
        return (docs[0] if len(docs) == 1 else docs), None
    except Exception as e:  # noqa: BLE001 (report any parse error)
        return None, str(e).splitlines()[0][:200]


METHODS = ("get", "put", "post", "delete", "patch", "head", "options", "trace")


def openapi_files(cfg):
    out = []
    for p in walk(folder(cfg, "architecture"), cfg, {".yaml", ".yml", ".json"}):
        data, err = load_structured(p)
        if isinstance(data, dict) and "openapi" in data:
            out.append((p, data))
    return out


def operations(spec):
    for path, item in (spec.get("paths") or {}).items():
        if not isinstance(item, dict):
            continue
        for method in METHODS:
            op = item.get(method)
            if isinstance(op, dict):
                yield path, method.upper(), op


def path_key(path):
    return re.sub(r"\{[^}]*\}", "{}", path.rstrip("/.,;:)"))


# ---------------------------------------------------------------- output

class Report:
    def __init__(self, name):
        self.name = name
        self.items = []

    def error(self, code, where, msg):
        self.items.append({"level": "ERROR", "code": code, "where": where, "msg": msg})

    def warn(self, code, where, msg):
        self.items.append({"level": "WARN", "code": code, "where": where, "msg": msg})

    def done(self, as_json, info=None, limit=None):
        errors = sum(1 for x in self.items if x["level"] == "ERROR")
        warns = len(self.items) - errors
        if as_json:
            print(json.dumps({"script": self.name, "errors": errors, "warnings": warns, "info": info or {},
                              "findings": self.items}, indent=2, default=str))
        else:
            for k, v in (info or {}).items():
                print(f"{k}: {v}")
            shown = self.items if limit is None else self.items[:limit]
            for x in shown:
                print(f"{x['level']:5} {x['code']:6} {x['where']}: {x['msg']}")
            if limit is not None and len(self.items) > limit:
                print(f"... {len(self.items) - limit} more (use --all or --json)")
            by_code = {}
            for x in self.items:
                by_code[(x["level"], x["code"])] = by_code.get((x["level"], x["code"]), 0) + 1
            if by_code:
                print("by code: " + ", ".join(f"{c} {n}" for (lv, c), n in sorted(by_code.items())))
            print(f"{self.name}: {errors} errors, {warns} warnings: {'FAIL' if errors else 'PASS'}")
        return 1 if errors else 0
