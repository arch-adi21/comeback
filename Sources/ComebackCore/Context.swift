import Foundation

public struct Meeting: Equatable, Hashable {
    public var start: Date
    public var end: Date
    /// Only filled when you turn on "Show meeting titles". Never saved to disk.
    public var title: String? = nil
    /// True when the event carries a Teams, Zoom, Meet or Webex link. Only this yes/no is read, never the title or notes.
    public var isOnline: Bool
    public init(start: Date, end: Date, isOnline: Bool = true, title: String? = nil) { self.start = start; self.end = end; self.isOnline = isOnline; self.title = title }
    /// Stable key for "already notified" bookkeeping.
    public var key: String { "\(Int(start.timeIntervalSince1970))-\(Int(end.timeIntervalSince1970))" }
}

public enum MeetingState: Equatable {
    case none
    case inMeeting(until: Date)
    case upcoming(at: Date)   // starts within the warning window
}

public enum MeetingLogic {
    /// The meeting that is on right now, if any.
    public static func current(now: Date, meetings: [Meeting]) -> Meeting? {
        meetings.filter { $0.start <= now && now < $0.end }.max { $0.end < $1.end }
    }

    /// Meetings that start within `lead` seconds from now and have not been announced yet (by `key`).
    public static func headsUp(now: Date, meetings: [Meeting], lead: TimeInterval = 5 * 60, sent: Set<String>) -> [Meeting] {
        meetings.filter { $0.start > now && $0.start.timeIntervalSince(now) <= lead && !sent.contains($0.key) }
                .sorted { $0.start < $1.start }
    }

    /// The longest stretch with no meeting between `from` and `to` (merged, so double-booked time counts once).
    /// Fragmentation matters as much as total meeting hours, so this is the number worth protecting.
    public static func longestFreeStretch(from: Date, to: Date, meetings: [Meeting]) -> TimeInterval {
        guard to > from else { return 0 }
        var cursor = from, best: TimeInterval = 0
        for m in meetings.filter({ $0.end > from && $0.start < to }).sorted(by: { $0.start < $1.start }) {
            if m.start > cursor { best = max(best, m.start.timeIntervalSince(cursor)) }
            cursor = max(cursor, m.end)
        }
        if to > cursor { best = max(best, to.timeIntervalSince(cursor)) }
        return best
    }

    /// `warn` = how early "upcoming" kicks in.
    public static func state(now: Date, meetings: [Meeting], warn: TimeInterval = 10 * 60) -> MeetingState {
        let current = meetings.filter { $0.start <= now && now < $0.end }.map(\.end).max()
        if let until = current { return .inMeeting(until: until) }
        let next = meetings.filter { $0.start > now && $0.start.timeIntervalSince(now) <= warn }.map(\.start).min()
        if let at = next { return .upcoming(at: at) }
        return .none
    }
}

public enum Place: String, Codable { case office, home, unknown }

/// Learns office vs home from the Wi-Fi name with one tap, then remembers it.
public struct PlaceModel: Codable, Equatable {
    public var officeNetworks: Set<String> = []
    public var homeNetworks: Set<String> = []
    public init() {}

    public func place(forNetwork name: String?) -> Place {
        guard let n = name, !n.isEmpty else { return .unknown }
        if officeNetworks.contains(n) { return .office }
        if homeNetworks.contains(n) { return .home }
        return .unknown
    }

    public mutating func mark(network: String, as place: Place) {
        officeNetworks.remove(network); homeNetworks.remove(network)
        switch place {
        case .office: officeNetworks.insert(network)
        case .home: homeNetworks.insert(network)
        case .unknown: break
        }
    }
}

/// Small settings file. `sensing` is the master switch and starts OFF.
public final class SettingsStore: ObservableObject {
    @Published public var sensingEnabled = false { didSet { save() } }
    @Published public var places = PlaceModel() { didSet { save() } }
    @Published public var soundsEnabled = true { didSet { save() } }
    @Published public var openWorldsAtLaunch = true { didSet { save() } }
    /// Notify 5 minutes before a calendar meeting. On by default; only needs the calendar permission.
    @Published public var meetingHeadsUp = true { didSet { save() } }
    /// Show real meeting titles in the list and notification. Off by default: titles are otherwise never read.
    @Published public var meetingTitles = false { didSet { save() } }
    /// Sound and limits for loud (!) and relentless (!!) alarms.
    @Published public var alarm = AlarmPrefs() { didSet { save() } }
    /// Count sleep, study and similar tasks from how the Mac is used (input idle time, and app names when focus sensing is on).
    @Published public var smartTasks = true { didSet { save() } }
    /// Optional: use microphone/camera ON-OFF state to sharpen call detection. Off by default. No audio or video is ever read.
    @Published public var useCallSignals = false { didSet { save() } }
    /// What the hero is called. Yours to change.
    @Published public var heroName = "The Wanderer" { didSet { save() } }
    /// Which avatar the hero is. "legacy/hero" is the original Wanderer (live 3D); others come from the catalog.
    @Published public var heroLook = "legacy/hero" { didSet { save() } }
    /// False until the welcome card has been dismissed. An existing installation counts as welcomed.
    @Published public var welcomed = false { didSet { save() } }
    /// False until the first-run permission setup has been finished or skipped. Existing installs count as done.
    @Published public var setupDone = false { didSet { save() } }
    private let fileURL: URL

