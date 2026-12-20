"""Tests of the rule packs (guidelines/packs.yaml, rule_packs.py) and their use in project.load_rules.
Run: python3 -m pytest pipeline/test_rule_packs.py"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "guidelines"))
import project  # noqa: E402
import rule_packs  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sats"))

ENGINE_RULES = json.loads((Path(__file__).resolve().parent.parent / "guidelines/rules.json").read_text(encoding="utf-8"))


def test_every_engine_rule_has_exactly_one_known_pack():
    cfg = rule_packs.load_packs()
    for r in ENGINE_RULES:
        assert r["pack"] in cfg["packs"], r["id"]
        assert rule_packs.pack_of(r["id"], cfg) == r["pack"], r["id"]


def test_no_choice_keeps_every_rule():
    kept, rep = rule_packs.select(ENGINE_RULES)
    assert len(kept) == len(ENGINE_RULES)
    assert rep["packs"] == ["core", "services"]


def test_core_only_drops_service_rules_and_the_moved_ones():
    kept, _ = rule_packs.select(ENGINE_RULES, ["core"])
    ids = {r["id"] for r in kept}
    assert "DDD-01" in ids and "OWT-A05" in ids and "NFR-01" in ids
    assert not any(i.split("-")[0] in {"MACH", "MSV", "OWA", "SOA", "BLG"} for i in ids)
    assert not ids & {"NFR-07", "NFR-11", "OWT-A07"}


def test_exclusions_need_a_known_id_and_a_reason():
    kept, rep = rule_packs.select(ENGINE_RULES, ["core"], {"NFR-09": "coverage set by the project's own rule"})
    assert "NFR-09" not in {r["id"] for r in kept}
    assert rep["excluded"] == {"NFR-09": "coverage set by the project's own rule"}
    with pytest.raises(ValueError, match="need a reason"):
        rule_packs.select(ENGINE_RULES, ["core"], {"NFR-09": " "})
    with pytest.raises(ValueError, match="not engine rules"):
        rule_packs.select(ENGINE_RULES, ["core"], {"XYZ-1": "typo"})
    with pytest.raises(ValueError, match="unknown rule pack"):
        rule_packs.select(ENGINE_RULES, ["native-app"])


def test_load_rules_follows_project_yaml_and_never_filters_project_rules(tmp_path, monkeypatch):
    eng, root = tmp_path / "engine", tmp_path / "project"
    (eng / "guidelines").mkdir(parents=True)
    (root / "guidelines").mkdir(parents=True)
    (eng / "guidelines/rules.json").write_text(json.dumps([{"id": "BLG-x", "rule": "rest"}, {"id": "DDD-01", "rule": "term"},
                                                          {"id": "NFR-11", "rule": "container"}]))
    (root / "guidelines/rules.json").write_text(json.dumps([{"id": "APP-01", "rule": "own"}]))
    monkeypatch.setattr(project, "ENGINE", eng)
    monkeypatch.setattr(project, "ROOT", root)
    monkeypatch.setattr(project, "SAT_ID", "dsc")
    monkeypatch.setattr(project, "RULE_PACKS", None)
    assert set(project.load_rules()) == {"BLG-x", "DDD-01", "NFR-11", "APP-01"}
    monkeypatch.setattr(project, "RULE_PACKS", ["core"])
    assert set(project.load_rules()) == {"DDD-01", "APP-01"}


def test_a_project_without_a_sat_stops_with_a_message(tmp_path, monkeypatch):
    (tmp_path / "engine/guidelines").mkdir(parents=True)
    (tmp_path / "engine/guidelines/rules.json").write_text(json.dumps([{"id": "DDD-01", "rule": "term"}]))
    monkeypatch.setattr(project, "ENGINE", tmp_path / "engine")
    monkeypatch.setattr(project, "ROOT", tmp_path)
    monkeypatch.setattr(project, "SAT_ID", None)
    monkeypatch.setattr(project, "RULE_PACKS", None)
    with pytest.raises(SystemExit, match="names no SAT"):
        project.load_rules()


def test_the_sat_gives_the_rule_packs_and_checks_its_channels(monkeypatch):
    monkeypatch.setattr(project, "SAT_ID", "dsc")
    monkeypatch.setattr(project, "SAT_CHANNELS", None)
    s = project.sat()
    assert s["rule_packs"] == ["core", "services"] and s["channels"] == ["web"]
    monkeypatch.setattr(project, "SAT_CHANNELS", ["macos"])
    with pytest.raises(SystemExit, match="not part of SAT dsc"):
        project.sat()
    monkeypatch.setattr(project, "SAT_ID", "nope")
    with pytest.raises(SystemExit, match="unknown SAT"):
        project.sat()


def test_personal_app_sat_takes_core_and_its_own_native_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(project, "ROOT", tmp_path)
    monkeypatch.setattr(project, "SAT_ID", "pna")
    monkeypatch.setattr(project, "SAT_CHANNELS", ["macos", "cli"])
    monkeypatch.setattr(project, "RULE_PACKS", None)
    rules = project.load_rules()
    assert "NAT-06" in rules and rules["NAT-06"]["origin"] == "sat (pna)"
    assert "DDD-01" in rules and "NFR-01" in rules
    assert not any(i.split("-")[0] in {"MACH", "MSV", "OWA", "SOA", "BLG"} for i in rules)
    assert "NFR-11" not in rules


def test_every_sat_resolves_and_names_only_existing_files():
    import sat as sats
    for sid in sats.known():
        s = sats.resolve(sid)
        assert s["channels"], sid
