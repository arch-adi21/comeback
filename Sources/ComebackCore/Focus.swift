import Foundation

public enum FocusCategory: String, Codable { case focused, offTask, neutral, idle, meeting }

/// Decides if what is on screen counts as focus. Rules are plain data so they can be tuned later.
public struct FocusClassifier {
    public var focusedApps: [String]
    public var offTaskApps: [String]
    public var offTaskTitleWords: [String]
    public var idleAfter: TimeInterval
    /// Apps that are never counted at all: Comeback itself and macOS system prompts.
    public var ignoredApps: [String]

    public func isIgnored(app: String) -> Bool {
        let a = app.lowercased()
        return ignoredApps.contains(where: { a == $0 })
    }

    public init(
        focusedApps: [String] = ["xcode", "terminal", "iterm", "visual studio code", "code", "cursor", "pycharm",
                                 "intellij", "sublime", "nova", "figma", "blender", "notion", "obsidian",
                                 "preview", "numbers", "keynote", "pages", "claude"],
        offTaskApps: [String] = ["netflix", "spotify", "tiktok", "instagram", "steam", "discord"],
        offTaskTitleWords: [String] = ["youtube", "instagram", "facebook", "reddit", "twitter", "x.com",
                                       "netflix", "tiktok", "twitch", "9gag", "prime video", "hotstar"],
        idleAfter: TimeInterval = 120,
        ignoredApps: [String] = ["comeback", "securityagent", "loginwindow", "usernotificationcenter",
                                 "notification center", "coreservicesuiagent", "control center", "dock", "windowserver"]
    ) {
        self.ignoredApps = ignoredApps
        self.focusedApps = focusedApps; self.offTaskApps = offTaskApps
        self.offTaskTitleWords = offTaskTitleWords; self.idleAfter = idleAfter
    }

    public func classify(app: String, title: String?, idleSeconds: TimeInterval, inMeeting: Bool) -> FocusCategory {
        if idleSeconds >= idleAfter { return .idle }
        let a = app.lowercased()
        // Time in a meeting app during a meeting is work, not distraction.
        if inMeeting && (a.contains("teams") || a.contains("zoom") || a.contains("meet")) { return .focused }
        let t = (title ?? "").lowercased()
        if offTaskTitleWords.contains(where: { t.contains($0) }) { return .offTask }
        if offTaskApps.contains(where: { a == $0 || a.contains($0) }) { return .offTask }
        if focusedApps.contains(where: { a == $0 || a.contains($0) }) { return .focused }
        return .neutral
    }
}

public struct DayStats: Codable, Equatable {
    public var focused: Double = 0
    public var offTask: Double = 0
    public var neutral: Double = 0
    public var idle: Double = 0
    public var meeting: Double = 0
    /// The part of meeting time with evidence you were there. Counts as work in the pulse (never as deep work).
    public var meetingAttended: Double = 0
    /// Only app names and seconds are kept. Window titles are never stored.
    public var perApp: [String: Double] = [:]
    /// Time-weighted sum of Level weights over normal (not idle, not meeting) time. pulse = pulseSum / pulseSeconds.
    public var pulseSum: Double = 0
    public var pulseSeconds: Double = 0
    public var deepSeconds: Double = 0          // time inside uninterrupted productive blocks of 20+ minutes
    public var deepBlocks: Int = 0
    public var longestBlock: Double = 0
    public var switches: Int = 0                // changes of app while working
    public var hourSeconds: [String: Double] = [:]      // "9" -> normal seconds in that hour of day
    public var hourWeighted: [String: Double] = [:]     // "9" -> weighted seconds
    public init() {}

