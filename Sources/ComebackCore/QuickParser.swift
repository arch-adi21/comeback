import Foundation

public struct ParsedTask: Equatable {
    public var title: String
    public var world: World
    public var due: Date?
    public var dueHasTime = false
    public var place: PlaceHint?
    public var recurrence: Recurrence?
    public var isBoss = false
    public var alarm: AlarmLevel = .off
}

public struct ParsedReminder: Equatable {
    public var title: String
    public var presetKey: String?
    public var schedule: ReminderSchedule?
    public var once: Date?
    public var place: PlaceHint?
    public var alarm: AlarmLevel = .off
}

public enum QuickAction: Equatable {
    case startTop, doneTop, bossTop, snoozeTop(minutes: Int)
    case pauseNudges(minutes: Int), resumeNudges
    case sensing(Bool)
    case openWorlds
    case addWorld(name: String)
    case goingToSleep
}

public enum ParsedInput: Equatable {
    case task(ParsedTask)
    case reminder(ParsedReminder)
    case action(QuickAction)
    case invalid(String)
}

/// Reads one line from the quick bar.  #category   @when-or-where   /action
public enum QuickParser {
    static let dayWords: [String: Int] = [
        "sun": 1, "sunday": 1, "mon": 2, "monday": 2, "tue": 3, "tues": 3, "tuesday": 3, "wed": 4, "weds": 4, "wednesday": 4,
        "thu": 5, "thur": 5, "thurs": 5, "thursday": 5, "fri": 6, "friday": 6, "sat": 7, "saturday": 7,
    ]

    public static func parse(_ line: String, now: Date = Date(), calendar cal: Calendar = .current,
                             fallbackWorld: World = WorldCatalog.shared.fallback) -> ParsedInput {
        let tokens = line.split(whereSeparator: \.isWhitespace).map(String.init)
        guard !tokens.isEmpty else { return .invalid("") }

        if tokens[0].hasPrefix("/") {
            let name = tokens[0].dropFirst().lowercased()
            let rest = Array(tokens.dropFirst())
            if let preset = ReminderLibrary.preset(String(name)) { return presetReminder(preset, rest, now: now, cal: cal) }
            switch name {
            case "remind": return remind(rest, now: now, cal: cal)
            case "start": return .action(.startTop)
            case "done": return .action(.doneTop)
            case "boss" where rest.isEmpty: return .action(.bossTop)
            case "snooze": return .action(.snoozeTop(minutes: minutes(rest.first) ?? 15))
            case "pause": return .action(.pauseNudges(minutes: minutes(rest.first) ?? 60))
            case "resume": return .action(.resumeNudges)
            case "worlds": return .action(.openWorlds)
            case "sleep" where rest.isEmpty: return .action(.goingToSleep)
            case "world":
                let name = rest.drop { ["add", "new"].contains($0.lowercased()) }.joined(separator: " ")
                return name.isEmpty ? .invalid("Name it: /world Fitness") : .action(.addWorld(name: name))
            case "sensing":
                if rest.first?.lowercased() == "on" { return .action(.sensing(true)) }
                if rest.first?.lowercased() == "off" { return .action(.sensing(false)) }
                return .invalid("Try /sensing on or /sensing off")
            default: break           // /boss or /every inside a task line, or unknown: handled below
            }
        }
        return task(tokens, now: now, cal: cal, fallbackWorld: fallbackWorld)
    }

    // MARK: tasks
    private static func task(_ tokens: [String], now: Date, cal: Calendar, fallbackWorld: World) -> ParsedInput {
        var world: World?, due: Date?, hasTime = false, place: PlaceHint?, boss = false, alarm = AlarmLevel.off
        var every: Every?, words: [String] = []
        var i = 0
        while i < tokens.count {
            let t = tokens[i], low = t.lowercased()
            if low.hasPrefix("#"), world == nil, let w = World.match(String(low.dropFirst())) { world = w; i += 1; continue }
            if low == "/boss" { boss = true; i += 1; continue }
            if low == "!" { alarm = max(alarm, .loud); i += 1; continue }
            if low == "!!" { alarm = .relentless; i += 1; continue }
            if low == "/every" {
                let (e, used) = parseEvery(Array(tokens[(i + 1)...]))
                guard let e = e else { return .invalid("After /every use: day, weekday, week, month, mon,wed, or 2 days") }
                every = e; i += 1 + used; continue
            }
            if low.hasPrefix("@"), let w = parseWhen(tokens, at: i, now: now, cal: cal) {
                if let d = w.due { due = d; hasTime = w.hasTime }
                if let p = w.place { place = p }
                i += w.used; continue
            }
            words.append(t); i += 1
        }
        let title = words.joined(separator: " ").trimmingCharacters(in: .whitespaces)
        guard !title.isEmpty else { return .invalid("Add some text for the task") }

        if alarm != .off && due == nil && every == nil { return .invalid("An alarm needs a time: add @7am or @in 30m") }
        var rec: Recurrence?
        switch every {
        case .none: break
        case .minutes: return .invalid("Tasks repeat by day, week or month. Use /remind for hours or minutes.")
        case .recurrence(var r)?:
            if r.kind == .monthly && r.dayOfMonth == 0 { r.dayOfMonth = cal.component(.day, from: due ?? now) }
            rec = r
            if due == nil {                                    // a repeating task starts today by default
                due = cal.startOfDay(for: now); hasTime = false
            }
        }
        return .task(ParsedTask(title: title, world: world ?? fallbackWorld, due: due, dueHasTime: hasTime,
                                place: place, recurrence: rec, isBoss: boss, alarm: alarm))
    }

