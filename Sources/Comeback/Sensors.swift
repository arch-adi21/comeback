import AppKit
import EventKit
import CoreLocation
import CoreWLAN
import ApplicationServices
import UserNotifications
import ComebackCore

/// Reads what is on screen, your meetings and your Wi-Fi name. Everything stays on this Mac.
/// Nothing runs until the master switch (SettingsStore.sensingEnabled) is on.
final class SensorHub: NSObject, ObservableObject, CLLocationManagerDelegate {
    @Published var currentApp = ""
    @Published var category: FocusCategory = .neutral
    @Published var meeting: MeetingState = .none
    @Published var network: String?
    @Published var accessibilityOK = false
    @Published var calendarOK = false
    @Published var locationOK = false

    let settings: SettingsStore
    let tracker: FocusTracker
    let rules: RuleStore
    let meetingLog = MeetingLog()
    /// Counts sleep, study and similar tasks from how the Mac is used. Only timestamps and app names are used; nothing is sent anywhere.
    let brain = SmartBrain(presence: PresenceLog(fileURL: PresenceLog.defaultURL()))
    var tasksProvider: (() -> [TodoTask])?
    var onSmart: ((SmartOutput) -> Void)?
    /// Called with attended meeting seconds and the meeting title (only when you opted in to titles).
    var onMeetingTime: ((Double, String?) -> Void)?
    /// What the app decided about the current moment, and why. Shown to you; titles are never stored.
    @Published var judgement: Judgement?
    @Published var suggestion: SuggestedRule?
    @Published var callStatus = MeetingStatus.none
    /// The world the current productive time is earning XP for, if any.
    @Published var creditedWorld: World?
    /// Supplies the active task and world keywords, so the classifier knows what "on task" means right now.
    var contextProvider: (() -> (TaskContext?, [World: Set<String>]))?
    /// Called each sample. Returns the world that was credited, if any.
    var onActivity: ((Judgement, Double, SessionStep) -> World?)?
    private let classifier = ActivityClassifier()
    private let fusion = MeetingFusion()
    private let events = EKEventStore()
    private let location = CLLocationManager()
    /// Today's timed events. Titles are filled only if you opted in.
    @Published private(set) var meetings: [Meeting] = []
    private var lastSample = Date()
    private var fast: Timer?
    private var slow: Timer?

    init(settings: SettingsStore, tracker: FocusTracker, rules: RuleStore) {
        self.settings = settings
        self.tracker = tracker
        self.rules = rules
        super.init()
        location.delegate = self
        NSWorkspace.shared.notificationCenter.addObserver(forName: NSWorkspace.willSleepNotification, object: nil, queue: .main) { [weak self] _ in
            self?.brain.presence.noteSystemSleep(at: Date()); self?.brain.presence.save()
        }
        fast = Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { [weak self] _ in self?.sample() }
        slow = Timer.scheduledTimer(withTimeInterval: 60, repeats: true) { [weak self] _ in self?.refreshContext() }
        fast?.tolerance = 1.0; slow?.tolerance = 10      // let the system batch wake-ups with other work
        if settings.sensingEnabled { askMissingPermissions() }
        refreshContext()
    }

    /// After an update macOS may treat the app as new; ask again for what is still undecided.
    private func askMissingPermissions() {
        if EKEventStore.authorizationStatus(for: .event) == .notDetermined {
            events.requestFullAccessToEvents { [weak self] _, _ in DispatchQueue.main.async { self?.refreshContext() } }
        }
        if location.authorizationStatus == .notDetermined { location.requestWhenInUseAuthorization() }
    }

