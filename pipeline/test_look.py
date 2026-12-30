"""Tests of the look checks: check_tokens.py (NAT-19) and look.py (NAT-20), 30 Dec 2026.
Run: python3 -m pytest pipeline/test_look.py"""
import json
import sys

import pytest

import acceptance
import check_tokens
import look

UI = "import SwiftUI\n"


def kinds(code):
    return [k for _, k, _ in check_tokens.scan(UI + code)]


@pytest.mark.parametrize("code, kind", [
    ("Color(red: 0.9, green: 0.3, blue: 0.2)", "colour"),
    ("NSColor(srgbRed: 1, green: 1, blue: 1, alpha: 1)", "colour"),
    ("Color(white: 0.8)", "colour"),
    ("let sun = c(0xFFC93C)", "colour"),
    ('let sun = hex("#FFC93C")', "colour"),
    ("NSColor.systemRed", "colour"),
    ("Text(a).foregroundStyle(.white)", "colour"),
    (".font(.system(size: 40))", "font size"),
    ("NSFont.boldSystemFont(ofSize: 32)", "font size"),
    ("VStack(alignment: .leading, spacing: 8) {", "spacing"),
    (".padding(12)", "spacing"),
    (".padding(.horizontal, 8)", "spacing"),
    (".padding([.top, .leading], 8)", "spacing"),
    ("RoundedRectangle(cornerRadius: 18, style: .continuous)", "corner radius"),
    ("layer.cornerRadius = 6", "corner radius"),
])
def test_a_literal_look_value_is_found(code, kind):
    assert kinds(code) == [kind]


@pytest.mark.parametrize("code", [
    "Text(a).foregroundStyle(Token.color.accent).padding(Token.space.m)",
    "VStack(spacing: 0) {",
    ".padding(0)",
    ".padding()",
    "// was Color(red: 1, green: 0, blue: 0)",
    "/* .padding(8)\n .padding(8) */",
    'let url = "https://example.org" // .padding(8)',
    "let mask = value & 0xFF",
    "Color(nsColor: Token.surface)",
])
def test_tokens_zero_comments_and_other_numbers_are_not(code):
    assert kinds(code) == []


def test_code_without_a_ui_import_is_not_ui_code():
    assert check_tokens.scan("import Foundation\nlet x = 0xFFC93C\n") == []


def token_run(tmp_path, tokens=True):
    run = tmp_path / "run"
    for rel, text in {"Sources/App/Tokens.swift": UI + "let a = Color(white: 0.5)\n",
                      "Sources/App/Home.swift": UI + "let b = Color(white: 0.5)\n",
                      "Sources/AppTest/Stage.swift": UI + "let c = Color(white: 0.5)\n",
                      "tools/icon.swift": UI + "let d = Color(white: 0.5)\n",
                      "Tests/AppTests/HomeTests.swift": UI + "let e = Color(white: 0.5)\n"}.items():
        f = run / "build/work" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
    if tokens:
        d = run / "build/input/specs/ux/macos"
        d.mkdir(parents=True)
        (d / "tokens.json").write_text("{}")
    return run


def test_only_the_apps_own_ui_code_counts(tmp_path, monkeypatch, capsys):
    run = token_run(tmp_path)
    monkeypatch.setattr(sys, "argv", ["check_tokens.py", "comp", str(run)])
    assert check_tokens.main() == 9
    assert [h["file"] for h in json.loads((run / "report/tokens.json").read_text())["hits"]] == ["Sources/App/Home.swift"]
    assert capsys.readouterr().out.startswith("1 literal look values in 1 of 1 Swift files")


def test_without_a_tokens_file_nothing_is_judged(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["check_tokens.py", "comp", str(token_run(tmp_path, tokens=False))])
    assert check_tokens.main() == 0
    assert "not checked" in capsys.readouterr().out        # acceptance.py reads these words as "not measured"


# ---------- look.py ----------
Image = pytest.importorskip("PIL.Image")


def pic(folder, name, colour=(200, 200, 200), size=(100, 100), dots=0):
    folder.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGB", size, colour)
    for i in range(dots):
        im.putpixel((i % size[0], i // size[0]), (0, 0, 0))
    im.save(folder / name)


@pytest.fixture
def world(tmp_path, monkeypatch):
    comp, run = tmp_path / "comp", tmp_path / "run1"
    comp.mkdir()
    (comp / "build.yaml").write_text("component: comp\n")
    import project
    monkeypatch.setattr(project, "component_dir", lambda name: comp)
    return comp / "look", run / "tests/work/reports/look", run


def results(run):
    return {x["name"]: x["result"] for x in json.loads((run / "report/look.json").read_text())["pictures"]}


def test_before_the_first_approval_nothing_is_judged(world, capsys):
    ref, taken, run = world
    pic(taken, "SF1.idle.light.png")
    assert look.main(["comp", str(run)]) == 0
    assert "not checked: 1 pictures taken, none approved yet" in capsys.readouterr().out


def test_approve_then_compare(world):
    ref, taken, run = world
    for n in ("SF1.idle.light.png", "SF1.idle.dark.png", "SF2.idle.light.png", "SF3.idle.light.png"):
        pic(taken, n)
    assert look.main(["comp", str(run), "approve", "--by", "Designer", "--all"]) == 0
    rec = json.loads((ref / "approvals.json").read_text())["SF1.idle.light.png"]
    assert (rec["by"], rec["run"]) == ("Designer", "run1")
    assert look.main(["comp", str(run)]) == 0

    pic(taken, "SF1.idle.light.png", dots=500)                    # 5 % differs
    pic(taken, "SF1.idle.dark.png", colour=(205, 205, 205))       # a shade: below the channel limit
    (taken / "SF2.idle.light.png").unlink()
    pic(taken, "SF3.idle.light.png", size=(100, 120))
    pic(taken, "SF4.idle.light.png")
    assert look.main(["comp", str(run)]) == 10
    assert results(run) == {"SF1.idle.light.png": "changed", "SF1.idle.dark.png": "same", "SF2.idle.light.png": "missing",
                            "SF3.idle.light.png": "changed", "SF4.idle.light.png": "new"}
    assert (run / "report/look/SF1.idle.light.diff.png").exists()
    assert not (run / "report/look/SF1.idle.dark.diff.png").exists()


def test_a_reference_replaced_without_approval_is_reported(world):
    ref, taken, run = world
    pic(taken, "SF1.idle.light.png")
    look.main(["comp", str(run), "approve", "--by", "Designer", "SF1.idle.light.png"])
    pic(ref, "SF1.idle.light.png", colour=(0, 0, 0))
    pic(taken, "SF1.idle.light.png", colour=(0, 0, 0))
    assert look.main(["comp", str(run)]) == 10
    assert results(run) == {"SF1.idle.light.png": "unapproved"}


def test_only_pictures_of_the_run_can_be_approved(world):
    ref, taken, run = world
    pic(taken, "SF1.idle.light.png")
    with pytest.raises(SystemExit):
        look.main(["comp", str(run), "approve", "--by", "Designer", "SF9.idle.light.png"])


def test_both_checks_are_observed():
    assert {"tokens", "look"} <= set(acceptance.KNOWN)
    assert not {"tokens", "look"} & set(acceptance.DEFAULTS["block"])