    // MARK: reminders
    private static func presetReminder(_ p: ReminderPreset, _ rest: [String], now: Date, cal: Calendar) -> ParsedInput {
        var schedule = p.schedule, place: PlaceHint?
        var i = 0
        while i < rest.count {
            let low = rest[i].lowercased()
            if low == "every", i + 1 < rest.count, let m = minutes(rest[i + 1]) {
                schedule.kind = .interval; schedule.intervalMinutes = max(5, m); i += 2; continue
            }
            if low == "@office" { place = .office } else if low == "@home" { place = .home }
            else { return .invalid("Try /\(p.key) every 90m, or /\(p.key) @office") }
            i += 1
        }
        return .reminder(ParsedReminder(title: p.title, presetKey: p.key, schedule: schedule, once: nil, place: place))
    }

    private static func remind(_ tokens: [String], now: Date, cal: Calendar) -> ParsedInput {
        var due: Date?, hasTime = false, clockMinute: Int?, place: PlaceHint?, alarm = AlarmLevel.off
        var every: Every?, words: [String] = []
        var i = 0
        while i < tokens.count {
            let t = tokens[i], low = t.lowercased()
            if low == "!" { alarm = max(alarm, .loud); i += 1; continue }
            if low == "!!" { alarm = .relentless; i += 1; continue }
            if low == "/every" {
                let (e, used) = parseEvery(Array(tokens[(i + 1)...]))
                guard let e = e else { return .invalid("After /every use: day, weekday, mon,wed, or 2h / 90m") }
                every = e; i += 1 + used; continue
            }
            if low.hasPrefix("@"), let w = parseWhen(tokens, at: i, now: now, cal: cal) {
                if let d = w.due { due = d; hasTime = w.hasTime; if w.hasTime { clockMinute = cal.component(.hour, from: d) * 60 + cal.component(.minute, from: d) } }
                if let p = w.place { place = p }
                i += w.used; continue
            }
            words.append(t); i += 1
        }
        let title = words.joined(separator: " ").trimmingCharacters(in: .whitespaces)
        guard !title.isEmpty else { return .invalid("What should I remind you about? /remind drink tea @5pm") }

        switch every {
        case .minutes(let m)?:
            return .reminder(ParsedReminder(title: title, presetKey: nil, schedule: .interval(every: m, from: 8 * 60, to: 21 * 60), once: nil, place: place, alarm: alarm))
        case .recurrence(let r)?:
            guard let minute = clockMinute else { return .invalid("Add a time, e.g. /remind stand-up @10am /every weekday") }
            switch r.kind {
            case .monthly: return .invalid("Use a repeating task for monthly things")
            case .weekdays: return .reminder(ParsedReminder(title: title, presetKey: nil, schedule: .at(minute: minute, weekdays: r.weekdays), once: nil, place: place, alarm: alarm))
            case .days:
                guard r.interval == 1 else { return .invalid("Reminders repeat daily, on weekdays, or every N minutes/hours") }
                return .reminder(ParsedReminder(title: title, presetKey: nil, schedule: .at(minute: minute), once: nil, place: place, alarm: alarm))
            }
        case nil:
            guard let d = due, hasTime else { return .invalid("Add a time, e.g. @5pm or @in 30m") }
            return .reminder(ParsedReminder(title: title, presetKey: nil, schedule: .at(minute: clockMinute ?? 0), once: d, place: place, alarm: alarm))
        }
    }

    // MARK: pieces
    enum Every { case recurrence(Recurrence), minutes(Int) }

