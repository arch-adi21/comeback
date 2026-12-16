import Foundation
import Combine

/// Local-only storage. One JSON file, written atomically. No network, no analytics.
public final class TaskStore: ObservableObject {
    @Published public private(set) var tasks: [TodoTask] = [] { didSet { revision += 1 } }
    private var revision = 0
    private var openCache: (rev: Int, list: [TodoTask])?
    private var winsCache: (rev: Int, day: Date, value: Int)?
    /// Finished tasks older than this many days move to tasks-archive.json, so the file the app rewrites stays small.
    public static let archiveAfterDays = 60
    private let fileURL: URL
    private let now: () -> Date
    private let calendar: Calendar
    /// The game layer listens here so XP is awarded the moment something happens.
    public var onStarted: ((TodoTask) -> Void)?
    public var onCompleted: ((TodoTask) -> Void)?

    /// Where Comeback keeps its files. Set COMEBACK_DATA_DIR to use a different folder (a second profile, or testing).
    public static func defaultURL() -> URL {
        if let custom = ProcessInfo.processInfo.environment["COMEBACK_DATA_DIR"], !custom.isEmpty {
            return URL(fileURLWithPath: custom, isDirectory: true).appendingPathComponent("tasks.json")
        }
        let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        return base.appendingPathComponent("Comeback", isDirectory: true).appendingPathComponent("tasks.json")
    }

    public init(fileURL: URL = TaskStore.defaultURL(), now: @escaping () -> Date = Date.init,
                calendar: Calendar = .current) {
        self.fileURL = fileURL
        self.now = now
        self.calendar = calendar
        load()
        archiveOld()
    }

    // MARK: queries (cached until a task changes)
    public var openTasks: [TodoTask] {
        if let c = openCache, c.rev == revision { return c.list }
        let cal = calendar
        let list = tasks.filter { !$0.isDone }.sorted { a, b in
            switch (a.remindAt(calendar: cal), b.remindAt(calendar: cal)) {
            case let (x?, y?): return x < y          // soonest due first
            case (_?, nil): return true               // anything with a due date before anything without
            case (nil, _?): return false
            default: return a.createdAt > b.createdAt
            }
        }
        openCache = (revision, list)
        return list
    }

    /// Wins today = tasks started or finished today. Never goes negative, never resets with guilt.
    public func winsToday(calendar: Calendar = .current) -> Int {
        let cal = calendar
        let start = cal.startOfDay(for: now())
        if let c = winsCache, c.rev == revision, c.day == start { return c.value }
        let end = cal.date(byAdding: .day, value: 1, to: start) ?? start.addingTimeInterval(86400)
        var n = 0
        for t in tasks {                                         // plain date comparisons: no calendar maths per task
            if let s = t.startedAt, s >= start, s < end { n += 1 }
            if let d = t.doneAt, d >= start, d < end { n += 1 }
        }
        winsCache = (revision, start, n)
        return n
    }

    // MARK: actions
    @discardableResult
    public func add(line: String, fallback: World = WorldCatalog.shared.fallback) -> TodoTask? {
        guard let parsed = QuickAddParser.parse(line, fallback: fallback) else { return nil }
        let task = TodoTask(title: parsed.title, world: parsed.world, createdAt: now())
        tasks.append(task)
        save()
        return task
    }

    @discardableResult
    public func add(parsed: ParsedTask) -> TodoTask {
        var t = TodoTask(title: parsed.title, world: parsed.world, createdAt: now(),
                         isBoss: parsed.isBoss, dueAt: parsed.due, dueHasTime: parsed.dueHasTime,
                         place: parsed.place, recurrence: parsed.recurrence, alarm: parsed.alarm,
                         smart: SmartCatalog.spec(forTitle: parsed.title))
        if parsed.recurrence != nil { t.seriesID = UUID() }
        tasks.append(t)
        if parsed.isBoss { for j in tasks.indices where tasks[j].world == t.world && tasks[j].id != t.id { tasks[j].isBoss = false } }
        save()
        return t
    }

    public func setAlarm(_ id: UUID, _ level: AlarmLevel) {
        guard let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        tasks[i].alarm = level; save()
    }

    // MARK: smart counting
    public func setSmart(_ id: UUID, _ spec: SmartSpec?) {
        guard let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        tasks[i].smart = spec; save()
    }

    /// Progress from the sensors. Like focus time it is saved with the next normal save, not on every sample.
    public func updateSmartProgress(_ id: UUID, _ spec: SmartSpec) {
        guard let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        tasks[i].smart = spec
    }

