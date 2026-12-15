import Testing
import Foundation
@testable import ComebackCore

func gtmp(_ n: String = "g.json") -> URL {
    FileManager.default.temporaryDirectory.appendingPathComponent("game-\(UUID().uuidString)/\(n)")
}

@Suite struct GameTests {
    var cal: Calendar { var c = Calendar(identifier: .gregorian); c.firstWeekday = 2; c.minimumDaysInFirstWeek = 4; return c }
    func day(_ n: Int) -> Date { Date(timeIntervalSince1970: 1_704_067_200 + Double(n) * 86400) }  // 2024-01-01 is a Monday

    // levels
    @Test func levelCurve() {
        #expect(Levels.progress(xp: 0).level == 1)
        #expect(Levels.progress(xp: 39).level == 1)
        #expect(Levels.progress(xp: 40).level == 2)
        let p = Levels.progress(xp: 60)
        #expect(p.level == 2 && p.xpToNext == Levels.xpNeeded(forLevel: 3) - 60 && p.fraction > 0 && p.fraction < 1)
    }
    @Test func fiftyLevelsAreReachableAndTheCurveIsSmooth() {
        #expect(Levels.xpNeeded(forLevel: 10) == 792 && Levels.xpNeeded(forLevel: 50) == 16072)
        #expect(Levels.progress(xp: 16072).level == 50)
        #expect(Levels.progress(xp: 16071).level == 49)
        var prev = 0
        for l in 2...120 {                                  // always increasing, and each step a little bigger than the last
            let step = Levels.xpNeeded(forLevel: l) - Levels.xpNeeded(forLevel: l - 1)
            #expect(step > prev); prev = step
        }
        #expect(Levels.progress(xp: 10_000_000).level == 1000)                 // never loops forever
    }
    @Test func fiveStagesSpreadOverTheLevels() {
        #expect([1, 4, 5, 11, 12, 24, 25, 39, 40, 80].map(Levels.stage(forLevel:)) == [1, 1, 2, 2, 3, 3, 4, 4, 5, 5])
        #expect(Levels.stageName(1) == "Awakening" && Levels.stageName(9) == "Legendary" && Levels.stageName(0) == "Awakening")
    }
    @Test func ranksChangeEveryFiveLevelsAndStarsComeAfterFifty() {
        #expect(Levels.rank(forLevel: 1) == "Newcomer" && Levels.rank(forLevel: 5) == "Seeker" && Levels.rank(forLevel: 44) == "Archon" && Levels.rank(forLevel: 49) == "Ascendant")
        #expect(Levels.rank(forLevel: 50) == "Mythic" && Levels.rank(forLevel: 500) == "Mythic")
        #expect(Levels.stars(forLevel: 49) == 0 && Levels.stars(forLevel: 50) == 1 && Levels.stars(forLevel: 60) == 2 && Levels.stars(forLevel: 100) == 6)
    }

    // XP rules
    @Test func startAndFinishAward() {
        let g = GameStore(fileURL: gtmp())
        let t = TodoTask(title: "x", world: .atlas)
        g.taskStarted(t); g.taskCompleted(t)
        #expect(g.xp(.atlas) == XPRules.start + XPRules.finish)
        #expect(g.xp(.work) == 0)
    }
    @Test func bossIsTriple() {
        let g = GameStore(fileURL: gtmp())
        let t = TodoTask(title: "big", world: .orbit, isBoss: true)
        g.taskStarted(t)
        #expect(g.xp(.orbit) == XPRules.start * 3)
    }
    @Test func focusMinutesCarryRemainder() {
        let g = GameStore(fileURL: gtmp())
        g.focused(seconds: 45, world: .atlas)
        #expect(g.xp(.atlas) == 0)
        g.focused(seconds: 45, world: .atlas)           // 90 s total -> 1 minute, 30 s carried
        #expect(g.xp(.atlas) == 1)
        g.focused(seconds: 30, world: .atlas)
        #expect(g.xp(.atlas) == 2)
    }
    @Test func comebackBonusAfterTwoDaysAway() {
        var clock = day(0)
        let g = GameStore(fileURL: gtmp(), now: { clock })
        g.taskStarted(TodoTask(title: "a", world: .work))
        clock = day(1)                                  // only 1 day gap: no bonus
        g.taskStarted(TodoTask(title: "b", world: .work))
        #expect(g.events.filter { $0.reason == .comeback }.isEmpty)
        clock = day(10)                                 // 9 days away
        g.taskStarted(TodoTask(title: "c", world: .work))
        #expect(g.events.filter { $0.reason == .comeback }.count == 1)
        #expect(g.xp(.work) == XPRules.start * 3 + XPRules.comeback)
    }
    @Test func firstEverStartHasNoComebackBonus() {
        let g = GameStore(fileURL: gtmp())
        g.taskStarted(TodoTask(title: "a", world: .life))
        #expect(g.events.filter { $0.reason == .comeback }.isEmpty)
    }
    @Test func ledgerSurvivesRestart() {
        let url = gtmp()
        let a = GameStore(fileURL: url)
        a.taskStarted(TodoTask(title: "a", world: .nova))
        #expect(GameStore(fileURL: url).xp(.nova) == XPRules.start)
    }

