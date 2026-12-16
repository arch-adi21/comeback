import SwiftUI
import ComebackCore


// NOTE: SwiftUI's @State is a macro whose plugin ships only with Xcode in this setup, so view
// state lives in small ObservableObjects instead.
final class RowState: ObservableObject {
    @Published var editingStep = false
    @Published var stepText = ""
    @Published var editingTitle = false
    @Published var titleText = ""
}
final class PanelState: ObservableObject {
    @Published var remindersOpen = false
    @Published var sensingOpen = false
    @Published var helpOpen = false
    @Published var startupOpen = false
    @Published var meetingsOpen = true
}

struct Collapsible<Content: View>: View {
    let title: String
    let summary: String
    @Binding var open: Bool
    @ViewBuilder let content: () -> Content

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Button { open.toggle() } label: {
                HStack {
                    Text(title).font(.subheadline.weight(.semibold))
                    Spacer()
                    Text(summary).font(.caption2).foregroundStyle(.secondary)
                    Image(systemName: open ? "chevron.up" : "chevron.down").font(.caption2).foregroundStyle(.secondary)
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if open { content() }
        }
        .padding(10)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 10))
    }
}

struct PopoverView: View {
    @EnvironmentObject var store: TaskStore
    @EnvironmentObject var reminders: ReminderStore
    @EnvironmentObject var settings: SettingsStore
    @EnvironmentObject var tracker: FocusTracker
    @EnvironmentObject var game: GameStore
    @EnvironmentObject var startup: StartupState
    @EnvironmentObject var hub: SensorHub
    @StateObject private var panel = PanelState()

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            header
            if panel.helpOpen { help }
            QuickBarView()
            if store.openTasks.isEmpty {
                emptyState
            } else {
                ScrollView {
                    VStack(spacing: 8) {
                        ForEach(store.openTasks) { task in TaskRow(task: task) }
                    }
                }
                .frame(minHeight: CGFloat(min(store.openTasks.count, 3)) * 92, maxHeight: 320)
            }
            Collapsible(title: "Meetings", summary: meetingsSummary, open: $panel.meetingsOpen) { MeetingsCard() }
            Collapsible(title: "Reminders", summary: reminders.active.isEmpty ? "none on" : "\(reminders.active.count) on",
                        open: $panel.remindersOpen) { RemindersCard() }
            Collapsible(title: "Focus", summary: focusSummary, open: $panel.sensingOpen) { SensingCard() }
            Collapsible(title: "Startup", summary: startup.loginOn ? "starts at login" : "manual", open: $panel.startupOpen) {
                VStack(alignment: .leading, spacing: 6) {
                    Toggle("Start Comeback at login", isOn: Binding(get: { startup.loginOn }, set: { startup.setLogin($0) }))
                    Toggle("Open the Worlds window at launch", isOn: $settings.openWorldsAtLaunch)
                }
                .font(.caption).toggleStyle(.checkbox)
            }
            Divider()
            HStack {
                Text("Missing a day costs nothing here.")
                    .font(.caption).foregroundStyle(.secondary)
                Spacer()
                Button("Quit") { NSApplication.shared.terminate(nil) }
                    .buttonStyle(.plain).font(.caption).foregroundStyle(.secondary)
            }
        }
        .padding(14)
        .frame(width: 440)
    }

    private var meetingsSummary: String {
        guard hub.calendarOK else { return "needs calendar" }
        let left = hub.meetings.filter { $0.end > Date() }.count
        let got = Int(hub.meetingLog.totalSecondsToday / 60)
        if got > 0 { return "\(Self.span(got)) attended" }
        return hub.meetings.isEmpty ? "none today" : "\(left) left today"
    }

    static func span(_ minutes: Int) -> String { minutes >= 60 ? "\(minutes / 60)h \(String(format: "%02d", minutes % 60))m" : "\(minutes)m" }

    private var focusSummary: String {
        guard settings.sensingEnabled else { return "off" }
        if let sc = Insights.focusSummary(tracker.today).score { return "on \u{00B7} score \(Int(sc))" }
        return "on"
    }

    private var header: some View {
        HStack {
            Text("Comeback").font(.title3.bold())
            Button { panel.helpOpen.toggle() } label: { Image(systemName: "questionmark.circle") }
                .buttonStyle(.plain).foregroundStyle(.secondary).help("Quick bar cheat sheet")
            Spacer()
            Button { WorldsWindowController.shared.show() } label: {
                Label("Worlds", systemImage: "diamond.fill").font(.caption.weight(.semibold))
            }
            .controlSize(.small)
            Label("\(store.winsToday()) wins", systemImage: "sparkles")
                .font(.caption.weight(.semibold))
                .padding(.horizontal, 8).padding(.vertical, 4)
                .background(.thinMaterial, in: Capsule())
        }
    }

    private var help: some View {
        VStack(alignment: .leading, spacing: 3) {
            Text("#  category   #atlas #nov #orb #work #life").font(.caption2)
            Text("@  when or where   @tomorrow 5pm  @mon  @in 2h  @office").font(.caption2)
            Text("/  actions   /water  /remind  /every  /boss  /done  /pause").font(.caption2)
            Text("!  loud alarm   !!  relentless alarm (needs a time):  wake up @7am /every day !!").font(.caption2)
            Text("Tab completes a suggestion. Example: fix sms #atlas @fri /every week").font(.caption2).foregroundStyle(.secondary)
        }
        .padding(8).frame(maxWidth: .infinity, alignment: .leading)
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 8))
    }

    private var emptyState: some View {
        VStack(spacing: 4) {
            Text("Nothing open.").font(.headline)
            Text("Add one thing. Starting it for 2 minutes already counts.")
                .font(.caption).foregroundStyle(.secondary).multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity).padding(.vertical, 18)
    }
}

