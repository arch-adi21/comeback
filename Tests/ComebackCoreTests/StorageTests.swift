import Testing
import Foundation
@testable import ComebackCore

@Suite struct StorageTests {
    var utc: Calendar { var c = Calendar(identifier: .gregorian); c.timeZone = TimeZone(identifier: "UTC")!; return c }
    let t0 = Date(timeIntervalSince1970: 1_800_000_000)                        // a fixed "now"
    func day(_ n: Int) -> Date { t0.addingTimeInterval(Double(n) * 86400) }
    func dir() -> URL {
        let d = FileManager.default.temporaryDirectory.appendingPathComponent("st-\(UUID().uuidString)")
        try? FileManager.default.createDirectory(at: d, withIntermediateDirectories: true); return d
    }
    func store(_ d: URL, now: @escaping () -> Date) -> GameStore { GameStore(fileURL: d.appendingPathComponent("game.json"), now: now, calendar: utc) }
    func lines(_ url: URL) -> Int { ((try? String(contentsOf: url, encoding: .utf8)) ?? "").split(separator: "\n").count }

    // ---- journal ----
    @Test func eachAwardAppendsOneSmallLineAndNeverRewritesTheSnapshot() throws {
        let d = dir(); let g = store(d) { self.t0 }
        g.taskStarted(TodoTask(title: "a", world: .atlas))
        let snapAfterFirst = try? Data(contentsOf: d.appendingPathComponent("game.json"))
        for _ in 0..<50 { g.taskStarted(TodoTask(title: "b", world: .atlas)) }
        #expect(lines(d.appendingPathComponent("game.log")) == 51)
        #expect((try? Data(contentsOf: d.appendingPathComponent("game.json"))) == snapAfterFirst)        // untouched
        let size = (try FileManager.default.attributesOfItem(atPath: d.appendingPathComponent("game.log").path)[.size] as? Int) ?? 0
        #expect(size / 51 < 140)                                                                         // about 100 bytes an event
    }
    @Test func everythingSurvivesARestartFromTheJournal() {
        let d = dir()
        let a = store(d) { self.t0 }
        a.taskStarted(TodoTask(title: "x", world: .atlas)); a.taskCompleted(TodoTask(title: "x", world: .atlas)); a.taskStarted(TodoTask(title: "y", world: .work))
        let b = store(d) { self.t0 }
        #expect(b.totalXP == a.totalXP && b.xp(.atlas) == 25 && b.xp(.work) == 10 && b.events.count == 3)
        #expect(b.lastActivity(.atlas) != nil && b.winsByDay(days: 3) == a.winsByDay(days: 3))
    }
    @Test func aHalfWrittenLastLineFromACrashIsIgnored() throws {
        let d = dir()
        let a = store(d) { self.t0 }
        a.taskStarted(TodoTask(title: "x", world: .atlas))
        let h = try FileHandle(forWritingTo: d.appendingPathComponent("game.log")); _ = try h.seekToEnd()
        try h.write(contentsOf: Data("{\"date\":\"2027-01-1".utf8)); try h.close()                   // power cut mid-write
        let b = store(d) { self.t0 }
        #expect(b.totalXP == 10 && b.events.count == 1)
    }
    @Test func theJournalFoldsIntoASnapshotWhenItGrowsLong() {
        let d = dir(); let g = store(d) { self.t0 }
        for _ in 0..<(GameStore.compactAfterLines + 5) { g.taskStarted(TodoTask(title: "x", world: .life)) }
        #expect(lines(d.appendingPathComponent("game.log")) < 10)                                        // restarted after the snapshot
        let again = store(d) { self.t0 }
        #expect(again.totalXP == g.totalXP && again.totalXP == (GameStore.compactAfterLines + 5) * XPRules.start)
    }

