import Testing
import Foundation
@testable import ComebackCore

/// Benchmarks on two years of synthetic data. They print timings and guard against regressions.
@Suite(.serialized) struct PerfBench {
    static func ms(_ block: () -> Void) -> Double {
        let c = ContinuousClock(); let t = c.measure(block)
        return Double(t.components.seconds) * 1000 + Double(t.components.attoseconds) / 1e15
    }
    static func tmp(_ n: String) -> URL { FileManager.default.temporaryDirectory.appendingPathComponent("perf-\(UUID().uuidString)/\(n)") }

    /// ~2 years: 100 XP events a day (starts, finishes, focus minutes) across 5 worlds.
    static func bigGameFile(days: Int = 730, perDay: Int = 96) throws -> URL {
        let url = tmp("game.json")
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        let worlds = ["atlas", "nova", "orbit", "work", "life"]
        let reasons = ["start", "finish", "focus", "focus", "focus", "deepWork", "comeback"]
        let now = Date()
        var out = "["
        var first = true
        for d in 0..<days {
            for k in 0..<perDay {
                let t = now.addingTimeInterval(-Double(d) * 86400 + Double(k) * 600)
                let iso = ISO8601DateFormatter().string(from: t)
                if !first { out += "," }; first = false
                out += "{\"date\":\"\(iso)\",\"world\":\"\(worlds[(d + k) % 5])\",\"amount\":\(1 + k % 15),\"reason\":\"\(reasons[k % reasons.count])\"}"
            }
        }
        out += "]"
        try out.write(to: url, atomically: true, encoding: .utf8)
        return url
    }

    @Test func gameStoreWithTwoYearsOfEvents() throws {
        let url = try Self.bigGameFile()
        let size = (try FileManager.default.attributesOfItem(atPath: url.path)[.size] as? Int ?? 0) / 1024
        var store: GameStore!
        let migrate = Self.ms { store = GameStore(fileURL: url) }                 // first open: converts the old 5 MB file once
        let snapKB = (try FileManager.default.attributesOfItem(atPath: url.path)[.size] as? Int ?? 0) / 1024
        let load = Self.ms { store = GameStore(fileURL: url) }                    // every later open
        let xp = Self.ms { for _ in 0..<2000 { _ = store.xp(.atlas) } } / 2000
        let total = Self.ms { for _ in 0..<2000 { _ = store.totalXP } } / 2000
        let prog = Self.ms { for _ in 0..<2000 { _ = store.progress(.work) } } / 2000
        let streak = Self.ms { for _ in 0..<200 { _ = store.streak } } / 200
        let last = Self.ms { for _ in 0..<2000 { _ = store.lastActivity(.atlas) } } / 2000
        let focusToday = Self.ms { for _ in 0..<2000 { _ = store.focusXPToday(.atlas) } } / 2000
        let add = Self.ms { for _ in 0..<50 { store.taskStarted(TodoTask(title: "x", world: .atlas)) } } / 50
        let wins = Self.ms { for _ in 0..<200 { _ = store.winsByDay(days: 14) } } / 200
        let xpDay = Self.ms { for _ in 0..<200 { _ = store.xpByDay(days: 7) } } / 200
        print("PERF game total=\(store.totalXP) listed=\(store.events.count) | old file \(size)KB -> snapshot \(snapKB)KB | first open (migrates) \(Int(migrate)) ms | later open \(Int(load)) ms | xp(world) \(String(format: "%.4f", xp)) ms | totalXP \(String(format: "%.4f", total)) ms | progress \(String(format: "%.4f", prog)) ms | streak \(String(format: "%.4f", streak)) ms | lastActivity \(String(format: "%.4f", last)) ms | focusXPToday \(String(format: "%.4f", focusToday)) ms | award(+journal) \(String(format: "%.2f", add)) ms | winsByDay \(String(format: "%.3f", wins)) ms | xpByDay \(String(format: "%.3f", xpDay)) ms")
        // guards (debug build, so generous): none of these may grow with history again
        #expect(snapKB * 5 < size)                      // history folds into a file at least 5x smaller
        #expect(load < 700 && xp < 0.5 && total < 0.5 && prog < 0.5 && last < 0.5 && focusToday < 0.5)
        #expect(streak < 5 && add < 15 && wins < 2 && xpDay < 5)
    }

