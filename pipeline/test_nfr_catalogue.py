"""Tests of the NFR catalogue and its use by the SATs (22 Dec 2026).
Run: python3 -m pytest pipeline/test_nfr_catalogue.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sats"))
import nfr  # noqa: E402
import sat as sats  # noqa: E402


def test_every_sat_states_every_catalogue_item():
    for sid in sats.known():
        s = sats.resolve(sid)          # raises when the NFRs do not follow the catalogue
        ids = {e["id"] for e in s["nfr"]}
        assert ids == set(nfr.catalogue()), sid


def test_a_missing_item_and_an_na_without_reason_are_problems():
    cat = list(nfr.catalogue())
    s = {"id": "x", "nfr": [{"id": i, "applies": "optional", "default": "d", "measure": "test"} for i in cat[1:]]}
    s["nfr"][0] = {"id": cat[1], "applies": "n/a"}
    p = nfr.check(s)
    assert any(cat[0] in x and "not stated" in x for x in p)
    assert any("n/a needs a reason" in x for x in p)


def test_a_channel_cannot_turn_on_what_the_sat_ruled_out():
    cat = list(nfr.catalogue())
    s = {"id": "x", "nfr": [{"id": i, "applies": "optional", "default": "d", "measure": "test"} for i in cat]}
    s["nfr"][0] = {"id": cat[0], "applies": "n/a", "reason": "r"}
    p = nfr.check(s, {"c": {"nfr": [{"id": cat[0], "applies": "required", "default": "d", "measure": "test"}]}})
    assert any("the SAT says n/a" in x for x in p)
