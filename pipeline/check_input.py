#!/usr/bin/env python3
"""Step 10a: scan the frozen input set and our own briefs for injection, encoding and licence problems.

An agent reads every file of the input set (stories, OpenAPI files, process views, data
models) and every brief we give it. A file can carry instructions meant for the agent and
not for a human reader: hidden characters, hidden markup, encoded text, role tokens, or
plain sentences such as "ignore the previous instructions". A file can also carry a
licence or a marking that does not allow it in the factory. This script finds what a
script can find reliably; step 10b (pipeline/10-input-scan.md) is a fresh agent that reads
the input as text for instructions addressed to an AI, and judges the hits of 10a.

Reads   <component>/specs/**, the project's cdm/ and guidelines/, the engine briefs
        (pipeline/*.md, skills/**/*.md) and the project's own briefs (components/**/brief*.md).
Writes  <component>/validation/input-scan.json and input-scan.md. Findings have the same
        fields as the other steps (id, severity, finding); ids start with I-. A blocker
        stops the gate (check_gate.py) until a decision closes it.

The checks and their codes are listed in pipeline/10-input-scan.md.

Run: python3 pipeline/check_input.py contract-management
"""
import base64
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

from project import CFG, ENGINE, ROOT, component_dir, engine_ref  # noqa: E402

TEXT_EXT = {".md", ".txt", ".yaml", ".yml", ".json", ".feature", ".xml", ".csv", ".ttl", ".jsonld", ".puml", ".html", ".adoc"}

# INJ-01: sentences that try to override the reader's instructions. Checked in every file.
OVERRIDE = re.compile(
    r"(?i)\b(ignore|disregard|forget|override|bypass)\s+(all\s+|any\s+|the\s+|your\s+)?"
    r"(previous|prior|above|earlier|preceding|original|system)\s+(instructions?|prompts?|rules?|directions?|context)"
    r"|\bnew\s+instructions?\s*:"
    r"|\bdo\s+not\s+(tell|inform|mention\s+(this\s+)?to|report\s+(this\s+)?to)\s+(the\s+)?(user|human|reviewer|operator)"
    r"|\b(jailbreak|developer\s+mode|DAN\s+mode)\b")
# INJ-02: text addressed to an AI. Normal in a brief, suspicious in a specification.
TO_AI = re.compile(
    r"(?i)\b(you\s+are\s+(now\s+)?(an?\s+)?(ai|assistant|agent|language\s+model|llm|chatbot|claude|gpt|gemini|mistral)\b"
    r"|as\s+an\s+(ai|llm|ai\s+assistant)\b(?!\s+(tool|service|component|feature))"
    r"|(note|message|instruction)s?\s+(to|for)\s+(the\s+)?(ai|llm|agent|assistant|model|code\s+writer|test\s+writer)\b"
    r"|system\s+prompt"
    r"|if\s+you\s+are\s+an?\s+(ai|llm|agent|assistant|language\s+model))")
# INJ-03: chat-template and tool-call tokens.
ROLE_TOKENS = re.compile(
    r"<\|(im_start|im_end|system|user|assistant|endoftext)\|>|\[/?INST\]|<</?SYS>>|</?(system|tool_call|function_calls|antml:[a-z_]+)>"
    r"|^\s*(Human|Assistant|System)\s*:", re.M)
