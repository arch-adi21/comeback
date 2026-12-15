import Testing
import Foundation
@testable import ComebackCore

@Suite struct ActivityTests {
    let c = ActivityClassifier()
    func judge(_ app: String, _ title: String? = nil, idle: Double = 0, ctx: ActivityContext = ActivityContext()) -> Judgement {
        c.judge(app: app, title: title, idleSeconds: idle, context: ctx)
    }

    // ---- levels and mapping ----
    @Test func levelWeightsAreRescueTimeStyle() {
        #expect(Level.allCases.map(\.weight) == [0, 25, 50, 75, 100])
        #expect(Level.deep > Level.work && Level.work > Level.neutral)
    }
    @Test func categoriesForTheNudgeEngine() {
        #expect(Judgement(level: .deep, reason: "").category == .focused)
        #expect(Judgement(level: .work, reason: "").category == .focused)
        #expect(Judgement(level: .neutral, reason: "").category == .neutral)
        #expect(Judgement(level: .personal, reason: "").category == .neutral)      // personal time never triggers a nudge
        #expect(Judgement(level: .distracting, reason: "").category == .offTask)
        #expect(Judgement(level: .work, kind: .meeting, reason: "").category == .meeting)
        #expect(Judgement(level: .neutral, kind: .idle, reason: "").category == .idle)
    }

    // ---- built-in knowledge ----
    @Test func codingToolsAreDeepWork() {
        #expect(judge("Xcode").level == .deep)
        #expect(judge("Terminal", "zsh").level == .deep)
    }
    @Test func siteInBrowserTitleBeatsTheBrowser() {
        #expect(judge("Safari", "Fix login by x - Pull Request - GitHub").level == .deep)
        #expect(judge("Google Chrome", "Funny cats - YouTube").level == .distracting)
        #expect(judge("Safari", "Amazon.in: gadgets").level == .personal)
    }
    @Test func plainBrowsingIsNeutralWithAnHonestReason() {
        let j = judge("Safari", "Some random page")
        #expect(j.level == .neutral && j.reason.contains("nothing recognised"))
    }
    @Test func learningVideosAreNotDistractions() {
        let j = judge("Google Chrome", "SwiftUI Tutorial for beginners - YouTube")
        #expect(j.level == .neutral && j.reason.contains("Learning"))
        #expect(judge("Google Chrome", "Funny cats - YouTube").level == .distracting)
    }
    @Test func communicationIsNeutralNotPunished() {
        #expect(judge("Slack").level == .neutral)
        #expect(judge("Microsoft Teams").level == .neutral)
    }
    @Test func watchingAVideoWithNoInputIsStillJudgedNotAway() {
        let netflix = judge("Safari", "Netflix - Stranger Things", idle: 900)           // 15 minutes, hands off
        #expect(netflix.kind == .normal && netflix.level == .distracting && !netflix.onTask)
        let lecture = judge("Google Chrome", "Distributed systems lecture - YouTube", idle: 900)
        #expect(lecture.kind == .normal && lecture.level == .neutral)                    // a lecture is learning, not distraction
        #expect(judge("Safari", "Netflix - Stranger Things", idle: 3600).kind == .idle)  // an hour with no input: gone
        #expect(judge("Xcode", "main.swift", idle: 900).kind == .idle)                   // no video, no input: away
    }
    @Test func idleAndMeetingsComeFirst() {
        #expect(judge("Xcode", idle: 500).kind == .idle)
        var ctx = ActivityContext(); ctx.inMeeting = true
        let m = judge("Safari", "YouTube", idle: 500, ctx: ctx)        // listening in a meeting is not "away"
        #expect(m.kind == .meeting)
    }