    /// One button in the UI calls this. It asks for the three permissions it needs.
    func turnOn() {
        settings.sensingEnabled = true
        let opts = [kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true] as CFDictionary
        accessibilityOK = AXIsProcessTrustedWithOptions(opts)
        events.requestFullAccessToEvents { [weak self] granted, _ in
            DispatchQueue.main.async { self?.calendarOK = granted; self?.refreshContext() }
        }
        location.requestWhenInUseAuthorization()
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in }
        refreshContext()
    }

    /// For `--snapshot-panel` only: sample meetings so the layout can be rendered to a picture.
    func loadSampleMeetings(_ m: [Meeting]) { meetings = m; calendarOK = true }

    /// Asks only for Calendar (used by the Meetings card).
    func requestCalendar() {
        events.requestFullAccessToEvents { [weak self] granted, _ in
            DispatchQueue.main.async { self?.calendarOK = granted; self?.refreshContext() }
        }
    }

    /// macOS often applies a new Accessibility grant only to a freshly started copy of the app.
    func relaunch() {
        let cfg = NSWorkspace.OpenConfiguration()
        cfg.createsNewApplicationInstance = true
        NSWorkspace.shared.openApplication(at: Bundle.main.bundleURL, configuration: cfg) { _, _ in
            DispatchQueue.main.async { NSApp.terminate(nil) }
        }
    }

    func turnOff() { settings.sensingEnabled = false; category = .neutral; currentApp = "" }

    func openAccessibilitySettings() {
        // The prompt option registers Comeback in the Accessibility list, then Settings opens next to it.
        let opts = [kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true] as CFDictionary
        accessibilityOK = AXIsProcessTrustedWithOptions(opts)
        NSWorkspace.shared.open(URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")!)
    }

    // MARK: sampling (every 5 s)
    private var tick = 0
    private func sample() {
        // Away from the keyboard for 5+ minutes (and not in a call): look only every 30 s instead of every 5 s.
        tick += 1
        let idleProbe = CGEventSource.secondsSinceLastEventType(.combinedSessionState, eventType: CGEventType(rawValue: ~0)!)
        let slowMode = idleProbe >= 300 && !callStatus.inMeeting
        if slowMode && tick % 6 != 0 { return }
        let now = Date()
        let elapsed = min(now.timeIntervalSince(lastSample), slowMode ? 40 : 10)   // a sleep gap never counts as focus
        lastSample = now
        // Sleep and away detection need only the idle time, so they work with focus sensing off.
        if settings.smartTasks, let tasks = tasksProvider?() {
            onSmart?(brain.tick(now: now, idle: idleProbe, app: nil, titleLower: nil, level: nil, seconds: elapsed, tasks: tasks))
        }
        guard settings.sensingEnabled, let front = NSWorkspace.shared.frontmostApplication else { return }
        accessibilityOK = AXIsProcessTrusted()
        let name = front.localizedName ?? "Unknown"
        if classifier.isIgnored(app: name) { currentApp = ""; return }   // not counted at all
        let title = accessibilityOK ? windowTitle(of: front) : nil
        let idle = CGEventSource.secondsSinceLastEventType(.combinedSessionState, eventType: CGEventType(rawValue: ~0)!)

        // Meetings: your calendar plus real call signals (mic and camera on/off state only).
        // Mic/camera on-off state is an OPTIONAL extra (Settings). Without it, detection still works from calendar + window titles.
        let signals = settings.useCallSignals ? CallSignalsReader.read() : CallSignals()
        let online = MeetingLogic.current(now: now, meetings: meetings)?.isOnline ?? true
        let status = fusion.update(now: now, calendar: meeting, calendarOnline: online, signals: signals,
                                   frontApp: name, title: title, userActive: idle < 20)
        callStatus = status

        let (task, words) = contextProvider?() ?? (nil, [:])
        let ctx = ActivityContext(activeTask: task, worldKeywords: words, inMeeting: status.inMeeting, userRules: rules.rules)
        let j = classifier.judge(app: name, title: title, idleSeconds: idle, context: ctx)
        currentApp = name
        judgement = j
        category = j.category
        // The title is used only here, to judge. Only the app name, level and seconds are stored.
        suggestion = j.kind == .normal ? ActivityClassifier.suggestedRule(app: name, title: title) : nil
        // Study, reading, writing and so on: counted from the app (and window title, used here and thrown away).
        if settings.smartTasks, j.kind == .normal, let tasks = tasksProvider?() {
            onSmart?(brain.tick(now: now, idle: idle, app: name, titleLower: (title ?? "").lowercased(), level: j.level, seconds: elapsed, tasks: tasks))
        }
        let step = tracker.record(app: name, judgement: j, seconds: elapsed, attended: status.attended)
        if status.attended {
            let m = MeetingLogic.current(now: now, meetings: meetings)
            meetingLog.add(key: m?.key ?? "call-\(status.source.rawValue)", seconds: elapsed)
            onMeetingTime?(elapsed, m?.title)
        }
        creditedWorld = onActivity?(j, elapsed, step)
    }

    /// Meeting state from the calendar alone (used by alarms when focus sensing is off).
    var meetingStateFromCalendar: MeetingState { settings.meetingHeadsUp || settings.sensingEnabled ? meeting : .none }

    /// The meeting state the nudges and reminders should obey: your calendar, corrected by what is really happening.
    var effectiveMeeting: MeetingState {
        if callStatus.inMeeting {
            if case .inMeeting = meeting { return meeting }
            return .inMeeting(until: Date().addingTimeInterval(30 * 60))       // an ad-hoc call: assume a while
        }
        if case .inMeeting = meeting { return .none }                          // calendar says meeting, nobody is on a call
        return meeting
    }

    private func windowTitle(of app: NSRunningApplication) -> String? {
        let el = AXUIElementCreateApplication(app.processIdentifier)
        var w: CFTypeRef?
        guard AXUIElementCopyAttributeValue(el, kAXFocusedWindowAttribute as CFString, &w) == .success, let win = w else { return nil }
        var t: CFTypeRef?
        guard AXUIElementCopyAttributeValue(win as! AXUIElement, kAXTitleAttribute as CFString, &t) == .success else { return nil }
        return t as? String
    }

    // MARK: context (every 60 s): meetings, Wi-Fi, permissions
    func refreshContext() {
        guard settings.sensingEnabled || settings.meetingHeadsUp else { return }
        if settings.sensingEnabled {
            accessibilityOK = AXIsProcessTrusted()
            let ls = location.authorizationStatus
            locationOK = (ls == .authorizedAlways || ls == .authorized)
            network = locationOK ? CWWiFiClient.shared().interface()?.ssid() : nil
        }

        let cal = EKEventStore.authorizationStatus(for: .event)
        calendarOK = (cal == .fullAccess)
        if calendarOK {
            let start = Calendar.current.startOfDay(for: Date())
            let end = Calendar.current.date(byAdding: .day, value: 1, to: start)!
            // Read: start, end, and a yes/no for "has a Teams/Zoom/Meet link". Titles only if you turned that on; attendees never.
            let withTitles = settings.meetingTitles
            meetings = events.events(matching: events.predicateForEvents(withStart: start, end: end, calendars: nil))
                .filter { !$0.isAllDay }
                .sorted { $0.startDate < $1.startDate }
                .map { Meeting(start: $0.startDate, end: $0.endDate, isOnline: Self.looksOnline($0), title: withTitles ? $0.title : nil) }
        } else if !meetings.isEmpty { meetings = [] }
        meeting = MeetingLogic.state(now: Date(), meetings: meetings)
    }

    /// Does the event carry a call link? Checked in memory only; the text is discarded immediately.
    private static func looksOnline(_ e: EKEvent) -> Bool {
        let hay = [e.url?.absoluteString, e.location, e.notes].compactMap { $0 }.joined(separator: " ").lowercased()
        return ["teams.microsoft.com", "teams.live.com", "microsoft teams meeting", "zoom.us", "meet.google.com", "webex.com",
                "whereby.com", "gotomeeting", "bluejeans", "chime.aws"].contains { hay.contains($0) }
    }

    func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) { refreshContext() }

    var place: Place { settings.places.place(forNetwork: network) }
}
