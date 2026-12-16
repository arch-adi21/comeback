import Foundation

public struct DayXP: Identifiable, Equatable {
    public var date: Date          // start of that day
    public var world: World
    public var amount: Int
    public var id: String { "\(date.timeIntervalSince1970)-\(world.rawValue)" }
}

public struct FocusTrend: Equatable {
    public var todayRatio: Double?
    public var averageRatio: Double?       // average of earlier days that had data
    public var bestDay: Date?
    public var bestRatio: Double?
}

/// Everything the Insights panel shows, computed from data you already have. Pure and tested.
public enum Insights {
    public static func startOfDay(_ d: Date, _ cal: Calendar) -> Date { cal.startOfDay(for: d) }

    /// XP earned per day per world for the last `days` days (oldest first). Days with nothing are omitted.
    public static func xpByDay(events: [XPEvent], days: Int = 7, now: Date, calendar cal: Calendar = .current) -> [DayXP] {
        let today = cal.startOfDay(for: now)
        guard let first = cal.date(byAdding: .day, value: -(days - 1), to: today) else { return [] }
        var sums: [Date: [World: Int]] = [:]
        for e in events where e.amount > 0 {
            let d = cal.startOfDay(for: e.date)
            if d >= first && d <= today { sums[d, default: [:]][e.world, default: 0] += e.amount }
        }
        return sums.keys.sorted().flatMap { d in
            (sums[d] ?? [:]).sorted { $0.key.id < $1.key.id }.map { DayXP(date: d, world: $0.key, amount: $0.value) }   // includes archived worlds
        }
    }

    /// Wins (starts and finishes) per day for the last `days` days, oldest first. Always `days` long.
    public static func winsByDay(events: [XPEvent], days: Int = 14, now: Date, calendar cal: Calendar = .current) -> [Int] {
        let today = cal.startOfDay(for: now)
        var out = [Int](repeating: 0, count: days)
        for e in events where e.isWin {
            let d = cal.startOfDay(for: e.date)
            if let diff = cal.dateComponents([.day], from: d, to: today).day, diff >= 0, diff < days { out[days - 1 - diff] += 1 }
        }
        return out
    }

    public static func winsThisWeek(events: [XPEvent], now: Date, calendar: Calendar = .current) -> Int {
        var cal = calendar; cal.firstWeekday = 2; cal.minimumDaysInFirstWeek = 4
        guard let week = cal.dateInterval(of: .weekOfYear, for: now) else { return 0 }
        return events.filter { $0.isWin && week.contains($0.date) }.count
    }

    public static func focusTrend(days: [String: DayStats], now: Date, calendar cal: Calendar = .current) -> FocusTrend {
        let todayKey = FocusTracker.key(now, cal)
        let today = days[todayKey]?.focusRatio
        let earlier = days.filter { $0.key != todayKey }.compactMap { k, v in v.focusRatio.map { (k, $0) } }
        let avg = earlier.isEmpty ? nil : earlier.map(\.1).reduce(0, +) / Double(earlier.count)
        let best = earlier.max { $0.1 < $1.1 }
        var bestDate: Date?
        if let b = best {
            let f = DateFormatter(); f.calendar = cal; f.timeZone = cal.timeZone; f.dateFormat = "yyyy-MM-dd"
            bestDate = f.date(from: b.0)
        }
        return FocusTrend(todayRatio: today, averageRatio: avg, bestDay: bestDate, bestRatio: best?.1)
    }

    /// The biggest-time apps today, longest first.
    public static func topApps(_ d: DayStats, count: Int = 4) -> [(name: String, seconds: Double)] {
        d.perApp.sorted { $0.value > $1.value }.prefix(count).map { ($0.key, $0.value) }
    }

    /// One sentence that tells you what is worth doing next. Rules run in priority order.
    public static func nextStep(tasks: [TodoTask], lastActivity: [World: Date], winsThisWeek: Int,
                                now: Date, calendar cal: Calendar = .current) -> String {
        let open = tasks.filter { !$0.isDone }
        if let boss = open.first(where: { $0.isBoss }) {
            let h = Int(BossHealth.fraction(of: boss) * 100)
            return boss.startedAt == nil
                ? "Boss \u{201C}\(boss.title)\u{201D} is at \(h)%. Start it for 2 minutes to land a hit."
                : "Boss \u{201C}\(boss.title)\u{201D} is at \(h)%. Every focused minute weakens it."
        }
        if let t = open.first(where: { $0.startedAt != nil }) {
            return "You already started \u{201C}\(t.title)\u{201D}. Two more minutes, or finish it?"
        }
        if winsThisWeek < 3 {
            let need = 3 - winsThisWeek
            return "\(need) more win\(need == 1 ? "" : "s") this week keeps your flame burning."
        }
        // a world you have used before that has gone quiet (the default catch-all world never nags)
        let fallback = WorldCatalog.shared.fallback
        if let quiet = WorldCatalog.shared.active.map({ World(id: $0.id) }).first(where: { w in
            w != fallback && (lastActivity[w].map { now.timeIntervalSince($0) > 3 * 86400 } ?? false)
        }) {
            return "\(quiet.title) is resting. One tiny task wakes it."
        }
        if open.isEmpty { return "Nothing open. Add one thing, for example: fix login #atlas @tomorrow." }
        return "You are in good shape. Pick the smallest open task and start it."
    }
}