    /// +1 on a counting task (glasses of water, pills). Completes the task at its target.
    public func tapCount(_ id: UUID) {
        guard let i = tasks.firstIndex(where: { $0.id == id }), var s = tasks[i].smart, s.kind == .count else { return }
        s.progressCount += 1; s.verification = .selfReported
        s.evidence = "\(s.progressCount)/\(s.targetCount)"
        tasks[i].smart = s; save()
        if s.isMet { complete(id) }
    }

    /// Gives tasks made before this feature (and any plain task whose title matches) a counting rule. A rule you chose is never replaced.
    @discardableResult
    public func attachSmartRules() -> Int {
        var n = 0
        for i in tasks.indices where !tasks[i].isDone && tasks[i].smart == nil {
            if let s = SmartCatalog.spec(forTitle: tasks[i].title) { tasks[i].smart = s; n += 1 }
        }
        if n > 0 { save() }
        return n
    }

    /// Undo for a task that was counted automatically. Repeating tasks lose the copy that was made for tomorrow.
    /// XP that was already awarded stays; it is a few points.
    public func undoAutoCount(_ id: UUID) {
        guard let i = tasks.firstIndex(where: { $0.id == id }), let done = tasks[i].doneAt else { return }
        if let series = tasks[i].seriesID {
            tasks.removeAll { $0.id != id && $0.seriesID == series && !$0.isDone && $0.startedAt == nil && $0.createdAt >= done.addingTimeInterval(-5) }
        }
        guard let j = tasks.firstIndex(where: { $0.id == id }) else { return }
        tasks[j].doneAt = nil
        if var s = tasks[j].smart { s.verification = .none; tasks[j].smart = s }
        save()
    }

    public func start(_ id: UUID) {
        guard let i = tasks.firstIndex(where: { $0.id == id }), tasks[i].startedAt == nil else { return }
        tasks[i].startedAt = now()
        save()
        onStarted?(tasks[i])
    }

    public func complete(_ id: UUID) {
        guard let i = tasks.firstIndex(where: { $0.id == id }), tasks[i].doneAt == nil else { return }
        tasks[i].doneAt = now()
        let wasStarted = tasks[i].startedAt != nil
        if !wasStarted { tasks[i].startedAt = tasks[i].doneAt }
        spawnNext(after: tasks[i])
        save()
        if !wasStarted { onStarted?(tasks[i]) }     // finishing straight away still counts as a start
        onCompleted?(tasks[i])
    }

    /// Skipping a repeating task costs nothing and earns nothing: the next copy appears.
    public func skip(_ id: UUID) {
        guard let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        let t = tasks[i]
        tasks.remove(at: i)
        spawnNext(after: t)
        save()
    }

    /// One open copy per series. The next due date is always in the future, so missed repeats never pile up.
    private func spawnNext(after t: TodoTask) {
        guard let rec = t.recurrence, let series = t.seriesID,
              !tasks.contains(where: { $0.seriesID == series && !$0.isDone && $0.id != t.id }) else { return }
        let cal = calendar
        let anchor = max(t.dueAt ?? now(), now())
        let minute = t.dueHasTime ? (t.dueAt.map { cal.component(.hour, from: $0) * 60 + cal.component(.minute, from: $0) } ?? 0) : 0
        let next = rec.next(after: anchor, minuteOfDay: minute, calendar: cal)
        tasks.append(TodoTask(title: t.title, world: t.world, tinyStep: t.tinyStep, createdAt: now(),
                              dueAt: next, dueHasTime: t.dueHasTime, place: t.place, recurrence: rec, seriesID: series, alarm: t.alarm, smart: t.smart?.fresh()))
    }

    /// Open repeating tasks that slipped into the past quietly move to their next slot. No penalty, no backlog.
    public func rollForward() {
        let cal = calendar
        let today = cal.startOfDay(for: now())
        var changed = false
        for i in tasks.indices where !tasks[i].isDone {
            guard let rec = tasks[i].recurrence, var due = tasks[i].dueAt, due < today else { continue }
            let minute = tasks[i].dueHasTime ? cal.component(.hour, from: due) * 60 + cal.component(.minute, from: due) : 0
            var steps = 0
            while due < today && steps < 400 { due = rec.next(after: due, minuteOfDay: minute, calendar: cal); steps += 1 }
            tasks[i].dueAt = due; changed = true
        }
        if changed { save() }
    }

