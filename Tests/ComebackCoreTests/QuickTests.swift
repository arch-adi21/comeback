import Testing
import Foundation
@testable import ComebackCore

func qtmp(_ n: String) -> URL {
    FileManager.default.temporaryDirectory.appendingPathComponent("quick-\(UUID().uuidString)/\(n)")
}

@Suite struct QuickTests {
    // Wednesday 2024-01-03 10:00 UTC-ish; use a fixed gregorian calendar in UTC so tests are stable anywhere
    var cal: Calendar { var c = Calendar(identifier: .gregorian); c.timeZone = TimeZone(identifier: "UTC")!; return c }
    var now: Date { cal.date(from: DateComponents(year: 2024, month: 1, day: 3, hour: 10, minute: 0))! }   // a Wednesday
    func parse(_ s: String) -> ParsedInput { QuickParser.parse(s, now: now, calendar: cal) }
    func date(_ y: Int, _ m: Int, _ d: Int, _ h: Int = 0, _ mi: Int = 0) -> Date {
        cal.date(from: DateComponents(year: y, month: m, day: d, hour: h, minute: mi))!
    }

    // ---- recurrence ----
    @Test func dailyAndEveryNDays() {
        #expect(Recurrence.daily().next(after: now, calendar: cal) == date(2024, 1, 4, 10))
        #expect(Recurrence.daily(3).next(after: now, calendar: cal) == date(2024, 1, 6, 10))
    }
    @Test func weeklyPicksNextListedDay() {
        let r = Recurrence.weekly([2, 4])                                     // Mon, Wed
        #expect(r.next(after: now, calendar: cal) == date(2024, 1, 8, 10))   // from Wed -> next Mon
        #expect(Recurrence.workdays.next(after: date(2024, 1, 5, 10), calendar: cal) == date(2024, 1, 8, 10)) // Fri -> Mon
    }
    @Test func monthlyClampsToShortMonths() {
        let r = Recurrence.monthly(day: 31)
        #expect(r.next(after: date(2024, 1, 31, 12), calendar: cal) == date(2024, 2, 29, 12))   // leap year
        #expect(r.next(after: date(2024, 1, 10, 12), calendar: cal) == date(2024, 1, 31, 12))
    }
    @Test func recurrenceSummaries() {
        #expect(Recurrence.daily().summary == "every day")
        #expect(Recurrence.workdays.summary == "weekdays")
        #expect(Recurrence.weekly([2, 4]).summary == "every Mon, Wed")
        #expect(Recurrence.daily(7).summary == "every week")
    }

    // ---- reminder schedules ----
    @Test func intervalWindowOnWorkdays() {
        let s = ReminderSchedule.interval(every: 120, from: 600, to: 1080, weekdays: [2, 3, 4, 5, 6])
        #expect(s.next(after: date(2024, 1, 3, 9), calendar: cal) == date(2024, 1, 3, 10))
        #expect(s.next(after: date(2024, 1, 3, 10), calendar: cal) == date(2024, 1, 3, 12))
        #expect(s.next(after: date(2024, 1, 3, 18), calendar: cal) == date(2024, 1, 4, 10))      // window ended
        #expect(s.next(after: date(2024, 1, 5, 18), calendar: cal) == date(2024, 1, 8, 10))      // Fri evening -> Mon
    }
    @Test func atTimeSchedule() {
        let s = ReminderSchedule.at(minute: 22 * 60 + 30)
        #expect(s.next(after: now, calendar: cal) == date(2024, 1, 3, 22, 30))
        #expect(s.next(after: date(2024, 1, 3, 23), calendar: cal) == date(2024, 1, 4, 22, 30))
    }