struct QuickBarView: View {
    @EnvironmentObject var bar: QuickBar
    @FocusState private var focused: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack(spacing: 6) {
            TextField("Add a task   # category   @ when   / action", text: $bar.line)
                .textFieldStyle(.roundedBorder)
                .focused($focused)
                .onSubmit { bar.submit() }
                .onKeyPress(.tab) { bar.acceptSelected() ? .handled : .ignored }
                .onKeyPress(.downArrow) { bar.move(1); return .handled }
                .onKeyPress(.upArrow) { bar.move(-1); return .handled }
                .onAppear { focused = true }
                Button { bar.alarm = bar.alarm.next } label: {
                    Image(systemName: bar.alarm.symbol).font(.body.weight(.semibold))
                        .foregroundStyle(bar.alarm == .off ? Color.secondary : (bar.alarm == .loud ? Color.orange : Color.red))
                        .frame(width: 26, height: 22)
                        .background(bar.alarm == .off ? Color.clear : Color.primary.opacity(0.12), in: RoundedRectangle(cornerRadius: 6))
                }
                .buttonStyle(.plain)
                .help("Alarm for this one: " + bar.alarm.title + ". Click to change. Or type ! (loud) or !! (relentless).")
            }
            if !bar.suggestions.isEmpty {
                VStack(spacing: 0) {
                    ForEach(Array(bar.suggestions.prefix(6).enumerated()), id: \.offset) { i, s in
                        Button { bar.accept(s) } label: {
                            HStack {
                                Text(s.label).font(.caption.weight(.semibold))
                                Text(s.detail).font(.caption2).foregroundStyle(.secondary).lineLimit(1)
                                Spacer()
                                if i == bar.selected { Text("Tab").font(.caption2).foregroundStyle(.secondary) }
                            }
                            .padding(.horizontal, 8).padding(.vertical, 3)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .background(i == bar.selected ? Color.accentColor.opacity(0.22) : Color.clear)
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                    }
                }
                .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 8))
            } else if !bar.preview.isEmpty {
                Text(bar.preview).font(.caption2)
                    .foregroundStyle(bar.previewIsError ? Color.orange : Color.secondary)
            }
            if let fb = bar.feedback {
                Text(fb.message).font(.caption.weight(.semibold))
                    .foregroundStyle(fb.ok ? Color.green : Color.orange)
            }
        }
    }
}

