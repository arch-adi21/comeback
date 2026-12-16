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
    /// The bell button: how loud this one should be. Resets after each add so nothing shouts by accident.
    @Published var alarm: AlarmLevel = .off { didSet { refresh() } }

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
        let p = withAlarm(QuickParser.parse(line))
        if line.trimmingCharacters(in: .whitespaces).isEmpty { preview = ""; previewIsError = false; return }
        preview = p.summary()
        if case .task(let t) = p, let hint = SmartCatalog.hint(forTitle: t.title) { preview += "  \u{00B7}  " + hint }
        if case .invalid = p { previewIsError = true } else { previewIsError = false }
    }

    /// Applies the bell button to a parsed task or reminder (a typed ! or !! wins if it is louder).
    private func withAlarm(_ p: ParsedInput) -> ParsedInput {
        guard alarm != .off else { return p }
        switch p {
        case .task(var t):
            t.alarm = max(t.alarm, alarm)
            if t.due == nil && t.recurrence == nil { return .invalid("An alarm needs a time: add @7am or @in 30m") }
            return .task(t)
        case .reminder(var r): r.alarm = max(r.alarm, alarm); return .reminder(r)
        default: return p
        }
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
        let parsed = withAlarm(QuickParser.parse(line))
        let fb = QuickRunner.run(parsed, tasks: tasks, reminders: reminders, worlds: worlds)
        if let e = fb.effect { apply(e) }
        if fb.ok, case .reminder = parsed { nudges.askNotificationsIfNeeded() }
        let keep = line
        if fb.ok { line = ""; alarm = .off } else { line = keep }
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
        case .goingToSleep: hub.brain.markBedtime(now: Date())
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
        // Alarms must also work with focus sensing off, so the meeting state is read even then (it only comes from your calendar).
        let alarmMeeting = hub.settings.sensingEnabled ? meeting : hub.meetingStateFromCalendar
        for f in engine.tick(now: now, items: reminders.items, meeting: alarmMeeting, place: place, away: away) {
            deliverReminder(f)
        }
        notifyDueTasks(now: now, meeting: alarmMeeting, place: place, away: away)
    }

    private func sound(_ c: UNMutableNotificationContent) { if hub.settings.soundsEnabled { c.sound = .default } }

    private func deliverReminder(_ f: ReminderFire) {
        if f.alarm != .off {
            AlarmCenter.shared.ring(id: f.id.uuidString, title: f.title, level: f.alarm, onDone: { [weak self] in self?.engine.acknowledge(f.id) })
            if f.isOneOff { DispatchQueue.main.async { self.reminders.remove(f.id) } }
            return
        }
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
        var inMeeting = false
        if case .inMeeting = meeting { inMeeting = true }
        let cal = Calendar.current
        for t in tasks.openTasks where !notifiedTasks.contains(t.id) {
            // Same rule as reminders: a loud alarm waits for meetings, a relentless one waits for nothing.
            if (inMeeting && t.alarm != .relentless) || (away && t.alarm == .off) { continue }
            guard let at = t.remindAt(calendar: cal), now >= at, now.timeIntervalSince(at) < 3600 else { continue }
            if (t.place == .office && place == .home) || (t.place == .home && place == .office) { continue }
            notifiedTasks.insert(t.id)
            if t.alarm != .off {
                let id = t.id
                AlarmCenter.shared.ring(id: id.uuidString, title: t.title, level: t.alarm,
                                        onStart: { [weak self] in self?.tasks.start(id) },
                                        onDone: nil)
                continue
            }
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