    public func reopen(_ id: UUID) {
        guard let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        tasks[i].doneAt = nil
        save()
    }

    public func setTinyStep(_ id: UUID, _ text: String) {
        guard let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        let t = text.trimmingCharacters(in: .whitespaces)
        tasks[i].tinyStep = t.isEmpty ? TodoTask.defaultTinyStep : t
        save()
    }

    /// Marks one task as the world's boss; any other boss in that world is unmarked. Marking again clears it.
    public func toggleBoss(_ id: UUID) {
        guard let i = tasks.firstIndex(where: { $0.id == id }), !tasks[i].isDone else { return }
        if tasks[i].isBoss { tasks[i].isBoss = false }
        else {
            let w = tasks[i].world
            for j in tasks.indices where tasks[j].world == w { tasks[j].isBoss = false }
            tasks[i].isBoss = true
        }
        save()
    }

    /// The task focus time counts toward: the most recently started task that is still open.
    public var activeTask: TodoTask? {
        tasks.filter { !$0.isDone && $0.startedAt != nil }.max { ($0.startedAt ?? .distantPast) < ($1.startedAt ?? .distantPast) }
    }

    public func addFocus(seconds: Double, to id: UUID) {
        guard seconds > 0, let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        tasks[i].focusSeconds += seconds
        // Saved with the next normal save; no need to write the file every few seconds.
    }

    public func flush() { save() }

    public func rename(_ id: UUID, _ title: String) {
        let t = title.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !t.isEmpty, let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        tasks[i].title = t; save()
    }

    /// Moves one task to another world. A boss mark does not travel if the new world already has a boss.
    public func setWorld(_ id: UUID, _ w: World) {
        guard let i = tasks.firstIndex(where: { $0.id == id }), tasks[i].world != w else { return }
        tasks[i].world = w
        if tasks[i].isBoss, tasks.contains(where: { $0.id != id && $0.world == w && $0.isBoss && !$0.isDone }) { tasks[i].isBoss = false }
        save()
    }

    /// Used when a world is removed: its open tasks move to another world. Returns how many moved.
    @discardableResult
    public func reassignOpenTasks(from: World, to: World) -> Int {
        var n = 0
        for i in tasks.indices where tasks[i].world == from && !tasks[i].isDone {
            tasks[i].world = to; n += 1
            if tasks[i].isBoss, tasks.contains(where: { $0.id != tasks[i].id && $0.world == to && $0.isBoss && !$0.isDone }) { tasks[i].isBoss = false }
        }
        if n > 0 { save() }
        return n
    }

    public func delete(_ id: UUID) {
        tasks.removeAll { $0.id == id }
        save()
    }

    // MARK: persistence
    private var archiveURL: URL { fileURL.deletingLastPathComponent().appendingPathComponent("tasks-archive.json") }

    /// Moves long-finished tasks out of the active file. Their XP is already in the ledger, so nothing earned is lost.
    @discardableResult
    public func archiveOld() -> Int {
        guard let cutoff = calendar.date(byAdding: .day, value: -TaskStore.archiveAfterDays, to: calendar.startOfDay(for: now())) else { return 0 }
        let old = tasks.filter { ($0.doneAt ?? .distantFuture) < cutoff }
        guard !old.isEmpty else { return 0 }
        let enc = JSONEncoder(); enc.dateEncodingStrategy = .iso8601
        let dec = JSONDecoder(); dec.dateDecodingStrategy = .iso8601
        var existing: [TodoTask] = []
        if let d = try? Data(contentsOf: archiveURL), let list = try? dec.decode([TodoTask].self, from: d) { existing = list }
        guard let data = try? enc.encode(existing + old) else { return 0 }
        guard (try? data.write(to: archiveURL, options: [.atomic])) != nil else { return 0 }   // only remove them once they are safely kept
        let ids = Set(old.map(\.id))
        tasks.removeAll { ids.contains($0.id) }
        save()
        return old.count
    }

    private func load() {
        guard let data = try? Data(contentsOf: fileURL) else { return }
        let dec = JSONDecoder(); dec.dateDecodingStrategy = .iso8601
        if let loaded = try? dec.decode([TodoTask].self, from: data) { tasks = loaded }
    }

    private func save() {
        let enc = JSONEncoder(); enc.dateEncodingStrategy = .iso8601; enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        guard let data = try? enc.encode(tasks) else { return }
        try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: fileURL, options: [.atomic])
    }
}