    private struct Disk: Codable { var sensingEnabled: Bool; var places: PlaceModel; var soundsEnabled: Bool?; var openWorldsAtLaunch: Bool?; var useCallSignals: Bool?; var heroName: String?; var welcomed: Bool?; var heroLook: String?; var setupDone: Bool?; var meetingHeadsUp: Bool?; var meetingTitles: Bool?; var alarm: AlarmPrefs?; var smartTasks: Bool? }

    public init(fileURL: URL = TaskStore.defaultURL().deletingLastPathComponent().appendingPathComponent("settings.json")) {
        self.fileURL = fileURL
        if let data = try? Data(contentsOf: fileURL), let d = try? JSONDecoder().decode(Disk.self, from: data) {
            sensingEnabled = d.sensingEnabled; places = d.places; soundsEnabled = d.soundsEnabled ?? true; openWorldsAtLaunch = d.openWorldsAtLaunch ?? true; useCallSignals = d.useCallSignals ?? false; heroName = d.heroName ?? "The Wanderer"; welcomed = d.welcomed ?? true; setupDone = d.setupDone ?? true; heroLook = d.heroLook ?? "legacy/hero"; meetingHeadsUp = d.meetingHeadsUp ?? true; meetingTitles = d.meetingTitles ?? false; alarm = d.alarm ?? AlarmPrefs(); smartTasks = d.smartTasks ?? true
        }
    }

    private func save() {
        guard let data = try? JSONEncoder().encode(Disk(sensingEnabled: sensingEnabled, places: places, soundsEnabled: soundsEnabled, openWorldsAtLaunch: openWorldsAtLaunch, useCallSignals: useCallSignals, heroName: heroName, welcomed: welcomed, heroLook: heroLook, setupDone: setupDone, meetingHeadsUp: meetingHeadsUp, meetingTitles: meetingTitles, alarm: alarm, smartTasks: smartTasks)) else { return }
        try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: fileURL, options: [.atomic])
    }
}

// MARK: calls and meetings

public struct CallSignals: Equatable {
    public var mic = false
    public var camera = false
    public init(mic: Bool = false, camera: Bool = false) { self.mic = mic; self.camera = camera }
}

public enum MeetingSource: String, Codable { case none, calendar, adhoc }

public struct MeetingStatus: Equatable {
    public var inMeeting: Bool
    public var source: MeetingSource
    public var note: String
    /// True only when there is evidence you are really there (joined the call, on a call, or an in-person event you did not work through).
    /// A booked online meeting you have not joined yet is "held" for nudges but is NOT attended.
    public var attended: Bool = false
    public static let none = MeetingStatus(inMeeting: false, source: .none, note: "")
}

/// Decides whether you are really in a meeting. It works fully WITHOUT microphone or camera signals; those are an optional
/// extra (a setting, off by default) that only sharpens the edges.
///
/// Baseline rules (no signals):
/// - an online calendar event (Teams/Zoom/Meet link) counts once the meeting app has been in front during that event, and
///   holds until the event ends, because people mute and work while the call runs
/// - an online event you never joined is held for 8 minutes (you may be about to), then counted as normal time
/// - an in-person event (no link) counts as a meeting, unless you work actively through it for 3 minutes
/// - a call that is not on your calendar is recognised from the call window's title, and lingers 3 minutes after it leaves the front
/// Optional signals: a live mic/camera keeps an already-started call going, and makes the end of an ad-hoc call exact.
public final class MeetingFusion {
    public var joinGrace: TimeInterval = 8 * 60
    public var inPersonActiveLimit: TimeInterval = 3 * 60
    public var adHocLinger: TimeInterval = 3 * 60
    private var lastEvidence: Date?
    private var callWindowAt: Date?
    private var meetingAppFrontAt: Date?
    private var calendarSince: Date?
    private var joinedThisEvent = false
    private var activeWorkSeconds: TimeInterval = 0
    private var lastTick: Date?
    public init() {}

    public static func isMeetingApp(_ app: String, title: String?) -> Bool {
        let a = app.lowercased(), t = (title ?? "").lowercased()
        if ["microsoft teams", "teams", "zoom", "webex", "facetime", "google meet", "around"].contains(where: { a.contains($0) }) { return true }
        if Rules.browsers.contains(where: { a.contains($0) }) {
            return t.contains("meet - ") || t.contains("zoom meeting") || t.contains("microsoft teams") || t.contains("meet.google.com")
        }
        return false
    }

