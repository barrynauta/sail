#!/usr/bin/env python3
"""Step 70 (runtime errors): what the services logged while the suites and the fuzzing ran.

A test looks at the answer. A build can give the right answer and still fail inside: an exception that a fallback
hides, a 5xx between two services, a retry that never succeeds. This check reads the container logs of the stack
under test for the time a suite ran and reports the errors, also when every test passed (22 Dec 2026).

An observed check: it is reported, it never decides, and it never stops a run. It cannot know which errors a test
causes on purpose (a stub in a failure mode), so the report lists every error and step 70b sorts them.

Counted, per service and per message (numbers, ids and quoted values are taken out, so the same error counts once):
- errors: log lines of level ERROR or higher (JSON logs, or a level word in a text line), stack traces;
- 5xx: a server error status in a request log line of a lower level;
- warnings: listed when the same one comes back REPEAT times or more, since a fallback often logs a warning only.
Errors of stub services (stack_guard.py) are listed apart: they say something about the tests, not the build.
The store-down suite is left out: it breaks the store on purpose.

run.py collects after each suite run (api, ui) and after the fuzzing. A later run of the same suite replaces the
earlier one, so the report is about the build as it is judged. Docker may rotate a log: then the start of the time
window is gone and the report says "partly read".

Only the message with its values taken out is kept, never a raw log line: logs can hold tokens and personal data.

Writes <run>/report/runtime/<window>.json, <run>/report/runtime-errors.json and <run>/report/runtime-errors.md.
Run by hand on a stack, running or stopped (prints, writes nothing):
  python3 runtime_errors.py <compose-project> [--since 2026-12-22T09:00:00Z] [--until ...]
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stack_guard  # noqa: E402

REPEAT = 100            # a warning seen this often in one window is worth a look
WINDOWS = ("api", "ui", "fuzz")
MAX_GROUPS = 2000       # per service: a log without a stable message must not fill the memory
READ_TIMEOUT = 300      # seconds to read one log

ERROR = {"ERROR", "FATAL", "SEVERE", "CRITICAL", "CRIT", "ALERT", "EMERG", "EMERGENCY", "PANIC"}
WARNING = {"WARN", "WARNING"}
# The first level word of a text line decides, so "INFO ... 0 ERROR" is not an error. Lower case only in brackets (nginx).
LEVEL = re.compile(r"\b(TRACE|DEBUG|INFO|NOTICE|LOG|WARN(?:ING)?|ERROR|FATAL|SEVERE|CRITICAL|PANIC)\b"
                   r"|\[(debug|info|notice|warn|error|crit|alert|emerg)\]")
HTTP_5XX = re.compile(r'HTTP/[\d.]+"?\s+5\d\d\b|\(5\d\d [A-Z][a-z]')
EXC_LINE = re.compile(r"^(?:Exception in thread \"[^\"]*\" )?((?:[A-Za-z_][\w$]*\.)*[A-Z][\w$]*(?:Exception|Error))(?::.*)?$")
CLEAN = [(re.compile(p), r) for p, r in (
    (r"\x1b\[[0-9;]*m", ""),
    (r"eyJ[\w-]+\.[\w-]+\.?[\w-]*", "<token>"),
    (r"(?i)\b(bearer|basic)\s+[\w.~+/=-]+", r"\1 <token>"),
    (r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key)(\s*[=:]\s*)\S+", r"\1\2<hidden>"),
    (r"[\w.+-]+@[\w-]+\.[\w.-]+", "<mail>"),
    (r"\d{4}[-/]\d\d[-/]\d\d[T ]\d\d:\d\d:\d\d(?:[.,]\d+)?(?:Z|[+-]\d\d:?\d\d| UTC)?", "<time>"),
    (r"\"[^\"]*\"|'[^']*'", "<value>"),
    (r"\b[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\b", "<id>"),
    (r"\b(?=\w*\d)[0-9a-fA-F]{8,}\b", "<id>"),
    (r"(?<![\w.])\d+(?:\.\d+)*\b", "<n>"),
)]


def clean(text, limit=200):
    """The message without its values: groups equal errors and keeps tokens and personal data out of the report."""
    for rx, rep in CLEAN:
        text = rx.sub(rep, text)
    return " ".join(text.split())[:limit]


def _dig(d, *keys):
    """The first value found: a flat key ("log.level") or the nested one ({"log": {"level": ...}})."""
    for k in keys:
        if k in d:
            return d[k]
        cur = d
        for part in k.split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
        if cur is not None:
            return cur
    return None


def classify_json(d):
    """(kind or None, message) of a JSON log line."""
    level = _dig(d, "log.level", "level", "severity", "levelname", "lvl")
    if isinstance(level, (int, float)) and not isinstance(level, bool):  # pino and bunyan: 40 warn, 50 error, 60 fatal
        level = "ERROR" if level >= 50 else "WARN" if level >= 40 else "INFO"
    level = str(level or "").upper()
    msg = _dig(d, "message", "msg", "event", "error.message")
    msg = msg if isinstance(msg, str) else json.dumps(msg) if msg is not None else ""
    exc = _dig(d, "error.type", "exception.type", "exception_class")
    if isinstance(exc, str) and exc:
        msg += f" [{exc}]"
    logger = _dig(d, "log.logger", "logger", "logger_name")
    if isinstance(logger, str) and logger:
        msg = f"{logger.split('.')[-1]}: {msg}"
    if level in ERROR:
        return "error", msg
    status = _dig(d, "http.response.status_code", "status_code", "statusCode", "status")
    if str(status).isdigit() and 500 <= int(status) <= 599:
        return "5xx", f"{msg} (status 5xx)"
    if HTTP_5XX.search(msg):
        return "5xx", msg
    return ("warning" if level in WARNING else None), msg


def events(lines):
    """(kind, message) per error, 5xx or warning. A stack trace counts once: with the error line above it, or by
    its own exception line."""
    after_error = False     # the last line was an error line: the exception below it belongs to it
    traceback = False       # inside a Python traceback, waiting for its last line
    for raw in lines:
        ln = raw.rstrip("\n")
        s = ln.strip()
        if not s:
            continue
        if s.startswith("{"):
            try:
                d = json.loads(s)
            except ValueError:
                d = None
            if isinstance(d, dict):
                kind, msg = classify_json(d)
                after_error, traceback = kind == "error", False
                if kind:
                    yield kind, msg
                continue
        if s.startswith("Traceback (most recent call last)"):
            traceback = True
            continue
        if ln[0] in " \t" or s.startswith(("Caused by:", "... ")):
            continue                                    # a frame of a trace
        if s.startswith(("During handling of the above", "The above exception was")):
            after_error = True                          # the next trace is about the same failure
            continue
        if traceback or EXC_LINE.match(s):              # the line that names the exception
            if not after_error:
                yield "error", s
            after_error = traceback = False
            continue
        m = LEVEL.search(s[:160])
        level = (m.group(1) or m.group(2)).upper() if m else ""
        after_error = level in ERROR
        if after_error:
            yield "error", s[m.end():].lstrip(" ]:-") or s
        elif HTTP_5XX.search(s):
            yield "5xx", s
        elif level in WARNING:
            yield "warning", s[m.end():].lstrip(" ]:-") or s


def group(lines):
    """{(kind, clean message): count} of one service's log."""
    out = {}
    for kind, msg in events(lines):
        key = (kind, clean(msg) or "(no message)")
        if key not in out and len(out) >= MAX_GROUPS:
            key = (kind, "(other messages)")
        out[key] = out.get(key, 0) + 1
    return out


