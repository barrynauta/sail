"""Tests of the workflow entry point (pipeline/workflow.py). Run: python3 -m pytest pipeline/test_workflow.py"""
from pathlib import Path

import workflow

F = workflow.load()


def test_every_ready_step_has_its_script():
    for name, flow in F.items():
        for s in flow.get("steps", []):
            assert (workflow.ENGINE / "pipeline" / f"{s['run'][0]}.py").exists(), (name, s["id"])
            assert s.get("model", "script") in workflow.MODEL_NOTE


def test_every_workflow_has_a_known_status_and_purpose():
    for flow in F.values():
        assert flow["status"] in ("ready", "planned", "elsewhere") and flow["purpose"].strip()
        assert ("steps" in flow) == (flow["status"] == "ready")


def test_code_expands_and_component_fills_in():
    s = F["retro-docs"]["steps"][0]
    assert workflow.args_for(s, "cm", [Path("/a"), Path("/b")]) == ["cm", "/a", "/b", "--pass=retro"]


def test_diff_is_skipped_without_stories_and_retro_stops_without_code():
    # 13c (ArchiMate) runs whenever 13a can: it needs only the retro stories.
    flow = F["retro-docs"]
    assert [w for _, w, _ in workflow.plan("retro-docs", flow, None, [Path("/a")], [])] == ["run", "skip", "run"]
    assert [w for _, w, _ in workflow.plan("retro-docs", flow, None, [], ["s.md"])] == ["stop", "run", "run"]