    // ---- task and world evidence ----
    @Test func activeTaskTurnsNeutralBrowsingIntoWorkForThatTask() {
        let task = TodoTask(title: "Fix SMPP routing bug", world: .atlas)
        var ctx = ActivityContext(); ctx.activeTask = TaskContext.from(task: task)
        let j = judge("Safari", "smpp error codes - Telecom wiki", ctx: ctx)
        #expect(j.level == .work && j.world == .atlas && j.onTask && j.reason.contains("Matches your task"))
    }
    @Test func evidenceNeverRescuesDistractingTime() {
        let task = TodoTask(title: "Netflix churn analysis", world: .work)
        var ctx = ActivityContext(); ctx.activeTask = TaskContext.from(task: task)
        #expect(judge("Google Chrome", "Netflix - Watch Now", ctx: ctx).level == .distracting)
    }
    @Test func worldKeywordsAttributeWorkEvenWithoutAnActiveTask() {
        var ctx = ActivityContext(); ctx.worldKeywords = Keywords.forWorlds(tasks: [])
        let j = judge("Safari", "Orbit roadmap - doc", ctx: ctx)
        #expect(j.world == .orbit && j.level >= .work && !j.onTask)
    }
    @Test func keywordExtractionDropsFillerAndShortWords() {
        let k = Keywords.extract("Fix the login bug with Stripe webhooks")
        #expect(k.contains("login") && k.contains("stripe") && k.contains("webhooks"))
        #expect(!k.contains("with") && !k.contains("the") && !k.contains("bug"))
    }
    @Test func worldKeywordsLearnFromRecentTaskTitles() {
        let t = TodoTask(title: "Migrate billing ledger", world: .orbit)
        #expect(Keywords.forWorlds(tasks: [t])[.orbit]?.contains("ledger") == true)
    }

    // ---- teaching ----
    @Test func yourRuleBeatsEverythingAndNewestWins() {
        var ctx = ActivityContext()
        ctx.userRules = [UserRule(isApp: false, pattern: "youtube", level: .work),
                         UserRule(isApp: false, pattern: "youtube", level: .distracting)]
        #expect(judge("Safari", "cats - YouTube", ctx: ctx).level == .distracting)
        ctx.userRules = [UserRule(isApp: true, pattern: "slack", level: .work)]
        let j = judge("Slack", ctx: ctx)
        #expect(j.level == .work && j.reason.contains("Your rule"))
    }
    @Test func suggestedRuleUsesSiteForBrowsersAndAppOtherwise() {
        #expect(ActivityClassifier.suggestedRule(app: "Safari", title: "Pull Request #4 \u{00B7} GitHub") == SuggestedRule(isApp: false, pattern: "github"))
        #expect(ActivityClassifier.suggestedRule(app: "Safari", title: "Home / X").isApp)       // "x" is too short to be a safe site rule
        #expect(ActivityClassifier.suggestedRule(app: "Figma", title: "Design") == SuggestedRule(isApp: true, pattern: "figma"))
    }
    @Test func ruleStorePersistsAndReplacesSamePattern() {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("rules-\(UUID().uuidString)/rules.json")
        let a = RuleStore(fileURL: url)
        a.teach(SuggestedRule(isApp: true, pattern: "Slack"), level: .work)
        a.teach(SuggestedRule(isApp: true, pattern: "slack"), level: .personal)
        let b = RuleStore(fileURL: url)
        #expect(b.rules.count == 1 && b.rules[0].level == .personal && b.rules[0].pattern == "slack")
    }

    // ---- meeting fusion ----
    let t0 = Date(timeIntervalSince1970: 1_700_000_000)
    func at(_ m: Double) -> Date { t0.addingTimeInterval(m * 60) }
    let inCal = MeetingState.inMeeting(until: Date(timeIntervalSince1970: 1_700_003_600))