struct RemindersCard: View {
    @EnvironmentObject var reminders: ReminderStore
    @EnvironmentObject var nudges: NudgeCenter

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            ScrollView {
                VStack(spacing: 6) {
                    ForEach(reminders.items) { item in row(item) }
                }
            }
            .frame(maxHeight: 190)
            Text("Try: /water every 90m   /remind call mum @5pm   /remind stand-up @10am /every weekday")
                .font(.caption2).foregroundStyle(.secondary)
        }
    }

    private func row(_ item: ReminderItem) -> some View {
        HStack(spacing: 8) {
            Image(systemName: item.symbol).frame(width: 18).foregroundStyle(item.enabled ? Color.accentColor : Color.secondary)
            VStack(alignment: .leading, spacing: 1) {
                Text(item.title).font(.caption).lineLimit(1)
                Text(detail(item)).font(.caption2).foregroundStyle(.secondary).lineLimit(1)
            }
            Spacer(minLength: 4)
            Button { reminders.setAlarm(item.id, item.level.next) } label: {
                Image(systemName: item.level.symbol)
                    .foregroundStyle(item.level == .off ? Color.secondary : (item.level == .loud ? Color.orange : Color.red))
            }
            .buttonStyle(.plain).help("Alarm: " + item.level.title + ". Click to change.")
            Toggle("", isOn: Binding(get: { item.enabled }, set: { on in
                reminders.setEnabled(item.id, on)
                if on { nudges.askNotificationsIfNeeded() }
            }))
            .labelsHidden().toggleStyle(.switch).controlSize(.mini)
            if item.presetKey == nil {
                Button { reminders.remove(item.id) } label: { Image(systemName: "trash") }
                    .buttonStyle(.plain).foregroundStyle(.secondary)
            }
        }
    }

    private func detail(_ item: ReminderItem) -> String {
        let place = (item.place.map { " \u{00B7} \($0.rawValue) only" } ?? "") + (item.level == .off ? "" : " \u{00B7} \(item.level.title.lowercased())")
        if let o = item.once { return "once \u{00B7} " + o.formatted(date: .abbreviated, time: .shortened) + place }
        return item.schedule.summary + place
    }
}

struct TaskRow: View {
    @EnvironmentObject var store: TaskStore
    @EnvironmentObject var worlds: WorldStore
    let task: TodoTask
    @StateObject private var ui = RowState()

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                Button { store.complete(task.id) } label: {
                    Image(systemName: "circle")
                }
                .buttonStyle(.plain).help("Mark done")
                if task.isBoss { Image(systemName: "star.fill").foregroundStyle(.yellow).help("Boss task") }
                if ui.editingTitle {
                    TextField("Task", text: $ui.titleText).textFieldStyle(.roundedBorder)
                        .onSubmit { store.rename(task.id, ui.titleText); ui.editingTitle = false }
                } else {
                    Text(task.title).font(.body).lineLimit(2)
                        .onTapGesture(count: 2) { ui.titleText = task.title; ui.editingTitle = true }
                }
                Spacer(minLength: 4)
                Text(task.world.title)
                    .font(.caption2.weight(.semibold))
                    .padding(.horizontal, 6).padding(.vertical, 2)
                    .background(task.world.color.opacity(0.22), in: Capsule())
            }
            if hasMeta { meta }
            HStack(spacing: 8) {
                if ui.editingStep {
                    TextField("Tiny first step", text: $ui.stepText)
                        .textFieldStyle(.roundedBorder).font(.caption)
                        .onSubmit { store.setTinyStep(task.id, ui.stepText); ui.editingStep = false }
                } else {
                    Text(task.tinyStep).font(.caption).foregroundStyle(.secondary).lineLimit(1)
                        .onTapGesture { ui.stepText = task.tinyStep; ui.editingStep = true }
                }
                Spacer(minLength: 4)
                if task.recurrence != nil {
                    Button("Skip") { store.skip(task.id) }.controlSize(.small).help("Skip this one. It costs nothing.")
                }
                if task.startedAt == nil {
                    Button("Start 2 min") { store.start(task.id) }
                        .controlSize(.small)
                } else {
                    Label("Started", systemImage: "checkmark").font(.caption).foregroundStyle(.green)
                }
            }
        }
        .padding(10)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 10))
        .contextMenu {
            Button("Rename") { ui.titleText = task.title; ui.editingTitle = true }
            Menu("Move to world") {
                ForEach(worlds.active) { w in
                    Button(w.name) { store.setWorld(task.id, World(id: w.id)) }.disabled(w.id == task.world.id)
                }
            }
            Divider()
            Menu("Alarm") {
                ForEach(AlarmLevel.allCases, id: \.self) { l in
                    Button { store.setAlarm(task.id, l) } label: { Label(l.title, systemImage: task.alarm == l ? "checkmark" : l.symbol) }
                }
            }
            Button(task.isBoss ? "Remove boss mark" : "Make boss") { store.toggleBoss(task.id) }
            if task.recurrence != nil { Button("Skip this one") { store.skip(task.id) } }
            Button("Delete", role: .destructive) { store.delete(task.id) }
        }
    }

    private var hasMeta: Bool { task.dueAt != nil || task.recurrence != nil || task.place != nil || task.alarm != .off }

    private var meta: some View {
        HStack(spacing: 6) {
            if let d = task.dueAt { chip("calendar", dueText(d)) }
            if let r = task.recurrence { chip("repeat", r.summary) }
            if let p = task.place { chip(p == .office ? "building.2" : "house", p.rawValue) }
            if task.alarm != .off {
                Label(task.alarm == .loud ? "loud" : "relentless", systemImage: task.alarm.symbol).font(.caption2.weight(.semibold))
                    .foregroundStyle(task.alarm == .loud ? Color.orange : Color.red)
                    .padding(.horizontal, 6).padding(.vertical, 2).background(.thinMaterial, in: Capsule())
            }
        }
    }

    private func chip(_ symbol: String, _ text: String) -> some View {
        Label(text, systemImage: symbol).font(.caption2)
            .padding(.horizontal, 6).padding(.vertical, 2)
            .background(.thinMaterial, in: Capsule())
    }

    private func dueText(_ d: Date) -> String {
        let cal = Calendar.current
        let day: String
        if cal.isDateInToday(d) { day = "today" }
        else if cal.isDateInTomorrow(d) { day = "tomorrow" }
        else { day = d.formatted(.dateTime.weekday(.abbreviated).day().month(.abbreviated)) }
        return task.dueHasTime ? "\(day) \(d.formatted(date: .omitted, time: .shortened))" : day
    }
}


