import Testing
import Foundation
@testable import ComebackCore

@Suite struct SensingTests {
    let c = FocusClassifier()

    @Test func ownAppAndSystemPromptsAreIgnored() {
        #expect(c.isIgnored(app: "Comeback"))
        #expect(c.isIgnored(app: "SecurityAgent"))
        #expect(!c.isIgnored(app: "Safari"))
    }
    @Test func codingAppIsFocused() {
        #expect(c.classify(app: "Terminal", title: "zsh", idleSeconds: 1, inMeeting: false) == .focused)
    }
    @Test func youtubeInBrowserIsOffTask() {
        #expect(c.classify(app: "Google Chrome", title: "Funny cats - YouTube", idleSeconds: 1, inMeeting: false) == .offTask)
    }
    @Test func plainBrowserIsNeutral() {
        #expect(c.classify(app: "Safari", title: "Docs", idleSeconds: 1, inMeeting: false) == .neutral)
    }
    @Test func idleWinsOverEverything() {
        #expect(c.classify(app: "Xcode", title: nil, idleSeconds: 500, inMeeting: false) == .idle)
    }
    @Test func teamsInMeetingIsFocusedButNotOutsideMeeting() {
        #expect(c.classify(app: "Microsoft Teams", title: "Standup", idleSeconds: 0, inMeeting: true) == .focused)
        #expect(c.classify(app: "Microsoft Teams", title: "Chat", idleSeconds: 0, inMeeting: false) == .neutral)
    }
    @Test func titleIsNeverStored() throws {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("f-\(UUID().uuidString)/focus.json")
        let t = FocusTracker(fileURL: url)
        t.record(app: "Safari", category: .offTask, seconds: 5)
        t.save()
        let text = try String(contentsOf: url, encoding: .utf8)
        #expect(text.contains("Safari"))
        #expect(!text.lowercased().contains("title"))
    }
    @Test func trackerAggregatesAndIgnoresIdleInRatio() {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("f-\(UUID().uuidString)/focus.json")
        let t = FocusTracker(fileURL: url)
        t.record(app: "Xcode", category: .focused, seconds: 60)
        t.record(app: "Safari", category: .offTask, seconds: 20)
        t.record(app: "Safari", category: .neutral, seconds: 20)
        t.record(app: "Xcode", category: .idle, seconds: 900)
        #expect(t.today.focused == 60)
        #expect(abs((t.today.focusRatio ?? 0) - 0.75) < 0.0001)   // 60 focused vs 20 off-task; neutral ignored
        #expect(t.today.perApp["Xcode"] == 60)   // idle time is not credited to an app
    }
    @Test func onlyNeutralTimeGivesNoRatio() {
        let t = FocusTracker(fileURL: FileManager.default.temporaryDirectory.appendingPathComponent("f-\(UUID().uuidString)/x.json"))
        t.record(app: "Safari", category: .neutral, seconds: 300)
        #expect(t.today.focusRatio == nil)
    }
    @Test func emptyDayHasNoRatio() {
        let t = FocusTracker(fileURL: FileManager.default.temporaryDirectory.appendingPathComponent("f-\(UUID().uuidString)/x.json"))
        #expect(t.today.focusRatio == nil)
    }
    @Test func trackerKeepsOnly14Days() {
        var clock = Date(timeIntervalSince1970: 1_700_000_000)
        let t = FocusTracker(fileURL: FileManager.default.temporaryDirectory.appendingPathComponent("f-\(UUID().uuidString)/x.json"),
                             now: { clock })
        for _ in 0..<20 { t.record(app: "Xcode", category: .focused, seconds: 1); clock = clock.addingTimeInterval(86400) }
        #expect(t.days.count == 14)
    }
    @Test func meetingStates() {
        let now = Date(timeIntervalSince1970: 1_700_000_000)
        let m = [Meeting(start: now.addingTimeInterval(-600), end: now.addingTimeInterval(600))]
        #expect(MeetingLogic.state(now: now, meetings: m) == .inMeeting(until: now.addingTimeInterval(600)))
        let soon = [Meeting(start: now.addingTimeInterval(300), end: now.addingTimeInterval(1800))]
        #expect(MeetingLogic.state(now: now, meetings: soon) == .upcoming(at: now.addingTimeInterval(300)))
        let far = [Meeting(start: now.addingTimeInterval(7200), end: now.addingTimeInterval(9000))]
        #expect(MeetingLogic.state(now: now, meetings: far) == .none)
        #expect(MeetingLogic.state(now: now, meetings: []) == .none)
    }
    @Test func meetingEndIsExclusive() {
        let now = Date(timeIntervalSince1970: 1_700_000_000)
        let m = [Meeting(start: now.addingTimeInterval(-600), end: now)]
        #expect(MeetingLogic.state(now: now, meetings: m) == .none)
    }
    @Test func placeLearningAndSwitching() {
        var p = PlaceModel()
        #expect(p.place(forNetwork: "OfficeWiFi") == .unknown)
        p.mark(network: "OfficeWiFi", as: .office)
        #expect(p.place(forNetwork: "OfficeWiFi") == .office)
        p.mark(network: "OfficeWiFi", as: .home)          // user corrects it
        #expect(p.place(forNetwork: "OfficeWiFi") == .home)
        #expect(p.place(forNetwork: nil) == .unknown)
        #expect(p.place(forNetwork: "") == .unknown)
    }
    @Test func oldSettingsFileWithoutSoundsDefaultsToOn() throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent("s-\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let url = dir.appendingPathComponent("settings.json")
        try #"{"places":{"homeNetworks":[],"officeNetworks":[]},"sensingEnabled":true}"#.write(to: url, atomically: true, encoding: .utf8)
        let s = SettingsStore(fileURL: url)
        #expect(s.sensingEnabled == true)
        #expect(s.soundsEnabled == true)
        #expect(s.openWorldsAtLaunch == true)      // the window opens at launch unless switched off
    }
    @Test func soundsSettingPersists() {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("s-\(UUID().uuidString)/settings.json")
        let a = SettingsStore(fileURL: url)
        a.soundsEnabled = false
        #expect(SettingsStore(fileURL: url).soundsEnabled == false)
    }
    @Test func sensingStartsOffAndPersists() {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("s-\(UUID().uuidString)/settings.json")
        let a = SettingsStore(fileURL: url)
        #expect(a.sensingEnabled == false)
        a.sensingEnabled = true
        a.places.mark(network: "HomeNet", as: .home)
        let b = SettingsStore(fileURL: url)
        #expect(b.sensingEnabled == true)
        #expect(b.places.place(forNetwork: "HomeNet") == .home)
    }
}
