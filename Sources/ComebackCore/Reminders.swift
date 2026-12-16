import Foundation

/// When a reminder fires: every N minutes inside a time window, or once a day at a set time.
public struct ReminderSchedule: Codable, Equatable {
    public enum Kind: String, Codable { case interval, atTime }
    public var kind: Kind
    public var intervalMinutes = 120
    public var startMinute = 10 * 60          // minutes after midnight
    public var endMinute = 18 * 60
    public var weekdays: Set<Int> = []         // 1 = Sunday ... 7 = Saturday. Empty means every day.

    public static func interval(every m: Int, from: Int = 10 * 60, to: Int = 18 * 60, weekdays: Set<Int> = []) -> ReminderSchedule {
        ReminderSchedule(kind: .interval, intervalMinutes: max(5, m), startMinute: from, endMinute: to, weekdays: weekdays)
    }
    public static func at(minute: Int, weekdays: Set<Int> = []) -> ReminderSchedule {
        ReminderSchedule(kind: .atTime, startMinute: minute, endMinute: minute, weekdays: weekdays)
    }

    public func next(after d: Date, calendar cal: Calendar = .current) -> Date? {
        let start = cal.startOfDay(for: d)
        let times: [Int] = kind == .atTime
            ? [startMinute]
            : Array(stride(from: startMinute, through: max(startMinute, endMinute), by: max(5, intervalMinutes)))
        for off in 0...14 {
            guard let day = cal.date(byAdding: .day, value: off, to: start) else { continue }
            if !weekdays.isEmpty && !weekdays.contains(cal.component(.weekday, from: day)) { continue }
            for t in times {
                if let c = cal.date(byAdding: .minute, value: t, to: day), c > d { return c }
            }
        }
        return nil
    }

    static func clock(_ m: Int) -> String {
        let h = m / 60, mm = m % 60
        let suffix = h >= 12 ? "pm" : "am"
        let h12 = h % 12 == 0 ? 12 : h % 12
        return mm == 0 ? "\(h12)\(suffix)" : "\(h12):\(String(format: "%02d", mm))\(suffix)"
    }

    public var summary: String {
        let days = weekdays.isEmpty ? "daily" : (weekdays == [2, 3, 4, 5, 6] ? "weekdays" : weekdays.sorted().compactMap { Recurrence.dayNames[$0] }.joined(separator: ","))
        switch kind {
        case .atTime: return "\(ReminderSchedule.clock(startMinute)) \(days)"
        case .interval:
            let every = intervalMinutes % 60 == 0 ? "\(intervalMinutes / 60)h" : "\(intervalMinutes)m"
            return "every \(every), \(ReminderSchedule.clock(startMinute))\u{2013}\(ReminderSchedule.clock(endMinute)), \(days)"
        }
    }
}

public struct ReminderItem: Codable, Identifiable, Equatable {
    public var id = UUID()
    public var title: String
    public var presetKey: String?
    public var enabled: Bool
    public var schedule: ReminderSchedule
    public var place: PlaceHint?
    /// A one-time reminder ("/remind call mum @5pm"). It switches itself off after it fires.
    public var once: Date?
    public var symbol: String = "bell"
    /// Optional so older reminders.json files still load. nil means a normal reminder.
    public var alarm: AlarmLevel?
    public var level: AlarmLevel { alarm ?? .off }

    public init(title: String, presetKey: String? = nil, enabled: Bool = true, schedule: ReminderSchedule,
                place: PlaceHint? = nil, once: Date? = nil, symbol: String = "bell", alarm: AlarmLevel = .off) {
        self.title = title; self.presetKey = presetKey; self.enabled = enabled; self.schedule = schedule
        self.place = place; self.once = once; self.symbol = symbol; self.alarm = alarm == .off ? nil : alarm
    }
}

public struct ReminderPreset {
    public let key: String, title: String, symbol: String, command: String, blurb: String
    public let schedule: ReminderSchedule
}

public enum ReminderLibrary {
    public static let presets: [ReminderPreset] = [
        ReminderPreset(key: "water", title: "Drink some water", symbol: "drop.fill", command: "water",
                       blurb: "A glass of water", schedule: .interval(every: 120, from: 10 * 60, to: 18 * 60, weekdays: [2, 3, 4, 5, 6])),
        ReminderPreset(key: "stretch", title: "Stand up and stretch for 2 minutes", symbol: "figure.walk", command: "stretch",
                       blurb: "Move for two minutes", schedule: .interval(every: 60, from: 10 * 60, to: 18 * 60, weekdays: [2, 3, 4, 5, 6])),
        ReminderPreset(key: "eyes", title: "Eye break: look 20 feet away for 20 seconds", symbol: "eye", command: "eyes",
                       blurb: "20-20-20 eye rest", schedule: .interval(every: 60, from: 10 * 60, to: 18 * 60, weekdays: [2, 3, 4, 5, 6])),
        ReminderPreset(key: "winddown", title: "Wind down: plan tomorrow's one tiny step", symbol: "moon.stars", command: "winddown",
                       blurb: "End-of-day wrap up", schedule: .at(minute: 22 * 60 + 30)),
    ]
    public static func preset(_ key: String) -> ReminderPreset? { presets.first { $0.key == key } }
}

public struct ReminderFire: Equatable {
    public var id: UUID
    public var title: String
    public var isRepeat: Bool
    public var isOneOff: Bool
    public var alarm: AlarmLevel = .off
}

