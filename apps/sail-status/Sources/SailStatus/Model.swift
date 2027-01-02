import Foundation

/// One run as `./factory status --json` gives it (pipeline/status.py in the SAIL engine).
struct RunStatus: Decodable, Equatable {
    struct Agent: Decodable, Equatable {
        let name: String
        let model: String?
        let cost_usd: Double
        let seconds: Double?
        let share_of_cap: Double?
    }

    struct Step: Decodable, Equatable {
        let name: String
        let status: String
        let seconds: Double?
        let cost_usd: Double
        let agents: [Agent]
        var what: String? = nil
        var expected_seconds: Double? = nil
        var expected_cost_usd: Double? = nil
    }

    struct StillToCome: Decodable, Equatable {
        let steps: Int
        let expected_seconds: Double?
        let expected_cost_usd: Double?
        let judged_by: String?
    }

    struct Finish: Decodable, Equatable {
        let verdict: String?
        let criteria_all_passing: Int?
        let criteria_with_a_scenario: Int?
        let passed: Int?
        let failed: Int?
    }

    let run: String
    let dir: String
    let component: String?
    let state: String
    let wall_seconds: Double?
    let cost_usd: Double
    let cost_from_base_usd: Double
    let paused_after: String?
    let steps: [Step]
    let warnings: [String]
    let finish: Finish
    struct Lifecycle: Decodable, Equatable {
        struct LStep: Decodable, Equatable { let n: Int; let name: String; let status: String; let detail: String }
        struct Phase: Decodable, Equatable { let n: Int; let name: String; let done_when: String }
        let steps: [LStep]
        let phase: Phase?
        let phase_count: Int?
    }

    struct SoFar: Decodable, Equatable { let runs: Int; let cost_usd: Double; let agent_seconds: Double }

    var lifecycle: Lifecycle? = nil
    var component_so_far: SoFar? = nil
    var purpose: String? = nil
    var operator_notes: [String]? = nil
    var still_to_come: StillToCome? = nil
    var continue_with: String? = nil

    /// One plain sentence: where the run is and what comes next (as status.py's detail view says it).
    var sentence: String {
        let cur = steps.first { $0.status == "running" || $0.status == "failed" }
        let next = steps.first { $0.status == "to come" }
        let last = steps.last { $0.status == "done" || $0.status == "from base" }
        var say: String
        switch state {
        case "running":
            if let c = cur { say = "Running \(c.name) for \(Format.duration(c.seconds))" + (c.what.map { ": \($0)" } ?? "") + "." }
            else { say = "Running, between steps." }
        case "paused": say = "Paused after \(paused_after ?? "a step"): waiting for you to read it."
        case "failed": say = "Failed at \(cur?.name ?? "a step")" + (cur?.what.map { ": \($0)" } ?? "") + "."
        case "stopped": say = "Stopped in \(cur?.name ?? "a step"): killed or crashed."
        case "finished": say = "Finished."
        default: say = last.map { "Nothing is running. It stopped after \($0.name)." } ?? "Not started."
        }
        if let n = next, state != "running" { say += " Next: \(n.name)" + (n.what.map { ", \($0)" } ?? "") + "." }
        return say
    }

    /// "SAIL step 6 of 8, Testing · build phase 1 of 5, File manager", or nil without a lifecycle.
    var whereInSail: String? {
        guard let lc = lifecycle else { return nil }
        let active = lc.steps.last { $0.status == "in progress" }
            ?? lc.steps.first { !["approved", "built"].contains($0.status) }
        let count = lc.steps.map(\.n).max() ?? 8   // an older engine reports seven steps
        var line = active.map { "SAIL step \($0.n) of \(count), \($0.name)" } ?? "SAIL steps all approved"
        if let p = lc.phase { line += " · build phase \(p.n) of \(lc.phase_count ?? p.n), \(p.name)" }
        return line
    }