    /// Reads what follows /every. Returns the rule and how many tokens it used.
    static func parseEvery(_ t: [String]) -> (Every?, Int) {
        guard let first = t.first?.lowercased() else { return (nil, 0) }
        if ["day", "daily", "days"].contains(first) { return (.recurrence(.daily()), 1) }
        if ["weekday", "weekdays", "workdays"].contains(first) { return (.recurrence(.workdays), 1) }
        if ["week", "weekly"].contains(first) { return (.recurrence(.daily(7)), 1) }
        if ["month", "monthly"].contains(first) { return (.recurrence(.monthly(day: 0)), 1) }
        let days = first.split(separator: ",").map { dayWords[String($0)] }
        if !days.isEmpty, !days.contains(where: { $0 == nil }) { return (.recurrence(.weekly(Set(days.compactMap { $0 }))), 1) }
        if let m = minutes(first) { return (.minutes(m), 1) }
        if let n = Int(first), n > 0, t.count > 1 {
            let unit = t[1].lowercased()
            if ["day", "days"].contains(unit) { return (.recurrence(.daily(n)), 2) }
            if ["week", "weeks"].contains(unit) { return (.recurrence(.daily(7 * n)), 2) }
        }
        return (nil, 0)
    }

    /// "30m", "2h", "90min", "1d" -> minutes
    static func minutes(_ s: String?) -> Int? {
        guard let s = s?.lowercased(),
              let m = s.range(of: #"^(\d+)(m|min|mins|h|hr|hrs|d)$"#, options: .regularExpression) else { return nil }
        let text = String(s[m])
        let digits = text.prefix { $0.isNumber }
        guard let n = Int(digits), n > 0 else { return nil }
        let unit = text.dropFirst(digits.count)
        return unit.hasPrefix("h") ? n * 60 : (unit == "d" ? n * 1440 : n)
    }

    /// "9am", "9:30pm", "17:30" -> minutes after midnight
    static func clock(_ s: String) -> Int? {
        let low = s.lowercased()
        guard low.range(of: #"^\d{1,2}(:\d{2})?(am|pm)?$"#, options: .regularExpression) != nil else { return nil }
        let hasSuffix = low.hasSuffix("am") || low.hasSuffix("pm"), hasColon = low.contains(":")
        guard hasSuffix || hasColon else { return nil }                // a bare "17" is too ambiguous
        let core = low.replacingOccurrences(of: "am", with: "").replacingOccurrences(of: "pm", with: "")
        let parts = core.split(separator: ":").compactMap { Int($0) }
        guard var h = parts.first else { return nil }
        let m = parts.count > 1 ? parts[1] : 0
        if hasSuffix {
            guard (1...12).contains(h) else { return nil }
            if low.hasSuffix("pm") && h != 12 { h += 12 }
            if low.hasSuffix("am") && h == 12 { h = 0 }
        }
        guard (0...23).contains(h), (0...59).contains(m) else { return nil }
        return h * 60 + m
    }

    struct When { var due: Date?; var hasTime = false; var place: PlaceHint?; var used = 1 }

    static func parseWhen(_ tokens: [String], at i: Int, now: Date, cal: Calendar) -> When? {
        let v = tokens[i].dropFirst().lowercased()
        let next = i + 1 < tokens.count ? tokens[i + 1] : nil
        let today = cal.startOfDay(for: now)
        func day(_ offset: Int) -> Date { cal.date(byAdding: .day, value: offset, to: today) ?? today }

        if v == "office" { return When(place: .office) }
        if v == "home" { return When(place: .home) }
        if v == "in", let n = next, let m = minutes(n) {
            return When(due: now.addingTimeInterval(Double(m) * 60), hasTime: true, used: 2)
        }
        if let m = clock(String(v)) {
            let todayAt = cal.date(byAdding: .minute, value: m, to: today) ?? today
            return When(due: todayAt > now ? todayAt : (cal.date(byAdding: .day, value: 1, to: todayAt) ?? todayAt), hasTime: true)
        }
        var base: Date?
        if v == "today" { base = day(0) }
        else if v == "tomorrow" || v == "tmrw" { base = day(1) }
        else if let wd = dayWords[String(v)] {
            let cur = cal.component(.weekday, from: today)
            base = day((wd - cur + 7) % 7 == 0 ? 7 : (wd - cur + 7) % 7)   // the next one, never today
        }
        guard let b = base else { return nil }
        if let n = next, let m = clock(n) {
            return When(due: cal.date(byAdding: .minute, value: m, to: b), hasTime: true, used: 2)
        }
        return When(due: b, hasTime: false)
    }
}

// MARK: live preview text and suggestions
public extension ParsedInput {
    func summary(now: Date = Date(), calendar cal: Calendar = .current) -> String {
        func when(_ d: Date, _ hasTime: Bool) -> String {
            let day: String
            if cal.isDate(d, inSameDayAs: now) { day = "today" }
            else if let t = cal.date(byAdding: .day, value: 1, to: now), cal.isDate(d, inSameDayAs: t) { day = "tomorrow" }
            else { day = d.formatted(.dateTime.weekday(.abbreviated).day().month(.abbreviated)) }
            return hasTime ? "\(day) \(d.formatted(date: .omitted, time: .shortened))" : day
        }
        switch self {
        case .task(let t):
            var p = ["Task", t.world.title]
            if let d = t.due { p.append("due " + when(d, t.dueHasTime)) }
            if let pl = t.place { p.append("at \(pl.rawValue)") }
            if let r = t.recurrence { p.append("repeats " + r.summary) }
            if t.isBoss { p.append("BOSS") }
            if t.alarm != .off { p.append(t.alarm.title.uppercased()) }
            return p.joined(separator: " \u{00B7} ")
        case .reminder(let r):
            let a = r.alarm == .off ? "" : " \u{00B7} " + r.alarm.title.uppercased()
            if let o = r.once { return "Reminder \u{00B7} \(when(o, true))" + a }
            return "Reminder \u{00B7} " + (r.schedule?.summary ?? "") + a
        case .action(let a):
            switch a {
            case .startTop: return "Start your newest open task"
            case .doneTop: return "Mark your current task done"
            case .bossTop: return "Toggle boss on your newest task"
            case .snoozeTop(let m): return "Snooze nudges \(m) min"
            case .pauseNudges(let m): return "Pause nudges for \(m) min"
            case .resumeNudges: return "Resume nudges"
            case .sensing(let on): return "Turn focus sensing \(on ? "on" : "off")"
            case .openWorlds: return "Open the Worlds window"
            case .goingToSleep: return "Going to bed: Comeback will count your sleep from now"
            case .addWorld(let n): return "Create the world \u{201C}\(n)\u{201D}"
            }
        case .invalid(let m): return m
        }
    }
}

public struct Suggestion: Equatable {
    public var label: String      // what is shown
    public var insert: String     // what replaces the typed token
    public var detail: String
}

public enum QuickSuggest {
    static let commands: [(String, String)] = [
        ("/water", "hydration reminder, e.g. /water every 90m"), ("/stretch", "stand up and move"),
        ("/eyes", "20-20-20 eye break"), ("/winddown", "end-of-day wrap up"),
        ("/remind", "one-off or repeating ping: /remind call mum @5pm"), ("/every", "repeat: day, weekday, mon,wed, 2 days, month"),
        ("/boss", "mark as your big scary task"), ("/start", "start your newest open task"),
        ("/done", "finish your current task"), ("/snooze", "quiet nudges for 15 min"),
        ("/pause", "pause nudges, e.g. /pause 2h"), ("/resume", "turn nudges back on"), ("/sensing", "on or off"), ("/worlds", "open the Worlds window"), ("/sleep", "going to bed now: counts your sleep from this moment"), ("/world", "create a world: /world Fitness"),
    ]
    static let whens: [(String, String)] = [
        ("@today", "today"), ("@tomorrow", "tomorrow"), ("@mon", "next Monday"), ("@tue", "next Tuesday"),
        ("@wed", "next Wednesday"), ("@thu", "next Thursday"), ("@fri", "next Friday"), ("@sat", "next Saturday"),
        ("@sun", "next Sunday"), ("@9am", "at 9am"), ("@5pm", "at 5pm"), ("@in", "in 30m / 2h / 3d"),
        ("@office", "only at the office"), ("@home", "only at home"),
    ]

    public static func suggestions(for line: String) -> [Suggestion] {
        guard !line.isEmpty, let last = line.split(separator: " ", omittingEmptySubsequences: false).last,
              !last.isEmpty, let first = last.first, "#@/".contains(first) else { return [] }
        let token = last.lowercased()
        switch first {
        case "#":
            let q = String(token.dropFirst())
            return World.allCases.filter { w in q.isEmpty || w.aliases.contains { $0.hasPrefix(q) } }
                .map { Suggestion(label: "#\($0.aliases[0])", insert: "#\($0.aliases[0])", detail: $0.title) }
        case "@":
            return whens.filter { $0.0.hasPrefix(token) }.map { Suggestion(label: $0.0, insert: $0.0, detail: $0.1) }
        default:
            return commands.filter { $0.0.hasPrefix(token) }.map { Suggestion(label: $0.0, insert: $0.0, detail: $0.1) }
        }
    }

    /// Replaces the token being typed with the chosen suggestion.
    public static func apply(_ s: Suggestion, to line: String) -> String {
        var parts = line.split(separator: " ", omittingEmptySubsequences: false).map(String.init)
        if !parts.isEmpty { parts.removeLast() }
        parts.append(s.insert)
        return parts.joined(separator: " ") + " "
    }
}
