#!/usr/bin/env python3
"""Step 13: retro-documentation. Stories and criteria read back from the upstream code, then
compared with the stories of the input set.

Two passes on a model through Ollama (a local open-weight model, so the code and the stories
stay on our own hardware; the model is set with RETRO_MODEL):

  13a retro  The model reads only the code (sources and configuration, no stories, no tests) and
             writes what the code does as stories with Given/When/Then criteria. Every criterion
             names the class and method it comes from. Writes <component>/retro/retro-stories.json
             and retro-stories.md.
  13b diff   The model compares the retro stories with the stories of specs/stories/ and sorts
             every behaviour: covered (both say the same), conflict (both, but different: status
             code, limit, rule, actor), code-only (no story says it), story-only (no code does it).
             Writes <component>/retro/retro-diff.json and retro-diff.md, and the differences as
             findings for step 20b in <component>/validation/retro-findings.json (ids X-).

The findings are pointers for 20b, like the 20a checks: 20b confirms them against the code and
the stories and turns the real ones into its own findings. They do not count in the gate.

Run: python3 pipeline/retro_docs.py contract-management <code-dir> [<code-dir> ...] [--pass retro|diff|both]
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from project import component_dir, engine_ref  # noqa: E402

MODEL = os.environ.get("RETRO_MODEL", "qwen4-200k")
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
CODE_EXT = {".java", ".kt", ".py", ".ts", ".go", ".yaml", ".yml", ".properties", ".sql"}
SKIP = re.compile(r"/(test|tests|generated|build|target|node_modules|\.git)/|/liquibase/|application-local")

RETRO = """You read the source code of a backend service and write down, as user stories, what the code actually does. You see only the code: no stories, no documentation. Describe behaviour that is in the code, never behaviour you expect or that would be good.

For every endpoint (REST controller method), message listener and scheduled job, find: who can call it (roles, checks), inputs and their validation, what is stored or changed, which other services are called, every response status and error, limits and configuration values that change behaviour, and state changes (statuses and their transitions).

Group behaviour into stories the way a product owner would (one story per user goal, usually one to three endpoints). Each criterion is one behaviour: one path through the code.

Answer with JSON only:
{{"stories": [{{"id": "RETRO-<n>", "title": "[API] <short title>", "actor": "<who>", "goal": "<I want ...>", "endpoints": ["<METHOD /path>", ...],
  "criteria": [{{"id": "AC<n>", "title": "<short>", "given": "<state>", "when": "<call>", "then": "<observable result: status code, body, stored data, call to another service>", "code": "<Class.method>"}}]}}],
 "not_understood": ["<code you could not place, with Class.method>"]}}

--- CODE ({n_files} files) ---
{code}
--- END CODE ---"""

DIFF = """RETRO is what the code of a service does, read back from the code; each criterion names its code. STORY is one product-owner story with acceptance criteria. For every acceptance criterion of STORY, find the retro criteria for the same operation and compare them as a tester would.

Check exactly: HTTP method, path, status code, response fields and values (including status values such as CREATED, FINALIZED, INITIATED), error status and error handling (thrown, swallowed, retried), limits, roles, and state transitions. A difference in any of these that a test would see is a conflict, even when the rest matches. Different wording or less detail is not a conflict.

Kinds, one item per story criterion:
- covered: a retro criterion for the same operation says the same on every point checked;
- conflict: same operation, but a test would see a difference: give both sides in "difference" (code says X, story says Y);
- story-only: no retro criterion covers this operation (not in this code: not built, or in another service);
- replaced: the story is marked [Replaced] or Cancelled (no comparison).
List in "retro" every retro criterion you matched (also for conflicts), as RETRO-n/ACn, comma-separated.

Answer with JSON only:
{{"items": [{{"story": "{key}/<ACn or AC title>", "kind": "covered"|"conflict"|"story-only"|"replaced", "retro": "<RETRO-n/ACn, ...>", "what": "<the behaviour, one line>", "difference": "<for a conflict: code says X, story says Y>"}}]}}

--- RETRO ---
{retro}
--- END RETRO ---

