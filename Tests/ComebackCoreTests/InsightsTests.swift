import Testing
import Foundation
@testable import ComebackCore

@Suite struct InsightsTests {
    var cal: Calendar { var c = Calendar(identifier: .gregorian); c.timeZone = TimeZone(identifier: "UTC")!; return c }
    // Wednesday 2024-01-10 12:00 UTC
    var now: Date { cal.date(from: DateComponents(year: 2024, month: 1, day: 10, hour: 12))! }
    func ev(_ daysAgo: Int, _ w: World, _ amt: Int, _ r: XPReason = .start) -> XPEvent {
        XPEvent(date: cal.date(byAdding: .day, value: -daysAgo, to: now)!, world: w, amount: amt, reason: r)
    }

    @Test func xpByDayGroupsAndLimitsToWindow() {
        let events = [ev(0, .atlas, 10), ev(0, .atlas, 15, .finish), ev(0, .work, 5, .focus), ev(2, .atlas, 10), ev(9, .atlas, 99)]
        let r = Insights.xpByDay(events: events, days: 7, now: now, calendar: cal)
        #expect(r.count == 3)                                          // 9 days ago is outside
        #expect(r.first { $0.world == .atlas && cal.isDate($0.date, inSameDayAs: now) }?.amount == 25)
        #expect(r.map(\.date) == r.map(\.date).sorted())               // oldest first
    }
    @Test func winsByDayIsAlwaysFullLengthAndIgnoresFocus() {
        let events = [ev(0, .atlas, 10, .start), ev(0, .atlas, 15, .finish), ev(0, .atlas, 3, .focus), ev(1, .work, 10, .start), ev(20, .work, 10, .start)]
        let w = Insights.winsByDay(events: events, days: 14, now: now, calendar: cal)
        #expect(w.count == 14 && w[13] == 2 && w[12] == 1 && w.reduce(0, +) == 3)
    }
    @Test func winsThisWeekCountsFromMonday() {
        let events = [ev(0, .atlas, 10), ev(1, .atlas, 10), ev(2, .atlas, 10), ev(3, .atlas, 10)]   // Wed, Tue, Mon, last Sun
        #expect(Insights.winsThisWeek(events: events, now: now, calendar: cal) == 3)
    }
    @Test func focusTrendComparesTodayToEarlierDays() {
        var a = DayStats(); a.focused = 60; a.offTask = 40         // 0.6
        var b = DayStats(); b.focused = 80; b.offTask = 20         // 0.8
        var c = DayStats(); c.focused = 30; c.offTask = 70         // 0.3 today
        let days = ["2024-01-08": a, "2024-01-09": b, "2024-01-10": c]
        let t = Insights.focusTrend(days: days, now: now, calendar: cal)
        #expect(abs((t.todayRatio ?? 0) - 0.3) < 0.0001)
        #expect(abs((t.averageRatio ?? 0) - 0.7) < 0.0001)
        #expect(abs((t.bestRatio ?? 0) - 0.8) < 0.0001)
        #expect(t.bestDay == cal.date(from: DateComponents(year: 2024, month: 1, day: 9)))
    }
    @Test func focusTrendWithNoDataIsNil() {
        let t = Insights.focusTrend(days: [:], now: now, calendar: cal)
        #expect(t.todayRatio == nil && t.averageRatio == nil && t.bestDay == nil)
    }
    @Test func topAppsSortedAndLimited() {
        var d = DayStats(); d.perApp = ["A": 10, "B": 300, "C": 50, "D": 5, "E": 70]
        let top = Insights.topApps(d, count: 3)
        #expect(top.map(\.name) == ["B", "E", "C"])
    }

    // next step priorities
    @Test func bossComesFirst() {
        let boss = TodoTask(title: "Ship v2", world: .atlas, isBoss: true)
        let s = Insights.nextStep(tasks: [boss, TodoTask(title: "x")], lastActivity: [:], winsThisWeek: 0, now: now, calendar: cal)
        #expect(s.contains("Boss") && s.contains("Ship v2") && s.contains("100%"))
    }
    @Test func startedTaskBeforeStreak() {
        var t = TodoTask(title: "Write docs"); t.startedAt = now
        let s = Insights.nextStep(tasks: [t], lastActivity: [:], winsThisWeek: 0, now: now, calendar: cal)
        #expect(s.contains("Write docs") && s.contains("started"))
    }
    @Test func streakNudgeWhenFewWinsThisWeek() {
        let s = Insights.nextStep(tasks: [TodoTask(title: "x")], lastActivity: [:], winsThisWeek: 1, now: now, calendar: cal)
        #expect(s.contains("2 more wins"))
        let one = Insights.nextStep(tasks: [TodoTask(title: "x")], lastActivity: [:], winsThisWeek: 2, now: now, calendar: cal)
        #expect(one.contains("1 more win ") || one.contains("1 more win this"))
    }
    @Test func restingWorldNamedWhenStreakIsFine() {
        let recent = now.addingTimeInterval(-3600), old = now.addingTimeInterval(-5 * 86400)
        let s = Insights.nextStep(tasks: [TodoTask(title: "x")], lastActivity: [.atlas: recent, .nova: recent, .orbit: old], winsThisWeek: 5, now: now, calendar: cal)
        #expect(s.contains("Orbit") && s.contains("resting"))
    }
    @Test func aWorldYouNeverUsedDoesNotNag() {
        let recent = now.addingTimeInterval(-3600)
        let s = Insights.nextStep(tasks: [TodoTask(title: "x")], lastActivity: [.atlas: recent], winsThisWeek: 5, now: now, calendar: cal)
        #expect(!s.contains("resting"))
    }
    @Test func emptyAndHealthyStates() {
        let recent = now.addingTimeInterval(-3600)
        let all: [World: Date] = [.atlas: recent, .nova: recent, .orbit: recent]
        #expect(Insights.nextStep(tasks: [], lastActivity: all, winsThisWeek: 5, now: now, calendar: cal).contains("Nothing open"))
        #expect(Insights.nextStep(tasks: [TodoTask(title: "x")], lastActivity: all, winsThisWeek: 5, now: now, calendar: cal).contains("good shape"))
    }
}