    // ---- parser: tasks ----
    @Test func plainTaskWithWorld() {
        guard case .task(let t) = parse("#atlas fix sms routing") else { Issue.record("not a task"); return }
        #expect(t.title == "fix sms routing" && t.world == .atlas && t.due == nil && t.recurrence == nil)
    }
    @Test func tomorrowWithTimeAndPlace() {
        guard case .task(let t) = parse("send invoice @tomorrow 5pm @office #work") else { Issue.record("not a task"); return }
        #expect(t.title == "send invoice" && t.world == .work && t.place == .office)
        #expect(t.due == date(2024, 1, 4, 17) && t.dueHasTime)
    }
    @Test func dayNameMeansNextOneNeverToday() {
        guard case .task(let t) = parse("review @wed") else { Issue.record("not a task"); return }     // today is Wednesday
        #expect(t.due == date(2024, 1, 10) && !t.dueHasTime)
        guard case .task(let u) = parse("review @fri") else { Issue.record("not a task"); return }
        #expect(u.due == date(2024, 1, 5))
    }
    @Test func relativeAndClockOnly() {
        guard case .task(let a) = parse("call @in 2h") else { Issue.record("x"); return }
        #expect(a.due == date(2024, 1, 3, 12) && a.dueHasTime)
        guard case .task(let b) = parse("call @9am") else { Issue.record("x"); return }                 // already past 9am today
        #expect(b.due == date(2024, 1, 4, 9))
        guard case .task(let c) = parse("call @5:30pm") else { Issue.record("x"); return }
        #expect(c.due == date(2024, 1, 3, 17, 30))
    }
    @Test func repeatingTaskAndBoss() {
        guard case .task(let t) = parse("#orbit weekly report /every mon,fri /boss") else { Issue.record("x"); return }
        #expect(t.recurrence == .weekly([2, 6]) && t.isBoss && t.world == .orbit && t.title == "weekly report")
        #expect(t.due != nil)                                   // a repeating task starts today
    }
    @Test func everyForms() {
        func rec(_ s: String) -> Recurrence? { if case .task(let t) = parse(s) { return t.recurrence }; return nil }
        #expect(rec("a /every day") == .daily())
        #expect(rec("a /every weekday") == .workdays)
        #expect(rec("a /every 2 days") == .daily(2))
        #expect(rec("a /every week") == .daily(7))
        #expect(rec("a /every month @tomorrow")?.dayOfMonth == 0 || rec("a /every month @tomorrow")?.dayOfMonth == 4)
    }
    @Test func hoursNotAllowedForTasks() {
        guard case .invalid = parse("stretch /every 2h") else { Issue.record("should be invalid"); return }
    }
    @Test func unknownHashStaysInTitle() {
        guard case .task(let t) = parse("#bogus hello") else { Issue.record("x"); return }
        #expect(t.title == "#bogus hello" && t.world == .life)
    }
    @Test func emptyIsInvalid() {
        guard case .invalid = parse("   ") else { Issue.record("x"); return }
        guard case .invalid = parse("#atlas") else { Issue.record("x"); return }
    }

    // ---- parser: reminders and actions ----
    @Test func presetCommandsAndOverrides() {
        guard case .reminder(let r) = parse("/water every 90m @office") else { Issue.record("x"); return }
        #expect(r.presetKey == "water" && r.schedule?.intervalMinutes == 90 && r.place == .office)
        guard case .reminder(let d) = parse("/stretch") else { Issue.record("x"); return }
        #expect(d.schedule?.intervalMinutes == 60)
    }
    @Test func oneOffAndRepeatingReminders() {
        guard case .reminder(let a) = parse("/remind call mum @5pm") else { Issue.record("x"); return }
        #expect(a.once == date(2024, 1, 3, 17) && a.title == "call mum")
        guard case .reminder(let b) = parse("/remind stand-up @10am /every weekday") else { Issue.record("x"); return }
        #expect(b.schedule == .at(minute: 600, weekdays: [2, 3, 4, 5, 6]))
        guard case .reminder(let c) = parse("/remind tea /every 45m") else { Issue.record("x"); return }
        #expect(c.schedule?.kind == .interval && c.schedule?.intervalMinutes == 45)
        guard case .invalid = parse("/remind call mum") else { Issue.record("needs a time"); return }
    }
    @Test func actionCommands() {
        #expect(parse("/done") == .action(.doneTop))
        #expect(parse("/start") == .action(.startTop))
        #expect(parse("/boss") == .action(.bossTop))
        #expect(parse("/pause 2h") == .action(.pauseNudges(minutes: 120)))
        #expect(parse("/pause") == .action(.pauseNudges(minutes: 60)))
        #expect(parse("/snooze 30m") == .action(.snoozeTop(minutes: 30)))
        #expect(parse("/resume") == .action(.resumeNudges))
        #expect(parse("/sensing off") == .action(.sensing(false)))
        #expect(parse("/worlds") == .action(.openWorlds))
    }

