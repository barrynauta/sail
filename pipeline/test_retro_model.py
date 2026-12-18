"""Tests of step 13c (pipeline/retro_model.py), without a model. Run: python3 -m pytest pipeline/test_retro_model.py"""
import xml.etree.ElementTree as ET

import retro_model

NS = {"a": "http://www.opengroup.org/xsd/archimate/3.0/", "xsi": "http://www.w3.org/2001/XMLSchema-instance"}
XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"
META = {"component": "c", "engine": "e", "model": "m", "date": "2026-12-18", "commit": "repo @ abc"}


def sample():
    return {"processes": [{"name": "Sign contract", "event": "Signing requested", "roles": ["Consumer"],
        "steps": [{"id": "S1", "name": "Request signing", "role": "Consumer", "stories": ["RETRO-1"], "code": ["A.b"]},
                  {"id": "S2", "name": "Sign", "role": "Signer (system)", "stories": ["RETRO-2", "RETRO-99"]}],
        "junctions": [{"id": "J1", "kind": "or"}], "outcomes": [{"id": "O1", "name": "Signed"}, {"id": "O2", "name": "Failed"}],
        "flows": [{"from": "EVENT", "to": "S1"}, {"from": "S1", "to": "S2"}, {"from": "S2", "to": "J1"},
                  {"from": "J1", "to": "O1", "condition": "signed"}, {"from": "J1", "to": "O2", "condition": "not signed"},
                  {"from": "O1", "to": "S1"}],
        "objects": [{"name": "Contract", "states": ["CREATED"], "access": [{"step": "S2", "kind": "write"}, {"step": "S9"}]}],
        "components": [{"name": "Contract Manager", "serves": ["S1", "S2"]}]}],
        "left_out": ["RETRO-3: health"]}


def test_checks_drop_what_refers_to_nothing_and_never_add():
    data, problems = retro_model.check(sample(), {"RETRO-1", "RETRO-2", "RETRO-3", "RETRO-4"})
    p = data["processes"][0]
    assert p["steps"][1]["stories"] == ["RETRO-2"] and "Signer (system)" in p["roles"]
    assert {"from": "O1", "to": "S1"} not in p["flows"] and len(p["flows"]) == 5
    assert p["objects"][0]["access"] == [{"step": "S2", "kind": "write"}]
    assert any("RETRO-99" in x for x in problems) and any("RETRO-4" in x for x in problems)
    assert not any("RETRO-3" in x for x in problems)   # listed as left out


def test_xml_uses_simpl_process_constructs_with_traceability():
    data, _ = retro_model.check(sample(), {"RETRO-1", "RETRO-2", "RETRO-3"})
    root = ET.fromstring(retro_model.to_xml(data, META))
    kinds = sorted(e.get(XSI) for e in root.find("a:elements", NS))
    assert kinds.count("BusinessProcess") == 3 and kinds.count("BusinessRole") == 2
    assert {"BusinessEvent", "OrJunction", "Outcome", "BusinessObject", "ApplicationComponent"} <= set(kinds)
    rels = {r.get(XSI) for r in root.find("a:relationships", NS)}
    assert {"Triggering", "Flow", "Assignment", "Composition", "Realization", "Access", "Serving"} <= rels
    step = next(e for e in root.find("a:elements", NS) if e.find("a:name", NS) is not None
                and e.find("a:name", NS).text == "Request signing")
    vals = [v.text for v in step.iter("{%s}value" % NS["a"])]
    assert "RETRO-1" in vals and "A.b" in vals and "repo @ abc" in vals
    view = root.find("a:views/a:diagrams/a:view", NS)
    assert view.find("a:name", NS).text.startswith("[SAIL retro]")
    lane = view.find("a:node", NS)
    kid = lane.find("a:node", NS)
    assert int(kid.get("x")) > int(lane.get("x")) and int(kid.get("y")) > int(lane.get("y"))  # absolute coordinates


def test_order_reads_left_to_right():
    data, _ = retro_model.check(sample(), {"RETRO-1", "RETRO-2", "RETRO-3"})
    col = retro_model.order(data["processes"][0])
    assert col["S1"] < col["S2"] < col["J1"]
