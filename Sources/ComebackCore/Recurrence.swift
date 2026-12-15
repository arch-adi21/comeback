import Foundation

/// "Every day", "every 3 days", "every Mon and Wed", "monthly on the 15th".
public struct Recurrence: Codable, Equatable {
    public enum Kind: String, Codable { case days, weekdays, monthly }
    public var kind: Kind
    public var interval: Int = 1            // .days: every N days
    public var weekdays: Set<Int> = []      // .weekdays: 1 = Sunday ... 7 = Saturday. Empty means every day.
    public var dayOfMonth: Int = 1          // .monthly (0 = "use the due date's day", resolved by the parser)

    public static func daily(_ n: Int = 1) -> Recurrence { Recurrence(kind: .days, interval: max(1, n)) }
    public static func weekly(_ days: Set<Int>) -> Recurrence { Recurrence(kind: .weekdays, weekdays: days) }
    public static let workdays = Recurrence.weekly([2, 3, 4, 5, 6])
    public static func monthly(day: Int) -> Recurrence { Recurrence(kind: .monthly, dayOfMonth: day) }

    static let dayNames = [1: "Sun", 2: "Mon", 3: "Tue", 4: "Wed", 5: "Thu", 6: "Fri", 7: "Sat"]

    public var summary: String {
        switch kind {
        case .days: return interval == 1 ? "every day" : (interval % 7 == 0 ? "every \(interval / 7 == 1 ? "week" : "\(interval / 7) weeks")" : "every \(interval) days")
        case .weekdays:
            if weekdays.isEmpty || weekdays.count == 7 { return "every day" }
            if weekdays == [2, 3, 4, 5, 6] { return "weekdays" }
            return "every " + weekdays.sorted().compactMap { Recurrence.dayNames[$0] }.joined(separator: ", ")
        case .monthly: return "monthly on the \(dayOfMonth)"
        }
    }

    /// The next date strictly after `after`, at `minuteOfDay` (or the same clock time as `after`).
    public func next(after d: Date, minuteOfDay: Int? = nil, calendar cal: Calendar = .current) -> Date {
        let startOfDay = cal.startOfDay(for: d)
        let minute = minuteOfDay ?? (cal.component(.hour, from: d) * 60 + cal.component(.minute, from: d))
        func at(_ day: Date) -> Date { cal.date(byAdding: .minute, value: minute, to: day) ?? day }
        func plus(_ n: Int) -> Date { cal.date(byAdding: .day, value: n, to: startOfDay) ?? startOfDay }
        switch kind {
        case .days:
            return at(plus(max(1, interval)))
        case .weekdays:
            let set = weekdays.isEmpty ? Set(1...7) : weekdays
            for off in 1...7 where set.contains(cal.component(.weekday, from: plus(off))) { return at(plus(off)) }
            return at(plus(1))
        case .monthly:
            func candidate(_ monthOffset: Int) -> Date {
                let base = cal.date(byAdding: .month, value: monthOffset, to: startOfDay) ?? startOfDay
                let length = cal.range(of: .day, in: .month, for: base)?.count ?? 28
                var c = cal.dateComponents([.year, .month], from: base)
                c.day = min(max(1, dayOfMonth), length)
                return at(cal.date(from: c) ?? base)
            }
            let thisMonth = candidate(0)
            return thisMonth > d ? thisMonth : candidate(1)
        }
    }
}
