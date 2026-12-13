#!/usr/bin/env python3
"""Step 70h: held-out verification of a running build, with checks no agent of the factory has seen.

Why (12 Dec 2026): a run is judged by its own suite, and the fix round sends the failed scenarios of that same
suite back to the code writer. A build repaired against one suite scores near perfect on it and barely better on
checks it never saw (Eddie's benchmark on the vocabulary manager, run 14). So a build also meets a held-out check:
black-box checks written from the decisions, kept outside the project and the runs, and run against the stack.

This script is the engine part and holds no check of any component. The checks live in a folder of their own
(for example ~/src/spec-factory-heldout/<component>/), which prepare_run.py never copies into a run and which no
agent brief names. That folder holds checks.py, a module with:

  CHECKS        a list of dicts {"id", "decisions", "title", "fn"}; fn(ctx) returns None or a short note
                when the check holds, raises AssertionError when the build answers wrongly, and calls
                ctx.inconclusive("why") when the environment is at fault
  preflight     optional, preflight(ctx): raises through ctx.inconclusive when the stack is not up
  cleanup       optional, cleanup(ctx): called once at the end, also after a failure

Each check gives one verdict:
  PASS          the build answered as the decisions say
  FAIL          the build answered, and wrongly (or not within the time a decision allows)
  INCONCLUSIVE  the environment is at fault: connection refused, stack not up, a tool missing, the token
                endpoint down. Never used when the build answers wrongly.

When the preflight fails, every check is INCONCLUSIVE and none runs.

Where the URLs and users come from: the run's own build profile (<run>/build/input/build.yaml, the copy
prepare_run.py made), else RUN.json build_profile, else the component's build.yaml. tests.environment gives the
URLs; a variable of the same name in the environment of this process wins, so a stack on other ports can be
checked. ctx.env holds them, ctx.profile the whole profile.

Run: ./factory verify_build <component> <run-folder> --checks <checks-folder> [--only ID,ID] [--list]
Writes <run>/report/heldout.md and <run>/report/heldout.json (ids, decisions, titles, verdicts and the build's
answers; the checks' inputs stay in the held-out folder).
Exit 0: every check passed. Exit 1: at least one FAIL. Exit 2: no FAIL, but at least one INCONCLUSIVE
(the preflight failed, or a check could not be judged).
"""
import argparse
import datetime
import http.client
import importlib.util
import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import time
import traceback
import urllib.parse
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import component_dir, engine_ref  # noqa: E402


class Inconclusive(Exception):
    """The environment is at fault, not the build."""


class Response:
    """One HTTP answer: status, headers (lower-case names, last value wins; all values in header_list), body."""

    def __init__(self, status, reason, header_list, body, seconds):
        self.status, self.reason, self.header_list, self.body, self.seconds = status, reason, header_list, body, seconds
        self.headers = {k.lower(): v for k, v in header_list}

    @property
    def text(self):
        return self.body.decode("utf-8", "replace")

    def json(self):
        try:
            return json.loads(self.body)
        except ValueError:
            raise AssertionError(f"answer {self.status} is not JSON: {self.text[:200]!r}")

    @property
    def content_type(self):
        return self.headers.get("content-type", "").split(";")[0].strip().lower()

    def short(self):
        return f"{self.status} {self.content_type} {self.text[:160]!r}"


REFUSED = (ConnectionRefusedError, socket.gaierror)