--- STORY {key} ---
{story}
--- END STORY ---"""


def ask(prompt, num_ctx, num_predict=32000):
    body = {"model": MODEL, "prompt": prompt, "stream": False, "format": "json", "think": False,
            "options": {"temperature": 0, "num_ctx": num_ctx, "num_predict": num_predict}, "keep_alive": "20m"}
    req = urllib.request.Request(f"{OLLAMA}/api/generate", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t = time.time()
    res = json.loads(urllib.request.urlopen(req, timeout=7200).read())
    print(f"  {MODEL}: {res.get('prompt_eval_count')} tokens in, {res.get('eval_count')} out, {time.time() - t:.0f} s", flush=True)
    return json.loads(res["response"])


def code_files(dirs):
    out = []
    for d in dirs:
        d = Path(d).expanduser().resolve()
        for p in sorted(d.rglob("*")):
            if p.is_file() and p.suffix in CODE_EXT and not SKIP.search(str(p)) and "/src/main/" in str(p):
                out.append((f"{d.name}/{p.relative_to(d)}", p.read_text(encoding="utf-8", errors="replace")))
    return out


def commit(d):
    r = subprocess.run(["git", "-C", str(Path(d).expanduser()), "log", "-1", "--format=%h %cs"], capture_output=True, text=True)
    return r.stdout.strip() or "not a git checkout"


def ctx_for(text):
    need = len(text) // 3 + 40000  # about 3 characters a token for code, plus room for the answer
    return min(max(65536, need), 400000)


def retro(comp, dirs):
    files = code_files(dirs)
    code = "\n".join(f"=== {name} ===\n{body}" for name, body in files)
    print(f"13a: {len(files)} files, {len(code)} characters", flush=True)
    res = ask(RETRO.format(n_files=len(files), code=code), ctx_for(code))
    res["source"] = {"dirs": [f"{Path(d).expanduser()} @ {commit(d)}" for d in dirs], "files": len(files), "model": MODEL,
                     "engine": engine_ref("retro_docs.py")}
    out = comp / "retro"
    out.mkdir(parents=True, exist_ok=True)
    (out / "retro-stories.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = [f"# Retro stories: what the code does ({comp.name})", "",
          f"Read back from the code by {MODEL}, without the stories ({len(files)} files: {'; '.join(res['source']['dirs'])}). "
          f"{res['source']['engine']}. Every criterion names its code; check it there before you trust it.", ""]
    for s in res.get("stories", []):
        md += [f"## {s['id']}: {s.get('title', '')}", "", f"- Actor: {s.get('actor', '')}", f"- Goal: {s.get('goal', '')}",
               f"- Endpoints: {', '.join(s.get('endpoints', []))}", ""]
        for a in s.get("criteria", []):
            md += [f"*{a['id']} - {a.get('title', '')}* (`{a.get('code', '')}`)\\",
                   f"**Given** {a.get('given', '')}\\", f"**When** {a.get('when', '')}\\", f"**Then** {a.get('then', '')}", ""]
    if res.get("not_understood"):
        md += ["## Not placed", ""] + [f"- {x}" for x in res["not_understood"]] + [""]
    (out / "retro-stories.md").write_text("\n".join(md), encoding="utf-8")
    n_ac = sum(len(s.get("criteria", [])) for s in res.get("stories", []))
    print(f"13a: {len(res.get('stories', []))} stories, {n_ac} criteria -> retro/retro-stories.md", flush=True)


def diff(comp):
    rs = json.loads((comp / "retro" / "retro-stories.json").read_text(encoding="utf-8"))
    retro_txt = json.dumps(rs.get("stories", []), ensure_ascii=False, indent=0)
    files = sorted((comp / "specs" / "stories").glob("*.md"))
    print(f"13b: retro {len(retro_txt)} characters, {len(files)} stories, one call each", flush=True)
    items = []
    for p in files:
        text = p.read_text(encoding="utf-8")
        res = ask(DIFF.format(retro=retro_txt, story=text, key=p.stem), ctx_for(retro_txt + text), num_predict=8000)
        got = res.get("items", []) if isinstance(res, dict) else []
        bad = [i for i in got if not isinstance(i, dict)]
        if bad:  # the model sometimes answers an item as plain text (Contract Management, 18 Dec 2026); keep the rest
            print(f"  {p.stem}: {len(bad)} item(s) not in the asked form, left out: {str(bad[0])[:120]}", flush=True)
        items += [i | {"story": i.get("story") or p.stem} for i in got if isinstance(i, dict) and i.get("kind")]
    # Code-only is counted, not asked: a retro criterion that no story criterion matched.
    matched = {r.strip() for i in items if i["kind"] in ("covered", "conflict") for r in (i.get("retro") or "").split(",")}
    for st in rs.get("stories", []):
        for a in st.get("criteria", []):
            ref = f"{st['id']}/{a['id']}"
            if ref not in matched:
                items.append({"kind": "code-only", "retro": ref, "story": "", "what": f"{st.get('title', '')}: {a.get('title', '')} ({a.get('code', '')})", "difference": ""})
    res = {"items": items, "model": MODEL, "engine": engine_ref("retro_docs.py")}
    out = comp / "retro"
    (out / "retro-diff.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kinds = ("conflict", "code-only", "story-only", "covered", "replaced")
    count = {k: sum(i.get("kind") == k for i in items) for k in kinds}
    md = [f"# Retro diff: code against stories ({comp.name})", "",
          f"By {MODEL}, one call per story; code-only counted by the script. " + ", ".join(f"{count[k]} {k}" for k in kinds) + ".", "",
          "A pointer list for step 20b, not findings yet: check each against the code and the story.", ""]
    for k in kinds:
        rows = [i for i in items if i.get("kind") == k]
        if rows:
            md += [f"## {k} ({len(rows)})", "", "| Story | Retro | Behaviour | Difference |", "|---|---|---|---|"]
            md += [f"| {i.get('story', '')} | {i.get('retro', '')} | {i.get('what', '')} | {i.get('difference', '')} |".replace("\n", " ")
                   for i in rows]
            md.append("")
    (out / "retro-diff.md").write_text("\n".join(md), encoding="utf-8")
    sev = {"conflict": "blocker", "story-only": "major", "code-only": "major"}
    findings = [{"id": f"X-{n:03d}", "target": i.get("story") or i.get("retro"), "rule": f"RETRO-{i['kind'].upper()}",
                 "severity": sev[i["kind"]], "retro": i.get("retro", ""), "story": i.get("story", ""),
                 "finding": i.get("what", "") + (f": {i['difference']}" if i.get("difference") else "")}
                for n, i in enumerate([i for i in items if i.get("kind") in sev], 1)]
    v = comp / "validation"
    v.mkdir(exist_ok=True)
    (v / "retro-findings.json").write_text(json.dumps(findings, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("13b: " + ", ".join(f"{count[k]} {k}" for k in kinds) + " -> retro/retro-diff.md, validation/retro-findings.json", flush=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    which = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--pass=")), "both")
    if not args:
        sys.exit(__doc__)
    comp = component_dir(args[0])
    if which in ("retro", "both"):
        if len(args) < 2:
            sys.exit("13a needs at least one code directory")
        retro(comp, args[1:])
    if which in ("diff", "both"):
        diff(comp)


if __name__ == "__main__":
    main()
