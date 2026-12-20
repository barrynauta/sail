"""stack_guard: stub restart choice and the stopped-service check (CM run 8, 20 Dec 2026)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import stack_guard  # noqa: E402

UP = {"state": "running", "health": "healthy", "exit_code": 0}


def test_default_stub_services_by_name():
    names = ["contract-manager", "stubs", "wiremock-connector", "postgres"]
    assert stack_guard.stub_services(names) == ["stubs", "wiremock-connector"]


def test_configured_stub_services_win_and_must_exist():
    assert stack_guard.stub_services(["a", "fake-neighbours"], ["fake-neighbours", "missing"]) == ["fake-neighbours"]
    assert stack_guard.stub_services(["stubs"], []) == []


def test_a_service_killed_during_the_suite_is_reported():
    before = {"stubs": UP, "postgres": UP}
    after = {"stubs": {"state": "exited", "health": "", "exit_code": 137}, "postgres": UP}
    assert stack_guard.stopped(before, after) == ["stubs (exited, exit 137: killed, often for memory)"]


def test_a_service_down_before_the_suite_is_not_blamed():
    # store-down: the store is stopped on purpose before the suite starts
    before = {"postgres": {"state": "exited", "health": "", "exit_code": 0}, "app": UP}
    assert stack_guard.stopped(before, {"postgres": before["postgres"], "app": UP}) == []


def test_a_service_that_disappeared_is_reported():
    assert stack_guard.stopped({"stubs": UP}, {}) == ["stubs (gone)"]


def test_ready_needs_health_when_there_is_a_check():
    assert stack_guard.ready(UP)
    assert stack_guard.ready({"state": "running", "health": ""})
    assert not stack_guard.ready({"state": "running", "health": "starting"})
    assert not stack_guard.ready({"state": "exited"})