struct SensingCard: View {
    @EnvironmentObject var hub: SensorHub
    @EnvironmentObject var settings: SettingsStore
    @EnvironmentObject var tracker: FocusTracker
    @EnvironmentObject var nudges: NudgeCenter

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if !settings.sensingEnabled { offState } else { onState }
        }
    }

    private var offState: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("Focus sensing is off").font(.subheadline.weight(.semibold))
            Text("When on, Comeback reads which app is in front, your meeting times (and whether they have a call link), and your Wi-Fi name. Window titles are never saved. Nothing leaves this Mac.")
                .font(.caption).foregroundStyle(.secondary)
            Button("Turn on") { hub.turnOn() }.controlSize(.small)
        }
    }

    private var onState: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(meetingText).font(.caption.weight(.semibold))
                Spacer()
                Text(hub.place == .office ? "Office" : hub.place == .home ? "Home" : "Place unknown")
                    .font(.caption2).padding(.horizontal, 6).padding(.vertical, 2)
                    .background(.thinMaterial, in: Capsule())
            }
            if hub.place == .unknown, let net = hub.network {
                HStack(spacing: 6) {
                    Text("Is \u{201C}\(net)\u{201D} your...").font(.caption2).foregroundStyle(.secondary)
                    Button("Office") { hub.settings.places.mark(network: net, as: .office); hub.refreshContext() }.controlSize(.mini)
                    Button("Home") { hub.settings.places.mark(network: net, as: .home); hub.refreshContext() }.controlSize(.mini)
                }
            }
            meter
            if !hub.accessibilityOK {
                HStack {
                    Text("Window titles need Accessibility access.").font(.caption2).foregroundStyle(.orange)
                    Button("Open Settings") { hub.openAccessibilitySettings() }.controlSize(.mini)
                    Button("Restart") { hub.relaunch() }.controlSize(.mini).help("Already switched it on? Restart Comeback to apply it.")
                }
            }
            if nudges.notificationStatus == .notDetermined {
                HStack {
                    Text("Notifications not allowed yet.").font(.caption2).foregroundStyle(.orange)
                    Button("Allow") { nudges.askNotificationsIfNeeded() }.controlSize(.mini)
                }
            } else if nudges.notificationStatus == .denied {
                HStack {
                    Text("Notifications are off for Comeback.").font(.caption2).foregroundStyle(.orange)
                    Button("Open Settings") { nudges.openNotificationSettings() }.controlSize(.mini)
                }
            }
            if !hub.calendarOK {
                Text("Calendar access is off, so meetings are not detected.").font(.caption2).foregroundStyle(.orange)
            }
            HStack(spacing: 8) {
                Text("Preview nudge:").font(.caption2).foregroundStyle(.secondary)
                Button("Pulse") { nudges.preview(.pulse) }.controlSize(.mini)
                Button("Banner") { nudges.preview(.banner) }.controlSize(.mini)
                Button("Full-screen") { nudges.preview(.fullScreen) }.controlSize(.mini)
            }
            Toggle("Nudge sounds", isOn: $settings.soundsEnabled).font(.caption2).toggleStyle(.checkbox)
            VStack(alignment: .leading, spacing: 2) {
                Toggle("Use mic/camera activity to detect calls (optional)", isOn: $settings.useCallSignals).font(.caption2).toggleStyle(.checkbox)
                Text("Reads only whether they are on or off, never any audio or video, and needs no permission. Meeting detection works without it; this just makes call starts and ends more exact.")
                    .font(.system(size: 9)).foregroundStyle(.secondary)
            }
            Button("Turn off sensing") { hub.turnOff() }
                .buttonStyle(.plain).font(.caption2).foregroundStyle(.secondary)
        }
    }

    private var meter: some View {
        let sum = Insights.focusSummary(tracker.today)
        return VStack(alignment: .leading, spacing: 5) {
            HStack {
                Text("Focus score").font(.caption)
                Spacer()
                Text(sum.score.map { "\(Int($0))" } ?? "no data yet").font(.caption.weight(.semibold))
            }
            ProgressView(value: (sum.score ?? 0) / 100).tint(.green)
            if sum.score != nil {
                Text("Pulse \(Int(sum.pulse ?? 0))  \u{00B7}  Depth \(Int(sum.depth))  \u{00B7}  Continuity \(Int(sum.continuity))  \u{00B7}  deep work \(sum.deepMinutes) min")
                    .font(.caption2).foregroundStyle(.secondary)
            }
            nowBlock
        }
    }

    /// What the app thinks you are doing right now, and why. You can correct it.
    @ViewBuilder private var nowBlock: some View {
        if let j = hub.judgement, !hub.currentApp.isEmpty {
            VStack(alignment: .leading, spacing: 3) {
                HStack(spacing: 6) {
                    Text("Now: \(hub.currentApp)").font(.caption2.weight(.semibold))
                    Text(j.kind == .meeting ? "Meeting" : (j.kind == .idle ? "Away" : j.level.title))
                        .font(.caption2).padding(.horizontal, 6).padding(.vertical, 1)
                        .background(levelColor(j).opacity(0.3), in: Capsule())
                }
                Text(j.reason).font(.caption2).foregroundStyle(.secondary).lineLimit(2)
                if let w = hub.creditedWorld {
                    Text("Earning XP for \(w.title)").font(.caption2).foregroundStyle(.green)
                } else if j.isProductive {
                    Text("Productive, but not tied to a task. Start one to earn XP for it.").font(.caption2).foregroundStyle(.orange)
                }
                if hub.callStatus.inMeeting || !hub.callStatus.note.isEmpty {
                    Label(hub.callStatus.note, systemImage: hub.callStatus.inMeeting ? "video.fill" : "info.circle")
                        .font(.caption2).foregroundStyle(hub.callStatus.inMeeting ? Color.blue : Color.orange)
                }
                if j.kind == .normal, let sug = hub.suggestion {
                    Menu("Wrong? Teach it: \(sug.label) is\u{2026}") {
                        ForEach(Array(Level.allCases.reversed()), id: \.self) { lv in
                            Button(lv.title) { hub.rules.teach(sug, level: lv) }
                        }
                    }
                    .controlSize(.mini).font(.caption2)
                }
            }
        }
    }

    private func levelColor(_ j: Judgement) -> Color {
        if j.kind == .meeting { return .blue }
        if j.kind == .idle { return .gray }
        switch j.level { case .deep: return .green; case .work: return .mint; case .neutral: return .gray; case .personal: return .yellow; case .distracting: return .red }
    }

    private func label(_ c: FocusCategory) -> String {
        switch c { case .focused: return "focus"; case .offTask: return "off-task"; case .neutral: return "neutral"; case .idle: return "idle"; case .meeting: return "meeting" }
    }

    private var meetingText: String {
        switch hub.meeting {
        case .none: return "No meeting now"
        case .inMeeting(let until): return "In a meeting until \(until.formatted(date: .omitted, time: .shortened))"
        case .upcoming(let at): return "Meeting at \(at.formatted(date: .omitted, time: .shortened))"
        }
    }
}