# ---------------------------------------------------------------- docker

def _docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True, errors="replace", timeout=60)


def containers(project):
    """[(service, container name)] of the compose project, running or not."""
    p = _docker("ps", "--all", "--filter", f"label=com.docker.compose.project={project}",
                "--format", '{{.Label "com.docker.compose.service"}}\t{{.Names}}')
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "docker ps failed").strip()[-200:])
    return sorted(tuple(ln.split("\t", 1)) for ln in p.stdout.splitlines() if "\t" in ln)


def when(text):
    """A docker timestamp (nanoseconds, Z) as a datetime; None when it is not one."""
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d+)?(Z|[+-]\d\d:\d\d)", text or "")
    if not m:
        return None
    return datetime.datetime.fromisoformat(m.group(1) + (m.group(2) or "")[:7] + m.group(3).replace("Z", "+00:00"))


def rotated(oldest, created, since):
    """True when the log no longer reaches back to the start of the window: its oldest line is later than the
    window start, although the container was already there and had logged at its start."""
    if not (oldest and created):
        return False
    begin = max(created, since) if since else created
    return oldest > begin + datetime.timedelta(seconds=60) and oldest > created + datetime.timedelta(minutes=5)


def read_log(name, since=None, until=None):
    """(groups, lines read, partly) of one container. Streams, so a large log does not fill the memory."""
    created = when(_docker("inspect", "--format", "{{.Created}}", name).stdout.strip())
    p = subprocess.Popen(["docker", "logs", "--timestamps", name], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, errors="replace")
    try:
        first = p.stdout.readline()
    finally:
        p.kill()
        p.stdout.close()
        p.wait()
    partly = rotated(when(first), created, when(since) if since else None)
    cmd = ["docker", "logs", *(["--since", since] if since else []), *(["--until", until] if until else []), name]
    n = 0

    def counted(stream):
        nonlocal n
        for ln in stream:
            n += 1
            yield ln

    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    timer = threading.Timer(READ_TIMEOUT, p.kill)
    timer.start()
    try:
        with p.stdout:
            groups = group(counted(p.stdout))
        p.wait()
    finally:
        timer.cancel()
    if p.returncode != 0:
        raise RuntimeError(f"docker logs {name} stopped with exit {p.returncode}")
    return groups, n, partly


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def collect(project, since=None, until=None, stubs=None):
    """The errors of one time window: {"since", "until", "services", "groups"}. A service that cannot be read is
    named with its reason. stubs: build.yaml tests.restart_before_suite, as in stack_guard."""
    found = containers(project)
    stub_names = set(stack_guard.stub_services([s for s, _ in found], stubs))
    services, groups = {}, []
    for service, name in found:
        try:
            g, n, partly = read_log(name, since, until)
        except (OSError, RuntimeError, subprocess.SubprocessError) as e:
            services[service] = {"error": str(e)[:200]}
            continue
        services[service] = {"lines": n, "partly": partly}
        groups += [{"service": service, "stub": service in stub_names, "kind": k, "message": m, "count": c}
                   for (k, m), c in g.items() if k != "warning" or c >= REPEAT]
    return {"since": since, "until": until, "services": services,
            "groups": sorted(groups, key=lambda x: (-x["count"], x["service"], x["message"]))}