    /// "Still to come: 8 steps, about 6m and 2.74 USD (as in werf-werf-run2)", or nil when nothing follows.
    var stillToComeLine: String? {
        guard let left = still_to_come, left.steps > 0 else { return nil }
        var line = "Still to come: \(left.steps) step\(left.steps == 1 ? "" : "s")"
        if let base = left.judged_by {
            line += ", about \(Format.duration(left.expected_seconds)) and \(Format.usd(left.expected_cost_usd ?? 0)) (as in \(base))"
        }
        return line
    }

    /// The step that is running or failed, else the next one still to come.
    var currentStep: String? {
        steps.first { $0.status == "running" || $0.status == "failed" }?.name
    }

    var nextStep: String? { steps.first { $0.status == "to come" }?.name }
}

enum Format {
    static func duration(_ seconds: Double?) -> String {
        guard let s = seconds.map({ Int($0) }) else { return "" }
        if s < 60 { return "\(s)s" }
        let m = s / 60
        if m < 60 { return "\(m)m" }
        return "\(m / 60)h\(String(format: "%02d", m % 60))m"
    }

    static func usd(_ v: Double) -> String { String(format: "%.2f USD", v) }

    static func mark(_ status: String) -> String {
        switch status {
        case "done": "✓"
        case "from base": "↺"
        case "running": "●"
        case "failed": "✗"
        default: "○"
        }
    }
}

/// What the menu bar shows, decided from the runs alone, so it can be tested without AppKit.
struct BarSummary: Equatable {
    enum Level: Equatable { case quiet, running, attention, problem }
    let title: String
    let level: Level

    static func from(_ runs: [RunStatus]) -> BarSummary {
        let running = runs.filter { $0.state == "running" }
        if let r = running.first {
            let step = r.currentStep.map { " · \($0)" } ?? ""
            let more = running.count > 1 ? " +\(running.count - 1)" : ""
            return BarSummary(title: "\(Format.duration(r.wall_seconds))\(step)\(more)",
                              level: r.warnings.isEmpty ? .running : .attention)
        }
        if runs.contains(where: { $0.state == "paused" }) { return BarSummary(title: "paused", level: .attention) }
        if let latest = runs.first, latest.state == "failed" || latest.state == "stopped" {
            return BarSummary(title: latest.state, level: .problem)
        }
        return BarSummary(title: "", level: .quiet)
    }
}

/// A change worth a notification: a run that was running and now is not.
struct Transition: Equatable {
    let run: String
    let from: String
    let to: String

    static func between(_ old: [RunStatus], _ new: [RunStatus]) -> [Transition] {
        let before = Dictionary(old.map { ($0.run, $0.state) }, uniquingKeysWith: { a, _ in a })
        return new.compactMap { r in
            guard let was = before[r.run], was != r.state else { return nil }
            guard was == "running" || r.state == "running" else { return nil }
            return Transition(run: r.run, from: was, to: r.state)
        }
    }

    var message: String {
        switch to {
        case "running": "started"
        case "finished": "finished"
        case "paused": "paused: waiting for you"
        case "failed": "failed"
        case "stopped": "stopped: killed or crashed"
        default: "stopped (\(to))"
        }
    }
}

/// Runs pipeline/status.py of the engine and decodes its JSON.
struct StatusSource {
    var engine: URL
    var python = "/usr/bin/python3"
    var count = 6

    func load() throws -> [RunStatus] {
        let script = engine.appendingPathComponent("pipeline/status.py")
        guard FileManager.default.fileExists(atPath: script.path) else {
            throw NSError(domain: "SailStatus", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: "SAIL engine not found at \(engine.path)"])
        }
        let p = Process()
        p.executableURL = URL(fileURLWithPath: python)
        p.arguments = [script.path, "--json", "-n", String(count)]
        p.currentDirectoryURL = FileManager.default.homeDirectoryForCurrentUser
        let out = Pipe()
        p.standardOutput = out
        p.standardError = Pipe()
        try p.run()
        let data = out.fileHandleForReading.readDataToEndOfFile()
        p.waitUntilExit()
        guard p.terminationStatus == 0 else {
            throw NSError(domain: "SailStatus", code: 2,
                          userInfo: [NSLocalizedDescriptionKey: "status.py ended with \(p.terminationStatus)"])
        }
        return try JSONDecoder().decode([RunStatus].self, from: data)
    }
}