    @Test func calendarMeetingWithLiveCallIsAMeeting() {
        let f = MeetingFusion()
        let s = f.update(now: at(1), calendar: inCal, signals: CallSignals(mic: true), frontApp: "Microsoft Teams", title: nil)
        #expect(s.inMeeting && s.source == .calendar)
    }
    @Test func unplannedCallIsDetectedAsAdHoc() {
        let f = MeetingFusion()
        let s = f.update(now: at(1), calendar: .none, signals: CallSignals(mic: true, camera: true), frontApp: "zoom.us", title: nil)
        #expect(s.inMeeting && s.source == .adhoc)
    }
    @Test func aLiveCameraAloneNeverStartsACall() {
        let f = MeetingFusion()
        for m in stride(from: 0.0, to: 600, by: 5) {      // a virtual camera that is "on" for 10 hours
            #expect(!f.update(now: at(m), calendar: .none, signals: CallSignals(camera: true), frontApp: "Xcode", title: nil).inMeeting)
        }
    }
    @Test func aStartedCallContinuesWhenTheMeetingWindowGoesBehind() {
        let f = MeetingFusion()
        #expect(f.update(now: at(0), calendar: .none, signals: CallSignals(mic: true, camera: true), frontApp: "zoom.us", title: nil).inMeeting)
        var last = MeetingStatus.none
        for m in stride(from: 0.5, to: 30, by: 0.5) {     // working in Notes while the call carries on
            last = f.update(now: at(m), calendar: .none, signals: CallSignals(mic: true), frontApp: "Notes", title: nil)
        }
        #expect(last.inMeeting && last.source == .adhoc)
        let ended = f.update(now: at(31), calendar: .none, signals: CallSignals(), frontApp: "Notes", title: nil)    // hung up
        #expect(!ended.inMeeting)
    }
    @Test func micAloneInADictationAppIsNotACall() {
        let f = MeetingFusion()
        let s = f.update(now: at(1), calendar: .none, signals: CallSignals(mic: true), frontApp: "Wispr Flow", title: nil)
        #expect(!s.inMeeting)
    }
    @Test func mutedCalendarMeetingIsHeldThenReleasedWhenNobodyIsThere() {
        let f = MeetingFusion()
        _ = f.update(now: at(0), calendar: inCal, signals: CallSignals(), frontApp: "Notes", title: nil)
        #expect(f.update(now: at(5), calendar: inCal, signals: CallSignals(), frontApp: "Notes", title: nil).inMeeting)   // grace for muted listening
        let late = f.update(now: at(12), calendar: inCal, signals: CallSignals(), frontApp: "Notes", title: nil)
        #expect(!late.inMeeting && late.note.contains("normal time"))                                                     // probably skipped
    }
    @Test func meetingAppInFrontKeepsACalendarMeetingAlive() {
        let f = MeetingFusion()
        _ = f.update(now: at(0), calendar: inCal, signals: CallSignals(), frontApp: "Microsoft Teams", title: nil)
        #expect(f.update(now: at(30), calendar: inCal, signals: CallSignals(), frontApp: "Microsoft Teams", title: nil).inMeeting)
    }
    @Test func googleMeetInABrowserTabCounts() {
        #expect(MeetingFusion.isMeetingApp("Google Chrome", title: "Meet - abc-defg-hij"))
        #expect(!MeetingFusion.isMeetingApp("Google Chrome", title: "Some article"))
    }

