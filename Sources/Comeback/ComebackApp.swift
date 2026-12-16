import SwiftUI
import ComebackCore

@main
struct ComebackApp: App {
    @StateObject private var store: TaskStore
    @StateObject private var hub: SensorHub
    @StateObject private var nudges: NudgeCenter
    @StateObject private var reminders: ReminderStore
    @StateObject private var bar: QuickBar
    @StateObject private var game: GameStore
    @StateObject private var worlds: WorldStore
    @StateObject private var rules: RuleStore
    @StateObject private var startup = StartupState()
    private let reminderCenter: ReminderCenter

    init() {
        // An existing installation keeps its five worlds; a new one starts with just Work and Life.
        let existing = FileManager.default.fileExists(atPath: TaskStore.defaultURL().path) || FileManager.default.fileExists(atPath: GameStore.defaultURL().path)
        let worlds = WorldStore(seed: existing ? WorldInfo.legacyFive : WorldInfo.starter, catalog: .shared)
        let rules = RuleStore()
        if let cat = Bundle.main.url(forResource: "catalog", withExtension: "json", subdirectory: "Looks") { LookCatalog.shared.load(from: cat) }
        let store = TaskStore()
        let game = GameStore()
        let hub = SensorHub(settings: SettingsStore(), tracker: FocusTracker(), rules: rules)
        let nudges = NudgeCenter(hub: hub, store: store)
        let reminders = ReminderStore()

        // XP is awarded the moment something happens.
        store.onStarted = { game.taskStarted($0) }
        store.onCompleted = { game.taskCompleted($0) }
        var samples = 0
        hub.contextProvider = { (TaskContext.from(task: store.activeTask), Keywords.forWorlds(tasks: store.tasks)) }
        hub.onActivity = { j, seconds, step in
            samples += 1
            if samples % 12 == 0 { store.flush() }          // save focus time about once a minute
            // Only productive time with evidence earns anything: on your task, or clearly in a world's keywords.
            guard let c = FocusCredit.target(j, activeTask: store.activeTask) else { return nil }
            if let id = c.taskID { store.addFocus(seconds: seconds, to: id) }
            game.focused(seconds: seconds, world: c.world, isBoss: c.isBoss)
            if step.deepReached { game.deepWork(world: c.world) }      // a finished 20+ minute block
            return c.world
        }

        AlarmCenter.shared.settings = hub.settings
        SmartCenter.shared.store = store; SmartCenter.shared.brain = hub.brain
        hub.tasksProvider = { store.openTasks }
        hub.onSmart = { SmartCenter.shared.apply($0) }
        store.attachSmartRules()
        hub.onMeetingTime = { seconds, title in
            game.meetingTime(seconds: seconds, world: MeetingCredit.world(title: title, worlds: worlds.all))
        }

        _store = StateObject(wrappedValue: store)
        _hub = StateObject(wrappedValue: hub)
        _nudges = StateObject(wrappedValue: nudges)
        _reminders = StateObject(wrappedValue: reminders)
        _game = StateObject(wrappedValue: game)
        _worlds = StateObject(wrappedValue: worlds)
        _rules = StateObject(wrappedValue: rules)
        _bar = StateObject(wrappedValue: QuickBar(tasks: store, reminders: reminders, worlds: worlds, hub: hub, nudges: nudges))
        reminderCenter = ReminderCenter(reminders: reminders, tasks: store, hub: hub, nudges: nudges)

        if CommandLine.arguments.contains("--snapshot-panel") {
            MainActor.assumeIsolated {
                PanelSnapshot.run(args: CommandLine.arguments, store: store, hub: hub, reminders: reminders, game: game, worlds: worlds,
                                  bar: QuickBar(tasks: store, reminders: reminders, worlds: worlds, hub: hub, nudges: nudges), nudges: nudges, startup: StartupState())
            }
        }
        WorldsWindowController.shared.makeRoot = {
            AnyView(WorldsView().environmentObject(game).environmentObject(store).environmentObject(hub.tracker)
                .environmentObject(worlds).environmentObject(hub.settings).environmentObject(rules).environmentObject(hub))
        }
        if hub.settings.openWorldsAtLaunch {
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.2) { WorldsWindowController.shared.show() }
        }
    }

    var body: some SwiftUI.Scene {
        MenuBarExtra {
            PopoverView()
                .environmentObject(store)
                .environmentObject(hub)
                .environmentObject(hub.settings)
                .environmentObject(hub.tracker)
                .environmentObject(nudges)
                .environmentObject(reminders)
                .environmentObject(bar)
                .environmentObject(game)
                .environmentObject(worlds)
                .environmentObject(startup)
        } label: {
            let open = store.openTasks.count
            if nudges.level != .none {
                HStack(spacing: 4) {
                    Image(systemName: "exclamationmark.triangle.fill")
                    Text("Drifting")
                }
            } else {
                Label(open > 0 ? "\(open)" : "", systemImage: open > 0 ? "bolt.fill" : "bolt")
            }
        }
        .menuBarExtraStyle(.window)
    }
}
