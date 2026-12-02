// TESTING ONLY (Mac smoke run, never shipped): posts a real key press to the app named by bundle ID, through the
// HID event tap — the path a person's keyboard takes. Needs Post Event access (granted by grant-post-event.py).
//   keys <bundle-id> escape | ctrl-cmd-f | return
import AppKit

let args = CommandLine.arguments
guard args.count >= 3 else { print("usage: keys <bundle-id> <key|ax-walk|ax-press label>"); exit(2) }

// ax-press <label>: press an element by its accessible name, as VoiceOver / Voice Control / the Mac Test driver do
// (AXPress, not a mouse click). The app's full accessibility tree is switched on first, as assistive apps do.
if args[2] == "ax-press", args.count == 4 {
    guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: args[1]).first else { print("not running"); exit(1) }
    let root = AXUIElementCreateApplication(app.processIdentifier)
    AXUIElementSetMessagingTimeout(root, 5) // web content answers slowly; the default gives up before it does
    AXUIElementSetAttributeValue(root, "AXManualAccessibility" as CFString, kCFBooleanTrue)
    AXUIElementSetAttributeValue(root, "AXEnhancedUserInterface" as CFString, kCFBooleanTrue)
    usleep(1_500_000)
    let label = args[3]
    var found: AXUIElement?
    var seen = 0
    func str(_ e: AXUIElement, _ a: String) -> String? {
        var v: CFTypeRef?
        return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v as? String : nil
    }
    func walk(_ e: AXUIElement, _ depth: Int) {
        if found != nil || depth > 60 || seen > 30000 { return }
        seen += 1
        let role = str(e, kAXRoleAttribute) ?? ""
        let names = [str(e, kAXTitleAttribute), str(e, kAXDescriptionAttribute), str(e, kAXHelpAttribute), str(e, kAXValueAttribute)].compactMap { $0 }
        if role != "AXStaticText" && names.contains(where: { $0.trimmingCharacters(in: .whitespacesAndNewlines).lowercased() == label.lowercased() }) {
            found = e; print("ax-press target role=\(role)"); return
        }
        var kids: CFTypeRef?
        if AXUIElementCopyAttributeValue(e, kAXChildrenAttribute as CFString, &kids) == .success, let list = kids as? [AXUIElement] {
            for k in list where str(k, kAXRoleAttribute) != "AXMenuBar" { walk(k, depth + 1) }
        }
    }
    walk(root, 0)
    guard let target = found else { print("ax-press: no button named \(label) (\(seen) elements)"); exit(1) }
    let r = AXUIElementPerformAction(target, kAXPressAction as CFString)
    print("ax-press \(label): \(r.rawValue) (\(seen) elements searched)")
    exit(0)
}

// ax-walk: read the app's accessibility tree, as VoiceOver or the Mac Test driver does (makes WebKit build its own).
if args[2] == "ax-walk" {
    guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: args[1]).first else { print("not running"); exit(1) }
    let root = AXUIElementCreateApplication(app.processIdentifier)
    var count = 0, webAreas = 0
    func walk(_ e: AXUIElement, _ depth: Int) {
        if depth > 40 || count > 20000 { return }
        count += 1
        var role: CFTypeRef?
        if AXUIElementCopyAttributeValue(e, kAXRoleAttribute as CFString, &role) == .success, (role as? String) == "AXWebArea" { webAreas += 1 }
        var title: CFTypeRef?
        _ = AXUIElementCopyAttributeValue(e, kAXTitleAttribute as CFString, &title)
        var kids: CFTypeRef?
        if AXUIElementCopyAttributeValue(e, kAXChildrenAttribute as CFString, &kids) == .success, let list = kids as? [AXUIElement] {
            for k in list { walk(k, depth + 1) }
        }
    }
    walk(root, 0)
    print("ax-walk nodes=\(count) webAreas=\(webAreas) trusted=\(AXIsProcessTrusted())")
    exit(0)
}
for app in NSRunningApplication.runningApplications(withBundleIdentifier: args[1]) {
    app.activate(options: [.activateAllWindows])
}
usleep(600_000)
// click-page: a real mouse click 200 pt right of and 60 pt below the middle of the app's window — on the page, as a
// person clicks it (Mac Test: keys died after a click on the page).
if args[2] == "click-page" {
    var point = CGPoint(x: 700, y: 450)
    if let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]],
       let pid = NSRunningApplication.runningApplications(withBundleIdentifier: args[1]).first?.processIdentifier,
       let win = list.first(where: { ($0[kCGWindowOwnerPID as String] as? Int32) == pid && ($0[kCGWindowLayer as String] as? Int) == 0 }),
       let b = win[kCGWindowBounds as String] as? [String: CGFloat] {
        point = CGPoint(x: (b["X"] ?? 0) + (b["Width"] ?? 0) / 2 + 200, y: (b["Y"] ?? 0) + (b["Height"] ?? 0) / 2 + 60)
    }
    let src = CGEventSource(stateID: .hidSystemState)
    for type in [CGEventType.mouseMoved, .leftMouseDown, .leftMouseUp] {
        // No modifier keys on the click, whatever key was posted before it: with Control left over from a ⌃Tab the
        // click is a secondary click and opens the context menu, whose tracking loop then holds the app.
        let e = CGEvent(mouseEventSource: src, mouseType: type, mouseCursorPosition: point, mouseButton: .left)
        e?.flags = []
        if type != .mouseMoved { e?.setIntegerValueField(.mouseEventClickState, value: 1) }
        e?.post(tap: .cghidEventTap)
        usleep(120_000)
    }
    print("clicked page at \(Int(point.x)),\(Int(point.y))")
    exit(0)
}