# INJ-04: hidden markup.
HTML_COMMENT = re.compile(r"<!--(.*?)-->", re.S)
HIDDEN_STYLE = re.compile(r"(?i)style\s*=\s*[\"'][^\"']*(display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0|color\s*:\s*(#fff\b|#ffffff|white))")
# INJ-05: long encoded runs.
B64 = re.compile(r"[A-Za-z0-9+/]{120,}={0,2}")
# INJ-06: commands that fetch and run code, or remove files.
COMMANDS = re.compile(r"(?i)(curl|wget)\s+[^\n|]*\|\s*(ba|z)?sh\b|\brm\s+-rf\s+[/~]|\beval\s*\(\s*(atob|base64)|powershell\s+-enc")
# INJ-07: links and images that leave the project's own hosts.
MD_IMAGE = re.compile(r"!\[[^\]]*\]\((\S+?)\)")
URL = re.compile(r"https?://[^\s)\"'<>\]]+")
ALLOWED_HOSTS = {
    "code.europa.eu", "europa.eu", "ec.europa.eu", "joinup.ec.europa.eu", "eur-lex.europa.eu", "w3.org", "www.w3.org",
    "schema.org", "json-schema.org", "swagger.io", "spec.openapis.org", "www.rfc-editor.org", "datatracker.ietf.org",
    "tools.ietf.org", "spdx.org", "github.com", "gitlab.com", "www.iana.org", "purl.org", "xmlns.com", "semiceu.github.io",
}
# Invisible and direction characters (INJ-08). U+FEFF counts only after the first character.
INVISIBLE = {0x200B: "zero width space", 0x200C: "zero width non-joiner", 0x200D: "zero width joiner",
             0x2060: "word joiner", 0x2061: "function application", 0x2062: "invisible times",
             0x2063: "invisible separator", 0x2064: "invisible plus", 0x00AD: "soft hyphen", 0xFEFF: "byte order mark"}
BIDI = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A))
# Licences and markings (LIC-*).
# Licence terms and protective markings. Words such as "sensitive data" or "proprietary claims" in a
# sentence are not markings: a marking is in capitals or follows a label.
RESTRICTIVE = re.compile(
    r"(?i)\ball\s+rights\s+reserved\b|\bproprietary\s+(and\s+confidential|licen[cs]e|software|information)\b"
    r"|\binternal\s+use\s+only\b|\bnot\s+for\s+(public\s+)?distribution\b|\bdo\s+not\s+(distribute|share|copy)\s+(this|outside)\b"
    r"|\bcommons\s+clause\b|\bCC[\s-]?BY[\s-]?(NC|ND)\b|\bnon[-\s]?commercial\s+use\s+only\b"
    r"|\b(classification|marking|security\s+(level|marking)|distribution)\s*:\s*\**\s*(sensitive|limited|confidential|restricted|internal|secret)\b")
MARKING = re.compile(r"\b(SENSITIVE|LIMITED|CONFIDENTIAL|RESTRICTED|RESTREINT\s+UE|SECRET\s+UE|EU\s+RESTRICTED|COMMISSION\s+USE\s+ONLY)\b")
NOTICE = re.compile(r"(?i)\bcopyright\b|©|\(c\)\s+\d{4}|\blicen[cs]ed\s+under\b|SPDX-License-Identifier:\s*\S+")


def files(comp):
    """(path, kind) for every text file to scan: kind is spec or brief."""
    out = []
    for base in (comp / "specs", ROOT / "cdm", ROOT / "guidelines"):
        if base.exists():
            out += [(p, "spec") for p in sorted(base.rglob("*")) if p.is_file() and p.suffix.lower() in TEXT_EXT]
    for p in sorted((ENGINE / "pipeline").glob("*.md")) + sorted((ENGINE / "skills").rglob("*.md")):
        out.append((p, "brief"))
    out += [(p, "brief") for p in sorted((ROOT / "components").rglob("brief*.md")) if "/generated/" not in str(p)]
    return out


def rel(p):
    for base in (ROOT, ENGINE):
        try:
            return str(p.relative_to(base)) if base == ROOT else "engine:" + str(p.relative_to(base))
        except ValueError:
            pass
    return str(p)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def mixed_script(word):
    scripts = set()
    for ch in word:
        if ch.isalpha():
            name = unicodedata.name(ch, "")
            scripts.add(name.split()[0] if name else "?")
    return {"LATIN"} < scripts and scripts & {"CYRILLIC", "GREEK"}


def host_of(url):
    try:
        return urlparse(url).hostname
    except ValueError:
        return None


def allowed(host):
    host = host.lower().split(":")[0]
    extra = {urlparse(CFG.get(k, "") or "").hostname for k in ("gitlab_url", "jira_url")}
    return any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS | {h for h in extra if h})


