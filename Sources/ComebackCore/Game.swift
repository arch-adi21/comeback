import Foundation

public struct XPRules {
    public static let start = 10
    public static let finish = 15
    public static let focusMinute = 1
    public static let comeback = 50
    public static let comebackAfterDays = 2
    public static let bossMultiplier = 3
    public static let deepWorkBonus = 10            // one finished 20+ minute block
    public static let deepWorkBonusesPerDay = 3
    public static let meetingMinutesPerXP = 2         // my choice: sitting in a call is real work but passive, so half the focus rate
    public static let meetingXPCapPerDay = 45         // about 90 attended minutes pay; more still counts as time
    public static let attendedThreshold = 5 * 60.0    // seconds before a meeting counts as "attended"
    public static let focusXPCapPerWorldPerDay = 120  // so grinding one world all day stops paying (about 2 hours)
}

public enum XPReason: String, Codable { case start, finish, focus, comeback, deepWork, meeting }

public struct XPEvent: Codable, Equatable {
    public var date: Date
    public var world: World
    public var amount: Int
    public var reason: XPReason
    public var isWin: Bool { reason == .start || reason == .finish }
}

public struct WorldProgress: Equatable {
    public var xp: Int
    public var level: Int
    /// 0...1 progress toward the next level.
    public var fraction: Double
    public var xpToNext: Int
}

public enum Levels {
    /// Cumulative XP needed to reach level L. A gentle curve so 50+ levels stay reachable:
    /// level 2 at 40 XP, level 10 at 792, level 25 at 4,272, level 50 at 16,072, level 100 at 62,172.
    public static func xpNeeded(forLevel l: Int) -> Int { l <= 1 ? 0 : 40 * (l - 1) + 6 * (l - 1) * (l - 2) }

    public static func progress(xp: Int) -> WorldProgress {
        var l = 1
        while l < 1000 && xpNeeded(forLevel: l + 1) <= xp { l += 1 }
        let lo = xpNeeded(forLevel: l), hi = xpNeeded(forLevel: l + 1)
        return WorldProgress(xp: xp, level: l, fraction: Double(xp - lo) / Double(hi - lo), xpToNext: hi - xp)
    }

    /// The five visual stages of a look begin at these levels.
    public static let stageLevels = [1, 5, 12, 25, 40]

    /// Which of the five pictures to show: 1 ... 5.
    public static func stage(forLevel l: Int) -> Int { max(1, stageLevels.filter { $0 <= l }.count) }

    public static let stageNames = ["Awakening", "Gilded", "Ascendant", "Radiant", "Legendary"]
    public static func stageName(_ stage: Int) -> String { stageNames[min(max(stage, 1), 5) - 1] }

    /// A title that changes every 5 levels, so progress always has a name.
    public static let ranks = ["Newcomer", "Seeker", "Apprentice", "Adept", "Keeper", "Warden", "Champion", "Sage", "Archon", "Ascendant", "Mythic"]
    public static func rank(forLevel l: Int) -> String { ranks[min(max(l, 1) / 5, ranks.count - 1)] }

    /// Prestige stars: one at level 50, then one more every 10 levels.
    public static func stars(forLevel l: Int) -> Int { l >= 50 ? (l - 50) / 10 + 1 : 0 }
}

/// How scary the boss still looks. Starting weakens it, focus weakens it more, finishing defeats it. Never goes below 0.
public enum BossHealth {
    public static func fraction(of t: TodoTask) -> Double {
        if t.isDone { return 0 }
        var h = 1.0
        if t.startedAt != nil { h -= 0.3 }
        h -= min(0.6, (t.focusSeconds / 60) * 0.02)
        return max(0.1, h)
    }
}

public struct StreakInfo: Equatable {
    public var weeks: Int
    public var freezes: Int
}

public enum WeeklyStreak {
    public static let winsNeeded = 3
    public static let weeksPerFreeze = 4
    public static let maxFreezes = 2

    /// A week counts when it holds at least 3 wins. Four active weeks in a row earn a freeze (max 2).
    /// A missed full week spends a freeze instead of breaking the streak. The current week is never held against you.
    public static func compute(winDates: [Date], now: Date, calendar: Calendar = .current) -> StreakInfo {
        var counts: [Date: Int] = [:]
        for d in winDates { counts[calendar.startOfDay(for: d), default: 0] += 1 }
        return compute(winDayCounts: counts, now: now, calendar: calendar)
    }

    /// The same rule from per-day win counts (one entry per active day), which is all that long history needs.
    public static func compute(winDayCounts: [Date: Int], now: Date, calendar: Calendar = .current) -> StreakInfo {
        var cal = calendar; cal.firstWeekday = 2; cal.minimumDaysInFirstWeek = 4
        func weekStart(_ d: Date) -> Date { cal.dateInterval(of: .weekOfYear, for: d)?.start ?? d }
        var perWeek: [Date: Int] = [:]
        for (d, n) in winDayCounts { perWeek[weekStart(d), default: 0] += n }
        guard let first = perWeek.keys.min() else { return StreakInfo(weeks: 0, freezes: 0) }
        let thisWeek = weekStart(now)
        var streak = 0, freezes = 0, w = first
        while w < thisWeek {
            if (perWeek[w] ?? 0) >= winsNeeded {
                streak += 1
                if streak % weeksPerFreeze == 0 { freezes = min(maxFreezes, freezes + 1) }
            } else if freezes > 0 { freezes -= 1 }
            else { streak = 0 }
            guard let n = cal.date(byAdding: .weekOfYear, value: 1, to: w) else { break }
            w = n
        }
        if (perWeek[thisWeek] ?? 0) >= winsNeeded { streak += 1 }   // this week already counts if it is on track
        return StreakInfo(weeks: streak, freezes: freezes)
    }
}

/// Who gets credit for focused time. Only productive time earns anything, and only when there is evidence about where it belongs.
public struct FocusCredit: Equatable {
    public var world: World
    public var isBoss: Bool
    public var taskID: UUID?

    public static func target(_ j: Judgement, activeTask: TodoTask?) -> FocusCredit? {
        guard j.isProductive else { return nil }                                  // neutral and distracting time earns nothing
        if let w = j.world {                                                       // evidence from a title or keyword
            if let t = activeTask, t.world == w { return FocusCredit(world: w, isBoss: t.isBoss, taskID: t.id) }
            return FocusCredit(world: w, isBoss: false, taskID: nil)
        }
        if let t = activeTask { return FocusCredit(world: t.world, isBoss: t.isBoss, taskID: t.id) }   // you said you are on this task
        return nil
    }
}
