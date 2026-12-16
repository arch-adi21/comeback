import SwiftUI
import ComebackCore

/// `Comeback --snapshot-panel out.png [tab] [tasks]` renders the menu-bar panel with sample data to a picture and exits.
/// Used to check the layout without a screen. Run it with COMEBACK_DATA_DIR pointing at an empty folder.
@MainActor
enum PanelSnapshot {
    static func run(args: [String], store: TaskStore, hub: SensorHub, reminders: ReminderStore, game: GameStore, worlds: WorldStore,
                    bar: QuickBar, nudges: NudgeCenter, startup: StartupState) {
        guard let i = args.firstIndex(of: "--snapshot-panel"), i + 1 < args.count else { return }
        let out = args[i + 1]
        let tab = args.count > i + 2 ? (PanelTab(rawValue: args[i + 2]) ?? .meetings) : .meetings
        let nTasks = args.count > i + 3 ? (Int(args[i + 3]) ?? 1) : 1
        let samples = ["Sleep @today 11pm /every day", "Study for the exam @today 6pm", "drink water @today 5pm", "Call the bank @fri"]
        for line in samples.prefix(nTasks) { _ = QuickRunner.run(QuickParser.parse(line), tasks: store, reminders: reminders, worlds: worlds) }
        let cal = Calendar.current, day = cal.startOfDay(for: Date())
        func at(_ h: Double) -> Date { day.addingTimeInterval(h * 3600) }
        hub.loadSampleMeetings([
            Meeting(start: at(10), end: at(10.75), isOnline: true, title: "Sprint planning"),
            Meeting(start: at(14), end: at(14.5), isOnline: true, title: "Wellpath - Additional Clarifications"),
            Meeting(start: at(16.5), end: at(17), isOnline: false, title: "1:1 with the team lead")])
        reminders.enablePreset("water")
        reminders.add(ReminderItem(title: "wake up", schedule: .at(minute: 7 * 60), symbol: "alarm.waves.left.and.right.fill", alarm: .relentless))
        SmartCenter.shared.store = store; SmartCenter.shared.brain = hub.brain
        if let sleep = store.tasks.first(where: { $0.smart?.kind == .sleep }) {
            SmartCenter.shared.apply(SmartOutput(pending: [
                SmartPending(taskID: sleep.id, kind: .sleepAsk, title: "Did you sleep?", detail: "No use of this Mac 11:42 PM \u{2013} 7:05 AM, 7h 23m. Your Mac stayed on but untouched.", minutes: 443)]))
        }
        let view = PopoverView(initialTab: tab)
            .environmentObject(store).environmentObject(hub).environmentObject(hub.settings).environmentObject(hub.tracker)
            .environmentObject(nudges).environmentObject(reminders).environmentObject(bar).environmentObject(game)
            .environmentObject(worlds).environmentObject(startup)
            .background(Color(white: 0.2)).environment(\.colorScheme, .dark)
        _ = NSApplication.shared
        let host = NSHostingView(rootView: view)
        let size = host.fittingSize
        let win = NSWindow(contentRect: NSRect(origin: .zero, size: size), styleMask: [.borderless], backing: .buffered, defer: false)
        win.appearance = NSAppearance(named: .darkAqua)
        win.contentView = host
        win.setFrameOrigin(NSPoint(x: -5000, y: -5000))          // off screen
        win.orderFront(nil)
        host.layoutSubtreeIfNeeded()
        RunLoop.current.run(until: Date().addingTimeInterval(1.0))   // let SwiftUI finish its first pass
        let size2 = host.fittingSize                                   // the fitted lists have measured themselves by now
        win.setContentSize(size2); host.frame = NSRect(origin: .zero, size: size2); host.layoutSubtreeIfNeeded()
        RunLoop.current.run(until: Date().addingTimeInterval(0.6))
        if let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds) {
            host.cacheDisplay(in: host.bounds, to: rep)
            if let png = rep.representation(using: .png, properties: [:]) {
                try? png.write(to: URL(fileURLWithPath: out)); print("wrote \(out) \(Int(size2.width))x\(Int(size2.height))")
            }
        }
        exit(0)
    }
}