// MARK: focus score
/// The daily score and its parts, so the number is never a black box.
public struct FocusSummary: Equatable {
    public var pulse: Double?                // 0...100, time-weighted average of the five levels (RescueTime-style)
    public var depth: Double                 // 0...100, deep-work minutes against a 2 hour goal
    public var continuity: Double            // 0...100, fewer app switches per hour is better
    public var score: Double?                // 0.5 pulse + 0.3 depth + 0.2 continuity
    public var deepMinutes: Int
    public var longestBlockMinutes: Int
    public var switchesPerHour: Double?
    public var meetingMinutes: Int
    public var attendedMinutes: Int
    public var workMinutes: Int              // normal time at work level or better
}

public struct ScoreTrend: Equatable {
    public var today: Double?
    public var average: Double?              // average of earlier days that had a score
    public var bestDay: Date?
    public var bestScore: Double?
}

public struct BestWindow: Equatable {
    public var startHour: Int                // a two-hour window: startHour ..< startHour + 2
    public var pulse: Double
    public var minutes: Int
}

public extension Insights {
    static let deepGoalSeconds = 2 * 3600.0       // a common "two hours of deep work" aim; a goal, not a proven target

    static func focusSummary(_ d: DayStats) -> FocusSummary {
        let depth = min(d.deepSeconds / deepGoalSeconds, 1) * 100
        let hours = d.pulseSeconds / 3600
        let spm: Double? = d.pulseSeconds >= 600 ? Double(d.switches) / hours : nil
        let continuity = spm.map { (1 - min($0 / 60, 1)) * 100 } ?? 50           // unknown until 10 minutes of data
        let score = d.pulse.map { ($0 * 0.5 + depth * 0.3 + continuity * 0.2).rounded() }
        return FocusSummary(pulse: d.pulse.map { $0.rounded() }, depth: depth.rounded(), continuity: continuity.rounded(), score: score,
                            deepMinutes: Int(d.deepSeconds / 60), longestBlockMinutes: Int(d.longestBlock / 60),
                            switchesPerHour: spm.map { ($0 * 10).rounded() / 10 }, meetingMinutes: Int(d.meeting / 60), attendedMinutes: Int(d.meetingAttended / 60),
                            workMinutes: Int(d.focused / 60))
    }

    static func scoreTrend(days: [String: DayStats], now: Date, calendar cal: Calendar = .current) -> ScoreTrend {
        let todayKey = FocusTracker.key(now, cal)
        let today = days[todayKey].map { focusSummary($0).score } ?? nil
        let earlier = days.filter { $0.key != todayKey }.compactMap { k, v in focusSummary(v).score.map { (k, $0) } }
        let avg = earlier.isEmpty ? nil : earlier.map(\.1).reduce(0, +) / Double(earlier.count)
        let best = earlier.max { $0.1 < $1.1 }
        var bestDate: Date?
        if let b = best {
            let f = DateFormatter(); f.calendar = cal; f.timeZone = cal.timeZone; f.dateFormat = "yyyy-MM-dd"
            bestDate = f.date(from: b.0)
        }
        return ScoreTrend(today: today, average: avg, bestDay: bestDate, bestScore: best?.1)
    }

    /// The two-hour stretch of the day where your time has scored best across the saved days (needs 20 minutes in the window).
    static func bestWindow(days: [String: DayStats]) -> BestWindow? {
        var secs = [Double](repeating: 0, count: 24), weighted = [Double](repeating: 0, count: 24)
        for d in days.values {
            for (h, v) in d.hourSeconds { if let i = Int(h), (0..<24).contains(i) { secs[i] += v } }
            for (h, v) in d.hourWeighted { if let i = Int(h), (0..<24).contains(i) { weighted[i] += v } }
        }
        var best: BestWindow?
        for h in 0..<23 {
            let s = secs[h] + secs[h + 1]
            guard s >= 20 * 60 else { continue }
            let p = (weighted[h] + weighted[h + 1]) / s
            let better = best.map { p > $0.pulse + 0.0001 || (abs(p - $0.pulse) < 0.0001 && Int(s / 60) > $0.minutes) } ?? true
            if better { best = BestWindow(startHour: h, pulse: p, minutes: Int(s / 60)) }
        }
        return best
    }

    /// Hours of day (0...23) with their average pulse, for a small chart. Hours with under 5 minutes are skipped.
    static func hourlyPulse(days: [String: DayStats]) -> [(hour: Int, pulse: Double)] {
        var secs = [Double](repeating: 0, count: 24), weighted = [Double](repeating: 0, count: 24)
        for d in days.values {
            for (h, v) in d.hourSeconds { if let i = Int(h), (0..<24).contains(i) { secs[i] += v } }
            for (h, v) in d.hourWeighted { if let i = Int(h), (0..<24).contains(i) { weighted[i] += v } }
        }
        return (0..<24).compactMap { secs[$0] >= 300 ? ($0, weighted[$0] / secs[$0]) : nil }
    }
}
