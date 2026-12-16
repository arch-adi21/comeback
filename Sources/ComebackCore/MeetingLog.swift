import Foundation

/// How long you were actually in each meeting, kept per day for 30 days. Only a start/end key and seconds: no titles.
public final class MeetingLog: ObservableObject {
    private var days: [String: [String: Double]] = [:]
    private let fileURL: URL
    private let now: () -> Date
    private let calendar: Calendar
    private var lastSave = Date.distantPast

    public init(fileURL: URL = TaskStore.defaultURL().deletingLastPathComponent().appendingPathComponent("meetings-log.json"),
                now: @escaping () -> Date = Date.init, calendar: Calendar = .current) {
        self.fileURL = fileURL; self.now = now; self.calendar = calendar
        if let d = try? Data(contentsOf: fileURL), let v = try? JSONDecoder().decode([String: [String: Double]].self, from: d) { days = v }
    }

    private func key() -> String { FocusTracker.key(now(), calendar) }

    public func add(key meeting: String, seconds: Double) {
        guard seconds > 0 else { return }
        objectWillChange.send()
        days[key(), default: [:]][meeting, default: 0] += seconds
        if now().timeIntervalSince(lastSave) > 30 { save() }
    }

    public func seconds(for meeting: String) -> Double { days[key()]?[meeting] ?? 0 }
    public var totalSecondsToday: Double { (days[key()] ?? [:]).values.reduce(0, +) }
    /// Meetings you were in for at least `XPRules.attendedThreshold` seconds today.
    public var attendedCountToday: Int { (days[key()] ?? [:]).values.filter { $0 >= XPRules.attendedThreshold }.count }

    public func save() {
        lastSave = now()
        let cutoff = calendar.date(byAdding: .day, value: -30, to: now()) ?? now()
        let keep = FocusTracker.key(cutoff, calendar)
        days = days.filter { $0.key >= keep }
        guard let data = try? JSONEncoder().encode(days) else { return }
        try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: fileURL, options: [.atomic])
    }
}

public enum MeetingCredit {
    /// Which world an attended meeting pays into. A title is only available if you opted in; a title that contains a world's
    /// name, alias or keyword wins. Otherwise the Work world (by id, then by look), then the first active world.
    public static func world(title: String?, worlds: [WorldInfo]) -> World {
        let active = worlds.filter { !$0.archived }
        if let t = title?.lowercased(), !t.isEmpty {
            for w in active {
                let words = ([w.name] + w.aliases + w.keywords).map { $0.lowercased() }.filter { $0.count >= 3 }
                if words.contains(where: { t.contains($0) }) { return World(id: w.id) }
            }
        }
        if let w = active.first(where: { $0.id == "work" }) ?? active.first(where: { $0.style == .work }) ?? active.first { return World(id: w.id) }
        return .work
    }
}
