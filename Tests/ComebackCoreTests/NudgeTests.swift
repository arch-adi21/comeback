import Testing
import Foundation
@testable import ComebackCore

@Suite struct NudgeTests {
    let t0 = Date(timeIntervalSince1970: 1_700_000_000)
    func at(_ minutes: Double) -> Date { t0.addingTimeInterval(minutes * 60) }

    /// Feeds off-task ticks every 30 s from `from` to `to` minutes; returns every escalation seen with its minute.
    func run(_ e: NudgeEngine, from: Double, to: Double, cat: FocusCategory = .offTask,
             meeting: MeetingState = .none, tasks: Bool = true) -> [(Double, NudgeLevel)] {
        var out: [(Double, NudgeLevel)] = []
        var m = from
        while m <= to {
            if let l = e.tick(now: at(m), category: cat, meeting: meeting, hasOpenTasks: tasks) { out.append((m, l)) }
            m += 0.5
        }
        return out
    }

    @Test func ladderFiresPulseBannerFullScreenOnSchedule() {
        let e = NudgeEngine()
        let r = run(e, from: 0, to: 40)
        #expect(r.map(\.1) == [.pulse, .banner, .fullScreen])
        #expect(r[0].0 == 10)    // 10 min off-task
        #expect(r[1].0 == 15)    // +5 after pulse
        #expect(r[2].0 == 25)    // +15 after pulse
    }
    @Test func nothingBeforeTenMinutes() {
        #expect(run(NudgeEngine(), from: 0, to: 9.5).isEmpty)
    }
    @Test func silentWithoutOpenTasks() {
        #expect(run(NudgeEngine(), from: 0, to: 60, tasks: false).isEmpty)
    }
    @Test func silentInMeetingAndResetsStreak() {
        let e = NudgeEngine()
        _ = run(e, from: 0, to: 9)
        _ = run(e, from: 9.5, to: 20, meeting: .inMeeting(until: at(30)))
        // streak was reset by the meeting: needs a fresh 10 minutes
        let r = run(e, from: 30, to: 39)
        #expect(r.isEmpty)
        #expect(run(e, from: 39.5, to: 41).first?.1 == .pulse)
    }
    @Test func focusingResetsTheLadder() {
        let e = NudgeEngine()
        _ = run(e, from: 0, to: 12)                 // pulse fired
        #expect(e.level == .pulse)
        _ = run(e, from: 12.5, to: 13, cat: .focused)
        #expect(e.level == .none)
    }
    @Test func neutralDoesNotResetOrStartAStreak() {
        let e = NudgeEngine()
        _ = run(e, from: 0, to: 5, cat: .neutral)   // browsing neutral first: no streak yet
        #expect(run(e, from: 5, to: 14.5).isEmpty)  // off-task begins at minute 5 -> pulse at 15
        let e2 = NudgeEngine()
        _ = run(e2, from: 0, to: 4)                 // off-task starts at 0
        _ = run(e2, from: 4.5, to: 9, cat: .neutral)
        #expect(run(e2, from: 9.5, to: 10.5).first?.1 == .pulse)  // streak survived neutral time
    }
    @Test func snoozeSilencesThenAllowsAgain() {
        let e = NudgeEngine()
        _ = run(e, from: 0, to: 12)
        e.snooze(now: at(12))
        #expect(run(e, from: 12.5, to: 26.5).isEmpty)   // 15 min snooze
        #expect(run(e, from: 27, to: 40).first?.1 == .pulse)
    }
    @Test func startingResetsEverything() {
        let e = NudgeEngine()
        _ = run(e, from: 0, to: 16)
        #expect(e.level == .banner)
        e.userStarted()
        #expect(e.level == .none)
    }
    @Test func dailyCapStopsNewSequences() {
        var cfg = NudgeConfig(); cfg.dailyCap = 2
        let e = NudgeEngine(config: cfg)
        var base = 0.0
        var pulses = 0
        for _ in 0..<4 {
            pulses += run(e, from: base, to: base + 12).filter { $0.1 == .pulse }.count
            e.userStarted()
            base += 20
        }
        #expect(pulses == 2)
        #expect(e.sequencesToday == 2)
    }
    @Test func cappedAtBannerWhenMeetingIsAboutToStart() {
        let e = NudgeEngine()
        let r = run(e, from: 0, to: 40, meeting: .upcoming(at: at(45)))
        #expect(r.map(\.1) == [.pulse, .banner])
    }
    @Test func fullScreenCanBeDisabled() {
        var cfg = NudgeConfig(); cfg.allowFullScreen = false
        let r = run(NudgeEngine(config: cfg), from: 0, to: 60)
        #expect(r.map(\.1) == [.pulse, .banner])
    }
    @Test func idleMeansAwayAndResets() {
        let e = NudgeEngine()
        _ = run(e, from: 0, to: 12)
        _ = run(e, from: 12.5, to: 13, cat: .idle)
        #expect(e.level == .none)
    }
}
