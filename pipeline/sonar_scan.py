#!/usr/bin/env python3
"""SonarQube Community Edition on a build (18 Dec 2026): the scanner a Directorate-General expects to see.

Why: the AI.Backbone comparison (14 Dec 2026) noted that a DG expects Fortify and Sonar results next to open tools,
and the Simpl decision of 14 Sep 2026 keeps Sonar as the free edition. eu-LISA's 2026 report on generative AI in
software development names SonarQube for AI code. Semgrep, Opengrep, gitleaks and Trivy stay; Sonar adds code
quality (bugs, code smells, duplication, maintainability) and its own security rules.

  sonar_scan.py <build-dir> <out-dir> --key <project-key>    scan, wait for the analysis, write sonar.json and sonar.md
  sonar_scan.py --stop                                       stop the local server (it keeps its data)

Everything runs on this machine: the server is the official sonarqube:community image in a Docker container
(sail-sonarqube, port 9000 on 127.0.0.1 only, telemetry off), the scanner is the sonarsource/sonar-scanner-cli image
with the build mounted read-only. Nothing is sent outside. SONAR_URL and SONAR_TOKEN point at another server
instead (a Commission one, say); then no container is started.

First start: the server needs a minute or two; the script changes the default admin password to a random one and
makes a token, both kept in ~/.config/sail/sonar.json (mode 600). If the container was removed (data gone), the
script sets it up again.

Java: Sonar wants compiled classes. The scan uses every target/classes folder of the build; without them it scans
the sources only (fewer Java rules), and says so. Like the other scans this is an observed check: a missing Docker,
a server that does not start or a failed analysis is recorded as "not run", and nothing here stops a run.
"""
import argparse
import base64
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONTAINER, NETWORK, VOLUME = "sail-sonarqube", "sail-sonar", "sail-sonarqube-data"
SERVER_IMAGE = os.environ.get("SONAR_SERVER_IMAGE", "sonarqube:community")
SCANNER_IMAGE = os.environ.get("SONAR_SCANNER_IMAGE", "sonarsource/sonar-scanner-cli")
LOCAL_URL = "http://127.0.0.1:9000"
CONF = Path("~/.config/sail/sonar.json").expanduser()
# Same folders as code_scan.py: not code the writer wrote.
EXCLUDE = ["node_modules", "target", "dist", "build", ".venv", ".angular", "coverage", "security-scan",
           "jacoco-resources", "lcov-report", "generated"]
METRICS = ["ncloc", "bugs", "vulnerabilities", "security_hotspots", "code_smells", "duplicated_lines_density",
           "reliability_rating", "security_rating", "sqale_rating"]
RATING = {"1.0": "A", "2.0": "B", "3.0": "C", "4.0": "D", "5.0": "E"}


def _docker(*args, check=True, timeout=600):
    r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args[:3])}: {(r.stderr or r.stdout).strip()[-400:]}")
    return r


def _api(url, path, auth=None, data=None, timeout=30):
    """GET (data None) or POST form data; auth is a token or (user, password). Returns (status, json or None)."""
    req = urllib.request.Request(url + path, data=urllib.parse.urlencode(data).encode() if data is not None else None)
    if auth:
        cred = f"{auth}:" if isinstance(auth, str) else f"{auth[0]}:{auth[1]}"
        req.add_header("Authorization", "Basic " + base64.b64encode(cred.encode()).decode())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, (json.loads(body) if body else None)
    except urllib.error.HTTPError as e:
        return e.code, None
    except (urllib.error.URLError, OSError):
        return 0, None


def start_local(wait=420):
    """Start (or create) the local server and wait until it is UP."""
    _docker("network", "create", NETWORK, check=False)
    st = _docker("inspect", "-f", "{{.State.Running}}", CONTAINER, check=False)
    if st.returncode != 0:
        _docker("run", "-d", "--name", CONTAINER, "--network", NETWORK, "-p", "127.0.0.1:9000:9000",
                "-e", "SONAR_TELEMETRY_ENABLE=false", "-v", f"{VOLUME}:/opt/sonarqube/data", SERVER_IMAGE, timeout=1800)
    elif st.stdout.strip() != "true":
        _docker("start", CONTAINER)
    t0 = time.time()
    while time.time() - t0 < wait:
        code, body = _api(LOCAL_URL, "/api/system/status")
        if code == 200 and (body or {}).get("status") == "UP":
            return
        time.sleep(5)
    raise RuntimeError(f"SonarQube did not come up within {wait} s (docker logs {CONTAINER})")


