"""Readers for the build systems the stack check knows (check_stack.py, step 70a).

The technology stack names the build systems a component uses (`build_systems: [maven, npm, swiftpm]`).
Maven and npm keep their own detailed checks in check_stack.py (parent, Simpl libraries, formatter, lock
file). Every other build system goes through one small interface: a reader turns one manifest into facts,
and check_stack.py compares the facts with the stack's section of the same name:

    swiftpm:
      language: {name: Swift, version: "6.0"}     # swift-tools-version of Package.swift
      platforms: {macOS: "15"}                    # minimum platform versions
      required:                                   # packages that must be declared
        - swift-collections                       # any version
        - {package: swift-argument-parser, version: 1.5.0}   # exact, or a prefix: "1.5" matches 1.5.2
      not_used: [Alamofire]                       # packages that must not be declared

A build system the stack names but no reader knows is reported as "not checked", never as failed.
To add one: write a function manifest path -> facts and register it in READERS.

Facts: {"language": "6.0" or "", "platforms": {"macOS": "15"}, "deps": {package name: version or ""}}.
Package names are compared case-insensitively.

Added 19 Dec 2026 (Barry: the build checks should be configurable to use others than npm and Maven),
for the Focus app v2 experiment, a native macOS app built with Swift Package Manager.
"""
import json
import re
from pathlib import Path


def _swift_name(url_or_id):
    """swift-collections from https://github.com/apple/swift-collections.git or from an identity."""
    return re.sub(r"\.git$", "", url_or_id.rstrip("/").rsplit("/", 1)[-1]).lower()


def swiftpm_facts(p):
    """Package.swift, with the resolved versions of Package.resolved next to it when present."""
    src = Path(p).read_text(encoding="utf-8")
    m = re.search(r"swift-tools-version\s*:\s*([0-9.]+)", src)
    language = m.group(1) if m else ""
    platforms = {name: ver.replace("_", ".") for name, ver in
                 re.findall(r"\.(macOS|iOS|watchOS|tvOS|visionOS|macCatalyst)\(\s*(?:\.v)?\"?([0-9_.]+)\"?\s*\)", src)}
    deps = {}
    for args in re.findall(r"\.package\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)", src):
        url = re.search(r"(?:url|path)\s*:\s*\"([^\"]+)\"", args)
        name = re.search(r"name\s*:\s*\"([^\"]+)\"", args)
        key = (name.group(1).lower() if name else _swift_name(url.group(1))) if (url or name) else None
        if not key:
            continue
        ver = re.search(r"(?:from|exact)\s*:\s*\"([^\"]+)\"", args) or re.search(r"\"([0-9][0-9.]*)\"\s*\.\.", args)
        deps[key] = ver.group(1) if ver else ""
    resolved = Path(p).parent / "Package.resolved"
    if resolved.is_file():
        try:
            data = json.loads(resolved.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        pins = data.get("pins") or (data.get("object") or {}).get("pins") or []   # format 2 and 3, and format 1
        for pin in pins:
            ident = pin.get("identity") or pin.get("package") or _swift_name(pin.get("location") or pin.get("repositoryURL") or "")
            ver = (pin.get("state") or {}).get("version")
            if ident and ver:
                deps[ident.lower()] = ver
    return {"language": language, "platforms": platforms, "deps": deps}


# name -> manifest file name and reader. Maven and npm have no reader here: check_stack.py checks them itself.
READERS = {
    "maven": {"manifest": "pom.xml", "read": None},
    "npm": {"manifest": "package.json", "read": None},
    "swiftpm": {"manifest": "Package.swift", "read": swiftpm_facts},
}

# Folders that never hold the component's own build: dependencies, outputs, test doubles of other components.
SKIP_PARTS = ("node_modules", "target", "dist", ".git", "stubs", ".build", "DerivedData", ".swiftpm", "build-output")


def manifests(work, system):
    """Every manifest of one build system under the build folder."""
    r = READERS.get(system)
    if not r:
        return []
    return [p for p in Path(work).rglob(r["manifest"]) if not any(x in p.parts for x in SKIP_PARTS)]


def version_ok(found, wanted):
    """Exact, or wanted is a prefix at a dot boundary ('1.5' matches '1.5.2'); a leading ^ ~ = or v is ignored."""
    f, w = str(found).lstrip("^~=v"), str(wanted).lstrip("^~=v")
    return f == w or f.startswith(w + ".")


def generic_rows(system, cfg, facts, where):
    """Rows (area, check, expected, found, ok) for one manifest of a build system with a reader."""
    rows = []
    lang = cfg.get("language") or {}
    if lang.get("version"):
        want = str(lang["version"])
        rows.append((system, f"{lang.get('name', 'language')} version ({where})", want, facts["language"] or "not set",
                     bool(facts["language"]) and version_ok(facts["language"], want)))
    for plat, want in (cfg.get("platforms") or {}).items():
        found = facts.get("platforms", {}).get(plat)
        rows.append((system, f"platform {plat} ({where})", str(want), found or "not set",
                     found is not None and version_ok(found, want)))
    deps = facts["deps"]
    for x in cfg.get("required") or []:
        name, want = (x, None) if isinstance(x, str) else (x.get("package") or x.get("artifact"), x.get("version"))
        found = deps.get(name.lower())
        ok = found is not None and (not want or not found or version_ok(found, want))
        rows.append((system, f"required {name} ({where})", str(want) if want else "present",
                     "missing" if found is None else (found or "declared"), ok))
    for bad in cfg.get("not_used") or []:
        hit = [d for d in deps if d == str(bad).lower()]
        rows.append((system, f"not used: {bad} ({where})", "absent", ", ".join(hit) or "absent", not hit))
    return rows