# ---------------------------------------------------------------- the report

def merge(windows):
    """One row per error over all windows, with the count per window."""
    rows = {}
    for w, data in windows.items():
        for g in data["groups"]:
            key = (g["service"], g["kind"], g["message"])
            r = rows.setdefault(key, {k: g[k] for k in ("service", "stub", "kind", "message")} | {"count": 0, "windows": {}})
            r["count"] += g["count"]
            r["windows"][w] = r["windows"].get(w, 0) + g["count"]
    rows = sorted(rows.values(), key=lambda x: (-x["count"], x["service"], x["message"]))
    own = [r for r in rows if not r["stub"]]
    err, warn = [r for r in own if r["kind"] != "warning"], [r for r in own if r["kind"] == "warning"]
    partly = sorted({f"{s} ({w})" for w, d in windows.items() for s, v in d["services"].items() if v.get("partly")})
    unread = sorted({f"{s} ({w})" for w, d in windows.items() for s, v in d["services"].items() if v.get("error")})
    lines = sum(v.get("lines", 0) for d in windows.values() for v in d["services"].values())
    return {"summary": {"windows": list(windows), "lines_read": lines, "errors": len(err), "error_lines": sum(r["count"] for r in err),
                        "repeated_warnings": len(warn), "stub_errors": sum(r["stub"] and r["kind"] != "warning" for r in rows),
                        "partly_read": partly, "not_read": unread}, "rows": rows}


def line(result):
    """The line in checks.json. With 'not checked' (acceptance.py: not measured) when no log was read, or when no
    error was found but a part of the logs is missing: no error seen is not the same as no error."""
    if not result or not result["summary"]["lines_read"]:
        return "not checked: no container log read"
    s = result["summary"]
    gaps = "not checked completely: " if not s["errors"] and (s["partly_read"] or s["not_read"]) else ""
    return (gaps + f"{s['errors']} different errors ({s['error_lines']} log lines) and {s['repeated_warnings']} repeated warnings in the "
            f"service logs during {', '.join(s['windows'])} (report/runtime-errors.md)"
            + (f"; partly read, log rotated: {', '.join(s['partly_read'])}" if s["partly_read"] else "")
            + (f"; not read: {', '.join(s['not_read'])}" if s["not_read"] else ""))


def table(rows):
    if not rows:
        return ["None."]
    return ["| Service | Kind | Times | During | Message |", "|---|---|---|---|---|"] + [
        f"| {r['service']} | {r['kind']} | {r['count']} | {', '.join(f'{w} {n}' for w, n in r['windows'].items())} | "
        f"{r['message'].replace('|', '/')} |" for r in rows]


def to_md(result):
    s, rows = result["summary"], result["rows"]
    own = [r for r in rows if not r["stub"]]
    md = ["# Runtime errors (step 70)", "",
          f"What the services logged during {', '.join(s['windows']) or 'no window'}: {s['lines_read']} log lines read. "
          "An observed check: it never decides. An error here can be one that a test causes on purpose, or one that a "
          "fallback hides while the test passes; step 70b says which. Values in the messages are taken out.", ""]
    if s["partly_read"]:
        md += [f"Partly read, because Docker rotated the log during the window: {', '.join(s['partly_read'])}. "
               "The real counts are higher.", ""]
    if s["not_read"]:
        md += [f"Not read: {', '.join(s['not_read'])}.", ""]
    md += [f"## Errors ({s['errors']})", ""] + table([r for r in own if r["kind"] != "warning"])
    md += ["", f"## Warnings seen {REPEAT} times or more in one window ({s['repeated_warnings']})", ""]
    md += table([r for r in own if r["kind"] == "warning"])
    md += ["", "## Stub services (about the tests, not the build)", ""] + table([r for r in rows if r["stub"]])
    return "\n".join(md) + "\n"


def save_window(report, window, data):
    d = Path(report) / "runtime"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{window}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def write_report(report):
    """Merge the windows collected so far; returns the result, or None when there is none."""
    report = Path(report)
    windows = {w: json.loads((report / "runtime" / f"{w}.json").read_text(encoding="utf-8"))
               for w in WINDOWS if (report / "runtime" / f"{w}.json").exists()}
    if not windows:
        return None
    result = merge(windows)
    (report / "runtime-errors.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (report / "runtime-errors.md").write_text(to_md(result), encoding="utf-8")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--since")
    ap.add_argument("--until")
    a = ap.parse_args()
    result = merge({"window": collect(a.project, a.since, a.until)})
    print(to_md(result))
    print(line(result))


if __name__ == "__main__":
    main()