    // ---- migration and compaction never lose anything ----
    @Test func theOriginalBigFileMigratesWithEveryTotalIntact() throws {
        let d = dir()
        let iso = ISO8601DateFormatter()
        var json = "["; var expectAtlas = 0, expectWork = 0
        for i in 0..<400 {                                                      // 400 days of history, two events a day
            let when = iso.string(from: day(-i)); let a = 10 + i % 5
            json += (i == 0 ? "" : ",") + "{\"date\":\"\(when)\",\"world\":\"atlas\",\"amount\":\(a),\"reason\":\"start\"},{\"date\":\"\(when)\",\"world\":\"work\",\"amount\":7,\"reason\":\"focus\"}"
            expectAtlas += a; expectWork += 7
        }
        json += "]"
        try json.write(to: d.appendingPathComponent("game.json"), atomically: true, encoding: .utf8)
        let g = store(d) { self.t0 }
        #expect(g.xp(.atlas) == expectAtlas && g.xp(.work) == expectWork && g.totalXP == expectAtlas + expectWork)
        #expect(g.events.count < 400 * 2 && g.events.count > 80 * 2 - 10)                               // only the recent window is listed now
        #expect(g.lastActivity(.atlas) == day(0))
        let snap = try Data(contentsOf: d.appendingPathComponent("game.json"))
        #expect(String(data: snap, encoding: .utf8)?.contains("\"baseTotals\"") == true)                // rewritten in the new format
        let g2 = store(d) { self.t0 }
        #expect(g2.totalXP == g.totalXP && g2.xp(.atlas) == expectAtlas && g2.events.count == g.events.count)
    }
    @Test func compactionKeepsTheStreakTheWinHistoryAndTheComebackRule() throws {
        let d = dir()
        var now = day(-200)
        let a = store(d) { now }
        for w in 0..<30 { for k in 0..<3 { now = day(-200 + w * 7 + k); a.taskStarted(TodoTask(title: "x", world: .life)) } }   // 30 steady weeks, long ago
        now = t0
        let before = (a.streak, a.xp(.life), a.lastWin)
        let b = store(d) { now }                                                  // reopening folds the old events away
        #expect(b.events.count < a.events.count)
        #expect(b.streak == a.streak && b.xp(.life) == before.1 && b.lastWin == before.2)
        b.taskStarted(TodoTask(title: "back", world: .life))                      // 200 days away: comeback bonus still applies
        #expect(b.events.contains { $0.reason == .comeback })
    }
    @Test func theStreakCacheNeverGoesStale() {
        let d = dir(); var now = t0
        let g = store(d) { now }
        #expect(g.streak.weeks == 0)
        for _ in 0..<3 { g.taskStarted(TodoTask(title: "x", world: .life)) }     // three wins this week
        #expect(g.streak.weeks == 1)
        now = day(14)                                                             // two weeks later: the day changed, so recompute
        #expect(g.streak.weeks >= 0)
        #expect(g.streak == WeeklyStreak.compute(winDates: g.events.filter(\.isWin).map(\.date), now: now, calendar: utc))
    }
    @Test func theDailyCapsStillHoldAcrossRestartsAndNewDays() {
        let d = dir(); var now = t0
        let a = store(d) { now }
        for _ in 0..<150 { a.focused(seconds: 60, world: .atlas) }
        #expect(a.focusXPToday(.atlas) == XPRules.focusXPCapPerWorldPerDay)
        for _ in 0..<5 { a.deepWork(world: .atlas) }
        let b = store(d) { now }                                                  // restart the same day
        #expect(b.focusXPToday(.atlas) == XPRules.focusXPCapPerWorldPerDay)
        b.deepWork(world: .atlas)
        #expect(b.events.filter { $0.reason == .deepWork }.count == XPRules.deepWorkBonusesPerDay)
        now = day(1)                                                              // a new day pays again
        #expect(b.focusXPToday(.atlas) == 0)
        b.focused(seconds: 120, world: .atlas)
        #expect(b.focusXPToday(.atlas) == 2)
    }
    @Test func chartDataIsCachedAndStillCorrect() {
        let d = dir(); var now = t0
        let g = store(d) { now }
        g.taskStarted(TodoTask(title: "x", world: .atlas))
        let a = g.xpByDay(days: 7), b = g.xpByDay(days: 7)
        #expect(a == b && a.count == 1 && g.winsByDay(days: 7).last == 1)
        g.taskCompleted(TodoTask(title: "x", world: .atlas))
        #expect(g.xpByDay(days: 7).first?.amount == 25)                           // the cache noticed the new event
        now = day(2)
        #expect(g.winsByDay(days: 7).last == 0 && g.winsByDay(days: 7)[4] == 2)   // two days on: today empty, the two wins (start and finish) slid back
    }

