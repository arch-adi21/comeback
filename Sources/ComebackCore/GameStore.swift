import Foundation

/// The XP ledger, built to stay instant after years of use.
///
/// - Saving one event appends ONE small line to `game.log` (a journal). The big file is never rewritten per event.
/// - `game.json` is a snapshot: the recent 90 days of events, plus running totals for everything older. Old events are folded
///   into those totals ("compaction"), so history of any length costs a fixed, small amount.
/// - Totals, last activity, today's focus XP and per-day win counts are kept up to date as events arrive, so reading them is O(1).
/// - The streak and chart data are cached and recomputed only when an event arrives or the day changes.
/// Nothing you earned is ever removed: compaction only changes how it is stored.
public final class GameStore: ObservableObject {
    /// The recent window of events (about 90 days). Older ones live on as totals.
    @Published public private(set) var events: [XPEvent] = []
    public static let recentDays = 90
    static let compactAfterLines = 2000

    private let fileURL: URL
    private let logURL: URL
    private let now: () -> Date
    private let calendar: Calendar
    private var focusRemainder: [World: Double] = [:]

    // running aggregates
    private var totals: [World: Int] = [:]
    private var totalValue = 0
    private var lastByWorld: [World: Date] = [:]
    private var winDays: [String: Int] = [:]          // "2026-12-16" -> wins that day, for the whole history
    private var lastWinDate: Date?
    private var baseTotals: [String: Int] = [:]       // XP already folded out of `events`
    private var baseLast: [String: Date] = [:]
    private var revision = 0
    private var focusDay = ""; private var focusByWorld: [World: Int] = [:]
    private var deepDay = ""; private var deepCount = 0
    private var meetingXPToday = 0
    private var meetingRemainder = 0.0
    private var logLines = 0
    private var streakCache: (key: String, value: StreakInfo)?
    private var xpDayCache: (key: String, value: [DayXP])?

    private struct Snapshot: Codable {
        var version = 2
        var events: [XPEvent]
        var baseTotals: [String: Int]
        var baseLast: [String: Date]
        var winDays: [String: Int]
        var lastWin: Date?
    }

    public static func defaultURL() -> URL {
        TaskStore.defaultURL().deletingLastPathComponent().appendingPathComponent("game.json")
    }

    public init(fileURL: URL = GameStore.defaultURL(), now: @escaping () -> Date = Date.init, calendar: Calendar = .current) {
        self.fileURL = fileURL
        self.logURL = fileURL.deletingLastPathComponent().appendingPathComponent("game.log")
        self.now = now; self.calendar = calendar
        load()
    }

    // MARK: reading (all O(1) or cached)
    public func xp(_ w: World) -> Int { totals[w] ?? 0 }
    public var totalXP: Int { totalValue }
    public func progress(_ w: World) -> WorldProgress { Levels.progress(xp: xp(w)) }
    /// Last time this world earned anything. Used only to make a quiet world look calm, never to punish.
    public func lastActivity(_ w: World) -> Date? { lastByWorld[w] }
    public var lastWin: Date? { lastWinDate }

    public var streak: StreakInfo {
        let key = "\(revision)|\(dayKey(now()))"
        if let c = streakCache, c.key == key { return c.value }
        var counts: [Date: Int] = [:]
        for (k, n) in winDays { if let d = dayDate(k) { counts[d, default: 0] += n } }
        let v = WeeklyStreak.compute(winDayCounts: counts, now: now(), calendar: calendar)
        streakCache = (key, v)
        return v
    }

    /// Wins per day for the last `days` days, oldest first. Read straight from the per-day counts.
    public func winsByDay(days: Int = 14) -> [Int] {
        let today = calendar.startOfDay(for: now())
        return (0..<days).reversed().map { i in
            calendar.date(byAdding: .day, value: -i, to: today).map { winDays[dayKey($0)] ?? 0 } ?? 0
        }
    }

    /// Wins so far this week (Monday to Sunday): seven lookups, however long the history.
    public func winsThisWeek() -> Int {
        var cal = calendar; cal.firstWeekday = 2; cal.minimumDaysInFirstWeek = 4
        guard let week = cal.dateInterval(of: .weekOfYear, for: now()) else { return 0 }
        var n = 0, d = week.start
        for _ in 0..<7 { n += winDays[dayKey(d)] ?? 0; d = cal.date(byAdding: .day, value: 1, to: d) ?? d }
        return n
    }