    enum CodingKeys: String, CodingKey {
        case focused, offTask, neutral, idle, meeting, meetingAttended, perApp, pulseSum, pulseSeconds, deepSeconds, deepBlocks, longestBlock, switches, hourSeconds, hourWeighted
    }
    /// Older saved days lack the newer fields; fill them in.
    public init(from d: Decoder) throws {
        let c = try d.container(keyedBy: CodingKeys.self)
        focused = try c.decodeIfPresent(Double.self, forKey: .focused) ?? 0
        offTask = try c.decodeIfPresent(Double.self, forKey: .offTask) ?? 0
        neutral = try c.decodeIfPresent(Double.self, forKey: .neutral) ?? 0
        idle = try c.decodeIfPresent(Double.self, forKey: .idle) ?? 0
        meeting = try c.decodeIfPresent(Double.self, forKey: .meeting) ?? 0
        meetingAttended = try c.decodeIfPresent(Double.self, forKey: .meetingAttended) ?? 0
        perApp = try c.decodeIfPresent([String: Double].self, forKey: .perApp) ?? [:]
        pulseSum = try c.decodeIfPresent(Double.self, forKey: .pulseSum) ?? 0
        pulseSeconds = try c.decodeIfPresent(Double.self, forKey: .pulseSeconds) ?? 0
        deepSeconds = try c.decodeIfPresent(Double.self, forKey: .deepSeconds) ?? 0
        deepBlocks = try c.decodeIfPresent(Int.self, forKey: .deepBlocks) ?? 0
        longestBlock = try c.decodeIfPresent(Double.self, forKey: .longestBlock) ?? 0
        switches = try c.decodeIfPresent(Int.self, forKey: .switches) ?? 0
        hourSeconds = try c.decodeIfPresent([String: Double].self, forKey: .hourSeconds) ?? [:]
        hourWeighted = try c.decodeIfPresent([String: Double].self, forKey: .hourWeighted) ?? [:]
    }

    /// Focused time vs off-task time. Neutral apps (e.g. a plain browser) and idle time are ignored,
    /// so browsing is neither rewarded nor punished. Nil until there is data.
    public var focusRatio: Double? {
        let judged = focused + offTask
        return judged > 0 ? focused / judged : nil
    }

    /// RescueTime-style pulse, 0 to 100: the time-weighted average of the five levels. Needs 5 minutes of data.
    public var pulse: Double? { pulseSeconds >= 300 ? pulseSum / pulseSeconds : nil }
}

/// One uninterrupted stretch of productive work. A short wander (up to `grace`) does not break it.
public struct SessionStep: Equatable {
    public var switched = false
    public var deepAdded: Double = 0
    public var deepReached = false      // true on the sample where the block first reaches the deep-work threshold
    public var blockEnded: Double?      // length of the block that just ended
    public var blockSeconds: Double = 0
}

public final class FocusSessionTracker {
    public var grace: Double = 60                 // my choice: a quick glance away should not end a block
    public var deepThreshold: Double = 20 * 60    // Toggl's rule of thumb: under 20 minutes counts as fragmented
    public private(set) var block = 0.0
    private var gap = 0.0
    private var deepCounted = false
    private var lastApp: String?
    public init() {}

    public func ingest(app: String, level: Level, kind: ActivityKind, seconds: Double) -> SessionStep {
        var step = SessionStep()
        if kind == .normal, !app.isEmpty {
            if let l = lastApp, l != app { step.switched = true }
            lastApp = app
        }
        if kind == .meeting { endBlock(&step); step.blockSeconds = block; return step }
        if kind == .normal && level >= .work {
            let add = seconds + gap
            block += add; gap = 0
            if !deepCounted {
                if block >= deepThreshold { deepCounted = true; step.deepReached = true; step.deepAdded = block }
            } else { step.deepAdded = add }
        } else {
            gap += seconds
            if gap > grace { endBlock(&step) }
        }
        step.blockSeconds = block
        return step
    }

    private func endBlock(_ step: inout SessionStep) {
        if block > 0 { step.blockEnded = block }
        block = 0; gap = 0; deepCounted = false
    }
}