    // boss health
    @Test func bossHealthDrainsAndNeverHitsZeroUntilDone() {
        var t = TodoTask(title: "b", world: .atlas, isBoss: true)
        #expect(BossHealth.fraction(of: t) == 1)
        t.startedAt = Date()
        #expect(abs(BossHealth.fraction(of: t) - 0.7) < 0.0001)
        t.focusSeconds = 60 * 600                       // absurd amount of focus
        #expect(BossHealth.fraction(of: t) == 0.1)      // floor until you actually finish it
        t.doneAt = Date()
        #expect(BossHealth.fraction(of: t) == 0)
    }

    // streak
    @Test func streakCountsWeeksWithThreeWins() {
        // weeks 0,1,2 each have 3 wins; now is in week 3 with no wins yet
        let wins = [0, 1, 2, 7, 8, 9, 14, 15, 16].map(day)
        let s = WeeklyStreak.compute(winDates: wins, now: day(22), calendar: cal)
        #expect(s.weeks == 3)
    }
    @Test func currentWeekNeverBreaksStreak() {
        let wins = [0, 1, 2].map(day)
        let s = WeeklyStreak.compute(winDates: wins, now: day(9), calendar: cal)   // week 1, nothing yet
        #expect(s.weeks == 1)
    }
    @Test func missedWeekWithoutFreezeResetsButNeverNegative() {
        let wins = [0, 1, 2].map(day)                                              // only week 0 active
        let s = WeeklyStreak.compute(winDates: wins, now: day(30), calendar: cal)  // weeks 1-3 missed
        #expect(s.weeks == 0 && s.freezes == 0)
    }
    @Test func freezeEarnedAfterFourWeeksAndSavesAMissedWeek() {
        var wins: [Date] = []
        for w in 0..<4 { for k in 0..<3 { wins.append(day(w * 7 + k)) } }          // 4 active weeks -> 1 freeze
        // week 4 missed (freeze spent), week 5 active
        for k in 0..<3 { wins.append(day(5 * 7 + k)) }
        let s = WeeklyStreak.compute(winDates: wins, now: day(6 * 7 + 1), calendar: cal)
        #expect(s.weeks == 5)       // 4 + (missed week held by freeze) + week 5 counted = 5 active weeks
        #expect(s.freezes == 0)
    }
    @Test func emptyHistoryIsZero() {
        #expect(WeeklyStreak.compute(winDates: [], now: Date(), calendar: cal) == StreakInfo(weeks: 0, freezes: 0))
    }

    // task store integration
    @Test func oneBossPerWorldAndToggleOff() {
        let s = TaskStore(fileURL: gtmp("t.json"))
        let a = s.add(line: "#atlas one")!, b = s.add(line: "#atlas two")!, c = s.add(line: "#work three")!
        s.toggleBoss(a.id); s.toggleBoss(c.id)
        s.toggleBoss(b.id)                                 // replaces a in atlas, work stays
        #expect(s.tasks.first { $0.id == a.id }?.isBoss == false)
        #expect(s.tasks.first { $0.id == b.id }?.isBoss == true)
        #expect(s.tasks.first { $0.id == c.id }?.isBoss == true)
        s.toggleBoss(b.id)
        #expect(s.tasks.first { $0.id == b.id }?.isBoss == false)
    }
    @Test func storeCallbacksAndFocusCredit() {
        let s = TaskStore(fileURL: gtmp("t.json"))
        var started = 0, completed = 0
        s.onStarted = { _ in started += 1 }; s.onCompleted = { _ in completed += 1 }
        let t = s.add(line: "#atlas x")!
        s.complete(t.id)                                   // finishing without starting still counts a start
        #expect(started == 1 && completed == 1)
        let u = s.add(line: "#atlas y")!
        s.start(u.id)
        #expect(s.activeTask?.id == u.id)
        s.addFocus(seconds: 120, to: u.id)
        #expect(s.tasks.first { $0.id == u.id }?.focusSeconds == 120)
    }
    @Test func oldTasksFileStillLoads() throws {
        let url = gtmp("t.json")
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        let old = #"[{"id":"7159181D-15D3-408C-913A-6805765214FA","title":"old","world":"atlas","tinyStep":"x","createdAt":"2026-12-15T15:25:11Z"}]"#
        try old.write(to: url, atomically: true, encoding: .utf8)
        let s = TaskStore(fileURL: url)
        #expect(s.tasks.count == 1 && s.tasks[0].isBoss == false && s.tasks[0].focusSeconds == 0)
    }
}