    /// XP per day per world for the last `days` days. Cached until something changes.
    public func xpByDay(days: Int = 7) -> [DayXP] {
        let key = "\(revision)|\(dayKey(now()))|\(days)"
        if let c = xpDayCache, c.key == key { return c.value }
        let v = Insights.xpByDay(events: events, days: days, now: now(), calendar: calendar)
        xpDayCache = (key, v)
        return v
    }

    /// Focus XP this world has earned today. The daily cap applies to this total, boss bonus included.
    public func focusXPToday(_ w: World) -> Int {
        ensureToday()
        return focusByWorld[w] ?? 0
    }

    // MARK: awarding
    public func taskStarted(_ t: TodoTask) {
        maybeComeback(world: t.world)
        add(t.world, XPRules.start * (t.isBoss ? XPRules.bossMultiplier : 1), .start)
    }

    public func taskCompleted(_ t: TodoTask) {
        add(t.world, XPRules.finish * (t.isBoss ? XPRules.bossMultiplier : 1), .finish)
    }

    /// Call with focused seconds; whole minutes become XP and the rest carries over.
    public func focused(seconds: Double, world: World, isBoss: Bool = false) {
        focusRemainder[world, default: 0] += seconds
        let minutes = Int(focusRemainder[world, default: 0] / 60)
        guard minutes > 0 else { return }
        focusRemainder[world, default: 0] -= Double(minutes) * 60
        // Past the daily cap the minutes still count as time, but stop paying XP.
        let room = XPRules.focusXPCapPerWorldPerDay - focusXPToday(world)
        guard room > 0 else { return }
        let amount = minutes * XPRules.focusMinute * (isBoss ? XPRules.bossMultiplier : 1)
        add(world, min(amount, room), .focus)
    }

    /// Attended meeting time. 1 XP per 2 minutes, at most 45 XP a day; the rest still counts as time.
    public func meetingTime(seconds: Double, world: World) {
        ensureToday()
        meetingRemainder += seconds
        let units = Int(meetingRemainder / Double(XPRules.meetingMinutesPerXP * 60))
        guard units > 0 else { return }
        meetingRemainder -= Double(units * XPRules.meetingMinutesPerXP * 60)
        let room = XPRules.meetingXPCapPerDay - meetingXPToday
        guard room > 0 else { return }
        add(world, min(units, room), .meeting)
    }

    /// A finished 20+ minute block of real work. Three a day at most.
    public func deepWork(world: World) {
        ensureToday()
        guard deepCount < XPRules.deepWorkBonusesPerDay else { return }
        add(world, XPRules.deepWorkBonus, .deepWork)
    }

    private func maybeComeback(world: World) {
        guard let last = lastWinDate else { return }
        let days = calendar.dateComponents([.day], from: calendar.startOfDay(for: last), to: calendar.startOfDay(for: now())).day ?? 0
        if days >= XPRules.comebackAfterDays { add(world, XPRules.comeback, .comeback) }
    }

    private func add(_ w: World, _ amount: Int, _ r: XPReason) {
        let e = XPEvent(date: now(), world: w, amount: amount, reason: r)
        apply(e, countWin: true)
        journal(e)
    }

    /// Updates every running aggregate for one event.
    private func apply(_ e: XPEvent, countWin: Bool) {
        ensureToday()                       // first, so a rebuild for a new day never counts this event twice
        events.append(e)
        totals[e.world, default: 0] += e.amount
        totalValue += e.amount
        if lastByWorld[e.world].map({ $0 < e.date }) ?? true { lastByWorld[e.world] = e.date }
        if countWin && e.isWin {
            winDays[dayKey(e.date), default: 0] += 1
            if lastWinDate.map({ $0 < e.date }) ?? true { lastWinDate = e.date }
        }
        if dayKey(e.date) == dayKey(now()) {
            if e.reason == .focus { focusByWorld[e.world, default: 0] += e.amount }
            if e.reason == .deepWork { deepCount += 1 }
            if e.reason == .meeting { meetingXPToday += e.amount }
        }
        revision += 1
    }

    /// Today's focus XP and deep-work count, rebuilt from the recent events only when the day changes.
    private func ensureToday() {
        let today = dayKey(now())
        guard today != focusDay || today != deepDay else { return }
        focusDay = today; deepDay = today; focusByWorld = [:]; deepCount = 0; meetingXPToday = 0
        for e in events.reversed() {                           // newest first; stop at the first event from an earlier day
            guard dayKey(e.date) == today else { break }
            if e.reason == .focus { focusByWorld[e.world, default: 0] += e.amount }
            if e.reason == .deepWork { deepCount += 1 }
            if e.reason == .meeting { meetingXPToday += e.amount }
        }
    }

