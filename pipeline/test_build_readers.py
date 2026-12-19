"""Tests of the configurable build checks (pipeline/build_readers.py and check_stack.py).
Run: python3 -m pytest pipeline/test_build_readers.py"""
import json
import sys

import yaml

import build_readers

PACKAGE = """// swift-tools-version:6.0
import PackageDescription

let package = Package(
    name: "Focus",
    platforms: [.macOS(.v15), .iOS("18.0")],
    dependencies: [
        .package(url: "https://github.com/apple/swift-collections.git", from: "1.1.0"),
        .package(url: "https://github.com/apple/swift-argument-parser", exact: "1.5.0"),
        .package(path: "Pal"),
    ],
    targets: [.executableTarget(name: "Focus", dependencies: [.product(name: "Pal", package: "Pal")])]
)
"""
RESOLVED = {"pins": [{"identity": "swift-collections", "location": "https://github.com/apple/swift-collections.git",
                      "state": {"version": "1.1.4"}}], "version": 2}


def write_package(d, resolved=True):
    d.mkdir(parents=True, exist_ok=True)
    (d / "Package.swift").write_text(PACKAGE)
    if resolved:
        (d / "Package.resolved").write_text(json.dumps(RESOLVED))
    return d / "Package.swift"


def test_swiftpm_reader_reads_tools_version_platforms_and_packages(tmp_path):
    f = build_readers.swiftpm_facts(write_package(tmp_path))
    assert f["language"] == "6.0"
    assert f["platforms"] == {"macOS": "15", "iOS": "18.0"}
    # Package.resolved wins over the declared lower bound
    assert f["deps"] == {"swift-collections": "1.1.4", "swift-argument-parser": "1.5.0", "pal": ""}


def test_version_prefix_matches_at_a_dot_only():
    assert build_readers.version_ok("1.5.2", "1.5")
    assert build_readers.version_ok("^3.5.44", "3.5.44")
    assert not build_readers.version_ok("1.50.0", "1.5")


def test_generic_rows_for_required_platform_and_not_used(tmp_path):
    facts = build_readers.swiftpm_facts(write_package(tmp_path))
    cfg = {"language": {"name": "Swift", "version": "6"}, "platforms": {"macOS": "15"},
           "required": ["swift-collections", {"package": "swift-argument-parser", "version": "1.4"}, "swift-log"],
           "not_used": ["Pal", "Alamofire"]}
    rows = {r[1].split(" (")[0]: r for r in build_readers.generic_rows("swiftpm", cfg, facts, "Package.swift")}
    assert rows["Swift version"][4] and rows["platform macOS"][4]
    assert rows["required swift-collections"][4]
    assert not rows["required swift-argument-parser"][4]      # 1.5.0 is not 1.4
    assert not rows["required swift-log"][4] and rows["required swift-log"][3] == "missing"
    assert not rows["not used: Pal"][4] and rows["not used: Alamofire"][4]


def test_manifests_skip_dependency_and_output_folders(tmp_path):
    write_package(tmp_path / "app", resolved=False)
    write_package(tmp_path / "app/.build/checkouts/x", resolved=False)
    assert [p.parent.name for p in build_readers.manifests(tmp_path, "swiftpm")] == ["app"]
    assert build_readers.manifests(tmp_path, "cobol") == []


def run_check(tmp_path, monkeypatch, stack):
    """check_stack.main() on a fake project and run; returns (exit code, stack.json)."""
    proj, run = tmp_path / "proj", tmp_path / "run"
    (proj / "components/c").mkdir(parents=True)
    (proj / "components/c/build.yaml").write_text("technology_stack: stack.yaml\n")
    (proj / "stack.yaml").write_text(yaml.safe_dump(stack))
    (proj / "project.yaml").write_text("name: test\n")
    write_package(run / "build/work/app")
    (run / "build/work/app/README.md").write_text("x")
    monkeypatch.setenv("SPEC_FACTORY_PROJECT", str(proj))
    for m in ("check_stack", "project"):
        sys.modules.pop(m, None)
    import check_stack
    monkeypatch.setattr(sys, "argv", ["check_stack.py", "c", str(run)])
    code = 0
    try:
        check_stack.main()
    except SystemExit as e:
        code = e.code
    return code, json.loads((run / "report/stack.json").read_text())


def test_check_stack_with_swiftpm_and_an_unknown_build_system(tmp_path, monkeypatch):
    stack = {"collected": "2026-12-19", "build_systems": ["swiftpm", "bazel"],
             "swiftpm": {"language": {"name": "Swift", "version": "6.0"}, "required": ["swift-collections"]},
             "repository": {"required": ["Package.swift", "README.md"]}}
    code, res = run_check(tmp_path, monkeypatch, stack)
    assert code == 0 and res["failed"] == 0
    bazel = [r for r in res["rows"] if r["area"] == "bazel"]
    assert bazel and bazel[0]["note"].startswith("not checked")
    assert any(r["check"].startswith("README.md in") and r["ok"] for r in res["rows"])


def test_check_stack_without_build_systems_keeps_maven_and_npm(tmp_path, monkeypatch):
    # an old stack file (backend and frontend sections, no build_systems): a Swift build is not looked at,
    # and the missing Maven and npm builds fail as before
    code, res = run_check(tmp_path, monkeypatch, {"backend": {"language": {"version": "21"}}, "frontend": {"packages": {"vue": "3"}}})
    assert code == 4
    assert {r["check"] for r in res["rows"] if not r["ok"]} == {"pom.xml", "package.json"}