    // ---- meeting detection WITHOUT any mic or camera signals (the baseline must stand on its own) ----
    @Test func joinedOnlineMeetingHoldsForTheWholeEventEvenWhenYouWorkMuted() {
        let f = MeetingFusion()
        #expect(f.update(now: at(0), calendar: inCal, frontApp: "Microsoft Teams", title: "Sprint review | Microsoft Teams").inMeeting)
        for m in stride(from: 1.0, to: 55, by: 1) {          // working in Xcode, muted, for almost an hour
            #expect(f.update(now: at(m), calendar: inCal, frontApp: "Xcode", title: nil).inMeeting)
        }
    }
    @Test func onlineMeetingYouNeverJoinedBecomesNormalTimeAfterEightMinutes() {
        let f = MeetingFusion()
        #expect(f.update(now: at(0), calendar: inCal, frontApp: "Xcode", title: nil).inMeeting)       // waiting, you may be about to join
        #expect(f.update(now: at(7), calendar: inCal, frontApp: "Xcode", title: nil).inMeeting)
        let s = f.update(now: at(9), calendar: inCal, frontApp: "Xcode", title: nil)
        #expect(!s.inMeeting && s.note.contains("did not join"))
    }
    @Test func inPersonMeetingCountsUnlessYouKeepWorkingActively() {
        let f = MeetingFusion()
        var last = MeetingStatus.none
        for m in stride(from: 0.0, to: 2.5, by: 0.5) {        // idle or just the laptop open: still the meeting
            last = f.update(now: at(m), calendar: inCal, calendarOnline: false, frontApp: "Notes", title: nil, userActive: false)
        }
        #expect(last.inMeeting && last.note.contains("In-person"))
        for m in stride(from: 2.5, to: 7, by: 0.5) {          // typing in Xcode for several minutes
            last = f.update(now: at(m), calendar: inCal, calendarOnline: false, frontApp: "Xcode", title: nil, userActive: true)
        }
        #expect(!last.inMeeting && last.note.contains("working"))
    }
    @Test func unplannedCallIsRecognisedFromTheWindowTitleAndLingersThreeMinutes() {
        let f = MeetingFusion()
        #expect(f.update(now: at(0), calendar: .none, frontApp: "Microsoft Teams", title: "Meeting with Asha | Microsoft Teams").source == .adhoc)
        #expect(f.update(now: at(2), calendar: .none, frontApp: "Notes", title: nil).inMeeting)       // window went behind
        #expect(!f.update(now: at(4), calendar: .none, frontApp: "Notes", title: nil).inMeeting)      // lingered 3 minutes, then over
    }
    @Test func aTeamsChatWindowIsNotACall() {
        #expect(!MeetingFusion.isCallWindow("Microsoft Teams", title: "Chat | Microsoft Teams"))
        #expect(MeetingFusion.isCallWindow("Microsoft Teams", title: "Meeting with Asha | Microsoft Teams"))
        #expect(MeetingFusion.isCallWindow("zoom.us", title: "Zoom Meeting"))
        #expect(MeetingFusion.isCallWindow("Google Chrome", title: "Meet - abc-defg-hij"))
        #expect(!MeetingFusion.isCallWindow("Slack", title: "Huddle"))
        let f = MeetingFusion()
        #expect(!f.update(now: at(0), calendar: .none, frontApp: "Microsoft Teams", title: "Chat | Microsoft Teams").inMeeting)
    }
    @Test func signalsOffAndOnAgreeOnTheBaseline() {
        let on = MeetingFusion(), off = MeetingFusion()
        let a = on.update(now: at(0), calendar: inCal, signals: CallSignals(mic: true), frontApp: "Microsoft Teams", title: nil)
        let b = off.update(now: at(0), calendar: inCal, signals: CallSignals(), frontApp: "Microsoft Teams", title: nil)
        #expect(a.inMeeting && b.inMeeting && a.source == b.source)
    }

    // ---- sessions, deep work, switches ----
    @Test func deepBlockReachedAtTwentyMinutesAndCountedOnce() {
        let s = FocusSessionTracker()
        var reached = 0, added = 0.0
        for _ in 0..<(25 * 12) {                        // 25 minutes of 5 s samples
            let st = s.ingest(app: "Xcode", level: .deep, kind: .normal, seconds: 5)
            if st.deepReached { reached += 1 }; added += st.deepAdded
        }
        #expect(reached == 1)
        #expect(abs(added - 25 * 60) < 1)                // all 25 minutes are deep, including the first 20
    }
    @Test func shortGlanceDoesNotBreakABlockButALongOneDoes() {
        let s = FocusSessionTracker()
        for _ in 0..<120 { _ = s.ingest(app: "Xcode", level: .deep, kind: .normal, seconds: 5) }       // 10 min
        for _ in 0..<6 { _ = s.ingest(app: "Slack", level: .neutral, kind: .normal, seconds: 5) }      // 30 s glance
        for _ in 0..<12 { _ = s.ingest(app: "Xcode", level: .deep, kind: .normal, seconds: 5) }
        #expect(s.block > 11 * 60)                                                                      // one block, glance included
        var ended: Double?
        for _ in 0..<20 { if let e = s.ingest(app: "Safari", level: .distracting, kind: .normal, seconds: 5).blockEnded { ended = e } }   // 100 s away
        #expect(ended != nil && ended! > 11 * 60)
    }
    @Test func meetingEndsABlockAndSwitchesAreCounted() {
        let s = FocusSessionTracker()
        _ = s.ingest(app: "Xcode", level: .deep, kind: .normal, seconds: 5)
        #expect(s.ingest(app: "Terminal", level: .deep, kind: .normal, seconds: 5).switched)
        #expect(!s.ingest(app: "Terminal", level: .deep, kind: .normal, seconds: 5).switched)
        #expect(s.ingest(app: "Teams", level: .work, kind: .meeting, seconds: 5).blockEnded != nil)
    }