class Context:
    """What a check gets: the profile, the URLs, users, tokens and two ways to call the stack."""

    def __init__(self, component, run, profile):
        self.component, self.run, self.profile = component, run, profile
        tests = profile.get("tests") or {}
        self.env = {k: str(v) for k, v in (tests.get("environment") or {}).items()}
        for k in list(self.env):
            if os.environ.get(k):
                self.env[k] = os.environ[k]
        self.ports = profile.get("ports") or {}
        self.users_note = tests.get("users", "")
        self.password_suffix = os.environ.get("PASSWORD_SUFFIX", "-pw")
        self._tokens = {}
        self.Inconclusive = Inconclusive
        self.data = {}  # shared between checks of one module (for example a Kafka reader), never between runs

    # ---- verdict helpers ------------------------------------------------------------------------------------
    @staticmethod
    def inconclusive(why):
        raise Inconclusive(why)

    # ---- HTTP ----------------------------------------------------------------------------------------------
    def http(self, method, url, headers=None, body=None, timeout=30):
        """One request through http.client (no redirects, no retries). body: bytes, str or a dict sent as JSON.
        Connection refused or a name that does not resolve: INCONCLUSIVE. No answer in time, or a connection
        closed without an answer: AssertionError, because the build was reached and did not answer."""
        headers = dict(headers or {})
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
            headers.setdefault("Content-Type", "application/json")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        u = urllib.parse.urlsplit(url)
        path = (u.path or "/") + (("?" + u.query) if u.query else "")
        cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
        kw = {"context": ssl._create_unverified_context()} if u.scheme == "https" else {}
        conn = cls(u.hostname, u.port, timeout=timeout, **kw)
        start = time.time()
        try:
            try:
                conn.connect()
            except REFUSED as e:
                raise Inconclusive(f"cannot reach {u.scheme}://{u.netloc}: {e}")
            except socket.timeout:
                raise Inconclusive(f"no connection to {u.scheme}://{u.netloc} within {timeout} s")
            try:
                conn.request(method, path, body=body, headers=headers)
                r = conn.getresponse()
                data = r.read()
            except socket.timeout:
                raise AssertionError(f"{method} {url}: no answer within {timeout} s")
            except (http.client.RemoteDisconnected, ConnectionResetError, BrokenPipeError) as e:
                raise AssertionError(f"{method} {url}: connection closed without an answer ({e.__class__.__name__})")
            return Response(r.status, r.reason, r.getheaders(), data, time.time() - start)
        finally:
            conn.close()

    def raw(self, url, request, timeout=20):
        """Send bytes exactly as given over a plain socket (no client library tidies the request) and read the
        answer until the server closes or the timeout passes. request is a str with \\r\\n line ends or bytes."""
        u = urllib.parse.urlsplit(url)
        data = request.encode("latin-1") if isinstance(request, str) else request
        start = time.time()
        try:
            s = socket.create_connection((u.hostname, u.port or 80), timeout=timeout)
        except REFUSED as e:
            raise Inconclusive(f"cannot reach {u.netloc}: {e}")
        except socket.timeout:
            raise Inconclusive(f"no connection to {u.netloc} within {timeout} s")
        chunks = []
        try:
            s.sendall(data)
            while True:
                try:
                    part = s.recv(65536)
                except socket.timeout:
                    break
                except ConnectionResetError:
                    break
                if not part:
                    break
                chunks.append(part)
                got = b"".join(chunks)
                if _complete(got):
                    break
        finally:
            s.close()
        got = b"".join(chunks)
        if not got:
            raise AssertionError("connection closed without an answer")
        head, _, body = got.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        try:
            _, code, *reason = lines[0].split(" ", 2)
            status = int(code)
        except ValueError:
            raise AssertionError(f"not an HTTP answer: {lines[0][:100]!r}")
        hl = [tuple(x.strip() for x in ln.split(":", 1)) for ln in lines[1:] if ":" in ln]
        h = {k.lower(): v for k, v in hl}
        if h.get("transfer-encoding", "").lower() == "chunked":
            body = _unchunk(body)
        return Response(status, " ".join(reason), hl, body, time.time() - start)

    # ---- tokens --------------------------------------------------------------------------------------------
    def token(self, user, client=None, url=None, fresh=False):
        """An access token by password grant (password = user name + suffix). The token endpoint down or not
        reachable: INCONCLUSIVE. The endpoint answers but refuses the user or client: AssertionError, because
        the realm is part of the build."""
        client = client or self.env.get("TOKEN_CLIENT")
        url = url or self.env.get("TOKEN_URL")
        if not url or not client:
            raise Inconclusive("TOKEN_URL or TOKEN_CLIENT missing in the build profile")
        key = (user, client, url)
        hit = self._tokens.get(key)
        if hit and not fresh and hit[1] - time.time() > 60:
            return hit[0]
        form = urllib.parse.urlencode({"grant_type": "password", "client_id": client, "username": user,
                                       "password": user + self.password_suffix, "scope": "openid"})
        r = self.http("POST", url, {"Content-Type": "application/x-www-form-urlencoded"}, form, timeout=20)
        if r.status >= 500:
            raise Inconclusive(f"token endpoint {url} answers {r.status}")
        if r.status != 200:
            raise AssertionError(f"no token for {user} through client {client}: {r.status} {r.text[:200]}")
        tok = r.json()["access_token"]
        self._tokens[key] = (tok, claims(tok).get("exp", 0))
        return tok


