import Foundation

// MARK: presence (only timestamps are stored: when you last used the Mac, and the quiet stretches)

public struct Gap: Codable, Equatable {
    public var start: Date
    public var end: Date
    /// True when the Mac stayed awake and was simply left alone; false when it slept, was closed, or was off.
    public var macOn: Bool
    public var minutes: Int { Int(end.timeIntervalSince(start) / 60) }
}

public struct SleepRecord: Codable, Equatable {
    public var start: Date
    public var end: Date
    public var minutes: Int
    public var macOn: Bool
    public var source: String            // auto, confirmed, bedtime
    public var summary: String {
        let f = { (d: Date) in d.formatted(date: .omitted, time: .shortened) }
        return "\(f(start)) \u{2013} \(f(end)), \(minutes / 60)h \(String(format: "%02d", minutes % 60))m"
    }
}

public final class PresenceLog {
    public static let minGapMinutes = 10
    private var lastActive: Date?
    private var lastSample: Date?
    private var hole = false
    private var sleepEvents: [Date] = []
    public private(set) var gaps: [Gap] = []
    public private(set) var sleeps: [SleepRecord] = []
    private let fileURL: URL?
    private var lastSave = Date.distantPast

    private struct Disk: Codable { var lastActive: Date?; var lastSample: Date?; var gaps: [Gap]; var sleeps: [SleepRecord] }

    public init(fileURL: URL? = nil) {
        self.fileURL = fileURL
        guard let u = fileURL, let d = try? Data(contentsOf: u) else { return }
        let dec = JSONDecoder(); dec.dateDecodingStrategy = .iso8601
        if let v = try? dec.decode(Disk.self, from: d) { lastActive = v.lastActive; lastSample = v.lastSample; gaps = v.gaps; sleeps = v.sleeps }
    }

    public static func defaultURL() -> URL {
        TaskStore.defaultURL().deletingLastPathComponent().appendingPathComponent("presence.json")
    }

    /// macOS told us the Mac is going to sleep.
    public func noteSystemSleep(at d: Date) { sleepEvents.append(d) }

    /// Call every few seconds with how long the keyboard and mouse have been idle. Returns a quiet stretch that has just ended.
    @discardableResult
    public func sample(now: Date, idleSeconds: Double) -> Gap? {
        if let ls = lastSample, now.timeIntervalSince(ls) > 180 { hole = true }       // we were not running, or the Mac was asleep
        lastSample = now
        defer { saveIfDue(now) }
        guard idleSeconds < 60 else { return nil }
        let activeAt = max(now.addingTimeInterval(-idleSeconds), lastActive ?? .distantPast)
        var closed: Gap?
        if let la = lastActive, activeAt.timeIntervalSince(la) >= Double(Self.minGapMinutes * 60) {
            let slept = sleepEvents.contains { $0 > la && $0 < activeAt }
            let g = Gap(start: la, end: activeAt, macOn: !hole && !slept)
            gaps.append(g); closed = g
            if gaps.count > 400 { gaps.removeFirst(gaps.count - 400) }
        }
        lastActive = activeAt; hole = false
        sleepEvents.removeAll { $0 < activeAt }
        return closed
    }

    /// Adds a night of sleep. A short wake-up in the night (under 25 minutes) joins the two halves into one night.
    @discardableResult
    public func addSleep(_ g: Gap, start: Date? = nil, source: String = "auto") -> SleepRecord {
        let s = start ?? g.start
        if let last = sleeps.last, s >= last.end, s.timeIntervalSince(last.end) < 25 * 60 {
            let merged = SleepRecord(start: last.start, end: g.end, minutes: last.minutes + Int(g.end.timeIntervalSince(s) / 60),
                                     macOn: last.macOn && g.macOn, source: source)
            sleeps[sleeps.count - 1] = merged
            return merged
        }
        let r = SleepRecord(start: s, end: g.end, minutes: Int(g.end.timeIntervalSince(s) / 60), macOn: g.macOn, source: source)
        sleeps.append(r)
        if sleeps.count > 90 { sleeps.removeFirst(sleeps.count - 90) }
        return r
    }

