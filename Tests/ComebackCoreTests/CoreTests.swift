import Testing
import Foundation
@testable import ComebackCore

func tmpURL() -> URL {
    FileManager.default.temporaryDirectory.appendingPathComponent("comeback-\(UUID().uuidString)/tasks.json")
}

@Suite struct CoreTests {
    @Test func parserPicksWorldAndStripsTag() {
        let r = QuickAddParser.parse("#atlas fix sms routing")
        #expect(r?.title == "fix sms routing")
        #expect(r?.world == .atlas)
    }
    @Test func parserTagAnywhereAndAlias() {
        let r = QuickAddParser.parse("write pitch #nov now")
        #expect(r?.title == "write pitch now")
        #expect(r?.world == .nova)
    }
    @Test func parserUnknownTagKeptAsText() {
        let r = QuickAddParser.parse("#bogus hello")
        #expect(r?.title == "#bogus hello")
        #expect(r?.world == .life)
    }
    @Test func parserRejectsEmpty() {
        #expect(QuickAddParser.parse("   ") == nil)
        #expect(QuickAddParser.parse("#atlas") == nil)
    }
    @Test func addStartCompleteAndWins() {
        let s = TaskStore(fileURL: tmpURL())
        let t = s.add(line: "#work prep standup")!
        #expect(s.openTasks.count == 1)
        #expect(s.winsToday() == 0)
        s.start(t.id)
        #expect(s.winsToday() == 1)          // starting is a win
        s.complete(t.id)
        #expect(s.winsToday() == 2)
        #expect(s.openTasks.count == 0)
    }
    @Test func completeWithoutStartCountsStartToo() {
        let s = TaskStore(fileURL: tmpURL())
        let t = s.add(line: "quick thing")!
        s.complete(t.id)
        #expect(s.tasks.first?.startedAt != nil)
    }
    @Test func persistenceRoundTrip() {
        let url = tmpURL()
        let a = TaskStore(fileURL: url)
        let t = a.add(line: "#orbit ship demo")!
        a.setTinyStep(t.id, "Open the repo")
        let b = TaskStore(fileURL: url)
        #expect(b.tasks.count == 1)
        #expect(b.tasks[0].world == .orbit)
        #expect(b.tasks[0].tinyStep == "Open the repo")
    }
    @Test func blankTinyStepFallsBackToDefault() {
        let s = TaskStore(fileURL: tmpURL())
        let t = s.add(line: "x y")!
        s.setTinyStep(t.id, "  ")
        #expect(s.tasks[0].tinyStep == TodoTask.defaultTinyStep)
    }
    @Test func deleteAndReopen() {
        let s = TaskStore(fileURL: tmpURL())
        let t = s.add(line: "a b")!
        s.complete(t.id); s.reopen(t.id)
        #expect(s.openTasks.count == 1)
        s.delete(t.id)
        #expect(s.tasks.isEmpty)
    }
    @Test func missedDaysNeverCreateNegatives() {
        // Wins are counted per day from timestamps only; an old task never reduces today's count.
        let old = Date().addingTimeInterval(-86400 * 10)
        let s = TaskStore(fileURL: tmpURL(), now: { old })
        let t = s.add(line: "ancient task")!
        s.complete(t.id)
        let later = TaskStore(fileURL: tmpURL(), now: Date.init)
        #expect(later.winsToday() == 0)
    }
}
