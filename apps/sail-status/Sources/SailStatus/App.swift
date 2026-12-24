import AppKit
import ServiceManagement
import UserNotifications

/// SAIL Status: a menu bar view of the SAIL runs. Reads `status.py --json` every few seconds; never changes a run.
@main
@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
    private var runs: [RunStatus] = []
    private var lastError: String?
    private var timer: Timer?
    private var source: StatusSource {
        let path = UserDefaults.standard.string(forKey: "enginePath")
            ?? FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("src/spec-factory").path
        return StatusSource(engine: URL(fileURLWithPath: (path as NSString).expandingTildeInPath))
    }

    static func main() {
        let app = NSApplication.shared
        let delegate = AppDelegate()
        app.delegate = delegate
        app.setActivationPolicy(.accessory)
        app.run()
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        item.button?.toolTip = "SAIL runs"
        let menu = NSMenu()
        menu.autoenablesItems = false
        menu.delegate = self
        item.menu = menu
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in }
        refresh()
        schedule()
    }

    private func schedule() {
        timer?.invalidate()
        let running = runs.contains { $0.state == "running" }
        timer = Timer.scheduledTimer(withTimeInterval: running ? 5 : 30, repeats: false) { [weak self] _ in
            Task { @MainActor in
                self?.refresh()
                self?.schedule()
            }
        }
    }

    private func refresh() {
        let src = source
        Task.detached {
            let result = Result { try src.load() }
            await MainActor.run { self.apply(result) }
        }
    }

    private func apply(_ result: Result<[RunStatus], Error>) {
        switch result {
        case .success(let new):
            for t in Transition.between(runs, new) { notify(t) }
            runs = new
            lastError = nil
        case .failure(let e):
            lastError = e.localizedDescription
        }
        drawButton()
    }

    private func drawButton() {
        guard let button = item.button else { return }
        let bar = BarSummary.from(runs)
        let image = NSImage(systemSymbolName: "sailboat", accessibilityDescription: "SAIL")
            ?? NSImage(systemSymbolName: "circle.dashed", accessibilityDescription: "SAIL")
        let colour: NSColor? = switch bar.level {
        case .quiet: nil
        case .running: .controlAccentColor
        case .attention: .systemOrange
        case .problem: .systemRed
        }
        if let colour, let image {
            let config = NSImage.SymbolConfiguration(paletteColors: [colour])
            button.image = image.withSymbolConfiguration(config)
        } else {
            image?.isTemplate = true
            button.image = image
        }
        button.imagePosition = .imageLeading
        button.title = lastError != nil ? " !" : (bar.title.isEmpty ? "" : " " + bar.title)
        button.setAccessibilityLabel("SAIL: " + (bar.title.isEmpty ? "no run going" : bar.title))
    }

    // The menu is built when it opens, from the latest data.
    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.removeAllItems()
        if let lastError {
            menu.addItem(disabled("⚠ \(lastError)"))
            menu.addItem(.separator())
        }
        if runs.isEmpty && lastError == nil { menu.addItem(disabled("No runs found")) }
        for r in runs { menu.addItem(runItem(r)) }
        menu.addItem(.separator())
        menu.addItem(action("Watch in Terminal", #selector(watchInTerminal), key: "t"))
        menu.addItem(action("Refresh now", #selector(refreshNow), key: "r"))
        let login = action("Open at Login", #selector(toggleLogin), key: "")
        login.state = SMAppService.mainApp.status == .enabled ? .on : .off
        menu.addItem(login)
        menu.addItem(.separator())
        menu.addItem(action("Quit SAIL Status", #selector(NSApplication.terminate(_:)), key: "q"))
    }

    private func runItem(_ r: RunStatus) -> NSMenuItem {
        var where_ = r.currentStep ?? (r.state == "finished" ? "" : r.nextStep.map { "next \($0)" } ?? "")
        if r.state == "paused", let p = r.paused_after { where_ = "after \(p)" }
        let warn = r.warnings.isEmpty ? "" : "  ⚠"
        let title = "\(r.run)   \(r.state)\(where_.isEmpty ? "" : " · " + where_)   "
            + "\(Format.duration(r.wall_seconds))   \(Format.usd(r.cost_usd))\(warn)"
        let it = NSMenuItem(title: title, action: nil, keyEquivalent: "")
        let sub = NSMenu()
        sub.autoenablesItems = false
        if let w = r.whereInSail { sub.addItem(info(w, bold: true)) }
        if let p = r.purpose { sub.addItem(info(p, dim: true)) }
        for n in r.operator_notes ?? [] { sub.addItem(info("This run: \(n)", dim: true)) }
        sub.addItem(info(r.sentence, bold: true))
        if let left = r.stillToComeLine { sub.addItem(info(left)) }
        if let lc = r.lifecycle {
            sub.addItem(.separator())
            for st in lc.steps {
                let mark = ["approved": "✓", "built": "✓", "in progress": "●", "in a run": "●",
                            "in validation": "◐", "draft": "◐"][st.status] ?? "○"
                sub.addItem(info("\(mark)  \(st.n) \(st.name)   \(st.status)\(st.detail.isEmpty ? "" : " (\(st.detail))")"))
            }
            if let p = lc.phase { sub.addItem(info("Phase \(p.n) is done when: \(p.done_when)")) }
            if let so = r.component_so_far, let c = r.component {
                sub.addItem(info("\(c) so far: \(so.runs) runs, \(Format.duration(so.agent_seconds)) of agents, \(Format.usd(so.cost_usd))"))
            }
        }
        if let cmd = r.continue_with, ["idle", "paused", "failed", "stopped"].contains(r.state) {
            let copy = NSMenuItem(title: "Copy: \(cmd)", action: #selector(copyText(_:)), keyEquivalent: "")
            copy.target = self
            copy.representedObject = cmd
            sub.addItem(copy)
        }
        sub.addItem(.separator())
        for s in r.steps {
            var line = "\(Format.mark(s.status))  \(s.name)"
            if s.status == "to come" {
                if let e = s.expected_seconds { line += "   ~\(Format.duration(e))" }
                if let c = s.expected_cost_usd, c > 0 { line += "   ~\(Format.usd(c))" }
                if let w = s.what { line += "   \(w)" }
            } else {
                if let d = s.seconds { line += "   \(Format.duration(d))" }
                if s.cost_usd > 0 { line += "   \(Format.usd(s.cost_usd))" }
                if s.status == "from base" { line += "   (from base)" }
            }
            sub.addItem(s.status == "to come" || s.status == "from base" ? info(line, dim: true) : info(line))
        }
        if r.cost_from_base_usd > 0 { sub.addItem(disabled("Carried from the base run: \(Format.usd(r.cost_from_base_usd))")) }
        if let total = r.finish.criteria_with_a_scenario {
            sub.addItem(.separator())
            let verdict = r.finish.verdict.map { "\($0), " } ?? ""
            sub.addItem(info("\(verdict)criteria \(r.finish.criteria_all_passing ?? 0) of \(total) passing"))
        }
        if !r.warnings.isEmpty {
            sub.addItem(.separator())
            for w in r.warnings { sub.addItem(info("⚠ \(w)")) }
        }
        sub.addItem(.separator())
        sub.addItem(open("Open Run Folder", r.dir))
        let report = (r.dir as NSString).appendingPathComponent("report/REPORT.md")
        if FileManager.default.fileExists(atPath: report) { sub.addItem(open("Open Report", report)) }
        let log = (r.dir as NSString).appendingPathComponent("report/RUNLOG.md")
        if FileManager.default.fileExists(atPath: log) { sub.addItem(open("Open Run Log", log)) }
        it.submenu = sub
        return it
    }

    /// A line to read: enabled so it is drawn in the normal text colour, but it does nothing.
    private func info(_ title: String, bold: Bool = false, dim: Bool = false) -> NSMenuItem {
        let it = NSMenuItem(title: title, action: nil, keyEquivalent: "")
        it.isEnabled = true
        let font = bold ? NSFont.menuFont(ofSize: 0).withWeight(.semibold) : NSFont.menuFont(ofSize: 0)
        it.attributedTitle = NSAttributedString(string: title, attributes: [
            .font: font, .foregroundColor: dim ? NSColor.secondaryLabelColor : NSColor.labelColor])
        return it
    }

    private func disabled(_ title: String) -> NSMenuItem {
        let it = NSMenuItem(title: title, action: nil, keyEquivalent: "")
        it.isEnabled = false
        return it
    }

    private func action(_ title: String, _ sel: Selector, key: String) -> NSMenuItem {
        let it = NSMenuItem(title: title, action: sel, keyEquivalent: key)
        it.target = sel == #selector(NSApplication.terminate(_:)) ? NSApp : self
        return it
    }

    private func open(_ title: String, _ path: String) -> NSMenuItem {
        let it = NSMenuItem(title: title, action: #selector(openPath(_:)), keyEquivalent: "")
        it.target = self
        it.representedObject = path
        return it
    }

    @objc private func openPath(_ sender: NSMenuItem) {
        if let p = sender.representedObject as? String { NSWorkspace.shared.open(URL(fileURLWithPath: p)) }
    }

    @objc private func refreshNow() { refresh() }

    @objc private func copyText(_ sender: NSMenuItem) {
        guard let text = sender.representedObject as? String else { return }
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(text, forType: .string)
    }

    @objc private func watchInTerminal() {
        let script = source.engine.appendingPathComponent("pipeline/status.py").path
        let target = runs.first { $0.state == "running" }?.run ?? ""
        let cmd = "/usr/bin/python3 '\(script)' \(target) --watch"
        let file = FileManager.default.temporaryDirectory.appendingPathComponent("sail-status-watch.command")
        try? "#!/bin/zsh\ncd ~\n\(cmd)\n".write(to: file, atomically: true, encoding: .utf8)
        try? FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: file.path)
        NSWorkspace.shared.open(file)
    }

    @objc private func toggleLogin() {
        do {
            if SMAppService.mainApp.status == .enabled { try SMAppService.mainApp.unregister() }
            else { try SMAppService.mainApp.register() }
        } catch {
            lastError = "Open at Login: \(error.localizedDescription)"
            drawButton()
        }
    }

    private func notify(_ t: Transition) {
        let c = UNMutableNotificationContent()
        c.title = "SAIL: \(t.run)"
        c.body = t.message
        if t.to == "failed" || t.to == "stopped" || t.to == "paused" { c.sound = .default }
        UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: UUID().uuidString, content: c,
                                                                     trigger: nil))
    }
}

extension NSFont {
    func withWeight(_ weight: NSFont.Weight) -> NSFont {
        NSFont.systemFont(ofSize: pointSize, weight: weight)
    }
}
