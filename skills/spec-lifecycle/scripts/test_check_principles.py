"""Tests of the architecture principle checks of check_ids.py (22 Dec 2026).
Run: python3 -m pytest test_check_principles.py"""
import check_ids
from lifecycle_common import Report


def setup(tmp_path, arch_text):
    (tmp_path / "PRINCIPLES.md").write_text("| Id | Group | Name |\n|---|---|---|\n| PRI-01 | Data | A |\n| PRI-02 | Technology | B |\n")
    (tmp_path / "02-architecture").mkdir()
    (tmp_path / "02-architecture/ARCHITECTURE.md").write_text(arch_text)
    return {"root": tmp_path, "folders": {"architecture": "02-architecture"}, "ignore_dirs": []}


def codes(rep):
    return [(x["code"], x["msg"].split(":")[0].split(" ")[0]) for x in rep.items]


def test_unknown_principle_is_an_error_and_unused_one_a_warning(tmp_path):
    cfg = setup(tmp_path, "| AD-01 | x | y | design | PRI-01, PRI-07 | none | R1 |\n")
    rep = Report("t")
    assert check_ids.check_principles(cfg, rep) == 2
    assert ("PR-UNRES", "PRI-07") in codes(rep)
    assert ("PR-UNUSED", "PRI-02") in codes(rep)


def test_no_principles_file_means_no_check(tmp_path):
    cfg = {"root": tmp_path, "folders": {}, "ignore_dirs": []}
    rep = Report("t")
    assert check_ids.check_principles(cfg, rep) == 0 and not rep.items