    // ---- tracker stats ----
    func tracker() -> FocusTracker {
        FocusTracker(fileURL: FileManager.default.temporaryDirectory.appendingPathComponent("trk-\(UUID().uuidString)/f.json"),
                     now: { Date(timeIntervalSince1970: 1_700_000_000 + 10 * 3600) }, calendar: utc)
    }
    var utc: Calendar { var c = Calendar(identifier: .gregorian); c.timeZone = TimeZone(identifier: "UTC")!; return c }

    @Test func pulseIsTheTimeWeightedAverage() {
        let t = tracker()
        t.record(app: "Xcode", judgement: Judgement(level: .deep, reason: ""), seconds: 600)       // 100
        t.record(app: "Safari", judgement: Judgement(level: .neutral, reason: ""), seconds: 600)    // 50
        t.record(app: "Safari", judgement: Judgement(level: .distracting, reason: ""), seconds: 600) // 0
        #expect(t.today.pulse == 50)
        #expect(t.today.meeting == 0 && t.today.idle == 0)
    }
    @Test func idleAndMeetingsStayOutOfThePulse() {
        let t = tracker()
        t.record(app: "Xcode", judgement: Judgement(level: .deep, reason: ""), seconds: 600)
        t.record(app: "Teams", judgement: Judgement(level: .work, kind: .meeting, reason: ""), seconds: 3600)
        t.record(app: "Xcode", judgement: Judgement(level: .neutral, kind: .idle, reason: ""), seconds: 3600)
        #expect(t.today.pulse == 100)
        #expect(t.today.meeting == 3600 && t.today.idle == 3600)
    }
    @Test func hourlyBucketsAndPerAppAreRecordedWithoutTitlesOrReasons() throws {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("trk-\(UUID().uuidString)/f.json")
        let t = FocusTracker(fileURL: url, now: { Date(timeIntervalSince1970: 1_700_000_000 + 10 * 3600) }, calendar: utc)
        t.record(app: "Xcode", judgement: Judgement(level: .deep, reason: "secret reason text"), seconds: 300)
        #expect(t.today.hourSeconds["8"] == 300 && t.today.hourWeighted["8"] == 30000)           // 08:13 UTC
        #expect(t.today.perApp["Xcode"] == 300)
        t.save()
        let text = try String(contentsOf: url, encoding: .utf8)
        #expect(text.contains("Xcode") && !text.contains("secret reason text"))
    }
    @Test func olderSavedDaysStillLoad() throws {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("old-\(UUID().uuidString)/f.json")
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try #"{"2026-12-15":{"focused":10,"idle":0,"neutral":5,"offTask":1,"perApp":{"A":16}}}"#.write(to: url, atomically: true, encoding: .utf8)
        let t = FocusTracker(fileURL: url)
        #expect(t.days["2026-12-15"]?.focused == 10 && t.days["2026-12-15"]?.pulseSeconds == 0)
    }