    /// A window that looks like a live call, not just the chat or home screen of a meeting app. Titles vary between app
    /// versions, so this is a heuristic.
    public static func isCallWindow(_ app: String, title: String?) -> Bool {
        let a = app.lowercased(), t = (title ?? "").lowercased()
        if a.contains("facetime") { return true }
        if a.contains("zoom") { return t.contains("meeting") || t.contains("webinar") }
        if a.contains("teams") { return t.contains("meeting") || t.contains("call") || t.contains("huddle") }
        if a.contains("webex") { return t.contains("meeting") }
        if Rules.browsers.contains(where: { a.contains($0) }) { return t.contains("meet - ") || t.contains("zoom meeting") || t.contains("meet.google.com") }
        return false
    }

    public func update(now: Date, calendar: MeetingState, calendarOnline: Bool = true, signals: CallSignals = CallSignals(),
                       frontApp: String, title: String?, userActive: Bool = true) -> MeetingStatus {
        let front = MeetingFusion.isMeetingApp(frontApp, title: title)
        let callWin = MeetingFusion.isCallWindow(frontApp, title: title)
        if front { meetingAppFrontAt = now }
        if callWin { callWindowAt = now }
        let recentFront = meetingAppFrontAt.map { now.timeIntervalSince($0) < 180 } ?? false
        let dt = lastTick.map { min(max(now.timeIntervalSince($0), 0), 30) } ?? 0
        lastTick = now

        var calNow = false
        if case .inMeeting = calendar { calNow = true }
        if !calNow { calendarSince = nil; joinedThisEvent = false; activeWorkSeconds = 0 }
        else if calendarSince == nil { calendarSince = now }

        // optional signals: they can start a call only with a meeting app involved, but keep a started call alive
        let signal = signals.camera || signals.mic
        let started = signal && (front || recentFront || calNow)
        let continuing = signal && (lastEvidence.map { now.timeIntervalSince($0) < 90 } ?? false)
        let signalEvidence = started || continuing
        if signalEvidence { lastEvidence = now }

        if calNow {
            if front { joinedThisEvent = true }
            if signalEvidence { joinedThisEvent = true; return MeetingStatus(inMeeting: true, source: .calendar, note: "On a call (calendar meeting)", attended: true) }
            if calendarOnline {
                if joinedThisEvent { return MeetingStatus(inMeeting: true, source: .calendar, note: "Calendar meeting you joined", attended: true) }
                if now.timeIntervalSince(calendarSince ?? now) < joinGrace {
                    return MeetingStatus(inMeeting: true, source: .calendar, note: "Calendar meeting, waiting for you to join")
                }
                return MeetingStatus(inMeeting: false, source: .none, note: "Calendar says meeting, but you did not join: counted as normal time")
            }
            // in person: assume you are there, unless you carry on working actively
            if userActive && !front { activeWorkSeconds += dt } else { activeWorkSeconds = max(0, activeWorkSeconds - dt) }
            if activeWorkSeconds < inPersonActiveLimit { return MeetingStatus(inMeeting: true, source: .calendar, note: "In-person meeting (calendar)", attended: true) }
            return MeetingStatus(inMeeting: false, source: .none, note: "In-person meeting, but you are working: counted as normal time")
        }

        // not on your calendar: a call window in front, or a call that left the front a moment ago
        if let t = callWindowAt, now.timeIntervalSince(t) < adHocLinger {
            return MeetingStatus(inMeeting: true, source: .adhoc, note: "On a call (not on your calendar)", attended: true)
        }
        if signalEvidence { return MeetingStatus(inMeeting: true, source: .adhoc, note: "On a call (mic or camera live)", attended: true) }
        return .none
    }
}

/// The corrections you taught the app. Saved locally in rules.json.
public final class RuleStore: ObservableObject {
    @Published public private(set) var rules: [UserRule] = []
    private let fileURL: URL
    public init(fileURL: URL = TaskStore.defaultURL().deletingLastPathComponent().appendingPathComponent("rules.json")) {
        self.fileURL = fileURL
        if let data = try? Data(contentsOf: fileURL), let r = try? JSONDecoder().decode([UserRule].self, from: data) { rules = r }
    }
    /// A new rule for the same pattern replaces the old one.
    public func teach(_ s: SuggestedRule, level: Level) {
        rules.removeAll { $0.isApp == s.isApp && $0.pattern == s.pattern.lowercased() }
        rules.append(UserRule(isApp: s.isApp, pattern: s.pattern, level: level))
        save()
    }
    public func remove(_ id: UUID) { rules.removeAll { $0.id == id }; save() }
    private func save() {
        guard let data = try? JSONEncoder().encode(rules) else { return }
        try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: fileURL, options: [.atomic])
    }
}