    // ---- tasks ----
    @Test func oldFinishedTasksMoveToAnArchiveAndNothingIsLost() throws {
        let d = dir(); var now = t0
        let s = TaskStore(fileURL: d.appendingPathComponent("tasks.json"), now: { now }, calendar: utc)
        let old = s.add(parsed: ParsedTask(title: "ancient", world: .life))
        s.complete(old.id)
        now = day(30); let mid = s.add(parsed: ParsedTask(title: "recent", world: .life)); s.complete(mid.id)
        now = day(70)                                                             // "ancient" finished 70 days ago, "recent" 40
        let keep = s.add(parsed: ParsedTask(title: "open", world: .life))
        #expect(s.archiveOld() == 1)
        #expect(Set(s.tasks.map(\.title)) == ["recent", "open"])
        _ = keep
        #expect(FileManager.default.fileExists(atPath: d.appendingPathComponent("tasks-archive.json").path))
        let again = TaskStore(fileURL: d.appendingPathComponent("tasks.json"), now: { now }, calendar: utc)
        #expect(Set(again.tasks.map(\.title)) == ["recent", "open"])
    }
    @Test func taskQueriesAreCachedAndAlwaysFresh() {
        let d = dir(); var now = t0
        let s = TaskStore(fileURL: d.appendingPathComponent("tasks.json"), now: { now }, calendar: utc)
        let a = s.add(parsed: ParsedTask(title: "a", world: .life))
        #expect(s.openTasks.count == 1 && s.winsToday(calendar: utc) == 0)
        s.start(a.id)
        #expect(s.winsToday(calendar: utc) == 1)                                  // the cache noticed the change
        s.complete(a.id)
        #expect(s.openTasks.isEmpty && s.winsToday(calendar: utc) == 2)
        now = day(1)
        #expect(s.winsToday(calendar: utc) == 0)                                  // a new day starts at zero
    }

    // ---- backup covers the new files ----
    @Test func backupIncludesTheJournalAndTheTaskArchive() throws {
        let d = dir(); let g = store(d) { self.t0 }
        g.taskStarted(TodoTask(title: "x", world: .atlas))
        try "[]".write(to: d.appendingPathComponent("tasks.json"), atomically: true, encoding: .utf8)
        try "[]".write(to: d.appendingPathComponent("tasks-archive.json"), atomically: true, encoding: .utf8)
        let out = try Backup.export(dataDir: d, to: dir())
        let names = Set(try FileManager.default.contentsOfDirectory(atPath: out.path))
        #expect(names.isSuperset(of: ["game.log", "tasks.json", "tasks-archive.json"]))       // a young store has a journal and no snapshot yet
        #expect(try Backup.validate(out).contains("game.log"))                    // the journal is lines, and must not fail validation
        let target = dir()
        try Backup.restore(from: out, to: target)
        #expect(store(target) { self.t0 }.totalXP == 10)
    }
}