    public func setLastSleep(minutes: Int, source: String) {
        guard !sleeps.isEmpty else { return }
        sleeps[sleeps.count - 1].minutes = max(0, minutes)
        sleeps[sleeps.count - 1].source = source
    }

    public func save() {
        guard let u = fileURL else { return }
        lastSave = Date()
        let cutoff = Date().addingTimeInterval(-14 * 86400)
        gaps = gaps.filter { $0.end > cutoff }
        let enc = JSONEncoder(); enc.dateEncodingStrategy = .iso8601
        guard let data = try? enc.encode(Disk(lastActive: lastActive, lastSample: lastSample, gaps: gaps, sleeps: sleeps)) else { return }
        try? FileManager.default.createDirectory(at: u.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: u, options: [.atomic])
    }
    private func saveIfDue(_ now: Date) { if now.timeIntervalSince(lastSave) > 60 { save() } }
}

// MARK: what a quiet stretch probably was

public enum Confidence: String { case high, medium }
public enum GapClass: Equatable { case sleep(Confidence), nap, away(Int), none }

public enum SleepAssessor {
    /// Minutes of `g` that fall inside a night window (22:00 to 08:00).
    public static func nightOverlap(_ g: Gap, calendar cal: Calendar = .current) -> Int {
        var total = 0.0
        let first = cal.startOfDay(for: g.start.addingTimeInterval(-86400))
        for off in 0...3 {
            guard let day = cal.date(byAdding: .day, value: off, to: first),
                  let ns = cal.date(byAdding: .hour, value: 22, to: day),
                  let ne = cal.date(byAdding: .hour, value: 32, to: day) else { continue }
            let lo = max(ns, g.start), hi = min(ne, g.end)
            if hi > lo { total += hi.timeIntervalSince(lo) }
        }
        return Int(total / 60)
    }

    /// Sleep needs a long stretch that mostly falls at night. It does not matter whether the Mac was open, closed or off:
    /// all of those look the same, a stretch with no use. A nap is a shorter afternoon stretch. Anything else 10 minutes to
    /// 3 hours long is "away".
    public static func classify(_ g: Gap, calendar cal: Calendar = .current) -> GapClass {
        let m = g.minutes, night = nightOverlap(g, calendar: cal)
        if m >= 180 && night >= 150 { return .sleep(m >= 300 && night >= 240 ? .high : .medium) }
        let hour = cal.component(.hour, from: g.start)
        if m >= 25 && m <= 150 && (12..<19).contains(hour) && night < 60 { return .nap }
        if m >= PresenceLog.minGapMinutes && m <= 180 { return .away(m) }
        return .none
    }
}

// MARK: the decisions

public enum PendingKind: String { case sleepAsk, napAsk, awayAsk, undoAuto }

/// Something Comeback wants you to confirm, or a note about what it just counted.
public struct SmartPending: Identifiable, Equatable {
    public var id = UUID()
    public var taskID: UUID
    public var kind: PendingKind
    public var title: String
    public var detail: String
    public var minutes: Int
    public init(taskID: UUID, kind: PendingKind, title: String, detail: String, minutes: Int) {
        self.taskID = taskID; self.kind = kind; self.title = title; self.detail = detail; self.minutes = minutes
    }
}

public struct SmartOutput: Equatable {
    public var specUpdates: [UUID: SmartSpec] = [:]
    public var complete: [UUID] = []
    public var pending: [SmartPending] = []
    public var isEmpty: Bool { specUpdates.isEmpty && complete.isEmpty && pending.isEmpty }
    public init(specUpdates: [UUID: SmartSpec] = [:], complete: [UUID] = [], pending: [SmartPending] = []) {
        self.specUpdates = specUpdates; self.complete = complete; self.pending = pending
    }
}

