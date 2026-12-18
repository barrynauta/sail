#!/usr/bin/env python3
"""Collect user stories into specs/stories/: from the published requirements, or from Jira.

Default since 10 Dec 2026 (--from-requirements): the Simpl-Open user stories and their
acceptance criteria are public, published as Markdown on code.europa.eu under
simpl-open/foundations/requirements. The script reads a clone of that repository (or makes a
shallow one), takes key, summary, status, type, dates and the description of each story, and
writes story files with the same header as before; the description stays as published
(already Markdown), so its layout follows the publication. No token, no model.

Jira mode (the first runs, before the requirements were published): Jira is read with a
personal access token, and the conversion from Jira wiki markup to Markdown runs on a local
model through Ollama, so no story text was sent to any other service.

Steps per story in Jira mode:
  1. Fetch key, summary, status, type, dates and description (no comments, no people).
  2. The local model converts the description from Jira wiki markup to plain Markdown.
  3. A check compares the model's words with the source words. If the model added,
     dropped or changed text, it retries once, then falls back to a plain conversion
     without the model. The report says which stories fell back.
  4. One layout for all stories: one line per clause, story and scenario keywords
     (As a, I want, So that, Given, When, Then, And, But) in bold and capitalised.

The script prints counts and check results only, never story text.

Configuration (environment variables):
  JIRA_URL      Jira base URL                 (default: jira_url in project.yaml)
  JIRA_PAT      personal access token         (required)
  OLLAMA_URL    Ollama base URL               (default http://localhost:11434)
  OLLAMA_MODEL  model name                    (default mistral-small3.2)

Usage:
  collect_stories.py --out specs/stories --from-requirements PROJ-101 ...       # public repo, shallow clone
  collect_stories.py --out specs/stories --from-requirements ~/req PROJ-101 ... # an existing clone
  collect_stories.py --out specs/stories PROJ-101 PROJ-102 ...                  # Jira mode
  collect_stories.py --out specs/stories --keys-from specs/stories   # same keys as the current files
  collect_stories.py --out specs/stories --no-llm ...                # plain conversion only
"""
import argparse
import datetime
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from project import JIRA_URL  # noqa: E402
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "mistral-small3.2")
REQUIREMENTS_GIT = "https://code.europa.eu/simpl/simpl-open/foundations/requirements.git"
REQUIREMENTS_WEB = "https://code.europa.eu/simpl/simpl-open/foundations/requirements/-/blob/main/"
MIN_RATIO = 0.98  # share of words that must match the source, in order

PROMPT = """Convert the Jira wiki markup below to plain Markdown.

Rules:
- Keep every word exactly as it is. Do not add, remove, reword, translate, correct or summarise anything.
- Remove the markup only: *bold*, _italic_, {_}, {{monospace}}, {color}, h1. to h6., [text|url] links.
- Write links as [text](url). Write bullet lists with "- ".
- Keep table rows as they are, one row per line: |cell|cell|. Do not split cells over lines.
- Keep the line structure: each line of the source stays its own line. Keep empty lines between blocks.
- Output only the converted text, nothing before or after it.

Jira wiki markup:
"""

STORY_KW = r"As an?|As the|I want|I need|So that"
STEP_KW = r"Given|When|Then|And|But"


# ---------- Jira ----------

def jira_issue(key, token):
    fields = "summary,status,issuetype,created,updated,description"
    url = f"{JIRA_URL}/rest/api/2/issue/{urllib.parse.quote(key)}?fields={fields}"
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        f = json.load(r)["fields"]
    return {"key": key, "summary": f["summary"], "status": f["status"]["name"], "type": f["issuetype"]["name"],
            "created": f["created"][:10], "updated": f["updated"][:10], "description": f.get("description") or ""}


# ---------- published requirements ----------

def requirements_index(root):
    """Story key -> README.md path, for every story folder (.../Story-KEY/README.md) of the clone."""
    idx = {}
    for dirpath, _, files in os.walk(root):
        m = re.search(r"Story-([A-Z]+-\d+)$", dirpath)
        if m and "README.md" in files:
            idx[m.group(1)] = os.path.join(dirpath, "README.md")
    return idx