def local_token():
    """A working token for the local server: from the config file, or set up anew (password and token)."""
    conf = json.loads(CONF.read_text()) if CONF.exists() else {}
    if conf.get("token") and _api(LOCAL_URL, "/api/authentication/validate", conf["token"])[1] == {"valid": True}:
        return conf["token"]
    pw = conf.get("password")
    if not pw or _api(LOCAL_URL, "/api/authentication/validate", ("admin", pw))[1] != {"valid": True}:
        # A new server (or its data was removed): it still has the default admin password.
        pw = secrets.token_urlsafe(24) + "aA1!"
        code, _ = _api(LOCAL_URL, "/api/users/change_password", ("admin", "admin"),
                       {"login": "admin", "previousPassword": "admin", "password": pw})
        if code not in (200, 204):
            raise RuntimeError("cannot set the admin password of the local SonarQube: neither the stored nor the default "
                               f"password works; remove the container and volume ({CONTAINER}, {VOLUME}) to start over")
    code, body = _api(LOCAL_URL, "/api/user_tokens/generate", ("admin", pw), {"name": f"sail-{int(time.time())}"})
    if code != 200:
        raise RuntimeError(f"cannot make a SonarQube token ({code})")
    CONF.parent.mkdir(parents=True, exist_ok=True)
    CONF.write_text(json.dumps({"password": pw, "token": body["token"]}) + "\n")
    CONF.chmod(0o600)
    return body["token"]


def java_binaries(build):
    return sorted(str(p.relative_to(build)) for p in build.rglob("target/classes")
                  if p.is_dir() and "node_modules" not in p.parts)


def run_scanner(build, key, url, token, local):
    bins = java_binaries(build)
    with tempfile.TemporaryDirectory() as empty:
        cmd = ["run", "--rm", "-v", f"{build}:/usr/src:ro", "-e", f"SONAR_TOKEN={token}"]
        if local:
            cmd += ["--network", NETWORK]
        props = {"sonar.projectKey": key, "sonar.projectName": key, "sonar.sources": ".",
                 "sonar.host.url": f"http://{CONTAINER}:9000" if local else url,
                 "sonar.working.directory": "/tmp/scannerwork", "sonar.scm.disabled": "true",
                 "sonar.exclusions": ",".join(f"**/{e}/**" for e in EXCLUDE),
                 "sonar.java.binaries": ",".join(bins) if bins else "/empty"}
        if not bins:
            cmd += ["-v", f"{empty}:/empty:ro"]
        cmd += [SCANNER_IMAGE] + [f"-D{k}={v}" for k, v in props.items()]
        r = _docker(*cmd, check=False, timeout=3600)
    if r.returncode != 0:
        tail = [ln for ln in (r.stdout + r.stderr).splitlines() if "ERROR" in ln][-5:]
        raise RuntimeError("sonar-scanner failed: " + (" | ".join(tail) or (r.stderr or r.stdout)[-400:]))
    return bins


def wait_analysis(url, token, key, wait=900):
    t0 = time.time()
    while time.time() - t0 < wait:
        code, body = _api(url, f"/api/ce/component?component={urllib.parse.quote(key)}", token)
        if code == 200 and not body.get("queue") and body.get("current"):
            cur = body["current"]
            if cur.get("status") != "SUCCESS":
                raise RuntimeError(f"Sonar analysis {cur.get('status')}: {cur.get('errorMessage', '')[:300]}")
            return
        time.sleep(3)
    raise RuntimeError(f"Sonar analysis not done within {wait} s")


def results(url, token, key):
    q = urllib.parse.quote(key)
    _, meas = _api(url, f"/api/measures/component?component={q}&metricKeys={','.join(METRICS)}", token)
    m = {x["metric"]: x.get("value") for x in ((meas or {}).get("component") or {}).get("measures", [])}
    _, gate = _api(url, f"/api/qualitygates/project_status?projectKey={q}", token)
    issues, page = [], 1
    while page <= 20:  # Sonar serves at most 10,000 issues
        _, body = _api(url, f"/api/issues/search?componentKeys={q}&resolved=false&ps=500&p={page}", token)
        batch = (body or {}).get("issues", [])
        issues += [{"rule": i["rule"], "type": i.get("type"), "severity": i.get("severity"),
                    "file": i["component"].split(":", 1)[-1], "line": i.get("line"), "message": i.get("message", "")[:200]}
                   for i in batch]
        if len(batch) < 500:
            break
        page += 1
    _, hs = _api(url, f"/api/hotspots/search?projectKey={q}&ps=500", token)
    by = {}
    for i in issues:
        by.setdefault(i["type"], {}).setdefault(i["severity"], 0)
        by[i["type"]][i["severity"]] += 1
    return {"measures": m, "quality_gate": ((gate or {}).get("projectStatus") or {}).get("status"),
            "issues_total": len(issues), "issues_by_type": by,
            "hotspots": len((hs or {}).get("hotspots", [])), "issues": issues}


