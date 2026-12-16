import Foundation

public enum SideEffect: Equatable {
    case pauseNudges(minutes: Int), resumeNudges, snoozeNudges(minutes: Int), sensing(Bool), openWorlds, goingToSleep
}

public struct QuickFeedback: Equatable {
    public var message: String
    public var ok: Bool
    public var effect: SideEffect?
}

/// Applies a parsed quick-bar line to the stores and says, in plain words, what happened.
public enum QuickRunner {
    public static func run(_ input: ParsedInput, tasks: TaskStore, reminders: ReminderStore, worlds: WorldStore? = nil,
                           now: Date = Date(), calendar: Calendar = .current) -> QuickFeedback {
        func ok(_ m: String, _ e: SideEffect? = nil) -> QuickFeedback { QuickFeedback(message: m, ok: true, effect: e) }
        func bad(_ m: String) -> QuickFeedback { QuickFeedback(message: m, ok: false, effect: nil) }

        switch input {
        case .invalid(let m): return bad(m.isEmpty ? "Nothing to add" : m)

        case .task(let t):
            tasks.add(parsed: t)
            return ok("Added \u{201C}\(t.title)\u{201D}  \u{00B7}  " + ParsedInput.task(t).summary(now: now, calendar: calendar))

        case .reminder(let r):
            if let key = r.presetKey, let sched = r.schedule {
                if reminders.enablePreset(key, schedule: sched, place: r.place) != nil {
                    return ok("\(r.title) \u{2014} on: \(sched.summary)")
                }
                return bad("Unknown reminder")
            }
            let item = ReminderItem(title: r.title, enabled: true, schedule: r.schedule ?? .at(minute: 0),
                                    place: r.place, once: r.once, symbol: r.alarm == .off ? "bell" : r.alarm.symbol, alarm: r.alarm)
            reminders.add(item)
            return ok("Reminder set: \(r.title) \u{2014} " + ParsedInput.reminder(r).summary(now: now, calendar: calendar).replacingOccurrences(of: "Reminder \u{00B7} ", with: ""))

        case .action(let a):
            switch a {
            case .startTop:
                guard let t = tasks.openTasks.first(where: { $0.startedAt == nil }) else { return bad("No unstarted task to start") }
                tasks.start(t.id); return ok("Started \u{201C}\(t.title)\u{201D}")
            case .doneTop:
                guard let t = tasks.activeTask ?? tasks.openTasks.first else { return bad("No open task") }
                tasks.complete(t.id); return ok("Done: \u{201C}\(t.title)\u{201D}")
            case .bossTop:
                guard let t = tasks.openTasks.first else { return bad("No open task to make a boss") }
                tasks.toggleBoss(t.id); return ok("Boss toggled on \u{201C}\(t.title)\u{201D}")
            case .snoozeTop(let m): return ok("Nudges quiet for \(m) min", .snoozeNudges(minutes: m))
            case .pauseNudges(let m): return ok("Nudges paused for \(m) min", .pauseNudges(minutes: m))
            case .resumeNudges: return ok("Nudges are back on", .resumeNudges)
            case .sensing(let on): return ok("Focus sensing \(on ? "on" : "off")", .sensing(on))
            case .openWorlds: return ok("Opening Worlds", .openWorlds)
            case .goingToSleep: return ok("Good night. Sleep counts from now; I will check in when you are back.", .goingToSleep)
            case .addWorld(let name):
                guard let ws = worlds else { return bad("Worlds can not be created from here.") }
                do {
                    let w = try ws.add(name: name)
                    return ok("World \u{201C}\(w.name)\u{201D} created. Add tasks to it with #\(w.aliases[0]).")
                } catch { return bad((error as? WorldError)?.errorDescription ?? error.localizedDescription) }
            }
        }
    }

}