/// Turns what the Mac sees into decisions about tasks. Pure logic: feed it samples, apply what comes back.
public final class SmartBrain {
    public let presence: PresenceLog
    private var bedtime: Date?
    private var blockState: [UUID: (last: Date, cur: Double)] = [:]
    public var minBlock: Double = 10 * 60
    public var blockGap: Double = 90

    public init(presence: PresenceLog) { self.presence = presence }

    /// "I am going to bed now". More exact than the last time you touched the Mac, because people read on their phone first.
    public func markBedtime(now: Date) { bedtime = now }

    public func evidenceMatches(_ e: SmartEntry, app: String, titleLower: String) -> Bool {
        let a = app.lowercased()
        if e.apps.contains(where: { a.contains($0) }) { return true }
        return e.titleWords.contains { titleLower.contains($0) }
    }

    /// One sample. `app`, `titleLower` and `level` are nil when focus sensing is off (sleep and away still work from idle time alone).
    public func tick(now: Date, idle: Double, app: String?, titleLower: String?, level: Level?, seconds: Double,
                     tasks: [TodoTask], calendar cal: Calendar = .current) -> SmartOutput {
        var out = SmartOutput()
        if let gap = presence.sample(now: now, idleSeconds: idle) { handle(gap, tasks: tasks, calendar: cal, into: &out) }
        if let app = app, let level = level { focus(now: now, idle: idle, app: app, title: titleLower ?? "", level: level, seconds: seconds, tasks: tasks, into: &out) }
        return out
    }

    private func openTasks(_ kind: SmartKind, _ tasks: [TodoTask]) -> [TodoTask] { tasks.filter { !$0.isDone && $0.smart?.kind == kind } }

    private func handle(_ gap: Gap, tasks: [TodoTask], calendar cal: Calendar, into out: inout SmartOutput) {
        var g = gap
        var start = gap.start
        // an explicit bedtime within two hours of the stretch wins if it is later (you kept reading on the phone)
        if let b = bedtime, g.minutes >= 180, b > g.start.addingTimeInterval(-120 * 60), b < g.end { start = max(b, g.start); g.start = start }
        let how = g.macOn ? "Your Mac stayed on but untouched" : "Your Mac was asleep, closed or off"
        switch SleepAssessor.classify(g, calendar: cal) {
        case .sleep(let conf):
            let rec = presence.addSleep(g, start: start, source: bedtime != nil ? "bedtime" : "auto")
            bedtime = nil
            guard let t = openTasks(.sleep, tasks).first, var s = t.smart else { return }
            s.evidence = "Slept \(rec.summary)"; s.progressSeconds = Double(rec.minutes * 60)
            if conf == .high && rec.minutes >= max(s.targetMinutes - 60, 240) {
                s.verification = .auto; out.specUpdates[t.id] = s; out.complete.append(t.id)
                out.pending.append(SmartPending(taskID: t.id, kind: .undoAuto, title: "Counted: \(t.title)",
                                                detail: "Slept \(rec.summary). \(how).", minutes: rec.minutes))
            } else {
                out.specUpdates[t.id] = s
                out.pending.append(SmartPending(taskID: t.id, kind: .sleepAsk, title: "Did you sleep?",
                                                detail: "No use of this Mac \(rec.summary). \(how).", minutes: rec.minutes))
            }
        case .nap:
            // An afternoon stretch could be a nap or a walk. Ask about whichever tasks are open (a nap is also recorded as rest).
            presence.addSleep(g, start: start, source: "nap")
            if let t = openTasks(.nap, tasks).first {
                out.pending.append(SmartPending(taskID: t.id, kind: .napAsk, title: "Did you nap?",
                                                detail: "Away from this Mac for \(g.minutes) min. \(how).", minutes: g.minutes))
            }
            askAway(g, minutes: g.minutes, tasks: tasks, calendar: cal, into: &out)
        case .away(let m):
            askAway(g, minutes: m, tasks: tasks, calendar: cal, into: &out)
        case .none: break
        }
    }

