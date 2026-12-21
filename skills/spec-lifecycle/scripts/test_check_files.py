"""Tests of check_files.py F-STALE (no stale decisions). Run: python3 -m pytest skills/spec-lifecycle/scripts/test_check_files.py"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_files.py"
HEAD = "| # | Date | From | Decision | Approver |\n|---|---|---|---|---|\n"


def run(tmp_path, rows):
    (tmp_path / "DECISIONS.md").write_text("# Decisions\n\n" + HEAD + rows)
    r = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path), "--json"], capture_output=True, text=True)
    return [f for f in json.loads(r.stdout)["findings"] if f["code"] == "F-STALE"]


def test_pointer_to_a_later_decision_is_stale(tmp_path):
    found = run(tmp_path, "| D1 | 2026-12-19 | chat | Sync through iCloud. **Changed by D29.** | Barry |\n")
    assert len(found) == 1 and "D1" in found[0]["msg"]


def test_rewritten_row_is_fine(tmp_path):
    assert run(tmp_path, "| D1 | 2026-12-19 | chat | Sync through kb-write. *Updated 21 Dec 2026: D29.* | Barry |\n") == []


def test_only_decision_rows_count(tmp_path):
    assert run(tmp_path, "| D1 | 2026-12-19 | chat | Sync. | Barry |\n\nThis note was changed by the carrier.\n") == []


def test_pointer_in_another_column_or_a_standard_is_stale(tmp_path):
    found = run(tmp_path, "| D2 | 2026-12-19 | chat | Sync through kb-write. | Barry; follows: changed by D30 |\n")
    assert len(found) == 1
    (tmp_path / "STANDARDS.md").write_text("| STD-04 | Principle | iCloud folder, replaced by D34 | 2 |\n")
    r = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path), "--json"], capture_output=True, text=True)
    assert any(f["code"] == "F-STALE" and "STD-04" in f["msg"] for f in json.loads(r.stdout)["findings"])