def requirements_issue(key, path, root):
    """The story as collect_stories writes it, read from the published Markdown file."""
    text = open(path, encoding="utf-8").read()
    head = re.search(r"<!--(.*?)-->", text, re.S).group(1)
    meta = {}
    for line in head.strip().splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip().strip('"')
    desc = re.search(r"<!-- field: description -->\s*\n## Description\s*\n(.*?)(?=\n---\s*\n|\n<!-- field:|\Z)", text, re.S)
    rel = os.path.relpath(path, root).replace(os.sep, "/")
    return {"key": key, "summary": meta.get("summary", ""), "status": meta.get("status", ""),
            "type": meta.get("type", "Story"), "created": meta.get("created", ""), "updated": meta.get("updated", ""),
            "description": desc.group(1).strip() if desc else "", "source": REQUIREMENTS_WEB + rel}


# ---------- conversion ----------

def plain(markup):
    """Conversion without a model: strip the common Jira wiki markup."""
    t = markup.replace("\r\n", "\n")
    t = re.sub(r"\{color(:[^}]*)?\}", "", t)
    t = re.sub(r"\{(code|noformat)(:[^}]*)?\}", "```", t)
    t = t.replace("{_}", "").replace("{*}", "")
    t = re.sub(r"\{\{(.*?)\}\}", r"`\1`", t)
    t = re.sub(r"\[([^|\]]+)\|([^\]]+)\]", r"[\1](\2)", t)
    t = re.sub(r"^h[1-6]\.\s*", "", t, flags=re.M)
    t = re.sub(r"^\s*[*#]+\s+", "- ", t, flags=re.M)
    t = re.sub(r"(?<![\w*])\*(\S(?:.*?\S)?)\*(?![\w*])", r"\1", t)
    t = re.sub(r"(?<![\w_])_(\S(?:.*?\S)?)_(?![\w_])", r"\1", t)
    return "\n".join(l.rstrip() for l in t.split("\n")).strip()


def ollama(markup):
    body = {"model": OLLAMA_MODEL, "stream": False, "options": {"temperature": 0},
            "messages": [{"role": "user", "content": PROMPT + markup}]}
    req = urllib.request.Request(OLLAMA_URL + "/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        text = json.load(r)["message"]["content"]
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)  # thinking models
    return re.sub(r"^```(markdown)?\n|\n```$", "", text.strip()).strip()


def words(text):
    text = re.sub(r"\]\([^)]*\)", "]", text)  # link targets do not count
    return re.findall(r"[a-z0-9]+", text.lower())


def same_words(source_markup, converted):
    """Ratio of matching words between the source and the converted text, in order."""
    return difflib.SequenceMatcher(None, words(plain(source_markup)), words(converted), autojunk=False).ratio()


# ---------- layout ----------

def layout(text):
    """One line per clause, keywords in bold and capitalised, hard line breaks between lines."""
    # a keyword may come wrapped in emphasis or after a bullet; that markup is dropped
    story = re.compile(rf"^(?:[-*]\s+)?[*_]*({STORY_KW})\b[*_]*\s*(.*)$", re.I)
    step = re.compile(rf"^(?:[-*]\s+)?[*_]*({STEP_KW})\b[*_]*\s+(.*)$", re.I)
    out, in_scenario = [], False
    table_row = re.compile(rf"^\|+\s*\**({STEP_KW})\**\s*\|+\s*(.*?)\s*\|*$", re.I)
    for raw in text.split("\n"):
        line = raw.strip()
        # emphasis around the keyword ("*As* a", "*Given*") is dropped; only the first 12 characters are touched
        if re.match(r"^(?:[-*]\s+)?[*_]\w", line):
            bare = re.sub(r"[*_]", "", line[:12]) + line[12:]
            if story.match(bare) or step.match(bare):
                line = bare
        t = table_row.match(line)
        if t:  # acceptance criteria written as a two-column table: |Given|text|
            line = f"{t.group(1)} {t.group(2)}"
        m = story.match(line)
        if m:
            kw = m.group(1)
            line = f"**{kw[0].upper() + kw[1:]}** {m.group(2)}".rstrip()
        else:
            m = step.match(line)
            # a lowercase keyword only counts when it continues a scenario
            if m and (m.group(1)[0].isupper() or in_scenario):
                line = f"**{m.group(1).capitalize()}** {m.group(2)}".rstrip()
                in_scenario = True
            elif line:
                in_scenario = False  # any other text line ends the scenario; empty lines do not
        out.append(line)
    for i in range(len(out) - 1):
        if out[i] and out[i + 1] and not out[i].endswith("\\"):
            out[i] += "\\"
    return "\n".join(out).strip()