def scan(build, out, key):
    """Scan one build; always writes sonar.json (with 'status') and sonar.md, never raises."""
    build, out = Path(build).resolve(), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res = {"status": "not run", "key": key, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    try:
        if subprocess.run(["docker", "info"], capture_output=True, timeout=60).returncode != 0:
            raise RuntimeError("Docker is not running")
        url, token = os.environ.get("SONAR_URL"), os.environ.get("SONAR_TOKEN")
        local = not (url and token)
        if local:
            start_local()
            url, token = LOCAL_URL, local_token()
        t0 = time.time()
        bins = run_scanner(build, key, url, token, local)
        wait_analysis(url, token, key)
        res.update(results(url, token, key), status="done", server="local container" if local else url,
                   java_binaries=bins, seconds=round(time.time() - t0))
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        res["reason"] = str(e)[:500]
    (out / "sonar.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    (out / "sonar.md").write_text(markdown(res), encoding="utf-8")
    return res


def summary(res):
    if not res or res.get("status") != "done":
        return f"Sonar not run ({(res or {}).get('reason', 'no result')})"
    m = res["measures"]
    return (f"Sonar quality gate {res.get('quality_gate') or '?'}: {m.get('bugs', '?')} bugs, {m.get('vulnerabilities', '?')} "
            f"vulnerabilities, {res.get('hotspots', '?')} security hotspots, {m.get('code_smells', '?')} code smells, "
            f"{m.get('duplicated_lines_density', '?')} % duplicated lines")


def markdown(res):
    lines = ["# SonarQube Community Edition", ""]
    if res.get("status") != "done":
        return "\n".join(lines + [summary(res), ""]) + "\n"
    m = res["measures"]
    lines += [f"Project key `{res['key']}`, {res['at']}, {res.get('server')}, {res.get('seconds')} s. An observed check: "
              "it reports and never decides.", "",
              f"- Quality gate (Sonar way): {res.get('quality_gate') or '?'}",
              f"- Lines of code: {m.get('ncloc', '?')}",
              f"- Reliability {RATING.get(m.get('reliability_rating'), '?')}: {m.get('bugs', '?')} bugs",
              f"- Security {RATING.get(m.get('security_rating'), '?')}: {m.get('vulnerabilities', '?')} vulnerabilities, "
              f"{res.get('hotspots', '?')} security hotspots to review",
              f"- Maintainability {RATING.get(m.get('sqale_rating'), '?')}: {m.get('code_smells', '?')} code smells",
              f"- Duplicated lines: {m.get('duplicated_lines_density', '?')} %",
              "- Java compiled classes: " + (", ".join(res.get("java_binaries") or []) or
                                             "none found, Java scanned from sources only (fewer rules)"), ""]
    top = [i for i in res["issues"] if i["type"] in ("BUG", "VULNERABILITY")
           or i["severity"] in ("BLOCKER", "CRITICAL")][:30]
    if top:
        lines += ["Bugs, vulnerabilities and blocker or critical issues (first 30):", "",
                  "| Type | Severity | File | Line | Rule | Message |", "|---|---|---|---|---|---|"]
        lines += [f"| {i['type']} | {i['severity']} | {i['file']} | {i['line'] or ''} | {i['rule']} | "
                  f"{i['message'].replace('|', '/')} |" for i in top]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--key")
    ap.add_argument("--stop", action="store_true")
    a = ap.parse_args()
    if a.stop:
        _docker("stop", CONTAINER, check=False)
        return
    if not (a.build and a.out and a.key):
        sys.exit("usage: sonar_scan.py <build-dir> <out-dir> --key <project-key>")
    res = scan(a.build, a.out, a.key)
    print(summary(res))


if __name__ == "__main__":
    main()
