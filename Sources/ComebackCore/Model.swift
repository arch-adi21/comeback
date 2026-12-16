import Foundation

public enum PlaceHint: String, Codable { case office, home }

public struct TodoTask: Identifiable, Codable, Equatable {
    public var id: UUID
    public var title: String
    public var world: World
    /// A deliberately tiny first step. Starting it counts as a win.
    public var tinyStep: String
    public var createdAt: Date
    public var startedAt: Date?
    public var doneAt: Date?
    /// A big, scary task you marked. One per world. Worth triple XP.
    public var isBoss: Bool
    /// Focused seconds credited to this task by the sensors.
    public var focusSeconds: Double
    /// When it is due. If `dueHasTime` is false only the day matters (reminded at 09:00).
    public var dueAt: Date?
    public var dueHasTime: Bool
    /// Where it should be done: office or home. Nil means anywhere.
    public var place: PlaceHint?
    public var recurrence: Recurrence?
    /// Copies of a repeating task share a series; only one copy is ever open.
    public var seriesID: UUID?
    /// Loud (!) or relentless (!!) alarm at the due time. Off by default.
    public var alarm: AlarmLevel
    /// How this task is counted (sleep from Mac activity, study from app use, and so on). Nil for a plain task.
    public var smart: SmartSpec?

    public static let defaultTinyStep = "Open it and work on it for 2 minutes"

    public init(id: UUID = UUID(), title: String, world: World = WorldCatalog.shared.fallback,
                tinyStep: String = TodoTask.defaultTinyStep,
                createdAt: Date = Date(), startedAt: Date? = nil, doneAt: Date? = nil,
                isBoss: Bool = false, focusSeconds: Double = 0,
                dueAt: Date? = nil, dueHasTime: Bool = false, place: PlaceHint? = nil,
                recurrence: Recurrence? = nil, seriesID: UUID? = nil, alarm: AlarmLevel = .off, smart: SmartSpec? = nil) {
        self.id = id; self.title = title; self.world = world; self.tinyStep = tinyStep
        self.createdAt = createdAt; self.startedAt = startedAt; self.doneAt = doneAt
        self.isBoss = isBoss; self.focusSeconds = focusSeconds
        self.dueAt = dueAt; self.dueHasTime = dueHasTime; self.place = place
        self.recurrence = recurrence; self.seriesID = seriesID; self.alarm = alarm; self.smart = smart
    }

    // Older saved files do not have the newer keys; fill them in instead of failing.
    public init(from d: Decoder) throws {
        let c = try d.container(keyedBy: CodingKeys.self)
        id = try c.decode(UUID.self, forKey: .id)
        title = try c.decode(String.self, forKey: .title)
        world = try c.decode(World.self, forKey: .world)
        tinyStep = try c.decode(String.self, forKey: .tinyStep)
        createdAt = try c.decode(Date.self, forKey: .createdAt)
        startedAt = try c.decodeIfPresent(Date.self, forKey: .startedAt)
        doneAt = try c.decodeIfPresent(Date.self, forKey: .doneAt)
        isBoss = try c.decodeIfPresent(Bool.self, forKey: .isBoss) ?? false
        focusSeconds = try c.decodeIfPresent(Double.self, forKey: .focusSeconds) ?? 0
        dueAt = try c.decodeIfPresent(Date.self, forKey: .dueAt)
        dueHasTime = try c.decodeIfPresent(Bool.self, forKey: .dueHasTime) ?? false
        place = try c.decodeIfPresent(PlaceHint.self, forKey: .place)
        recurrence = try c.decodeIfPresent(Recurrence.self, forKey: .recurrence)
        seriesID = try c.decodeIfPresent(UUID.self, forKey: .seriesID)
        alarm = try c.decodeIfPresent(AlarmLevel.self, forKey: .alarm) ?? .off
        smart = try c.decodeIfPresent(SmartSpec.self, forKey: .smart)
    }

    public var isDone: Bool { doneAt != nil }

    /// The moment a reminder should fire. A date-only task is reminded at 09:00 that day.
    public func remindAt(calendar: Calendar = .current) -> Date? {
        guard let d = dueAt else { return nil }
        return dueHasTime ? d : calendar.date(byAdding: .hour, value: 9, to: calendar.startOfDay(for: d))
    }
}

/// Parses one line from quick add, e.g. "#atlas fix sms routing".
public enum QuickAddParser {
    public static func parse(_ raw: String, fallback: World = WorldCatalog.shared.fallback) -> (title: String, world: World)? {
        var world: World? = nil
        var words: [String] = []
        for token in raw.split(whereSeparator: { $0.isWhitespace }).map(String.init) {
            if token.hasPrefix("#"), world == nil {
                let key = token.dropFirst().lowercased()
                if let match = World.allCases.first(where: { $0.aliases.contains(key) }) {
                    world = match
                    continue
                }
            }
            words.append(token)
        }
        let title = words.joined(separator: " ").trimmingCharacters(in: .whitespaces)
        guard !title.isEmpty else { return nil }
        return (title, world ?? fallback)
    }
}