    // ---- suggestions ----
    @Test func suggestionsForEachSymbol() {
        #expect(QuickSuggest.suggestions(for: "fix #at").map(\.label) == ["#atlas"])
        #expect(QuickSuggest.suggestions(for: "x #").count == World.allCases.count)
        #expect(QuickSuggest.suggestions(for: "x @to").map(\.label) == ["@today", "@tomorrow"])
        #expect(QuickSuggest.suggestions(for: "/wa").map(\.label) == ["/water"])
        #expect(QuickSuggest.suggestions(for: "nothing here").isEmpty)
        #expect(QuickSuggest.suggestions(for: "ends with space ").isEmpty)
    }
    @Test func applyingASuggestion() {
        let s = QuickSuggest.suggestions(for: "fix sms #at")[0]
        #expect(QuickSuggest.apply(s, to: "fix sms #at") == "fix sms #atlas ")
    }

    // ---- reminder engine ----
    func item(_ sched: ReminderSchedule, place: PlaceHint? = nil, once: Date? = nil) -> ReminderItem {
        ReminderItem(title: "Water", enabled: true, schedule: sched, place: place, once: once)
    }
    let every2h = ReminderSchedule.interval(every: 120, from: 600, to: 1080)

    @Test func firesOnTimeThenOneRepeatThenSilent() {
        let e = ReminderEngine(); let it = item(every2h)
        func tick(_ d: Date) -> [ReminderFire] { e.tick(now: d, items: [it], meeting: .none, place: .home, away: false, calendar: cal) }
        _ = tick(date(2024, 1, 3, 9, 59))                                   // starts looking forward from here
        #expect(tick(date(2024, 1, 3, 10, 0)).count == 1)                   // fires at 10:00
        #expect(tick(date(2024, 1, 3, 10, 5)).isEmpty)
        let rep = tick(date(2024, 1, 3, 10, 10))
        #expect(rep.count == 1 && rep[0].isRepeat)                          // one repeat after 10 minutes
        #expect(tick(date(2024, 1, 3, 10, 20)).isEmpty)                     // then quiet
        #expect(tick(date(2024, 1, 3, 12, 0)).first?.isRepeat == false)     // next slot fires normally
    }
    @Test func acknowledgeCancelsTheRepeat() {
        let e = ReminderEngine(); let it = item(every2h)
        _ = e.tick(now: date(2024, 1, 3, 9, 59), items: [it], meeting: .none, place: .home, away: false, calendar: cal)
        _ = e.tick(now: date(2024, 1, 3, 10, 0), items: [it], meeting: .none, place: .home, away: false, calendar: cal)
        e.acknowledge(it.id)
        #expect(e.tick(now: date(2024, 1, 3, 10, 11), items: [it], meeting: .none, place: .home, away: false, calendar: cal).isEmpty)
    }
    @Test func noCatchUpAfterRestart() {
        let e = ReminderEngine(); let it = item(every2h)
        // first tick happens at 15:30: the 10, 12, 14 slots are never replayed
        let out = e.tick(now: date(2024, 1, 3, 15, 30), items: [it], meeting: .none, place: .home, away: false, calendar: cal)
        #expect(out.isEmpty)
    }
    @Test func heldDuringMeetingThenFiresWhenItEnds() {
        let e = ReminderEngine(); let it = item(every2h)
        let inMeeting = MeetingState.inMeeting(until: date(2024, 1, 3, 10, 20))
        _ = e.tick(now: date(2024, 1, 3, 9, 59), items: [it], meeting: .none, place: .home, away: false, calendar: cal)
        #expect(e.tick(now: date(2024, 1, 3, 10, 0), items: [it], meeting: inMeeting, place: .home, away: false, calendar: cal).isEmpty)
        #expect(e.tick(now: date(2024, 1, 3, 10, 10), items: [it], meeting: inMeeting, place: .home, away: false, calendar: cal).isEmpty)
        #expect(e.tick(now: date(2024, 1, 3, 10, 21), items: [it], meeting: .none, place: .home, away: false, calendar: cal).count == 1)
    }
    @Test func heldTooLongIsSkippedNotStacked() {
        let e = ReminderEngine(); let it = item(every2h)
        let m = MeetingState.inMeeting(until: date(2024, 1, 3, 11, 59))
        _ = e.tick(now: date(2024, 1, 3, 9, 59), items: [it], meeting: .none, place: .home, away: false, calendar: cal)
        _ = e.tick(now: date(2024, 1, 3, 10, 0), items: [it], meeting: m, place: .home, away: false, calendar: cal)
        _ = e.tick(now: date(2024, 1, 3, 10, 31), items: [it], meeting: m, place: .home, away: false, calendar: cal)   // held > 30 min: slot dropped
        #expect(e.tick(now: date(2024, 1, 3, 11, 5), items: [it], meeting: .none, place: .home, away: false, calendar: cal).isEmpty)
        #expect(e.tick(now: date(2024, 1, 3, 12, 0), items: [it], meeting: .none, place: .home, away: false, calendar: cal).count == 1)
    }
    @Test func awayHoldsAndOfficeOnlyIsQuietAtHome() {
        let e = ReminderEngine(); let it = item(every2h)
        _ = e.tick(now: date(2024, 1, 3, 9, 59), items: [it], meeting: .none, place: .home, away: false, calendar: cal)
        #expect(e.tick(now: date(2024, 1, 3, 10, 0), items: [it], meeting: .none, place: .home, away: true, calendar: cal).isEmpty)
        #expect(e.tick(now: date(2024, 1, 3, 10, 5), items: [it], meeting: .none, place: .home, away: false, calendar: cal).count == 1)
        let e2 = ReminderEngine(); let office = item(every2h, place: .office)
        _ = e2.tick(now: date(2024, 1, 3, 9, 59), items: [office], meeting: .none, place: .home, away: false, calendar: cal)
        #expect(e2.tick(now: date(2024, 1, 3, 10, 0), items: [office], meeting: .none, place: .home, away: false, calendar: cal).isEmpty)
        let e3 = ReminderEngine()
        _ = e3.tick(now: date(2024, 1, 3, 9, 59), items: [office], meeting: .none, place: .office, away: false, calendar: cal)
        #expect(e3.tick(now: date(2024, 1, 3, 10, 0), items: [office], meeting: .none, place: .office, away: false, calendar: cal).count == 1)
    }
    @Test func oneOffFiresOnceAndStaleOnesAreDropped() {
        let e = ReminderEngine(); let it = item(.at(minute: 0), once: date(2024, 1, 3, 17))
        let out = e.tick(now: date(2024, 1, 3, 17, 0), items: [it], meeting: .none, place: .home, away: false, calendar: cal)
        #expect(out.count == 1 && out[0].isOneOff)
        #expect(e.tick(now: date(2024, 1, 3, 17, 1), items: [it], meeting: .none, place: .home, away: false, calendar: cal).isEmpty)
        let e2 = ReminderEngine()
        #expect(e2.tick(now: date(2024, 1, 3, 20), items: [it], meeting: .none, place: .home, away: false, calendar: cal).isEmpty)   // 3 h late
    }
    @Test func disabledItemsNeverFire() {
        let e = ReminderEngine(); var it = item(every2h); it.enabled = false
        _ = e.tick(now: date(2024, 1, 3, 9, 59), items: [it], meeting: .none, place: .home, away: false, calendar: cal)
        #expect(e.tick(now: date(2024, 1, 3, 10, 0), items: [it], meeting: .none, place: .home, away: false, calendar: cal).isEmpty)
    }

