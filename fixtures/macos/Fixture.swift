import AppKit

final class FixtureController: NSObject, NSApplicationDelegate {
    private var window: NSWindow!
    private let status = NSTextField(labelWithString: "BEFORE")
    private let note = NSTextField()
    private let remember = NSButton(checkboxWithTitle: "Remember state", target: nil, action: nil)
    private var state: [String: Any] = ["note": "", "applied": 0, "remember": false]

    private var stateURL: URL {
        URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent("fixture-state.json")
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 520, height: 300),
            styleMask: [.titled, .closable, .miniaturizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Lab Fixture"
        window.center()
        window.backgroundColor = NSColor(calibratedRed: 0.10, green: 0.17, blue: 0.26, alpha: 1)

        let content = NSView(frame: NSRect(x: 0, y: 0, width: 520, height: 300))
        addLabel("Note", x: 24, y: 240, into: content)

        note.frame = NSRect(x: 24, y: 208, width: 460, height: 26)
        note.setAccessibilityLabel("Note")
        note.setAccessibilityIdentifier("Note")
        note.placeholderString = "Type a note"
        content.addSubview(note)

        remember.frame = NSRect(x: 24, y: 176, width: 220, height: 22)
        remember.setAccessibilityLabel("Remember")
        remember.setAccessibilityIdentifier("Remember")
        content.addSubview(remember)

        let apply = NSButton(title: "Apply", target: self, action: #selector(applyNote))
        apply.frame = NSRect(x: 24, y: 128, width: 110, height: 32)
        apply.bezelStyle = .rounded
        apply.setAccessibilityLabel("Apply")
        apply.setAccessibilityIdentifier("Apply")
        content.addSubview(apply)

        let reset = NSButton(title: "Reset", target: self, action: #selector(resetAll))
        reset.frame = NSRect(x: 146, y: 128, width: 110, height: 32)
        reset.bezelStyle = .rounded
        reset.setAccessibilityLabel("Reset")
        reset.setAccessibilityIdentifier("Reset")
        content.addSubview(reset)

        addLabel("Status", x: 24, y: 92, into: content)
        status.frame = NSRect(x: 24, y: 60, width: 460, height: 24)
        status.textColor = .white
        status.font = .systemFont(ofSize: 16)
        status.setAccessibilityLabel("Status")
        status.setAccessibilityIdentifier("Status")
        content.addSubview(status)

        window.contentView = content
        window.makeKeyAndOrderFront(nil)
        window.makeFirstResponder(note)
        NSApp.activate(ignoringOtherApps: true)

        let ready = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "fixture-ready"
        FileManager.default.createFile(atPath: ready, contents: Data())
    }

    private func addLabel(_ text: String, x: CGFloat, y: CGFloat, into view: NSView) {
        let field = NSTextField(labelWithString: text)
        field.frame = NSRect(x: x, y: y, width: 200, height: 18)
        field.textColor = .white
        view.addSubview(field)
    }

    @objc private func applyNote() {
        let typed = note.stringValue
        let count = (state["applied"] as? Int ?? 0) + 1
        state = ["note": typed, "applied": count, "remember": remember.state == .on]
        status.stringValue = "AFTER: " + (typed.isEmpty ? "no note" : typed)
        if remember.state == .on,
           let data = try? JSONSerialization.data(withJSONObject: state, options: [.prettyPrinted]) {
            try? data.write(to: stateURL)
        }
    }

    @objc private func resetAll() {
        state = ["note": "", "applied": 0, "remember": false]
        note.stringValue = ""
        remember.state = .off
        status.stringValue = "BEFORE"
        try? FileManager.default.removeItem(at: stateURL)
    }
}

let app = NSApplication.shared
let controller = FixtureController()
app.delegate = controller
app.setActivationPolicy(.regular)
app.run()
