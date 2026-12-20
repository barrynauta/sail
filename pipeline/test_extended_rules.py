"""Tests of the extended rules in project.load_rules. Run: python3 -m pytest pipeline/test_extended_rules.py"""
import json

import project


def test_only_approved_extended_rules_count_and_never_replace_frozen_ones(tmp_path, monkeypatch):
    eng, root = tmp_path / "engine", tmp_path / "project"
    (eng / "guidelines").mkdir(parents=True)
    (root / "guidelines").mkdir(parents=True)
    (eng / "guidelines/rules.json").write_text(json.dumps([{"id": "BLG-1", "rule": "engine"}]))
    (root / "guidelines/rules.json").write_text(json.dumps([{"id": "API-38", "rule": "frozen"}]))
    (root / "guidelines/rules-extended-2026-12-19.json").write_text(json.dumps([
        {"id": "API-X01", "rule": "order", "status": "approved"},
        {"id": "API-X09", "rule": "draft", "status": "proposed"},
        {"id": "API-38", "rule": "would replace", "status": "approved"}]))
    monkeypatch.setattr(project, "ENGINE", eng)
    monkeypatch.setattr(project, "ROOT", root)
    monkeypatch.setattr(project, "SAT_ID", "dsc")
    rules = project.load_rules()
    assert set(rules) == {"BLG-1", "API-38", "API-X01"}
    assert rules["API-38"]["rule"] == "frozen"
    assert rules["API-X01"]["origin"] == "project-extended (rules-extended-2026-12-19.json)"


def test_no_extended_file_changes_nothing(tmp_path, monkeypatch):
    (tmp_path / "guidelines").mkdir()
    monkeypatch.setattr(project, "ENGINE", tmp_path / "none")
    monkeypatch.setattr(project, "ROOT", tmp_path)
    monkeypatch.setattr(project, "SAT_ID", "dsc")
    assert project.load_rules() == {}