    // ---- library and stores ----
    @Test func libraryStartsOffAndPersists() {
        let url = qtmp("r.json")
        let a = ReminderStore(fileURL: url)
        #expect(a.items.count == ReminderLibrary.presets.count && a.active.isEmpty)
        a.enablePreset("water", schedule: .interval(every: 90))
        let b = ReminderStore(fileURL: url)
        #expect(b.active.count == 1 && b.active[0].schedule.intervalMinutes == 90)
    }

    // ---- recurring tasks in the store ----
    @Test func finishingARepeatingTaskCreatesExactlyOneNext() {
        var clock = date(2024, 1, 3, 10)
        let s = TaskStore(fileURL: qtmp("t.json"), now: { clock }, calendar: cal)
        let t = s.add(parsed: ParsedTask(title: "water plants", world: .life, due: date(2024, 1, 3), recurrence: .daily()))
        s.complete(t.id)
        #expect(s.openTasks.count == 1)
        #expect(s.openTasks[0].dueAt == date(2024, 1, 4) && s.openTasks[0].seriesID == t.seriesID)
        clock = date(2024, 1, 4, 9)
        s.complete(s.openTasks[0].id)
        #expect(s.openTasks.count == 1 && s.openTasks[0].dueAt == date(2024, 1, 5))
    }
    @Test func lateCompletionNeverCreatesBacklog() {
        var clock = date(2024, 1, 3, 10)
        let s = TaskStore(fileURL: qtmp("t.json"), now: { clock }, calendar: cal)
        let t = s.add(parsed: ParsedTask(title: "report", world: .work, due: date(2024, 1, 3), recurrence: .daily()))
        clock = date(2024, 1, 20, 10)                                           // 17 days later
        s.complete(t.id)
        #expect(s.openTasks.count == 1 && s.openTasks[0].dueAt! > clock)        // next is in the future, not 17 copies
    }
    @Test func skipCostsNothingAndSpawnsNext() {
        let s = TaskStore(fileURL: qtmp("t.json"), now: { self.now }, calendar: cal)
        let g = GameStore(fileURL: qtmp("g.json"), now: { self.now })
        s.onCompleted = { g.taskCompleted($0) }
        let t = s.add(parsed: ParsedTask(title: "gym", world: .life, due: date(2024, 1, 3), recurrence: .daily()))
        s.skip(t.id)
        #expect(s.openTasks.count == 1 && s.openTasks[0].dueAt == date(2024, 1, 4))
        #expect(g.totalXP == 0)
    }
    @Test func rollForwardMovesOldRepeatsQuietly() {
        var clock = date(2024, 1, 3, 10)
        let s = TaskStore(fileURL: qtmp("t.json"), now: { clock }, calendar: cal)
        _ = s.add(parsed: ParsedTask(title: "daily", world: .life, due: date(2024, 1, 3), recurrence: .daily()))
        clock = date(2024, 1, 10, 8)
        s.rollForward()
        #expect(s.openTasks.count == 1 && s.openTasks[0].dueAt! >= date(2024, 1, 10))
    }
    @Test func oldFilesWithoutNewFieldsStillLoad() throws {
        let url = qtmp("t.json")
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try #"[{"id":"7159181D-15D3-408C-913A-6805765214FA","title":"old","world":"atlas","tinyStep":"x","createdAt":"2026-12-15T15:25:11Z","isBoss":false,"focusSeconds":0}]"#
            .write(to: url, atomically: true, encoding: .utf8)
        let s = TaskStore(fileURL: url)
        #expect(s.tasks[0].dueAt == nil && s.tasks[0].recurrence == nil && s.tasks[0].place == nil)
    }

    // ---- runner ----
    @Test func runnerAppliesEachKind() {
        let ts = TaskStore(fileURL: qtmp("t.json"), now: { self.now }, calendar: cal), rs = ReminderStore(fileURL: qtmp("r.json"))
        func run(_ line: String) -> QuickFeedback { QuickRunner.run(parse(line), tasks: ts, reminders: rs, now: now, calendar: cal) }
        #expect(run("#atlas ship fix @tomorrow").ok && ts.openTasks.count == 1)
        #expect(run("/water every 90m").ok && rs.active.first?.presetKey == "water")
        #expect(run("/remind call mum @5pm").ok && rs.active.count == 2)
        #expect(run("/start").ok && ts.tasks[0].startedAt != nil)
        #expect(run("/boss").ok && ts.tasks[0].isBoss)
        #expect(run("/done").ok && ts.openTasks.isEmpty)
        #expect(run("/start").ok == false)                                      // nothing left to start
        #expect(run("/pause 2h").effect == .pauseNudges(minutes: 120))
        #expect(run("/sensing on").effect == .sensing(true))
        #expect(run("/remind nope").ok == false)
    }
}