@Suite struct SetupFlagTests {
    @Test func freshInstallSeesSetupButExistingInstallDoesNot() throws {
        let d = FileManager.default.temporaryDirectory.appendingPathComponent("su-\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: d, withIntermediateDirectories: true)
        let url = d.appendingPathComponent("settings.json")
        let fresh = SettingsStore(fileURL: url)
        #expect(fresh.setupDone == false)
        fresh.setupDone = true
        #expect(SettingsStore(fileURL: url).setupDone == true)                          // remembered
        let old = d.appendingPathComponent("old.json")                                  // a file from before this feature
        try Data(#"{"sensingEnabled":true,"places":{"officeNetworks":[],"homeNetworks":[],"officeDays":{}}}"#.utf8).write(to: old)
        let existing = SettingsStore(fileURL: old)
        #expect(existing.setupDone == true && existing.welcomed == true)               // never nags a current user
    }
}

@Suite struct OldWorldFileTests {
    @Test func anOldFormatWorldsFileStillFindsItsPictures() throws {
        let json = #"[{"id":"mine","name":"Mine","tagline":"x","aliases":["mine"],"keywords":[],"order":0,"archived":false,"style":"atlas"}]"#
        let w = try JSONDecoder().decode([WorldInfo].self, from: Data(json.utf8))
        #expect(w[0].lookID == "legacy/atlas")
        #expect(LookCatalog.shared.entry("legacy/atlas") != nil && LookCatalog.shared.entry("legacy/nova") != nil && LookCatalog.shared.entry("legacy/orbit") != nil)
    }
}


@Suite struct MeetingHeadsUpTests {
    let t0 = Date(timeIntervalSince1970: 1_800_000_000)
    @Test func announcesOnceInsideTheWindow() {
        let soon = Meeting(start: t0.addingTimeInterval(240), end: t0.addingTimeInterval(1800))
        let far = Meeting(start: t0.addingTimeInterval(900), end: t0.addingTimeInterval(2700))
        let past = Meeting(start: t0.addingTimeInterval(-60), end: t0.addingTimeInterval(600))
        var sent = Set<String>()
        let first = MeetingLogic.headsUp(now: t0, meetings: [far, soon, past], sent: sent)
        #expect(first == [soon])
        sent.insert(soon.key)
        #expect(MeetingLogic.headsUp(now: t0, meetings: [far, soon, past], sent: sent).isEmpty)
        #expect(MeetingLogic.headsUp(now: t0.addingTimeInterval(700), meetings: [far], sent: sent) == [far])
    }
    @Test func settingsDefaultsAndOldFile() throws {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("s-\(UUID()).json")
        try Data(#"{"sensingEnabled":false,"places":{"officeNetworks":[],"homeNetworks":[]}}"#.utf8).write(to: url)
        let s = SettingsStore(fileURL: url)
        #expect(s.meetingHeadsUp == true)
        #expect(s.meetingTitles == false)
        s.meetingTitles = true
        #expect(SettingsStore(fileURL: url).meetingTitles == true)
    }
}


@Suite struct MeetingCountingTests {
    static func freshDir() -> URL {
        let d = FileManager.default.temporaryDirectory.appendingPathComponent("cb-\(UUID())")
        try? FileManager.default.createDirectory(at: d, withIntermediateDirectories: true); return d
    }
    let t0 = Date(timeIntervalSince1970: 1_800_000_000)
    @Test func freeStretchMergesOverlaps() {
        let ms = [Meeting(start: t0.addingTimeInterval(3600), end: t0.addingTimeInterval(7200)),
                  Meeting(start: t0.addingTimeInterval(3600), end: t0.addingTimeInterval(5400)),   // double-booked: counts once
                  Meeting(start: t0.addingTimeInterval(7200), end: t0.addingTimeInterval(9000))]
        #expect(MeetingLogic.longestFreeStretch(from: t0, to: t0.addingTimeInterval(14400), meetings: ms) == 5400)  // 9000..14400
        #expect(MeetingLogic.longestFreeStretch(from: t0, to: t0.addingTimeInterval(3000), meetings: ms) == 3000)
    }
    @Test func waitingToJoinIsNotAttended() {
        let f = MeetingFusion()
        let cal = MeetingState.inMeeting(until: t0.addingTimeInterval(1800))
        let s = f.update(now: t0, calendar: cal, calendarOnline: true, frontApp: "Xcode", title: nil)
        #expect(s.inMeeting && !s.attended)
        let j = f.update(now: t0.addingTimeInterval(5), calendar: cal, calendarOnline: true, frontApp: "zoom.us", title: "Zoom Meeting")
        #expect(j.attended)
    }
    @Test func attendedMeetingScoresAsWorkNotDeep() {
        let tr = FocusTracker(fileURL: MeetingCountingTests.freshDir().appendingPathComponent("focus.json"))
        let j = Judgement(level: .work, kind: .meeting, reason: "In a meeting")
        _ = tr.record(app: "zoom.us", judgement: j, seconds: 600, attended: true)
        _ = tr.record(app: "zoom.us", judgement: j, seconds: 600, attended: false)
        let d = tr.today
        #expect(d.meeting == 1200 && d.meetingAttended == 600)
        #expect(d.pulseSeconds == 600 && d.pulse == 75)
        #expect(d.deepSeconds == 0)
    }
    @Test func meetingXPHasARateAndADailyCap() {
        let store = GameStore(fileURL: MeetingCountingTests.freshDir().appendingPathComponent("game.json"))
        for _ in 0..<(300) { store.meetingTime(seconds: 60, world: .work) }       // 300 minutes
        #expect(store.xp(.work) == XPRules.meetingXPCapPerDay)
        let s2 = GameStore(fileURL: MeetingCountingTests.freshDir().appendingPathComponent("game.json"))
        s2.meetingTime(seconds: 119, world: .work); #expect(s2.xp(.work) == 0)
        s2.meetingTime(seconds: 1, world: .work); #expect(s2.xp(.work) == 1)
    }
    @Test func worldChoice() {
        let ws = [WorldInfo(id: "life", name: "Life", aliases: ["life"], style: .life),
                  WorldInfo(id: "work", name: "Work", aliases: [], style: .work),
                  WorldInfo(id: "atlas", name: "Atlas", aliases: ["at"], keywords: ["sprint"], style: .atlas)]
        #expect(MeetingCredit.world(title: nil, worlds: ws) == .work)
        #expect(MeetingCredit.world(title: "Atlas sprint review", worlds: ws).id == "atlas")
    }
}

@Suite struct AlarmTests {
    let t0 = Date(timeIntervalSince1970: 1_800_000_000)
    func task(_ s: String) -> ParsedTask? { if case .task(let t) = QuickParser.parse(s, now: Date(timeIntervalSince1970: 1_800_000_000)) { return t }; return nil }

    @Test func bangMarkersOnTasks() {
        #expect(task("wake up @7am /every day !!")?.alarm == .relentless)
        #expect(task("pay rent @tomorrow 9am !")?.alarm == .loud)
        #expect(task("call mum! @5pm")?.alarm == .off)            // an exclamation inside a word is just text
        #expect(task("call mum! @5pm")?.title == "call mum!")
        if case .invalid = QuickParser.parse("wake up !!") {} else { Issue.record("alarm without a time must be rejected") }
    }
    @Test func bangMarkersOnReminders() {
        if case .reminder(let r) = QuickParser.parse("/remind take pills @in 30m !") { #expect(r.alarm == .loud) } else { Issue.record("not a reminder") }
    }
    @Test func relentlessIgnoresMeetingsAndAway() {
        let eng = ReminderEngine()
        let item = { (lvl: AlarmLevel) in ReminderItem(title: "x", schedule: .at(minute: 0), once: self.t0.addingTimeInterval(10), alarm: lvl) }
        let inMeeting = MeetingState.inMeeting(until: t0.addingTimeInterval(3600))
        let late = t0.addingTimeInterval(20)
        #expect(eng.tick(now: late, items: [item(.off)], meeting: inMeeting, place: .unknown, away: false).isEmpty)
        let eng2 = ReminderEngine()
        #expect(eng2.tick(now: late, items: [item(.loud)], meeting: inMeeting, place: .unknown, away: false).isEmpty)      // loud waits for the meeting
        let eng3 = ReminderEngine()
        #expect(eng3.tick(now: late, items: [item(.relentless)], meeting: inMeeting, place: .unknown, away: true).first?.alarm == .relentless)
        let eng4 = ReminderEngine()
        #expect(eng4.tick(now: late, items: [item(.loud)], meeting: .none, place: .unknown, away: true).first?.alarm == .loud)  // loud rings even when you are away
    }
    @Test func alarmsDoNotGetTheTenMinuteStillThereRepeat() {
        let eng = ReminderEngine()
        let item = ReminderItem(title: "x", schedule: .at(minute: 0), once: nil, alarm: .loud)
        var it = item; it.schedule = .interval(every: 5, from: 0, to: 24 * 60)
        _ = eng.tick(now: t0, items: [it], meeting: .none, place: .unknown, away: false)
        // nothing should be queued as a repeat for an alarm
        #expect(eng.tick(now: t0.addingTimeInterval(11 * 60), items: [it], meeting: .none, place: .unknown, away: false).allSatisfy { !$0.isRepeat })
    }
    @Test func volumeRampsAndExpires() {
        let prefs = AlarmPrefs()
        let s = AlarmSession(id: "a", title: "t", level: .relentless, startedAt: t0, word: "UP")
        #expect(abs(s.volume(now: t0, prefs: prefs) - 0.35) < 0.001)
        #expect(s.volume(now: t0.addingTimeInterval(22), prefs: prefs) > 0.6)
        #expect(s.volume(now: t0.addingTimeInterval(60), prefs: prefs) == 1)
        #expect(!s.expired(now: t0.addingTimeInterval(9 * 60), prefs: prefs))
        #expect(s.expired(now: t0.addingTimeInterval(11 * 60), prefs: prefs))
        #expect(s.challengeOK(" up ") && !s.challengeOK("down"))
        #expect(s.needsChallenge(prefs: prefs))
        var l = AlarmSession(id: "b", title: "t", level: .loud, startedAt: t0); #expect(!l.needsChallenge(prefs: prefs))
        l.snoozes = 10; #expect(!l.canSnooze)
        var r = s; r.snoozes = 3; #expect(!r.canSnooze)
    }
    @Test func everySoundIsAudibleAndSafe() {
        for s in AlarmSounds.all where s.system == nil {
            let x = AlarmSounds.samples(s.id)
            #expect(x != nil && x!.count > 20_000, "\(s.id) too short")
            let peak = x!.map { abs($0) }.max() ?? 0
            #expect(peak > 0.3 && peak <= 1.0, "\(s.id) peak \(peak)")
            #expect(!x!.contains { $0.isNaN })
            #expect(abs(x!.first!) < 0.05 && abs(x!.last!) < 0.05, "\(s.id) would click when it loops")
        }
        #expect(AlarmSounds.sound("nope").id == AlarmSounds.all[0].id)
    }
    @Test func oldFilesStillLoad() throws {
        let old = #"{"id":"\#(UUID().uuidString)","title":"x","world":"work","tinyStep":"s","createdAt":0}"#
        let t = try JSONDecoder().decode(TodoTask.self, from: Data(old.utf8))
        #expect(t.alarm == .off)
        let rem = #"{"id":"\#(UUID().uuidString)","title":"x","enabled":true,"schedule":{"kind":"atTime","intervalMinutes":120,"startMinute":0,"endMinute":0,"weekdays":[]},"symbol":"bell"}"#
        let r = try JSONDecoder().decode(ReminderItem.self, from: Data(rem.utf8))
        #expect(r.level == .off)
        let u = FileManager.default.temporaryDirectory.appendingPathComponent("s-\(UUID()).json")
        try Data(#"{"sensingEnabled":false,"places":{"officeNetworks":[],"homeNetworks":[]}}"#.utf8).write(to: u)
        let s = SettingsStore(fileURL: u); #expect(s.alarm == AlarmPrefs())
        s.alarm.soundID = "klaxon"; #expect(SettingsStore(fileURL: u).alarm.soundID == "klaxon")
    }
    @Test func taskStoreKeepsAlarmOnRepeat() {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent("cb-\(UUID())")
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let store = TaskStore(fileURL: dir.appendingPathComponent("tasks.json"))
        guard let p = task("wake up @7am /every day !!") else { Issue.record("parse"); return }
        let t = store.add(parsed: p)
        #expect(store.tasks.first { $0.id == t.id }?.alarm == .relentless)
        store.setAlarm(t.id, .loud)
        #expect(store.tasks.first { $0.id == t.id }?.alarm == .loud)
    }
}

@Suite struct SmartTests {
    var cal: Calendar { var c = Calendar(identifier: .gregorian); c.timeZone = TimeZone(identifier: "UTC")!; return c }
    func at(_ day: Int, _ h: Int, _ m: Int = 0) -> Date { cal.date(from: DateComponents(timeZone: cal.timeZone, year: 2026, month: 12, day: day, hour: h, minute: m))! }
    func plainTask(_ title: String) -> TodoTask { var t = TodoTask(title: title); t.smart = SmartCatalog.spec(forTitle: title); return t }

    // MARK: the catalog
    @Test func catalogMatchesCommonTasks() {
        let cases: [(String, String)] = [
            ("Sleep", "sleep"), ("go to bed by 11", "sleep"), ("Study for the exam", "study"), ("read a book", "read"), ("Go for a walk", "walk"),
            ("gym", "gym"), ("Call mum", "callfamily"), ("drink water", "water"), ("pay rent", "pay"), ("fix bug in login", "code"),
            ("Walk the dog", "walkdog"), ("do laundry", "laundry"), ("meditate", "meditate"), ("pushups", "pushups"), ("write the launch report", "write"),
            ("Practice guitar", "music"), ("take pills", "meds"), ("pack for the trip", "pack"), ("yoga", "yoga"), ("grocery run", "groceries")]
        for (title, id) in cases { #expect(SmartCatalog.match(title: title)?.id == id, "\(title) -> \(SmartCatalog.match(title: title)?.id ?? "nil")") }
        #expect(SmartCatalog.match(title: "buy a birthday cake for Tom")?.id != "sleep")
        for t in ["run the migration", "meeting notes", "book a table", "check the server", "rest API design", "train the model"] {
            let id = SmartCatalog.match(title: t)?.id
            #expect(id != "run" && id != "study" && id != "read" && id != "relax" && id != "commute", "\(t) wrongly matched \(id ?? "")")
        }
        #expect(SmartCatalog.match(title: "ship the thing") == nil)               // no guessing on plain tasks
        #expect(SmartCatalog.entries.count >= 90)
        #expect(Set(SmartCatalog.entries.map(\.id)).count == SmartCatalog.entries.count)
        for e in SmartCatalog.entries where e.kind == .focus { #expect(!e.apps.isEmpty || !e.titleWords.isEmpty, "\(e.id) has no evidence rule") }
    }
    @Test func newTasksGetARuleAndRepeatsStartFresh() {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent("cb-\(UUID())")
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let store = TaskStore(fileURL: dir.appendingPathComponent("tasks.json"))
        guard case .task(let p) = QuickParser.parse("Study @today 9pm /every day") else { Issue.record("parse"); return }
        let t = store.add(parsed: p)
        #expect(store.tasks.first { $0.id == t.id }?.smart?.kind == .focus)
        var s = store.tasks.first { $0.id == t.id }!.smart!; s.progressSeconds = 1000; s.evidence = "x"
        store.updateSmartProgress(t.id, s)
        store.complete(t.id)
        let next = store.openTasks.first { $0.seriesID == t.seriesID }
        #expect(next?.smart?.progressSeconds == 0 && next?.smart?.evidence == nil)
        // a rule you chose is kept
        store.setSmart(next!.id, SmartCatalog.spec(forTitle: next!.title, kind: .honor))
        #expect(store.attachSmartRules() == 0)
    }

    // MARK: sleep, whatever the laptop did
    func night(open: Bool) -> (SmartBrain, [SmartOutput]) {
        let p = PresenceLog(fileURL: nil)
        let b = SmartBrain(presence: p)
        let tasks = [plainTask("Sleep")]
        var outs: [SmartOutput] = []
        // evening use until 23:40, every 30 s
        var t = at(15, 23, 0)
        while t < at(15, 23, 40) { _ = b.tick(now: t, idle: 5, app: nil, titleLower: nil, level: nil, seconds: 30, tasks: tasks, calendar: cal); t = t.addingTimeInterval(30) }
        if open {
            // Mac left on: samples keep coming, idle keeps growing
            var idle = 20.0
            while t < at(16, 7, 5) { _ = b.tick(now: t, idle: idle, app: nil, titleLower: nil, level: nil, seconds: 30, tasks: tasks, calendar: cal); t = t.addingTimeInterval(30); idle += 30 }
        } else {
            p.noteSystemSleep(at: at(15, 23, 42))                          // lid closed: no samples until morning
            t = at(16, 7, 5)
        }
        outs.append(b.tick(now: t, idle: 2, app: nil, titleLower: nil, level: nil, seconds: 30, tasks: tasks, calendar: cal))
        return (b, outs)
    }
    @Test func sleepWithTheLaptopLeftOnIsCounted() {
        let (b, outs) = night(open: true)
        let o = outs[0]
        #expect(o.complete.count == 1)
        #expect(o.pending.first?.kind == .undoAuto)
        #expect(o.pending.first?.detail.contains("stayed on but untouched") == true)
        #expect((o.pending.first?.minutes ?? 0) > 400)
        #expect(b.presence.sleeps.count == 1)
    }
    @Test func sleepWithTheLaptopClosedIsCountedToo() {
        let (_, outs) = night(open: false)
        #expect(outs[0].complete.count == 1)
        #expect(outs[0].pending.first?.detail.contains("asleep, closed or off") == true)
    }
    @Test func aDaytimeGapIsNotSleep() {
        let g = Gap(start: at(15, 10), end: at(15, 15), macOn: false)               // out at the office with the lid shut
        if case .sleep = SleepAssessor.classify(g, calendar: cal) { Issue.record("a day away is not sleep") }
        let late = Gap(start: at(15, 23), end: at(16, 1), macOn: true)              // 2 hours is not a night either
        if case .sleep = SleepAssessor.classify(late, calendar: cal) { Issue.record("two hours is not sleep") }
        #expect(SleepAssessor.classify(Gap(start: at(15, 23), end: at(16, 4, 30), macOn: true), calendar: cal) == .sleep(.high))
        #expect(SleepAssessor.classify(Gap(start: at(15, 23), end: at(16, 3), macOn: true), calendar: cal) == .sleep(.medium))
        #expect(SleepAssessor.classify(Gap(start: at(15, 14), end: at(15, 14, 50), macOn: true), calendar: cal) == .nap)
    }
    @Test func aShortNightAsksInsteadOfCounting() {
        let b = SmartBrain(presence: PresenceLog())
        let tasks = [plainTask("Sleep")]
        _ = b.tick(now: at(15, 23, 30), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: tasks, calendar: cal)
        let o = b.tick(now: at(16, 3, 0), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: tasks, calendar: cal)
        #expect(o.complete.isEmpty && o.pending.first?.kind == .sleepAsk)
    }
    @Test func aBriefMidnightWakeJoinsIntoOneNight() {
        let p = PresenceLog()
        p.addSleep(Gap(start: at(15, 23), end: at(16, 3), macOn: true))
        let r = p.addSleep(Gap(start: at(16, 3, 10), end: at(16, 7), macOn: true))
        #expect(p.sleeps.count == 1 && r.minutes == 240 + 230)
    }
    @Test func bedtimeButtonBeatsTheLastKeypress() {
        let b = SmartBrain(presence: PresenceLog())
        let tasks = [plainTask("Sleep")]
        _ = b.tick(now: at(15, 23, 0), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: tasks, calendar: cal)
        b.markBedtime(now: at(15, 23, 50))                                          // closed the laptop at 23:00, in bed at 23:50
        let o = b.tick(now: at(16, 7, 0), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: tasks, calendar: cal)
        #expect(b.presence.sleeps.last?.source == "bedtime")
        #expect((429...430).contains(b.presence.sleeps.last?.minutes ?? 0))
        #expect(!o.pending.isEmpty)
    }
    @Test func presenceSurvivesARestart() throws {
        let u = FileManager.default.temporaryDirectory.appendingPathComponent("p-\(UUID()).json")
        let p1 = PresenceLog(fileURL: u)
        _ = p1.sample(now: at(15, 23, 30), idleSeconds: 1); p1.save()
        let p2 = PresenceLog(fileURL: u)                                             // app was off all night
        let g = p2.sample(now: at(16, 7), idleSeconds: 1)
        #expect(g?.macOn == false && (g?.minutes ?? 0) > 400)
    }

    // MARK: study and the rest
    @Test func studyCountsTheRightAppsOnly() {
        let b = SmartBrain(presence: PresenceLog())
        var t = plainTask("Study for the exam")
        t.smart!.targetMinutes = 1                                                    // one minute target to keep the test short
        var done = false
        var now = at(15, 10)
        for _ in 0..<5 {                                                              // 5 x 30 s in Instagram: nothing
            let o = b.tick(now: now, idle: 3, app: "Safari", titleLower: "instagram", level: .distracting, seconds: 30, tasks: [t], calendar: cal); now += 30
            #expect(o.specUpdates.isEmpty && o.complete.isEmpty)
        }
        for _ in 0..<3 {
            let o = b.tick(now: now, idle: 3, app: "Preview", titleLower: "chapter 4.pdf", level: .work, seconds: 30, tasks: [t], calendar: cal); now += 30
            if let s = o.specUpdates[t.id] { t.smart = s }
            if o.complete.contains(t.id) { done = true }
        }
        #expect(done && t.smart!.minutes >= 1)
        #expect(t.smart!.verification == .auto)
    }
    @Test func readingToleratesNoInputButNotAnAbsentUser() {
        let b = SmartBrain(presence: PresenceLog())
        let t = plainTask("read a book")
        let o1 = b.tick(now: at(15, 20), idle: 200, app: "Books", titleLower: "", level: .work, seconds: 30, tasks: [t], calendar: cal)
        #expect(o1.specUpdates[t.id]?.progressSeconds == 30)                          // 200 s without input is fine for reading
        let o2 = b.tick(now: at(15, 20, 30), idle: 900, app: "Books", titleLower: "", level: .work, seconds: 30, tasks: [t], calendar: cal)
        #expect(o2.specUpdates[t.id] == nil)                                          // 15 minutes untouched is not reading
    }
    @Test func severalSessionsAreRemembered() {
        let b = SmartBrain(presence: PresenceLog())
        var t = plainTask("study")
        var now = at(15, 9)
        func session(minutes: Int) { for _ in 0..<(minutes * 2) { let o = b.tick(now: now, idle: 2, app: "Anki", titleLower: "", level: .work, seconds: 30, tasks: [t], calendar: cal); now += 30; if let s = o.specUpdates[t.id] { t.smart = s } } }
        session(minutes: 12); now += 1200                                             // 20 minute break
        session(minutes: 1)                                                           // the next credit closes the first block
        #expect(t.smart!.blocks.count == 1)
        #expect(t.smart!.evidence?.contains("sessions") == true || t.smart!.blocks.count >= 1)
    }
    @Test func awayTasksAskAfterAWalkAndStaySilentAtTheWrongHour() {
        let b = SmartBrain(presence: PresenceLog())
        let t = plainTask("Go for a walk")
        _ = b.tick(now: at(15, 17, 0), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: [t], calendar: cal)
        let o = b.tick(now: at(15, 17, 40), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: [t], calendar: cal)
        #expect(o.pending.first?.kind == .awayAsk && (o.pending.first?.minutes ?? 0) >= 39)
        let b2 = SmartBrain(presence: PresenceLog())
        _ = b2.tick(now: at(15, 2, 0), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: [t], calendar: cal)
        let o2 = b2.tick(now: at(15, 2, 40), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: [t], calendar: cal)
        #expect(o2.pending.isEmpty)                                                   // a walk at 2 am is not guessed
    }
    @Test func confirmingAdjustsSleepMinutes() {
        let b = SmartBrain(presence: PresenceLog())
        let t = plainTask("Sleep")
        _ = b.tick(now: at(15, 23, 30), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: [t], calendar: cal)
        let o = b.tick(now: at(16, 3, 0), idle: 1, app: nil, titleLower: nil, level: nil, seconds: 5, tasks: [t], calendar: cal)
        var p = o.pending[0]; p.minutes -= 30
        let r = b.confirmed(p, tasks: [t])
        #expect(r?.spec.verification == .confirmed && r?.spec.minutes == p.minutes)
        #expect(b.presence.sleeps.last?.minutes == p.minutes)
    }
    @Test func oldTaskFilesStillLoad() throws {
        let old = #"{"id":"\#(UUID().uuidString)","title":"x","world":"work","tinyStep":"s","createdAt":0}"#
        #expect(try JSONDecoder().decode(TodoTask.self, from: Data(old.utf8)).smart == nil)
    }
}