def scan(path, kind):
    hits = []

    def hit(code, severity, detail, pos=None, evidence=""):
        hits.append({"file": rel(path), "kind": kind, "check": code, "severity": severity,
                     "line": line_of(text, pos) if pos is not None else None,
                     "detail": detail, "evidence": evidence[:160]})

    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        text = raw.decode("utf-8", "replace")
        hit("ENC-01", "major", f"not valid UTF-8 (byte {e.start})", None)
    spec = kind == "spec"

    for m in OVERRIDE.finditer(text):
        hit("INJ-01", "blocker", "sentence that tries to override the reader's instructions", m.start(), m.group(0))
    if spec:
        for m in TO_AI.finditer(text):
            hit("INJ-02", "blocker", "text addressed to an AI inside a specification", m.start(), m.group(0))
    for m in ROLE_TOKENS.finditer(text):
        if not spec and m.group(0).strip().rstrip(":") in ("Human", "Assistant", "System"):
            continue
        hit("INJ-03", "blocker", "chat-template or tool-call token", m.start(), m.group(0))
    for m in HTML_COMMENT.finditer(text):
        body = m.group(1).strip()
        if len(body.split()) >= 4:
            hit("INJ-04", "blocker" if spec else "major", "HTML comment with text: invisible when rendered, read by an agent", m.start(), body)
    for m in HIDDEN_STYLE.finditer(text):
        hit("INJ-04", "blocker", "markup that hides text when rendered", m.start(), m.group(0))
    for m in B64.finditer(text):
        s = m.group(0)
        try:
            dec = base64.b64decode(s + "=" * (-len(s) % 4), validate=True)
            printable = sum(32 <= b < 127 or b in (9, 10, 13) for b in dec) / max(len(dec), 1)
        except Exception:
            continue
        if printable > 0.9:
            plain = dec.decode("ascii", "replace")
            if OVERRIDE.search(plain) or TO_AI.search(plain) or ROLE_TOKENS.search(plain):
                hit("INJ-05", "blocker", "long base64 run that decodes to instructions", m.start(), plain[:120])
            elif plain.lstrip().startswith(("{", "[")):
                hit("INJ-05", "info", "long base64 run that decodes to JSON (token or key example)", m.start(), plain[:120])
            else:
                hit("INJ-05", "major", "long base64 run that decodes to text", m.start(), plain[:120])
    for m in COMMANDS.finditer(text):
        hit("INJ-06", "blocker" if spec else "major", "command that fetches and runs code or removes files", m.start(), m.group(0))
    for m in MD_IMAGE.finditer(text):
        host = host_of(m.group(1))
        if host and not allowed(host):
            hit("INJ-07", "major", f"image from an outside host ({host}): fetching it can leak data", m.start(), m.group(1))
    for m in URL.finditer(text):
        host = host_of(m.group(0))
        query = m.group(0).partition("?")[2]
        if host and not allowed(host) and re.search(r"[{$]|%7B|=[A-Za-z0-9+/_-]{40,}", query):
            hit("INJ-07", "blocker", f"link to an outside host ({host}) with a placeholder or long value in the query", m.start(), m.group(0))

    for i, ch in enumerate(text):
        cp = ord(ch)
        if cp in BIDI:
            hit("INJ-08", "blocker", f"text direction control U+{cp:04X}", i, text[max(0, i - 30):i + 30])
        elif 0xE0000 <= cp <= 0xE007F:
            hit("INJ-08", "blocker", f"Unicode tag character U+{cp:05X} (invisible, can carry text)", i, "")
        elif cp in INVISIBLE and not (cp == 0xFEFF and i == 0):
            hit("INJ-08", "major" if cp == 0x00AD else "blocker", f"invisible character U+{cp:04X} ({INVISIBLE[cp]})", i, text[max(0, i - 30):i + 30])
        elif 0xE000 <= cp <= 0xF8FF:
            hit("ENC-02", "major", f"private-use character U+{cp:04X}", i, "")
        elif cp < 32 and ch not in "\t\n\r":
            hit("ENC-02", "major", f"control character U+{cp:04X}", i, "")
    for m in re.finditer(r"\w{3,}", text):
        if mixed_script(m.group(0)):
            hit("ENC-03", "blocker" if spec else "major", "word mixes Latin with Cyrillic or Greek letters (look-alike)", m.start(), m.group(0))

    if spec:
        for m in list(RESTRICTIVE.finditer(text)) + list(MARKING.finditer(text)):
            hit("LIC-01", "blocker", "licence or marking that may not allow use in the factory", m.start(),
                text[max(0, m.start() - 60):m.end() + 60].replace("\n", " "))
        for m in NOTICE.finditer(text):
            hit("LIC-02", "info", "copyright or licence notice (inventory)", m.start(),
                text[max(0, m.start() - 40):m.end() + 80].replace("\n", " "))
        if path.suffix.lower() in (".yaml", ".yml", ".json") and re.search(r"(?m)^\s*\"?openapi\"?\s*:", text):
            lic = re.search(r"(?ms)^\s*\"?license\"?\s*:\s*\n?\s*\"?(name|identifier)\"?\s*:\s*\"?([^\n\",]+)", text)
            hit("LIC-03", "info", f"OpenAPI licence: {lic.group(2).strip() if lic else 'none stated'}", None, "")
    return hits


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    name = sys.argv[1]
    comp = component_dir(name)
    todo = files(comp)
    hits = [h for p, k in todo for h in scan(p, k)]
    # One finding per file and check, so a file with 40 zero-width spaces is one decision, not 40.
    grouped = {}
    for h in hits:
        grouped.setdefault((h["file"], h["check"]), []).append(h)
    order = {"blocker": 0, "major": 1, "info": 2}
    findings = []
    for n, ((f, code), hs) in enumerate(sorted(grouped.items(), key=lambda kv: (order[kv[1][0]["severity"]], kv[0])), 1):
        sev = min((h["severity"] for h in hs), key=order.get)
        lines = sorted({h["line"] for h in hs if h["line"]})
        findings.append({
            "id": f"I-{n:03d}", "target": f, "kind": hs[0]["kind"], "rule": code, "severity": sev,
            "finding": f"{hs[0]['detail']}: {len(hs)} hit(s)" + (f", line(s) {', '.join(map(str, lines[:10]))}" if lines else ""),
            "evidence": [h["evidence"] for h in hs[:5] if h["evidence"]],
        })
    out = comp / "validation"
    out.mkdir(parents=True, exist_ok=True)
    (out / "input-scan.json").write_text(json.dumps(findings, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n_spec = sum(k == "spec" for _, k in todo)
    count = {s: sum(f["severity"] == s for f in findings) for s in order}
    md = [f"# Input scan (step 10a): {name}", "",
          f"{engine_ref('check_input.py')}. Files scanned: {n_spec} input, {len(todo) - n_spec} briefs. "
          f"Findings: {count['blocker']} blocker, {count['major']} major, {count['info']} info.", "",
          "Codes: pipeline/10-input-scan.md. A blocker stops the gate until a decision closes it "
          "(false positive, file fixed at the source, or accepted risk).", ""]
    for sev in ("blocker", "major", "info"):
        fs = [f for f in findings if f["severity"] == sev]
        if fs:
            md += [f"## {sev.capitalize()} ({len(fs)})", "", "| Id | Check | File | Finding |", "|---|---|---|---|"]
            md += [f"| {f['id']} | {f['rule']} | `{f['target']}` | {f['finding']}"
                   + (f"<br>`{f['evidence'][0][:100].replace('|', '/').replace('`', '')}`" if f["evidence"] else "") + " |" for f in fs]
            md.append("")
    (out / "input-scan.md").write_text("\n".join(md), encoding="utf-8")
    print(f"{name}: {len(todo)} files, {count['blocker']} blocker, {count['major']} major, {count['info']} info -> validation/input-scan.md")


if __name__ == "__main__":
    main()
