import SwiftUI
import AppKit
import UserNotifications
import ComebackCore

/// Turns NudgeEngine decisions into what you see: a menu bar pulse, a banner, a full-screen card.
final class NudgeCenter: NSObject, ObservableObject, UNUserNotificationCenterDelegate {
    @Published var level: NudgeLevel = .none
    @Published var notificationStatus: UNAuthorizationStatus = .notDetermined
    private let engine = NudgeEngine()
    private let hub: SensorHub
    private let store: TaskStore
    private var timer: Timer?
    private var lastStartSeen = Date()
    private var overlay: OverlayController?
    /// Reminders and due-task notifications are handled by ReminderCenter.
    var externalHandler: ((UNNotificationResponse) -> Void)?

    init(hub: SensorHub, store: TaskStore) {
        self.hub = hub; self.store = store
        super.init()
        let center = UNUserNotificationCenter.current()
        center.delegate = self
        let start = UNNotificationAction(identifier: "START", title: "Start 2 min", options: [.foreground])
        let snooze = UNNotificationAction(identifier: "SNOOZE", title: "Snooze 15 min", options: [])
        let remDone = UNNotificationAction(identifier: "REM_DONE", title: "Done", options: [])
        let remSnooze = UNNotificationAction(identifier: "REM_SNOOZE", title: "Snooze 10 min", options: [])
        let taskStart = UNNotificationAction(identifier: "TASK_START", title: "Start 2 min", options: [.foreground])
        center.setNotificationCategories([
            UNNotificationCategory(identifier: "NUDGE", actions: [start, snooze], intentIdentifiers: [], options: []),
            UNNotificationCategory(identifier: "REMINDER", actions: [remDone, remSnooze], intentIdentifiers: [], options: []),
            UNNotificationCategory(identifier: "TASKDUE", actions: [taskStart], intentIdentifiers: [], options: []),
        ])
        timer = Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { [weak self] _ in self?.tick() }
        timer?.tolerance = 1.5
        refreshNotificationStatus()
        if hub.settings.sensingEnabled { askNotificationsIfNeeded() }
    }

    func refreshNotificationStatus() {
        UNUserNotificationCenter.current().getNotificationSettings { s in
            DispatchQueue.main.async { self.notificationStatus = s.authorizationStatus }
        }
    }

    /// An accessory app has no window, so macOS may skip its prompt unless the app comes forward first.
    func askNotificationsIfNeeded() {
        UNUserNotificationCenter.current().getNotificationSettings { s in
            guard s.authorizationStatus == .notDetermined else { return }
            DispatchQueue.main.async {
                NSApp.activate(ignoringOtherApps: true)
                UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in
                    self.refreshNotificationStatus()
                }
            }
        }
    }

    func openNotificationSettings() {
        NSWorkspace.shared.open(URL(string: "x-apple.systempreferences:com.apple.Notifications-Settings.extension")!)
    }

    private func play(_ name: String) {
        guard hub.settings.soundsEnabled else { return }
        NSSound(named: NSSound.Name(name))?.play()
    }

    private var topTask: TodoTask? { store.openTasks.first }

    private var headsUpSent = Set<String>()

    /// "Meeting in 5 min" for each meeting not yet announced. Works with just the calendar permission.
    private func checkMeetingHeadsUp() {
        guard hub.settings.meetingHeadsUp, hub.calendarOK else { return }
        let now = Date()
        headsUpSent = headsUpSent.filter { k in hub.meetings.contains { $0.key == k && $0.end > now } }
        for m in MeetingLogic.headsUp(now: now, meetings: hub.meetings, sent: headsUpSent) {
            headsUpSent.insert(m.key)
            let mins = max(1, Int((m.start.timeIntervalSince(now) / 60).rounded()))
            let c = UNMutableNotificationContent()
            c.title = "Meeting in \(mins) min"
            let at = m.start.formatted(date: .omitted, time: .shortened)
            if let t = m.title, !t.isEmpty { c.body = "\(t), \(at)" } else { c.body = m.isOnline ? "Starts at \(at). It has a call link." : "Starts at \(at)." }
            if hub.settings.soundsEnabled { c.sound = .default }
            let center = UNUserNotificationCenter.current()
            center.getNotificationSettings { s in
                guard [.authorized, .provisional].contains(s.authorizationStatus) else { return }
                center.add(UNNotificationRequest(identifier: "meeting-\(m.key)", content: c, trigger: nil)) { _ in }
            }
        }
    }

    private func tick() {
        refreshNotificationStatus()          // so the card follows changes made in System Settings
        checkMeetingHeadsUp()
        guard hub.settings.sensingEnabled else { if level != .none { settle() }; return }
        if let s = store.tasks.compactMap(\.startedAt).max(), s > lastStartSeen {
            lastStartSeen = s
            engine.userStarted()
        }
        if let new = engine.tick(now: Date(), category: hub.category, meeting: hub.effectiveMeeting,
                                 hasOpenTasks: !store.openTasks.isEmpty) {
            fire(new)
        }
        if engine.level == .none && level != .none { settle() }
    }

    private func settle() { level = .none; overlay?.close(); overlay = nil }

    private func fire(_ l: NudgeLevel) {
        level = l
        switch l {
        case .none: break
        case .pulse: play("Tink")                       // soft tick + "Drifting" text next to the menu bar icon
        case .banner: sendBanner()                      // notification with its own sound
        case .fullScreen: play("Hero"); showOverlay()
        }
    }

    /// For the Preview buttons. The next 5 s tick clears it again because the engine is idle.
    func preview(_ l: NudgeLevel) { fire(l) }

    // MARK: banner
    /// Sends only once macOS has allowed notifications. Asks the first time; never drops one silently.
    private func sendBanner() {
        let c = UNMutableNotificationContent()
        c.title = "Drifting a bit?"
        c.body = topTask.map { "Tiny first step for \u{201C}\($0.title)\u{201D}: \($0.tinyStep)" } ?? "Pick one small thing and start for 2 minutes."
        c.categoryIdentifier = "NUDGE"
        if hub.settings.soundsEnabled { c.sound = .default }
        let req = UNNotificationRequest(identifier: UUID().uuidString, content: c, trigger: nil)
        let center = UNUserNotificationCenter.current()
        center.getNotificationSettings { s in
            func add() {
                center.add(req) { err in if let err = err { NSLog("Comeback: banner failed: \(err.localizedDescription)") } }
            }
            switch s.authorizationStatus {
            case .authorized, .provisional, .ephemeral: add()
            case .notDetermined:
                DispatchQueue.main.async {
                    NSApp.activate(ignoringOtherApps: true)
                    center.requestAuthorization(options: [.alert, .sound]) { granted, _ in
                        if granted { add() } else { NSLog("Comeback: notifications not allowed") }
                        self.refreshNotificationStatus()
                    }
                }
            default:
                NSLog("Comeback: notifications are denied in System Settings")
                self.refreshNotificationStatus()
            }
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent n: UNNotification,
                                withCompletionHandler done: @escaping (UNNotificationPresentationOptions) -> Void) {
        done([.banner, .list])
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive r: UNNotificationResponse,
                                withCompletionHandler done: @escaping () -> Void) {
        if r.notification.request.content.categoryIdentifier != "NUDGE" {
            DispatchQueue.main.async { self.externalHandler?(r); done() }
            return
        }
        DispatchQueue.main.async {
            switch r.actionIdentifier {
            case "START": self.startTopTask()
            case "SNOOZE": self.snooze()
            default: break
            }
            done()
        }
    }

    // MARK: actions shared by banner and full-screen
    func startTopTask() {
        if let t = topTask { store.start(t.id) }
        engine.userStarted(); settle()
    }
    func snooze() { engine.snooze(now: Date()); settle() }
    func pause(minutes: Int) { engine.pause(now: Date(), minutes: minutes); settle() }
    func resume() { engine.resume() }
    func inMeeting() { engine.snoozeForMeeting(now: Date()); settle() }
    func dismissOnly() { overlay?.close(); overlay = nil }

    // MARK: full-screen
    private func showOverlay() {
        overlay?.close()
        let c = OverlayController()
        c.show(task: topTask, onStart: { [weak self] in self?.startTopTask() },
               onSnooze: { [weak self] in self?.snooze() },
               onMeeting: { [weak self] in self?.inMeeting() },
               onDismiss: { [weak self] in self?.dismissOnly() })
        overlay = c
    }
}

