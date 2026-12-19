"""Tests of the interface checks for builds whose own services sit in nested folders, and stubs that are not
WireMock (Contract Manager run 4, 19 Dec 2026). Run: python3 -m pytest pipeline/test_interfaces.py"""
import json

import yaml

import interfaces
import outbound_check
from run import interface_line

OWN = {"openapi": "3.0.0", "servers": [{"url": "http://x/contract/v1"}],
       "paths": {"/agreements/{id}/search": {"post": {"operationId": "search"}}}}
NEIGHBOUR = {"openapi": "3.0.0", "servers": [{"url": "http://x/signer/v1"}],
             "paths": {"/signatures": {"post": {"operationId": "sign"}}}}


def make_run(tmp, profile=None):
    api = tmp / "build/input/specs/api"
    (api / "contract-manager-be").mkdir(parents=True)
    (api / "contract-manager-be/openapi.yaml").write_text(yaml.safe_dump(OWN))
    pub = tmp / "build/input/specs/reference/published"
    pub.mkdir(parents=True)
    (pub / "signer.yaml").write_text(yaml.safe_dump(NEIGHBOUR))
    (tmp / "build/work/backend/contract-manager/src").mkdir(parents=True)
    (tmp / "build/work/stubs/signer").mkdir(parents=True)      # a stub folder never makes a service own
    (tmp / "build/input/build.yaml").write_text(yaml.safe_dump(profile or {}))
    return tmp


def test_own_service_in_a_nested_folder_without_the_be_suffix(tmp_path):
    ops = interfaces.load_ops(make_run(tmp_path))
    own = {o["service"]: o["own"] for o in ops}
    assert own == {"contract-manager-be": True, "signer": False}


def test_journal_sources_default_to_wiremock_and_follow_build_yaml(tmp_path):
    run = make_run(tmp_path, {"ports": {"stubs": 8596}})
    assert outbound_check.journal_sources(run) == [("http://localhost:8596", "wiremock")]
    run = make_run(tmp_path / "b", {"stub_journals": [{"url": "http://localhost:8596/signer/__calls", "format": "calls"}]})
    assert outbound_check.journal_sources(run) == [("http://localhost:8596/signer/__calls", "calls")]


def test_calls_format_is_read_and_classified(tmp_path, monkeypatch):
    run = make_run(tmp_path)
    calls = [{"method": "POST", "path": "/signatures", "fullPath": "/signer/signer/v1/signatures", "headers": {}},
             {"method": "POST", "path": "/signature", "fullPath": "/signer/signer/v1/signature", "headers": {}}]
    monkeypatch.setattr(outbound_check, "_get", lambda url, data=None: calls)
    j = outbound_check.fetch_source("http://localhost:8596/signer/__calls", "calls")
    assert [e["request"]["url"] for e in j["requests"]] == ["/signer/signer/v1/signatures", "/signer/signer/v1/signature"]
    found = outbound_check.journal(run, [("signer", j)])
    assert [(f["rule"], f["call"]) for f in found] == [("UNKNOWN", "POST /signer/signer/v1/signature")]


def test_interface_line_says_not_checked_when_nothing_was_read():
    nothing = {"wiremock_mappings": 0, "journals_read": 0, "journals_tried": 1, "neighbour_operations": 0, "own_operations": 17}
    assert interface_line(0, nothing).startswith("not checked")
    some = dict(nothing, journals_read=8, journals_tried=8)
    line = interface_line(0, some)
    assert line.startswith("0 errors") and "journals read 8 of 8" in line
    assert interface_line(2, None).startswith("2 errors")
    json.dumps(some)


def test_interface_checks_writes_its_scope(tmp_path, monkeypatch):
    """Regression (19 Dec 2026): interface_checks used the scope before it was set and failed every verify step."""
    import run
    r = run.Run.__new__(run.Run)
    r.dir, r.dry, r.prof = make_run(tmp_path), False, {}
    monkeypatch.setattr(outbound_check, "journal_sources", lambda d: [])
    md, errs = r.interface_checks("final")
    data = json.loads((r.dir / "report/checks/final/interfaces.json").read_text())
    assert data["scope"]["journals_tried"] == 0 and data["scope"]["own_operations"] == 1
    assert errs == 0 and "Stub lint" in md
