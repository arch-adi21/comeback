import SwiftUI
import UserNotifications
import ComebackCore

/// The quick bar: parses what you type, shows suggestions and a live preview, and runs it on Enter.
final class QuickBar: ObservableObject {
    @Published var line = "" { didSet { refresh() } }
    @Published var suggestions: [Suggestion] = []
    @Published var selected = 0
    @Published var preview = ""
    @Published var previewIsError = false
    @Published var feedback: QuickFeedback?

    private let tasks: TaskStore
    private let reminders: ReminderStore
    private let worlds: WorldStore
    private let hub: SensorHub
    private let nudges: NudgeCenter
    private var clearTimer: Timer?

    init(tasks: TaskStore, reminders: ReminderStore, worlds: WorldStore, hub: SensorHub, nudges: NudgeCenter) {
        self.tasks = tasks; self.reminders = reminders; self.worlds = worlds; self.hub = hub; self.nudges = nudges
    }

    private func refresh() {
        suggestions = QuickSuggest.suggestions(for: line)
        selected = 0
        feedback = nil
        let p = QuickParser.parse(line)
        if line.trimmingCharacters(in: .whitespaces).isEmpty { preview = ""; previewIsError = false; return }
        preview = p.summary()
        if case .invalid = p { previewIsError = true } else { previewIsError = false }
    }

    func move(_ d: Int) {
        guard !suggestions.isEmpty else { return }
        selected = (selected + d + min(6, suggestions.count)) % min(6, suggestions.count)
    }

    @discardableResult
    func acceptSelected() -> Bool {
        guard suggestions.indices.contains(selected) else { return false }
        accept(suggestions[selected]); return true
    }

    func accept(_ s: Suggestion) { line = QuickSuggest.apply(s, to: line) }

    func submit() {
        // Enter with a suggestion list open and an unfinished symbol completes it instead of submitting.
        if let last = line.split(separator: " ", omittingEmptySubsequences: false).last, !last.isEmpty,
           "#@/".contains(last.first!), !suggestions.isEmpty,
           !suggestions.contains(where: { $0.insert == String(last).lowercased() }) {
            _ = acceptSelected(); return
        }
        let parsed = QuickParser.parse(line)
        let fb = QuickRunner.run(parsed, tasks: tasks, reminders: reminders, worlds: worlds)
        if let e = fb.effect { apply(e) }
        if fb.ok, case .reminder = parsed { nudges.askNotificationsIfNeeded() }
        let keep = line
        if fb.ok { line = "" } else { line = keep }
        feedback = fb
        clearTimer?.invalidate()
        clearTimer = Timer.scheduledTimer(withTimeInterval: 5, repeats: false) { [weak self] _ in self?.feedback = nil }
    }

    private func apply(_ e: SideEffect) {
        switch e {
        case .pauseNudges(let m), .snoozeNudges(let m): nudges.pause(minutes: m)
        case .resumeNudges: nudges.resume()
        case .sensing(let on): if on { hub.turnOn() } else { hub.turnOff() }
        case .openWorlds: WorldsWindowController.shared.show()
        }
    }
}

/// Fires reminders and due-task notifications. Quiet in meetings, patient when you are away.
final class ReminderCenter {
    private let engine = ReminderEngine()
    private let reminders: ReminderStore
    private let tasks: TaskStore
    private let hub: SensorHub
    private let nudges: NudgeCenter
    private var timer: Timer?
    private var notifiedTasks = Set<UUID>()
    private var lastDay = ""

    init(reminders: ReminderStore, tasks: TaskStore, hub: SensorHub, nudges: NudgeCenter) {
        self.reminders = reminders; self.tasks = tasks; self.hub = hub; self.nudges = nudges
        // Anything already more than an hour overdue at launch is not announced: no flood after a restart.
        let cal = Calendar.current
        for t in tasks.tasks where !t.isDone {
            if let at = t.remindAt(calendar: cal), Date().timeIntervalSince(at) > 3600 { notifiedTasks.insert(t.id) }
        }
        tasks.rollForward()
        nudges.externalHandler = { [weak self] r in self?.handle(r) }
        timer = Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { [weak self] _ in self?.tick() }
        timer?.tolerance = 2
    }

    private func tick() {
        let now = Date(), cal = Calendar.current
        let day = cal.startOfDay(for: now).description
        if day != lastDay { lastDay = day; tasks.rollForward() }

        let sensing = hub.settings.sensingEnabled
        let meeting = sensing ? hub.effectiveMeeting : MeetingState.none
        let place = sensing ? hub.place : Place.unknown
        let away = sensing && hub.category == .idle
        for f in engine.tick(now: now, items: reminders.items, meeting: meeting, place: place, away: away) {
            deliverReminder(f)
        }
        notifyDueTasks(now: now, meeting: meeting, place: place, away: away)
    }

    private func sound(_ c: UNMutableNotificationContent) { if hub.settings.soundsEnabled { c.sound = .default } }

    private func deliverReminder(_ f: ReminderFire) {
        let c = UNMutableNotificationContent()
        c.title = f.isRepeat ? "Still there?" : "Reminder"
        c.body = f.title
        c.categoryIdentifier = "REMINDER"
        c.userInfo = ["rid": f.id.uuidString]
        sound(c)
        UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: UUID().uuidString, content: c, trigger: nil))
        if f.isOneOff { DispatchQueue.main.async { self.reminders.remove(f.id) } }   // one-time reminders clean up after themselves
    }

    private func notifyDueTasks(now: Date, meeting: MeetingState, place: Place, away: Bool) {
        if case .inMeeting = meeting { return }
        if away { return }
        let cal = Calendar.current
        for t in tasks.openTasks where !notifiedTasks.contains(t.id) {
            guard let at = t.remindAt(calendar: cal), now >= at, now.timeIntervalSince(at) < 3600 else { continue }
            if (t.place == .office && place == .home) || (t.place == .home && place == .office) { continue }
            notifiedTasks.insert(t.id)
            let c = UNMutableNotificationContent()
            c.title = "Due now"
            c.body = "\u{201C}\(t.title)\u{201D}. Tiny first step: \(t.tinyStep)"
            c.categoryIdentifier = "TASKDUE"
            c.userInfo = ["tid": t.id.uuidString]
            sound(c)
            UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: UUID().uuidString, content: c, trigger: nil))
        }
    }

    private func handle(_ r: UNNotificationResponse) {
        let info = r.notification.request.content.userInfo
        switch r.actionIdentifier {
        case "REM_DONE": if let s = info["rid"] as? String, let id = UUID(uuidString: s) { engine.acknowledge(id) }
        case "REM_SNOOZE": if let s = info["rid"] as? String, let id = UUID(uuidString: s) { engine.snooze(id, now: Date(), minutes: 10) }
        case "TASK_START": if let s = info["tid"] as? String, let id = UUID(uuidString: s) { tasks.start(id) }
        default: break
        }
    }
}