final class OverlayWindow: NSWindow { override var canBecomeKey: Bool { true } }

final class OverlayController {
    private var window: OverlayWindow?

    func show(task: TodoTask?, onStart: @escaping () -> Void, onSnooze: @escaping () -> Void,
              onMeeting: @escaping () -> Void, onDismiss: @escaping () -> Void) {
        guard let screen = NSScreen.main else { return }
        let w = OverlayWindow(contentRect: screen.frame, styleMask: [.borderless], backing: .buffered, defer: false)
        w.level = .screenSaver
        w.backgroundColor = .clear
        w.isOpaque = false
        w.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        w.contentView = NSHostingView(rootView: OverlayView(task: task, onStart: onStart, onSnooze: onSnooze,
                                                            onMeeting: onMeeting, onDismiss: onDismiss))
        NSApp.activate(ignoringOtherApps: true)
        w.makeKeyAndOrderFront(nil)
        window = w
    }

    func close() { window?.orderOut(nil); window = nil }
}

struct OverlayView: View {
    let task: TodoTask?
    let onStart: () -> Void, onSnooze: () -> Void, onMeeting: () -> Void, onDismiss: () -> Void

    var body: some View {
        ZStack {
            Color.black.opacity(0.78).ignoresSafeArea()
            VStack(spacing: 18) {
                Text("Comeback").font(.title3.weight(.semibold)).foregroundStyle(.white.opacity(0.7))
                Text("One tiny step, right now.").font(.system(size: 40, weight: .bold)).foregroundStyle(.white)
                if let t = task {
                    Text(t.title).font(.title2).foregroundStyle(.white)
                    Text(t.tinyStep).font(.title3).foregroundStyle(.white.opacity(0.75))
                } else {
                    Text("Pick one small thing and start for 2 minutes.").font(.title3).foregroundStyle(.white.opacity(0.75))
                }
                HStack(spacing: 14) {
                    Button("Start 2 min", action: onStart).keyboardShortcut(.defaultAction).controlSize(.large)
                    Button("Snooze 15 min", action: onSnooze).controlSize(.large)
                    Button("I\u{2019}m in a meeting", action: onMeeting).controlSize(.large)
                }
                .padding(.top, 8)
                Button("Dismiss (Esc)", action: onDismiss)
                    .buttonStyle(.plain).foregroundStyle(.white.opacity(0.55)).keyboardShortcut(.cancelAction)
                Text("Never a lock. Skipping a day costs nothing.").font(.caption).foregroundStyle(.white.opacity(0.45))
            }
            .padding(40)
        }
    }
}