/// Keeps per-day totals on disk, 14 days only. No network.
public final class FocusTracker: ObservableObject {
    @Published public private(set) var days: [String: DayStats] = [:]
    public let sessions = FocusSessionTracker()
    private let fileURL: URL
    private let now: () -> Date
    private let calendar: Calendar
    private let retentionDays = 14
    private var lastSave = Date.distantPast

    public static func defaultURL() -> URL {
        TaskStore.defaultURL().deletingLastPathComponent().appendingPathComponent("focus.json")
    }

    public init(fileURL: URL = FocusTracker.defaultURL(), now: @escaping () -> Date = Date.init, calendar: Calendar = .current) {
        self.fileURL = fileURL; self.now = now; self.calendar = calendar; load()
    }

    static func key(_ d: Date, _ cal: Calendar) -> String {
        let c = cal.dateComponents([.year, .month, .day], from: d)
        return String(format: "%04d-%02d-%02d", c.year ?? 0, c.month ?? 0, c.day ?? 0)
    }

    public var today: DayStats { days[FocusTracker.key(now(), calendar)] ?? DayStats() }

    /// The older, coarser entry point. Kept so existing code and tests still work.
    public func record(app: String, category: FocusCategory, seconds: Double) {
        let level: Level, kind: ActivityKind
        switch category {
        case .focused: level = .work; kind = .normal
        case .offTask: level = .distracting; kind = .normal
        case .neutral: level = .neutral; kind = .normal
        case .idle: level = .neutral; kind = .idle
        case .meeting: level = .work; kind = .meeting
        }
        _ = record(app: app, judgement: Judgement(level: level, kind: kind, reason: ""), seconds: seconds)
    }

    @discardableResult
    public func record(app: String, judgement j: Judgement, seconds: Double, attended: Bool = false) -> SessionStep {
        guard seconds > 0 else { return SessionStep() }
        let t = now()
        let k = FocusTracker.key(t, calendar)
        var d = days[k] ?? DayStats()
        switch j.category {
        case .focused: d.focused += seconds
        case .offTask: d.offTask += seconds
        case .neutral: d.neutral += seconds
        case .idle: d.idle += seconds
        case .meeting: d.meeting += seconds
        }
        if j.kind == .normal {
            d.pulseSum += j.level.weight * seconds
            d.pulseSeconds += seconds
            let h = String(calendar.component(.hour, from: t))
            d.hourSeconds[h, default: 0] += seconds
            d.hourWeighted[h, default: 0] += j.level.weight * seconds
            d.perApp[app, default: 0] += seconds
        }
        if j.kind == .meeting && attended {
            // Attended meetings are work (75), so a day of calls is not scored as an empty day. They never add deep time.
            d.meetingAttended += seconds
            d.pulseSum += Level.work.weight * seconds
            d.pulseSeconds += seconds
            let h = String(calendar.component(.hour, from: t))
            d.hourSeconds[h, default: 0] += seconds
            d.hourWeighted[h, default: 0] += Level.work.weight * seconds
        }
        let step = sessions.ingest(app: app, level: j.level, kind: j.kind, seconds: seconds)
        if step.switched { d.switches += 1 }
        d.deepSeconds += step.deepAdded
        if step.deepReached { d.deepBlocks += 1 }
        d.longestBlock = max(d.longestBlock, step.blockSeconds)
        days[k] = d
        prune()
        if t.timeIntervalSince(lastSave) > 30 { save() }
        return step
    }

    private func prune() {
        guard days.count > retentionDays else { return }
        for k in days.keys.sorted().dropLast(retentionDays) { days.removeValue(forKey: k) }
    }

    public func save() {
        lastSave = now()
        let enc = JSONEncoder(); enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        guard let data = try? enc.encode(days) else { return }
        try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: fileURL, options: [.atomic])
    }

    private func load() {
        guard let data = try? Data(contentsOf: fileURL),
              let d = try? JSONDecoder().decode([String: DayStats].self, from: data) else { return }
        days = d
    }
}