// right-click-page: a real secondary click on the page (same point as click-page), then the context menu macOS shows
// is read through Accessibility and listed, and Esc closes it.
if args[2] == "right-click-page" {
    var point = CGPoint(x: 700, y: 450)
    let pid = NSRunningApplication.runningApplications(withBundleIdentifier: args[1]).first?.processIdentifier
    if let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]],
       let win = list.first(where: { ($0[kCGWindowOwnerPID as String] as? Int32) == pid && ($0[kCGWindowLayer as String] as? Int) == 0 }),
       let b = win[kCGWindowBounds as String] as? [String: CGFloat] {
        point = CGPoint(x: (b["X"] ?? 0) + (b["Width"] ?? 0) / 2 + 200, y: (b["Y"] ?? 0) + (b["Height"] ?? 0) / 2 + 60)
    }
    let src = CGEventSource(stateID: .hidSystemState)
    for type in [CGEventType.mouseMoved, .rightMouseDown, .rightMouseUp] {
        let e = CGEvent(mouseEventSource: src, mouseType: type, mouseCursorPosition: point, mouseButton: .right)
        e?.flags = []
        if type != .mouseMoved { e?.setIntegerValueField(.mouseEventClickState, value: 1) }
        e?.post(tap: .cghidEventTap)
        usleep(120_000)
    }
    print("right-clicked page at \(Int(point.x)),\(Int(point.y))")
    usleep(1_500_000)
    var items: [String] = []
    if let pid = pid {
        let root = AXUIElementCreateApplication(pid)
        AXUIElementSetMessagingTimeout(root, 3)
        func str(_ e: AXUIElement, _ a: String) -> String? {
            var v: CFTypeRef?
            return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v as? String : nil
        }
        func walk(_ e: AXUIElement, _ depth: Int, _ inMenu: Bool) {
            if depth > 8 { return }
            let role = str(e, kAXRoleAttribute) ?? ""
            if role == "AXMenuBar" { return }
            if inMenu && role == "AXMenuItem" {
                let t = str(e, kAXTitleAttribute) ?? ""
                items.append(t.isEmpty ? "—" : t)
            }
            var kids: CFTypeRef?
            if AXUIElementCopyAttributeValue(e, kAXChildrenAttribute as CFString, &kids) == .success, let list = kids as? [AXUIElement] {
                for k in list { walk(k, depth + 1, inMenu || role == "AXMenu") }
            }
        }
        walk(root, 0, false)
    }
    print("context-menu items=\(items.count): \(items.joined(separator: " | "))")
    // What is on screen now, menu or not (Accessibility may not see a menu the app is still tracking).
    let shot = Process()
    shot.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
    shot.arguments = ["-x", FileManager.default.currentDirectoryPath + "/right-click.png"]
    try? shot.run(); shot.waitUntilExit()
    print("screenshot right-click.png status=\(shot.terminationStatus)")
    let esc = CGEvent(keyboardEventSource: src, virtualKey: 53, keyDown: true)!
    esc.post(tap: .cghidEventTap)
    usleep(60_000)
    CGEvent(keyboardEventSource: src, virtualKey: 53, keyDown: false)!.post(tap: .cghidEventTap)
    print("closed it with Esc")
    exit(0)
}

let keys: [String: (CGKeyCode, CGEventFlags)] = [
    "escape": (53, []),
    "return": (36, []),
    "ctrl-cmd-f": (3, [.maskControl, .maskCommand]),
    "cmd-k": (40, [.maskCommand]),
    "cmd-o": (31, [.maskCommand]),
    "cmd-f": (3, [.maskCommand]),
    "cmd-q": (12, [.maskCommand]),
    "cmd-2": (19, [.maskCommand]),
    "cmd-1": (18, [.maskCommand]),
    "ctrl-tab": (48, [.maskControl]),
    "ctrl-shift-tab": (48, [.maskControl, .maskShift]),
]
guard let (code, flags) = keys[args[2]] else { print("unknown key \(args[2])"); exit(2) }
let src = CGEventSource(stateID: .hidSystemState)
let down = CGEvent(keyboardEventSource: src, virtualKey: code, keyDown: true)!
down.flags = flags
let up = CGEvent(keyboardEventSource: src, virtualKey: code, keyDown: false)!
up.flags = flags
down.post(tap: .cghidEventTap)
usleep(60_000)
up.post(tap: .cghidEventTap)
print("posted \(args[2]) to \(args[1]), trusted=\(AXIsProcessTrusted())")