def claims(tok):
    import base64
    part = tok.split(".")[1]
    part += "=" * (-len(part) % 4)
    return json.loads(base64.urlsafe_b64decode(part))


def _complete(got):
    """True when a raw answer is complete by Content-Length or the end of a chunked body."""
    head, sep, body = got.partition(b"\r\n\r\n")
    if not sep:
        return False
    h = head.decode("latin-1").lower()
    for ln in h.split("\r\n"):
        if ln.startswith("content-length:"):
            try:
                return len(body) >= int(ln.split(":", 1)[1])
            except ValueError:
                return False
    if "transfer-encoding: chunked" in h:
        return body.endswith(b"0\r\n\r\n")
    return False


def _unchunk(body):
    out, rest = b"", body
    while rest:
        size, _, rest = rest.partition(b"\r\n")
        try:
            n = int(size.split(b";")[0], 16)
        except ValueError:
            break
        if n == 0:
            break
        out, rest = out + rest[:n], rest[n + 2:]
    return out


def load_profile(component, run):
    for f in (run / "build/input/build.yaml",):
        if f.exists():
            return yaml.safe_load(f.read_text(encoding="utf-8")) or {}, str(f)
    rj = run / "RUN.json"
    if rj.exists():
        prof = json.loads(rj.read_text(encoding="utf-8")).get("build_profile")
        if prof:
            return prof, str(rj) + " build_profile"
    f = component_dir(component) / "build.yaml"
    if f.exists():
        return yaml.safe_load(f.read_text(encoding="utf-8")) or {}, str(f)
    sys.exit(f"no build profile for {component} in {run}")