def story_file(issue, body, today):
    return (f"# {issue['key']}: {issue['summary']}\n"
            f"- Status: {issue['status']}\n- Type: {issue['type']}\n"
            f"- Created: {issue['created']}, updated: {issue['updated']}\n"
            f"- Source: {issue.get('source') or JIRA_URL + '/browse/' + issue['key']} (collected {today})\n\n"
            f"## Description and acceptance criteria\n\n{body}\n")


# ---------- main ----------

def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("keys", nargs="*", help="issue keys, e.g. PROJ-101")
    ap.add_argument("--keys-from", help="take the keys from the *.md file names in this folder")
    ap.add_argument("--out", required=True, help="output folder for the story files")
    ap.add_argument("--no-llm", action="store_true", help="Jira mode: plain conversion only, no model")
    ap.add_argument("--from-requirements", nargs="?", const="", metavar="CLONE",
                    help="read the published requirements (a clone folder; empty: make a shallow clone)")
    ap.add_argument("--jira-fallback", action="store_true",
                    help="with --from-requirements: read the stories that are not published from Jira")
    return ap


def main():
    a = parser().parse_args()

    keys = list(a.keys)
    if a.keys_from:
        keys += sorted(f[:-3] for f in os.listdir(a.keys_from) if re.fullmatch(r"[A-Z]+-\d+\.md", f))
    if not keys:
        sys.exit("no issue keys given")
    os.makedirs(a.out, exist_ok=True)
    today = datetime.date.today().isoformat()

    if a.from_requirements is not None:
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.expanduser(a.from_requirements)
            if not root:
                root = os.path.join(tmp, "requirements")
                subprocess.run(["git", "clone", "-q", "--depth", "1", REQUIREMENTS_GIT, root], check=True)
            commit = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"],
                                    capture_output=True, text=True).stdout.strip() or "?"
            idx = requirements_index(root)
            print(f"source: published requirements at {commit}, {len(idx)} stories there, {len(keys)} asked")
            missing = []
            for key in keys:
                if key not in idx:
                    missing.append(key)
                    continue
                issue = requirements_issue(key, idx[key], root)
                with open(os.path.join(a.out, key + ".md"), "w") as f:
                    f.write(story_file(issue, issue["description"], today))  # already Markdown: kept as published
                print(f"  {key:12} published")
        print(f"done: {len(keys) - len(missing)} stories" + (f", not published: {', '.join(missing)}" if missing else ""))
        if not missing:
            sys.exit(0)
        if not a.jira_fallback:
            sys.exit(1)
        print(f"jira fallback: {len(missing)} stories not published, read from Jira")
        keys = missing

    token = os.environ.get("JIRA_PAT") or sys.exit("JIRA_PAT is not set")
    print(f"model: {'none' if a.no_llm else OLLAMA_MODEL}, stories: {len(keys)}")
    fallbacks = []
    for key in keys:
        issue = jira_issue(key, token)
        source, how, ratio = issue["description"], "plain", 1.0
        if not a.no_llm and source.strip():
            for attempt in (1, 2):
                converted = ollama(source)
                ratio = same_words(source, converted)
                if ratio >= MIN_RATIO:
                    how = "model" if attempt == 1 else "model, 2nd try"
                    break
            else:
                fallbacks.append(key)
        if how == "plain":
            converted = plain(source)
            ratio = same_words(source, converted)
        with open(os.path.join(a.out, key + ".md"), "w") as f:
            f.write(story_file(issue, layout(converted), today))
        print(f"  {key:12} {how:15} word match {ratio:.3f}")
    print(f"done: {len(keys)} stories, {len(fallbacks)} fell back to the plain conversion"
          + (f" ({', '.join(fallbacks)})" if fallbacks else ""))


if __name__ == "__main__":
    main()