    private func askAway(_ g: Gap, minutes m: Int, tasks: [TodoTask], calendar cal: Calendar, into out: inout SmartOutput) {
        let hour = cal.component(.hour, from: g.start)
        for t in openTasks(.away, tasks).prefix(2) {
            guard let s = t.smart, m >= max(s.targetMinutes, PresenceLog.minGapMinutes) else { continue }
            if SmartCatalog.entry(s.entryID)?.hours.contains(hour) ?? true {
                out.pending.append(SmartPending(taskID: t.id, kind: .awayAsk, title: "Did you do \u{201C}\(t.title)\u{201D}?",
                                                detail: "You were away from this Mac for \(m) min.", minutes: m))
            }
        }
    }

    private func focus(now: Date, idle: Double, app: String, title: String, level: Level, seconds: Double, tasks: [TodoTask], into out: inout SmartOutput) {
        var creditedEntries = Set<String>()
        for t in tasks where !t.isDone {
            guard var s = out.specUpdates[t.id] ?? t.smart, s.kind == .focus else { continue }
            let e = SmartCatalog.entry(s.entryID)
            let tolerance = e?.idleTolerance ?? 90
            // Evidence: the right app or window, or you said you are working on this task and you are in a work-level app.
            let onIt = (e.map { evidenceMatches($0, app: app, titleLower: title) } ?? false) || (t.startedAt != nil && level >= .work)
            if onIt, idle < tolerance, level != .distracting, !creditedEntries.contains(s.entryID) {
                creditedEntries.insert(s.entryID)
                var st = blockState[t.id] ?? (now, 0)
                if now.timeIntervalSince(st.last) > blockGap { if st.cur >= minBlock { s.blocks.append(st.cur) }; st.cur = 0 }
                st.cur += seconds; st.last = now; blockState[t.id] = st
                s.progressSeconds += seconds
                s.verification = .auto
                s.evidence = Self.focusEvidence(s, current: st.cur)
                out.specUpdates[t.id] = s
                if s.isMet {
                    out.complete.append(t.id)
                    out.pending.append(SmartPending(taskID: t.id, kind: .undoAuto, title: "Counted: \(t.title)",
                                                    detail: (s.evidence ?? "") + ".", minutes: s.minutes))
                }
            } else if let st = blockState[t.id], now.timeIntervalSince(st.last) > blockGap, st.cur > 0 {
                if st.cur >= minBlock { s.blocks.append(st.cur); out.specUpdates[t.id] = s }
                blockState[t.id] = (st.last, 0)
            }
        }
        out.complete = Array(Set(out.complete))
    }

    static func focusEvidence(_ s: SmartSpec, current: Double) -> String {
        let sessions = s.blocks.count + (current >= 600 ? 1 : 0)
        let base = "\(s.minutes) min counted from your app use"
        return sessions >= 2 ? base + ", in \(sessions) sessions" : base
    }

    // MARK: answers to the questions

    /// You said yes. For sleep, `minutes` can have been adjusted.
    public func confirmed(_ p: SmartPending, tasks: [TodoTask]) -> (spec: SmartSpec, complete: Bool)? {
        guard let t = tasks.first(where: { $0.id == p.taskID }), var s = t.smart else { return nil }
        s.verification = .confirmed
        switch p.kind {
        case .sleepAsk: s.progressSeconds = Double(p.minutes * 60); s.evidence = "Slept \(p.minutes / 60)h \(String(format: "%02d", p.minutes % 60))m (you confirmed)"; presence.setLastSleep(minutes: p.minutes, source: "confirmed")
        case .napAsk: s.progressSeconds = Double(p.minutes * 60); s.evidence = "Napped about \(p.minutes) min (you confirmed)"
        case .awayAsk: s.progressSeconds = Double(p.minutes * 60); s.evidence = "About \(p.minutes) min away from the Mac (you confirmed)"
        case .undoAuto: return nil
        }
        return (s, true)
    }
}
