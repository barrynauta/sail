"""Tests of the step 10 hand-over from collect_specs.py to collect_stories.py.
Run: python3 -m pytest pipeline/test_collect_specs.py"""
import collect_specs
import collect_stories

KEYS = ["SIMPL-19824", "SIMPL-19829", "SIMPL-19927"]


def parse(args):
    return collect_stories.parser().parse_args(["--out", "x", *args])


def test_requirements_mode_keeps_every_key():
    for source in (None, "requirements"):
        a = parse(collect_specs.stories_args(source, KEYS))
        assert a.keys == KEYS
        assert a.from_requirements == ""   # empty: a fresh shallow clone
        assert not a.jira_fallback


def test_jira_mode_passes_keys_only():
    a = parse(collect_specs.stories_args("jira", KEYS))
    assert a.keys == KEYS
    assert a.from_requirements is None


def test_requirements_then_jira():
    a = parse(collect_specs.stories_args("requirements, jira", KEYS))
    assert a.keys == KEYS
    assert a.from_requirements == ""
    assert a.jira_fallback


def test_unknown_source_stops():
    import pytest
    with pytest.raises(SystemExit):
        collect_specs.stories_args("confluence", KEYS)


def test_bare_flag_would_swallow_the_first_key():
    # the bug of 18 Dec 2026: the first key became the clone folder and its story was lost
    a = parse(["--from-requirements", *KEYS])
    assert a.from_requirements == KEYS[0]
    assert a.keys == KEYS[1:]
