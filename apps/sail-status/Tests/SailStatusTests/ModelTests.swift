import Foundation
import Testing
@testable import SailStatus

func run(_ name: String, _ state: String, steps: [(String, String)] = [], warnings: [String] = [],
         wall: Double? = 4320) -> RunStatus {
    RunStatus(run: name, dir: "/tmp/\(name)", component: "c", state: state, wall_seconds: wall, cost_usd: 1,
              cost_from_base_usd: 0, paused_after: nil,
              steps: steps.map { .init(name: $0.0, status: $0.1, seconds: 60, cost_usd: 0, agents: []) },
              warnings: warnings, finish: .init(verdict: nil, criteria_all_passing: nil, criteria_with_a_scenario: nil,
                                                passed: nil, failed: nil))
}

@Test func decodesTheJsonOfStatusPy() throws {
    let json = """
    [{"run": "w-w-r2b", "dir": "/x", "component": "werf", "project": "Werf", "state": "idle", "lock": "",
      "began": null, "wall_seconds": 103, "agent_seconds": 2092, "cost_usd": 57.48, "cost_from_base_usd": 46.0,
      "cap_per_agent_usd": 60, "extends": "w-w-r2", "paused_after": null,
      "steps": [{"name": "repair", "status": "done", "seconds": null, "cost_usd": 57.48,
                 "agents": [{"name": "repair_55op", "model": "default", "cost_usd": 57.48, "seconds": 2092,
                             "error": false, "share_of_cap": 0.96}]}],
      "warnings": ["repair: 57.48 USD, approved at most 20 USD"], "finish": {}}]
    """
    let runs = try JSONDecoder().decode([RunStatus].self, from: Data(json.utf8))
    #expect(runs[0].steps[0].agents[0].share_of_cap == 0.96)
    #expect(runs[0].warnings.count == 1)
}

@Test func barShowsTheRunningRunItsStepAndTime() {
    let b = BarSummary.from([run("a", "running", steps: [("write", "done"), ("suite", "running")]), run("b", "finished")])
    #expect(b == BarSummary(title: "1h12m · suite", level: .running))
}

@Test func barTurnsOrangeOnWarningsOrAPauseAndRedOnFailure() {
    #expect(BarSummary.from([run("a", "running", warnings: ["x"])]).level == .attention)
    #expect(BarSummary.from([run("a", "paused")]) == BarSummary(title: "paused", level: .attention))
    #expect(BarSummary.from([run("a", "failed")]).level == .problem)
    #expect(BarSummary.from([run("a", "finished")]) == BarSummary(title: "", level: .quiet))
}

@Test func notifiesOnlyWhenARunStartsOrStopsRunning() {
    let t = Transition.between([run("a", "running"), run("b", "idle")], [run("a", "paused"), run("b", "finished")])
    #expect(t == [Transition(run: "a", from: "running", to: "paused")])
    #expect(t[0].message == "paused: waiting for you")
    #expect(Transition.between([], [run("a", "running")]).isEmpty)
}

@Test func durations() {
    #expect(Format.duration(45) == "45s")
    #expect(Format.duration(600) == "10m")
    #expect(Format.duration(4320) == "1h12m")
    #expect(Format.duration(nil) == "")
}

@Test func sentenceAndStillToComeFromTheNewFields() throws {
    let json = """
    [{"run": "w-r2b", "dir": "/x", "component": "werf", "state": "idle", "wall_seconds": 103, "cost_usd": 57.48,
      "cost_from_base_usd": 46.0, "paused_after": null, "warnings": [], "finish": {},
      "purpose": "run 2 = the app", "operator_notes": ["repair: operator: O1 to O5"],
      "continue_with": "./factory run werf run2b --from ui",
      "still_to_come": {"steps": 2, "expected_seconds": 7680, "expected_cost_usd": 3.64, "judged_by": "w-r2"},
      "steps": [{"name": "suite", "status": "done", "seconds": 98, "cost_usd": 0, "agents": [], "what": "the suite"},
                {"name": "ui", "status": "to come", "seconds": null, "cost_usd": 0, "agents": [],
                 "what": "an agent writes the UI tests", "expected_seconds": 7680, "expected_cost_usd": 3.64}]}]
    """
    let r = try JSONDecoder().decode([RunStatus].self, from: Data(json.utf8))[0]
    #expect(r.sentence == "Nothing is running. It stopped after suite. Next: ui, an agent writes the UI tests.")
    #expect(r.stillToComeLine == "Still to come: 2 steps, about 2h08m and 3.64 USD (as in w-r2)")
    #expect(run("a", "running", steps: [("suite", "running")]).sentence == "Running suite for 1m.")
}

@Test func whereInSailNamesTheActiveStepAndThePhase() throws {
    let json = """
    [{"run": "w-r2b", "dir": "/x", "component": "werf", "state": "running", "wall_seconds": 60, "cost_usd": 1,
      "cost_from_base_usd": 0, "paused_after": null, "warnings": [], "finish": {}, "steps": [],
      "lifecycle": {"steps": [{"n": 4, "name": "UX and UI", "status": "approved", "detail": ""},
                              {"n": 5, "name": "Code", "status": "in a run", "detail": "w-r2b"},
                              {"n": 6, "name": "Testing", "status": "in progress", "detail": "w-r2b, step rerun"},
                              {"n": 7, "name": "Documentation", "status": "not started", "detail": ""},
                              {"n": 8, "name": "Deployment", "status": "not started", "detail": ""}],
                    "phase": {"n": 1, "name": "File manager", "done_when": "used for a day"}, "phase_count": 5},
      "component_so_far": {"runs": 3, "cost_usd": 193.51, "agent_seconds": 30600}}]
    """
    let r = try JSONDecoder().decode([RunStatus].self, from: Data(json.utf8))[0]
    #expect(r.whereInSail == "SAIL step 6 of 8, Testing · build phase 1 of 5, File manager")
}
