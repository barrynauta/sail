"""Tests of the Definition of Done as an input (engine rules DOD-01 to DOD-03, 21 Dec 2026).
Run: python3 -m pytest pipeline/test_dod.py"""
import acceptance
import project


def test_every_sat_has_a_dod_with_known_checks(monkeypatch):
    monkeypatch.setattr(project, "SAT_CHANNELS", None)
    allowed = set(acceptance.KNOWN) | {"all_criteria", "person", "none"}
    for sid in ("dsc", "pna"):
        monkeypatch.setattr(project, "SAT_ID", sid)
        items = project.dod()
        assert items, sid
        assert len({i["id"] for i in items}) == len(items), sid
        for i in items:
            assert i["check"] in allowed, (sid, i)
            assert i["check"] != "person" or i.get("who"), (sid, i)


def test_a_project_list_replaces_the_sats(monkeypatch):
    monkeypatch.setattr(project, "SAT_ID", "dsc")
    monkeypatch.setattr(project, "SAT_CHANNELS", None)
    own = [{"id": "x", "item": "Own item", "check": "person", "who": "me"}]
    monkeypatch.setitem(project.CFG, "dod", own)
    assert project.dod() == own


def test_untested_criteria_count_as_not_met():
    s = {"criteria_live": 210, "criteria_with_a_scenario": 208, "criteria_all_passing": 208}
    rows = acceptance.dod_rows([{"id": "criteria", "item": "All criteria", "check": "all_criteria"}], {}, s)
    assert rows[0][2] is False
    assert "2 have no test" in rows[0][3]


def test_checks_persons_and_unchecked_items_are_mapped():
    res = {"security": (True, "0 new"), "coverage": (None, "own line coverage: not checked")}
    items = [{"id": "a", "item": "No vulnerabilities", "check": "security"},
             {"id": "b", "item": "Coverage", "check": "coverage"},
             {"id": "c", "item": "Accepted", "check": "person", "who": "the product owner"},
             {"id": "d", "item": "Quality gate", "check": "none"}]
    rows = acceptance.dod_rows(items, res, {"criteria_live": 0})
    assert [r[2] for r in rows] == [True, None, "person", "none"]
    assert "the product owner" in rows[2][3]