    // MARK: day keys without a DateFormatter
    private func dayKey(_ d: Date) -> String { FocusTracker.key(d, calendar) }
    private func dayDate(_ key: String) -> Date? {
        let p = key.split(separator: "-").compactMap { Int($0) }
        guard p.count == 3 else { return nil }
        return calendar.date(from: DateComponents(year: p[0], month: p[1], day: p[2]))
    }

    // MARK: persistence: snapshot + journal
    private func load() {
        let dec = JSONDecoder(); dec.dateDecodingStrategy = .iso8601
        var migrated = false
        if let data = try? Data(contentsOf: fileURL) {
            if let snap = try? dec.decode(Snapshot.self, from: data) {
                events = snap.events; baseTotals = snap.baseTotals; baseLast = snap.baseLast; winDays = snap.winDays; lastWinDate = snap.lastWin
            } else if let old = try? dec.decode([XPEvent].self, from: data) {          // the original format: one big list
                events = old; migrated = true
                for e in old where e.isWin {
                    winDays[dayKey(e.date), default: 0] += 1
                    if lastWinDate.map({ $0 < e.date }) ?? true { lastWinDate = e.date }
                }
            }
        }
        // totals = everything folded away + everything still listed
        for (k, v) in baseTotals { totals[World(id: k), default: 0] += v; totalValue += v }
        for (k, d) in baseLast { lastByWorld[World(id: k)] = d }
        for e in events {
            totals[e.world, default: 0] += e.amount; totalValue += e.amount
            if lastByWorld[e.world].map({ $0 < e.date }) ?? true { lastByWorld[e.world] = e.date }
        }
        // replay what the journal holds since the snapshot (a half-written last line is ignored)
        var replayed = 0
        if let text = try? String(contentsOf: logURL, encoding: .utf8) {
            for line in text.split(separator: "\n") {
                guard let d = line.data(using: .utf8), let e = try? dec.decode(XPEvent.self, from: d) else { continue }
                apply(e, countWin: true); replayed += 1
            }
        }
        logLines = replayed
        revision += 1
        let cutoff = recentCutoff()
        if migrated || replayed > 500 || (events.first.map { $0.date < cutoff } ?? false) { compact() }
    }

    private func recentCutoff() -> Date {
        calendar.date(byAdding: .day, value: -GameStore.recentDays, to: calendar.startOfDay(for: now())) ?? .distantPast
    }

    /// Folds events older than 90 days into the running totals, writes a fresh snapshot, and empties the journal.
    public func compact() {
        let cutoff = recentCutoff()
        var recent: [XPEvent] = []
        recent.reserveCapacity(events.count)
        for e in events {
            if e.date < cutoff {
                baseTotals[e.world.id, default: 0] += e.amount
                if baseLast[e.world.id].map({ $0 < e.date }) ?? true { baseLast[e.world.id] = e.date }
            } else { recent.append(e) }
        }
        events = recent
        let enc = JSONEncoder(); enc.dateEncodingStrategy = .iso8601
        let snap = Snapshot(events: events, baseTotals: baseTotals, baseLast: baseLast, winDays: winDays, lastWin: lastWinDate)
        guard let data = try? enc.encode(snap) else { return }
        try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        guard (try? data.write(to: fileURL, options: [.atomic])) != nil else { return }
        try? Data().write(to: logURL, options: [.atomic])                 // the snapshot has everything, so the journal restarts empty
        logLines = 0
    }

    /// Adds one line to the journal. Cost does not depend on how much history exists.
    private func journal(_ e: XPEvent) {
        let enc = JSONEncoder(); enc.dateEncodingStrategy = .iso8601
        guard var data = try? enc.encode(e) else { return }
        data.append(0x0A)
        let fm = FileManager.default
        try? fm.createDirectory(at: logURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        if !fm.fileExists(atPath: logURL.path) { fm.createFile(atPath: logURL.path, contents: data) }
        else if let h = try? FileHandle(forWritingTo: logURL) {
            defer { try? h.close() }
            _ = try? h.seekToEnd(); try? h.write(contentsOf: data)
        }
        logLines += 1
        if logLines > GameStore.compactAfterLines { compact() }
    }
}
