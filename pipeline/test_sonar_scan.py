"""Tests of the SonarQube wrapper (pipeline/sonar_scan.py), without a server. Run: python3 -m pytest pipeline/test_sonar_scan.py"""
import subprocess

import sonar_scan

DONE = {"status": "done", "key": "p-c-r1", "at": "2026-12-18T14:22:04", "server": "local container", "seconds": 62,
        "quality_gate": "OK", "hotspots": 0, "issues_total": 2, "java_binaries": [],
        "measures": {"ncloc": "100", "bugs": "1", "vulnerabilities": "1", "code_smells": "0",
                     "duplicated_lines_density": "0.0", "reliability_rating": "3.0", "security_rating": "1.0",
                     "sqale_rating": "1.0"},
        "issues": [{"type": "BUG", "severity": "MAJOR", "file": "a/B.java", "line": 3, "rule": "java:S1", "message": "x | y"},
                   {"type": "CODE_SMELL", "severity": "MINOR", "file": "a/C.java", "line": 1, "rule": "java:S2", "message": "z"}]}


def test_summary_and_markdown_of_a_scan():
    assert sonar_scan.summary(DONE).startswith("Sonar quality gate OK: 1 bugs, 1 vulnerabilities")
    md = sonar_scan.markdown(DONE)
    assert "Reliability C: 1 bugs" in md and "Java scanned from sources only" in md
    assert "x / y" in md and "java:S2" not in md   # minor code smells stay out of the short list


def test_no_docker_is_recorded_not_raised(tmp_path, monkeypatch):
    monkeypatch.delenv("SONAR_URL", raising=False)
    monkeypatch.setattr(sonar_scan.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 1, b"", b"no docker"))
    res = sonar_scan.scan(tmp_path, tmp_path / "out", "k")
    assert res["status"] == "not run" and "Docker is not running" in res["reason"]
    assert (tmp_path / "out/sonar.json").exists() and "not run" in (tmp_path / "out/sonar.md").read_text()


def test_java_binaries_found_outside_node_modules(tmp_path):
    (tmp_path / "be/target/classes").mkdir(parents=True)
    (tmp_path / "fe/node_modules/x/target/classes").mkdir(parents=True)
    assert sonar_scan.java_binaries(tmp_path) == ["be/target/classes"]