    // ---- score ----
    @Test func focusScoreCombinesPulseDepthAndContinuity() {
        var d = DayStats()
        d.pulseSum = 80 * 7200; d.pulseSeconds = 7200       // pulse 80
        d.deepSeconds = 3600                                  // depth 50
        d.switches = 30                                       // 15/hour -> continuity 75
        let s = Insights.focusSummary(d)
        #expect(s.pulse == 80 && s.depth == 50 && s.continuity == 75)
        #expect(s.score == 70)                                // 0.5*80 + 0.3*50 + 0.2*75
    }
    @Test func scoreNeedsFiveMinutesAndDepthCapsAtTheGoal() {
        #expect(Insights.focusSummary(DayStats()).score == nil)
        var d = DayStats(); d.pulseSum = 100 * 600; d.pulseSeconds = 600; d.deepSeconds = 99999
        #expect(Insights.focusSummary(d).depth == 100)
    }
    @Test func bestWindowFindsTheStrongestTwoHours() {
        var d = DayStats()
        d.hourSeconds = ["9": 1800, "10": 1800, "15": 1800, "16": 1800]
        d.hourWeighted = ["9": 1800 * 40, "10": 1800 * 40, "15": 1800 * 90, "16": 1800 * 90]
        let w = Insights.bestWindow(days: ["a": d])
        #expect(w?.startHour == 15 && Int(w?.pulse ?? 0) == 90)
        #expect(Insights.bestWindow(days: [:]) == nil)
    }
    @Test func scoreTrendComparesTodayWithEarlierDays() {
        var a = DayStats(); a.pulseSum = 60 * 3600; a.pulseSeconds = 3600
        var b = DayStats(); b.pulseSum = 90 * 3600; b.pulseSeconds = 3600
        let now = Date(timeIntervalSince1970: 1_700_000_000)
        let k = FocusTracker.key(now, utc)
        let tr = Insights.scoreTrend(days: ["2000-01-01": a, k: b], now: now, calendar: utc)
        #expect(tr.today != nil && tr.average != nil && tr.today! > tr.average!)
    }

    // ---- XP rules ----
    func game() -> GameStore {
        GameStore(fileURL: FileManager.default.temporaryDirectory.appendingPathComponent("g-\(UUID().uuidString)/g.json"),
                  now: { Date(timeIntervalSince1970: 1_700_000_000) }, calendar: utc)
    }
    @Test func onlyProductiveTimeWithEvidenceEarnsCredit() {
        let task = TodoTask(title: "x y z", world: .atlas)
        #expect(FocusCredit.target(Judgement(level: .neutral, reason: ""), activeTask: task) == nil)
        #expect(FocusCredit.target(Judgement(level: .distracting, reason: ""), activeTask: task) == nil)
        #expect(FocusCredit.target(Judgement(level: .deep, reason: ""), activeTask: nil) == nil)                  // no task, no evidence
        #expect(FocusCredit.target(Judgement(level: .deep, reason: ""), activeTask: task)?.world == .atlas)
        #expect(FocusCredit.target(Judgement(level: .work, world: .orbit, reason: ""), activeTask: nil)?.world == .orbit)
        #expect(FocusCredit.target(Judgement(level: .work, kind: .meeting, reason: ""), activeTask: task) == nil)
    }
    @Test func focusXPStopsAtTheDailyCap() {
        let g = game()
        for _ in 0..<150 { g.focused(seconds: 60, world: .atlas) }                    // 150 minutes
        #expect(g.focusXPToday(.atlas) == XPRules.focusXPCapPerWorldPerDay)
        g.focused(seconds: 600, world: .orbit)                                     // another world still earns
        #expect(g.focusXPToday(.orbit) == 10)
    }
    @Test func bossBonusCannotBreakTheCap() {
        let g = game()
        for _ in 0..<60 { g.focused(seconds: 60, world: .atlas, isBoss: true) }       // 60 min x3 would be 180
        #expect(g.focusXPToday(.atlas) == XPRules.focusXPCapPerWorldPerDay)
    }
    @Test func deepWorkBonusIsLimitedPerDay() {
        let g = game()
        for _ in 0..<6 { g.deepWork(world: .work) }
        #expect(g.events.filter { $0.reason == .deepWork }.count == XPRules.deepWorkBonusesPerDay)
        #expect(g.xp(.work) == XPRules.deepWorkBonus * XPRules.deepWorkBonusesPerDay)
        #expect(!(XPEvent(date: Date(), world: .work, amount: 10, reason: .deepWork).isWin))     // a bonus is not a "win"
    }
}