    @Test func taskStoreWithEightThousandTasks() throws {
        let url = Self.tmp("tasks.json")
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        let dec = ISO8601DateFormatter()
        var out = "["
        let worlds = ["atlas", "work", "life", "orbit"]
        for i in 0..<8000 {
            let created = dec.string(from: Date().addingTimeInterval(-Double(i) * 6000))
            let done = i > 12 ? ",\"doneAt\":\"\(created)\",\"startedAt\":\"\(created)\"" : ""
            out += (i == 0 ? "" : ",") + "{\"id\":\"\(UUID().uuidString)\",\"title\":\"task number \(i) about something\",\"world\":\"\(worlds[i % 4])\",\"tinyStep\":\"x\",\"createdAt\":\"\(created)\"\(done)}"
        }
        out += "]"
        try out.write(to: url, atomically: true, encoding: .utf8)
        var s: TaskStore!
        let load = Self.ms { s = TaskStore(fileURL: url) }
        let open = Self.ms { for _ in 0..<200 { _ = s.openTasks } } / 200
        let wins = Self.ms { for _ in 0..<200 { _ = s.winsToday() } } / 200
        let add = Self.ms { for i in 0..<5 { s.add(line: "bench \(i) #work") } } / 5
        let start = Self.ms { s.start(s.openTasks.first!.id) }
        print("PERF tasks=\(s.tasks.count) (older finished ones archived) | load \(Int(load)) ms | openTasks \(String(format: "%.3f", open)) ms | winsToday \(String(format: "%.3f", wins)) ms | add(+save) \(String(format: "%.1f", add)) ms | start(+save) \(String(format: "%.1f", start)) ms")
        #expect(s.tasks.count < 8005 && open < 0.5 && wins < 0.5 && add < 60 && start < 60)
    }

    @Test func lookCatalogWithAThousandLooks() {
        let fams = ["towers", "trees", "portals", "shrines", "islands", "machines", "crystals", "creatures", "mages", "knights", "rangers", "spirits"]
        let list = (0..<1000).map { i in LookEntry(id: "\(fams[i % 12])-\(String(format: "%03d", i))", name: "Name \(i) Spire", family: fams[i % 12],
                                                  kind: i % 4 == 0 ? "avatar" : "world", tags: ["tag\(i % 7)", "ember"], accent: [0.5, 0.5, 0.5], palette: "Ember") }
        let c = LookCatalog()
        let load = Self.ms { c.load(list) }
        let search = Self.ms { for i in 0..<200 { _ = c.search(kind: "world", text: "spire \(i % 50)") } } / 200
        let entry = Self.ms { for i in 0..<2000 { _ = c.entry("towers-\(String(format: "%03d", (i * 12) % 1000))") } } / 2000
        let suggest = Self.ms { for i in 0..<200 { _ = c.suggestWorldLook(for: "World \(i)", avoiding: Set(c.worlds.prefix(300).map(\.id))) } } / 200
        #expect(entry < 0.05 && search < 2 && suggest < 3)
        print("PERF catalog=1000 | load \(String(format: "%.2f", load)) ms | search \(String(format: "%.2f", search)) ms | entry(id) \(String(format: "%.3f", entry)) ms | suggestWorldLook \(String(format: "%.2f", suggest)) ms")
    }

    @Test func focusTrackerThroughAFullDay() {
        let url = Self.tmp("focus.json")
        let t = FocusTracker(fileURL: url)
        let ms = Self.ms { for i in 0..<(8 * 720) { t.record(app: i % 3 == 0 ? "Xcode" : "Safari", judgement: Judgement(level: .work, reason: ""), seconds: 5) } } / Double(8 * 720)
        print("PERF focus record per 5 s sample \(String(format: "%.3f", ms)) ms (\(8 * 720) samples = a full 8 h day)")
    }
}
