import Foundation

public enum NudgeLevel: Int, Comparable {
    case none = 0, pulse, banner, fullScreen
    public static func < (a: NudgeLevel, b: NudgeLevel) -> Bool { a.rawValue < b.rawValue }
}

public struct NudgeConfig {
    public var firstAfter: TimeInterval = 10 * 60        // continuous off-task before the first nudge
    public var bannerAfterPulse: TimeInterval = 5 * 60
    public var fullScreenAfterPulse: TimeInterval = 15 * 60
    public var dailyCap = 10                              // nudge sequences per day
    public var snooze: TimeInterval = 15 * 60
    public var meetingSnooze: TimeInterval = 60 * 60
    public var allowFullScreen = true
    public init() {}
}

/// Pure logic for the escalation ladder. It never touches the screen; the app layer reacts to what it returns.
/// Rules: silent in meetings, silent with no open tasks, silent while snoozed, capped per day,
/// never full-screen right before a meeting, and every step is escapable.
public final class NudgeEngine {
    public private(set) var level: NudgeLevel = .none
    public private(set) var sequencesToday = 0
    private var cfg: NudgeConfig
    private var offTaskSince: Date?
    private var pulseAt: Date?
    private var snoozedUntil: Date = .distantPast
    private var dayKey = ""
    private let cal: Calendar

    public init(config: NudgeConfig = NudgeConfig(), calendar: Calendar = .current) {
        self.cfg = config; self.cal = calendar
    }

    /// Call every few seconds. Returns the new level only at the moment it goes UP (fire once per step).
    @discardableResult
    public func tick(now: Date, category: FocusCategory, meeting: MeetingState, hasOpenTasks: Bool) -> NudgeLevel? {
        rollDay(now)
        if now < snoozedUntil || !hasOpenTasks { reset(); return nil }
        if case .inMeeting = meeting { reset(); return nil }

        switch category {
        case .offTask:
            if offTaskSince == nil { offTaskSince = now }
        case .focused, .idle, .meeting:
            reset(); return nil           // working again, in a meeting, or away from the desk
        case .neutral:
            break                          // neither starts nor stops a streak
        }
        guard let since = offTaskSince else { return nil }

        var target = level
        if level == .none {
            if now.timeIntervalSince(since) >= cfg.firstAfter, sequencesToday < cfg.dailyCap {
                sequencesToday += 1
                pulseAt = now
                target = .pulse
            }
        } else if let p = pulseAt {
            let since = now.timeIntervalSince(p)
            if since >= cfg.fullScreenAfterPulse, cfg.allowFullScreen {
                if case .upcoming = meeting { target = max(level, .banner) } else { target = .fullScreen }
            } else if since >= cfg.bannerAfterPulse {
                target = max(level, .banner)
            }
        }
        if target > level { level = target; return target }
        return nil
    }

    /// "Start 2 min" or any started task: the sequence ends, nothing is held against you.
    public func userStarted() { reset() }

    public func snooze(now: Date) { snoozedUntil = now.addingTimeInterval(cfg.snooze); reset() }
    /// Quiet for a while (from the /pause command).
    public func pause(now: Date, minutes: Int) { snoozedUntil = now.addingTimeInterval(Double(max(1, minutes)) * 60); reset() }
    public func resume() { snoozedUntil = .distantPast }
    public func snoozeForMeeting(now: Date) { snoozedUntil = now.addingTimeInterval(cfg.meetingSnooze); reset() }

    private func reset() { level = .none; offTaskSince = nil; pulseAt = nil }

    private func rollDay(_ now: Date) {
        let c = cal.dateComponents([.year, .month, .day], from: now)
        let k = "\(c.year ?? 0)-\(c.month ?? 0)-\(c.day ?? 0)"
        if k != dayKey { dayKey = k; sequencesToday = 0 }
    }
}