/// Today's meetings, a switch for the 5-minute heads-up, and an opt-in for real titles.
struct MeetingsCard: View {
    @EnvironmentObject var hub: SensorHub
    @EnvironmentObject var settings: SettingsStore

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if !hub.calendarOK {
                Text("Comeback can't see your calendar yet.").font(.caption).foregroundStyle(.secondary)
                Button("Allow calendar access") { hub.requestCalendar() }.controlSize(.small)
            } else if hub.meetings.isEmpty {
                Text("No meetings today.").font(.caption).foregroundStyle(.secondary)
            } else {
                let shown = Array(hub.meetings.filter { $0.end > Date().addingTimeInterval(-1800) }.prefix(6))
                VStack(alignment: .leading, spacing: 6) {
                    ForEach(shown, id: \.key) { m in row(m) }
                    if hub.meetings.count > shown.count {
                        Text("+ \(hub.meetings.count - shown.count) earlier or later").font(.caption2).foregroundStyle(.secondary)
                    }
                }
            }
            if hub.calendarOK && !hub.meetings.isEmpty { summaryLine }
            Divider()
            VStack(alignment: .leading, spacing: 6) {
                Toggle("Tell me 5 minutes before a meeting", isOn: $settings.meetingHeadsUp)
                Toggle("Show meeting titles (otherwise just times)", isOn: Binding(
                    get: { settings.meetingTitles },
                    set: { settings.meetingTitles = $0; hub.refreshContext() }))
            }
            .font(.caption).toggleStyle(.checkbox)
        }
    }

    /// Attended time today and the longest stretch with no meeting left in the working day (9:00 to 18:00).
    private var summaryLine: some View {
        let cal = Calendar.current, now = Date()
        let day = cal.startOfDay(for: now)
        let from = max(now, cal.date(byAdding: .hour, value: 9, to: day) ?? now)
        let to = cal.date(byAdding: .hour, value: 18, to: day) ?? now
        let free = Int(MeetingLogic.longestFreeStretch(from: from, to: to, meetings: hub.meetings) / 60)
        let got = Int(hub.meetingLog.totalSecondsToday / 60)
        var parts: [String] = []
        if got > 0 { parts.append("Attended \(PopoverView.span(got)) in \(hub.meetingLog.attendedCountToday) meeting\(hub.meetingLog.attendedCountToday == 1 ? "" : "s")") }
        if to > from { parts.append("Longest free stretch left: \(PopoverView.span(free))") }
        return Text(parts.joined(separator: "  \u{00B7}  ")).font(.caption2).foregroundStyle(.secondary)
    }

    private func row(_ m: Meeting) -> some View {
        let now = Date()
        let live = m.start <= now && now < m.end
        let past = m.end <= now
        return HStack(spacing: 8) {
            Image(systemName: m.isOnline ? "video.fill" : "person.2.fill").font(.caption2)
                .foregroundStyle(live ? Color.accentColor : Color.secondary).frame(width: 14)
            Text("\(m.start.formatted(date: .omitted, time: .shortened)) – \(m.end.formatted(date: .omitted, time: .shortened))")
                .font(.caption.monospacedDigit())
            Text(m.title ?? "Meeting").font(.caption).lineLimit(1).foregroundStyle(.secondary)
            Spacer()
            if hub.meetingLog.seconds(for: m.key) >= 60 {
                Text("\(PopoverView.span(Int(hub.meetingLog.seconds(for: m.key) / 60))) there").font(.caption2).foregroundStyle(.secondary)
            }
            if live { Text("now").font(.caption2.weight(.semibold)).foregroundStyle(Color.accentColor) }
            else if !past { Text(m.start, style: .relative).font(.caption2).foregroundStyle(.secondary) }
        }
        .opacity(past ? 0.45 : 1)
    }
}