/// Decides when reminders fire. Pure logic. Rules (from your choices):
/// - no catch-up flood after a restart or sleep: it only looks forward
/// - waits while you are in a meeting or away from the Mac, and skips the slot if held too long
/// - place-aware (office-only reminders stay quiet at home)
/// - if ignored: one repeat after 10 minutes, then silent until the next slot
public final class ReminderEngine {
    private struct State {
        var nextDue: Date?
        var heldSince: Date?
        var repeatAt: Date?
        var consumed = false          // a one-time reminder that has fired or been dropped
    }
    private var state: [UUID: State] = [:]
    public var repeatAfter: TimeInterval = 10 * 60
    public var maxHold: TimeInterval = 30 * 60
    public init() {}

    @discardableResult
    public func tick(now: Date, items: [ReminderItem], meeting: MeetingState, place: Place, away: Bool,
                     calendar: Calendar = .current) -> [ReminderFire] {
        var out: [ReminderFire] = []
        var inMeeting = false
        if case .inMeeting = meeting { inMeeting = true }
        let live = Set(items.filter(\.enabled).map(\.id))
        for k in state.keys where !live.contains(k) { state[k] = nil }

        for item in items where item.enabled {
            // A loud alarm only waits for meetings; a relentless one does not wait for anything (that is the point of it).
            let lvl = item.level
            let blocked = (inMeeting && lvl != .relentless) || (away && lvl == .off)
            var st = state[item.id] ?? State()
            if st.consumed { state[item.id] = st; continue }
            if st.nextDue == nil { st.nextDue = item.once ?? item.schedule.next(after: now, calendar: calendar) }

            // the single repeat for an ignored (or snoozed) reminder
            if let r = st.repeatAt, now >= r, !blocked {
                out.append(ReminderFire(id: item.id, title: item.title, isRepeat: true, isOneOff: false, alarm: lvl))
                st.repeatAt = nil
            }

            if let due = st.nextDue, now >= due {
                let placeWrong = (item.place == .office && place == .home) || (item.place == .home && place == .office)
                if item.once != nil {
                    if now.timeIntervalSince(due) > maxHold { st.nextDue = nil; st.consumed = true }   // too stale: drop it quietly
                    else if !blocked {
                        out.append(ReminderFire(id: item.id, title: item.title, isRepeat: false, isOneOff: true, alarm: lvl))
                        st.nextDue = nil; st.consumed = true
                    }
                } else if placeWrong {
                    st.nextDue = item.schedule.next(after: now, calendar: calendar); st.heldSince = nil
                } else if blocked {
                    if st.heldSince == nil { st.heldSince = now }
                    if now.timeIntervalSince(st.heldSince!) > maxHold {
                        st.nextDue = item.schedule.next(after: now, calendar: calendar); st.heldSince = nil
                    }
                } else {
                    out.append(ReminderFire(id: item.id, title: item.title, isRepeat: false, isOneOff: false, alarm: lvl))
                    if lvl == .off { st.repeatAt = now.addingTimeInterval(repeatAfter) }
                    st.nextDue = item.schedule.next(after: now, calendar: calendar)
                    st.heldSince = nil
                }
            }
            state[item.id] = st
        }
        return out
    }

    /// You acted on it (Done): no repeat.
    public func acknowledge(_ id: UUID) { state[id]?.repeatAt = nil }
    /// Snooze: it fires once more after `minutes`.
    public func snooze(_ id: UUID, now: Date, minutes: Int) { state[id]?.repeatAt = now.addingTimeInterval(Double(minutes) * 60) }
}

/// Saved reminders. The library items always exist but start switched off.
public final class ReminderStore: ObservableObject {
    @Published public private(set) var items: [ReminderItem] = []
    private let fileURL: URL

    public static func defaultURL() -> URL {
        TaskStore.defaultURL().deletingLastPathComponent().appendingPathComponent("reminders.json")
    }

    public init(fileURL: URL = ReminderStore.defaultURL()) {
        self.fileURL = fileURL
        if let data = try? Data(contentsOf: fileURL), let d = try? JSONDecoder().decode([ReminderItem].self, from: data) { items = d }
        ensureLibrary()
    }

    private func ensureLibrary() {
        var changed = false
        for p in ReminderLibrary.presets where !items.contains(where: { $0.presetKey == p.key }) {
            items.append(ReminderItem(title: p.title, presetKey: p.key, enabled: false, schedule: p.schedule, symbol: p.symbol))
            changed = true
        }
        if changed { save() }
    }

    public func setEnabled(_ id: UUID, _ on: Bool) {
        guard let i = items.firstIndex(where: { $0.id == id }) else { return }
        items[i].enabled = on; save()
    }

    /// Switches a preset on, optionally with your own schedule or place.
    @discardableResult
    public func enablePreset(_ key: String, schedule: ReminderSchedule? = nil, place: PlaceHint? = nil) -> ReminderItem? {
        guard let i = items.firstIndex(where: { $0.presetKey == key }) else { return nil }
        items[i].enabled = true
        if let s = schedule { items[i].schedule = s }
        if let p = place { items[i].place = p }
        save()
        return items[i]
    }

    @discardableResult
    public func add(_ item: ReminderItem) -> ReminderItem { items.append(item); save(); return item }
    public func remove(_ id: UUID) { items.removeAll { $0.id == id }; save() }
    public func setAlarm(_ id: UUID, _ level: AlarmLevel) {
        guard let i = items.firstIndex(where: { $0.id == id }) else { return }
        items[i].alarm = level == .off ? nil : level; save()
    }
    public var active: [ReminderItem] { items.filter(\.enabled) }

    private func save() {
        guard let data = try? JSONEncoder().encode(items) else { return }
        try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: fileURL, options: [.atomic])
    }
}