def load_checks(folder):
    f = folder / "checks.py"
    if not f.exists():
        sys.exit(f"no checks.py in {folder}")
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location("heldout_checks", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ids = [c["id"] for c in mod.CHECKS]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        sys.exit(f"duplicate check ids: {', '.join(sorted(dup))}")
    return mod


def git_commit(folder):
    try:
        return subprocess.run(["git", "-C", str(folder), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def stack_note(profile, project=None):
    """Which containers of the compose project run, for the report only. Never decides a verdict.
    project: the stack under test when it runs under another name than the profile's (offb-heldout-deepseek)."""
    proj = project or profile.get("compose_project")
    if not proj or not shutil.which("docker"):
        return "docker not available or no compose_project: containers not listed"
    try:
        r = subprocess.run(["docker", "ps", "--filter", f"label=com.docker.compose.project={proj}",
                            "--format", "{{.Names}} {{.Status}}"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return "docker did not answer: containers not listed"
    names = [ln for ln in r.stdout.splitlines() if ln.strip()]
    return f"compose project {proj}: {len(names)} containers running" + ("" if names else " (none)")


def run_one(ctx, c):
    start = time.time()
    try:
        note = c["fn"](ctx)
        verdict, detail = "PASS", note or ""
    except Inconclusive as e:
        verdict, detail = "INCONCLUSIVE", str(e)
    except AssertionError as e:
        verdict, detail = "FAIL", str(e) or "assertion failed"
    except Exception as e:  # a fault in the check code: shown as FAIL with the trace, so a person looks at it
        tb = traceback.extract_tb(e.__traceback__)[-1]
        verdict, detail = "FAIL", f"check error {e.__class__.__name__}: {e} (at {Path(tb.filename).name}:{tb.lineno}); look at the check before blaming the build"
    return {"id": c["id"], "decisions": c["decisions"], "title": c["title"], "verdict": verdict,
            "detail": " ".join(str(detail).split())[:600], "seconds": round(time.time() - start, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("component")
    ap.add_argument("run")
    ap.add_argument("--checks", required=True, help="folder with checks.py, outside the project and the runs")
    ap.add_argument("--only", default="", help="comma-separated check ids")
    ap.add_argument("--list", action="store_true", help="list the checks and stop")
    ap.add_argument("--compose-project", default="", help="compose project of the stack under test, when not the profile's")
    a = ap.parse_args()
    run = Path(a.run).expanduser().resolve()
    folder = Path(a.checks).expanduser().resolve()
    if str(folder).startswith(str(run)) or (run / "tests/input").resolve() in folder.parents:
        sys.exit("the held-out checks may not live inside the run folder")
    profile, source = load_profile(a.component, run)
    mod = load_checks(folder)
    checks = mod.CHECKS
    if a.only:
        want = {x.strip() for x in a.only.split(",") if x.strip()}
        checks = [c for c in checks if c["id"] in want]
    if a.list:
        for c in checks:
            print(f"{c['id']:6} {', '.join(c['decisions']):24} {c['title']}")
        return 0
    ctx = Context(a.component, run, profile)
    started = datetime.datetime.now(datetime.timezone.utc)
    pre, results = "", []
    try:
        if hasattr(mod, "preflight"):
            mod.preflight(ctx)
        pre = "stack up"
    except Inconclusive as e:
        pre = f"stack not up: {e}"
    except AssertionError as e:
        pre = f"stack not up: {e}"
    print(f"preflight: {pre}", flush=True)
    try:
        for c in checks:
            if not pre.startswith("stack up"):
                results.append({"id": c["id"], "decisions": c["decisions"], "title": c["title"],
                                "verdict": "INCONCLUSIVE", "detail": pre, "seconds": 0})
                continue
            res = run_one(ctx, c)
            results.append(res)
            print(f"  {res['verdict']:12} {res['id']:6} {res['title']}" + (f": {res['detail'][:160]}" if res["verdict"] != "PASS" else ""),
                  flush=True)
    finally:
        if hasattr(mod, "cleanup"):
            try:
                mod.cleanup(ctx)
            except Exception as e:  # cleanup never changes a verdict
                print(f"cleanup: {e}", file=sys.stderr)
    count = {v: sum(1 for r in results if r["verdict"] == v) for v in ("PASS", "FAIL", "INCONCLUSIVE")}
    code = 1 if count["FAIL"] else (2 if count["INCONCLUSIVE"] else 0)
    rep = run / "report"
    rep.mkdir(parents=True, exist_ok=True)
    out = {"component": a.component, "run": run.name, "started": started.isoformat(timespec="seconds"),
           "profile": source, "checks_folder": str(folder).replace(str(Path.home()), "~"),
           "checks_commit": git_commit(folder), "preflight": pre, "stack": stack_note(profile, a.compose_project or None),
           "summary": count | {"total": len(results), "exit": code}, "results": results}
    (rep / "heldout.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = [f"# Held-out verification: {a.component}, {run.name}", "",
          f"Generated by {engine_ref('verify_build.py')} with the held-out checks at commit {out['checks_commit']} "
          f"(kept outside the project and the runs; no agent of the factory has seen them). Started "
          f"{out['started']}. Profile: `{source.replace(str(Path.home()), '~')}`.", "",
          f"Preflight: {pre}. {out['stack']}.", "",
          f"**{count['PASS']} PASS, {count['FAIL']} FAIL, {count['INCONCLUSIVE']} INCONCLUSIVE** of {len(results)} checks "
          f"(exit {code}). INCONCLUSIVE means the environment was at fault, not the build.", "",
          "| Id | Decisions | Check | Verdict | Detail |", "|---|---|---|---|---|"]
    md += [f"| {r['id']} | {', '.join(r['decisions'])} | {r['title']} | {r['verdict']} | "
           f"{r['detail'][:300].replace('|', '/')} |" for r in results]
    (rep / "heldout.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{count['PASS']} PASS, {count['FAIL']} FAIL, {count['INCONCLUSIVE']} INCONCLUSIVE; {rep / 'heldout.md'}")
    return code


if __name__ == "__main__":
    sys.exit(main())
