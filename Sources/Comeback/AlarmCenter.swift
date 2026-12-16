import SwiftUI
import AVFoundation
import IOKit.pwr_mgt
import UserNotifications
import ComebackCore

/// Plays a looping alarm sound. Synthesized sounds loop an in-memory buffer; Mac sounds loop through NSSound.
final class AlarmPlayer {
    private let engine = AVAudioEngine()
    private let node = AVAudioPlayerNode()
    private var attached = false
    private var nsSound: NSSound?
    private var cache: [String: AVAudioPCMBuffer] = [:]

    func start(soundID: String, volume: Float) {
        stop()
        let s = AlarmSounds.sound(soundID)
        if let name = s.system {
            nsSound = NSSound(named: NSSound.Name(name))
            nsSound?.loops = true; nsSound?.volume = volume; nsSound?.play()
            return
        }
        guard let buf = buffer(for: s.id) else { return }
        if !attached { engine.attach(node); attached = true }
        engine.disconnectNodeOutput(node)
        engine.connect(node, to: engine.mainMixerNode, format: buf.format)
        node.volume = volume
        try? engine.start()
        node.scheduleBuffer(buf, at: nil, options: .loops)
        node.play()
    }

    func setVolume(_ v: Float) { node.volume = v; nsSound?.volume = v }

    func stop() {
        node.stop(); engine.stop()
        nsSound?.stop(); nsSound = nil
    }

    private func buffer(for id: String) -> AVAudioPCMBuffer? {
        if let b = cache[id] { return b }
        guard let samples = AlarmSounds.samples(id),
              let fmt = AVAudioFormat(standardFormatWithSampleRate: AlarmSounds.sampleRate, channels: 1),
              let buf = AVAudioPCMBuffer(pcmFormat: fmt, frameCapacity: AVAudioFrameCount(samples.count)) else { return nil }
        buf.frameLength = AVAudioFrameCount(samples.count)
        samples.withUnsafeBufferPointer { buf.floatChannelData![0].update(from: $0.baseAddress!, count: samples.count) }
        cache[id] = buf
        return buf
    }
    func purge() { cache.removeAll() }
}

/// Reads and sets the Mac's output volume with the standard "set volume" command (no extra permission needed).
enum SystemVolume {
    static func read() -> (volume: Int, muted: Bool)? {
        guard let r = NSAppleScript(source: "set s to get volume settings\nreturn (output volume of s as text) & \",\" & (output muted of s as text)")?
            .executeAndReturnError(nil).stringValue else { return nil }
        let p = r.split(separator: ",")
        guard p.count == 2, let v = Int(p[0]) else { return nil }
        return (v, p[1] == "true")
    }
    static func set(_ v: Int, muted: Bool) {
        NSAppleScript(source: "set volume output volume \(max(0, min(100, v)))\nset volume \(muted ? "with" : "without") output muted")?.executeAndReturnError(nil)
    }
}

final class AlarmUI: ObservableObject {
    @Published var typed = ""
    @Published var now = Date()
}

/// Rings loud (!) and relentless (!!) alarms: loops a chosen noise, climbs in volume, keeps a full-screen window up until you stop it.
final class AlarmCenter: ObservableObject {
    static let shared = AlarmCenter()

    @Published private(set) var session: AlarmSession?
    @Published private(set) var extraTitles: [String] = []
    let ui = AlarmUI()
    var settings: SettingsStore?
    var testing = false

    private var onDone: (() -> Void)?
    private var onStart: (() -> Void)?
    private let player = AlarmPlayer()
    private var window: NSWindow?
    private var timer: Timer?
    private var savedVolume: (volume: Int, muted: Bool)?
    private var sleepAssertion: IOPMAssertionID = 0
    private var snoozeTimer: Timer?
    private var tickCount = 0

    private var prefs: AlarmPrefs { settings?.alarm ?? AlarmPrefs() }

    func ring(id: String, title: String, level: AlarmLevel, onStart: (() -> Void)? = nil, onDone: (() -> Void)? = nil) {
        guard level != .off else { return }
        if var s = session {                                   // already ringing: list this one too, and never go quieter
            extraTitles.append(title)
            if level > s.level { s.level = level; session = s }
            return
        }
        self.onStart = onStart; self.onDone = onDone
        begin(AlarmSession(id: id, title: title, level: level, startedAt: Date()))
    }

    /// For the Settings buttons. Stops by itself after 15 seconds.
    func test(level: AlarmLevel) {
        guard session == nil else { return }
        testing = true
        ring(id: "test", title: "Test alarm", level: level)
    }

    /// Plays the chosen sound briefly so you can choose by ear.
    func preview(soundID: String) {
        guard session == nil else { return }
        player.start(soundID: soundID, volume: 0.6)
        DispatchQueue.main.asyncAfter(deadline: .now() + 3) { [weak self] in if self?.session == nil { self?.player.stop() } }
    }

    private func begin(_ s: AlarmSession) {
        session = s; ui.typed = ""
        snoozeTimer?.invalidate(); snoozeTimer = nil
        if prefs.raiseSystemVolume, savedVolume == nil {
            savedVolume = SystemVolume.read()
            SystemVolume.set(prefs.systemVolume, muted: false)
        }
        IOPMAssertionCreateWithName(kIOPMAssertionTypePreventUserIdleSystemSleep as CFString, IOPMAssertionLevel(kIOPMAssertionLevelOn),
                                    "Comeback alarm" as CFString, &sleepAssertion)
        player.start(soundID: prefs.soundID, volume: s.volume(now: Date(), prefs: prefs))
        showWindow()
        timer?.invalidate()
        timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in self?.tick() }
        // A silent note in Notification Center, so there is a record of what rang
        let c = UNMutableNotificationContent(); c.title = "Alarm"; c.body = s.title
        UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: "alarm-\(s.id)", content: c, trigger: nil))
    }

    private func tick() {
        guard let s = session else { return }
        let now = Date(); ui.now = now; tickCount += 1
        player.setVolume(s.volume(now: now, prefs: prefs))
        if testing ? now.timeIntervalSince(s.startedAt) > 15 : s.expired(now: now, prefs: prefs) {
            if !testing {
                let c = UNMutableNotificationContent(); c.title = "Missed alarm"; c.body = s.title
                c.sound = settings?.soundsEnabled == false ? nil : .default
                UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: UUID().uuidString, content: c, trigger: nil))
            }
            end(); return
        }
        if s.level == .relentless, tickCount % 5 == 0 { window?.orderFrontRegardless() }   // keeps coming back to the front
    }

    var hasStart: Bool { onStart != nil }
    func stop() { let done = onDone; end(); done?() }
    func startTask() { let go = onStart; end(); go?() }

    func snooze() {
        guard var s = session, s.canSnooze else { return }
        let mins = prefs.snoozeMinutes
        s.snoozes += 1
        let (start, done, extras) = (onStart, onDone, extraTitles)
        end(keepCallbacks: true)
        snoozeTimer = Timer.scheduledTimer(withTimeInterval: Double(mins * 60), repeats: false) { [weak self] _ in
            guard let self = self else { return }
            var again = AlarmSession(id: s.id, title: s.title, level: s.level, startedAt: Date())
            again.snoozes = s.snoozes
            self.onStart = start; self.onDone = done; self.extraTitles = extras
            self.begin(again)
        }
    }

    private func end(keepCallbacks: Bool = false) {
        timer?.invalidate(); timer = nil
        player.stop()
        if sleepAssertion != 0 { IOPMAssertionRelease(sleepAssertion); sleepAssertion = 0 }
        if let v = savedVolume { SystemVolume.set(v.volume, muted: v.muted); savedVolume = nil }
        window?.orderOut(nil); window = nil
        session = nil; extraTitles = []; testing = false; tickCount = 0
        if !keepCallbacks { onDone = nil; onStart = nil }
    }

    private func showWindow() {
        guard let screen = NSScreen.main else { return }
        let w = AlarmWindow(contentRect: screen.frame, styleMask: [.borderless], backing: .buffered, defer: false)
        w.level = .screenSaver
        w.backgroundColor = .clear; w.isOpaque = false
        w.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        w.contentView = NSHostingView(rootView: AlarmView(center: self, ui: ui))
        NSApp.activate(ignoringOtherApps: true)
        w.makeKeyAndOrderFront(nil)
        window = w
    }
}

final class AlarmWindow: NSWindow { override var canBecomeKey: Bool { true } }

struct AlarmView: View {
    @ObservedObject var center: AlarmCenter
    @ObservedObject var ui: AlarmUI

    var body: some View {
        let s = center.session
        let relentless = s?.level == .relentless
        ZStack {
            TimelineView(.animation(minimumInterval: 0.5)) { ctx in
                let pulse = (sin(ctx.date.timeIntervalSinceReferenceDate * (relentless ? 5 : 3)) + 1) / 2
                (relentless ? Color.red : Color.orange).opacity(0.55 + 0.3 * pulse).ignoresSafeArea()
            }
            VStack(spacing: 20) {
                Image(systemName: s?.level.symbol ?? "alarm").font(.system(size: 84, weight: .bold)).foregroundStyle(.white)
                    .symbolEffect(.pulse)
                Text(ui.now.formatted(date: .omitted, time: .shortened)).font(.system(size: 30, weight: .semibold)).foregroundStyle(.white.opacity(0.85))
                Text(s?.title ?? "").font(.system(size: 54, weight: .heavy)).foregroundStyle(.white).multilineTextAlignment(.center).lineLimit(3)
                if !center.extraTitles.isEmpty {
                    Text("Also: " + center.extraTitles.joined(separator: ", ")).font(.title3).foregroundStyle(.white.opacity(0.85))
                }
                if let s = s {
                    if s.needsChallenge(prefs: center.settings?.alarm ?? AlarmPrefs()) {
                        Text("Type \(s.word) to stop the alarm").font(.title2.weight(.semibold)).foregroundStyle(.white)
                        TextField("", text: $ui.typed).textFieldStyle(.roundedBorder).frame(width: 260).font(.title2)
                            .onSubmit { if s.challengeOK(ui.typed) { center.stop() } }
                    }
                    HStack(spacing: 16) {
                        if center.session != nil, !s.needsChallenge(prefs: center.settings?.alarm ?? AlarmPrefs()) || s.challengeOK(ui.typed) {
                            Button("Stop alarm") { center.stop() }.keyboardShortcut(.defaultAction)
                        } else {
                            Button("Stop alarm") {}.disabled(true)
                        }
                        if center.hasStart { Button("Start 2 min") { center.startTask() } }
                        Button("Snooze \(center.settings?.alarm.snoozeMinutes ?? 5) min") { center.snooze() }.disabled(!s.canSnooze)
                    }
                    .controlSize(.extraLarge)
                    if !s.canSnooze { Text("No snoozes left.").foregroundStyle(.white.opacity(0.85)) }
                }
            }
            .padding(48)
        }
    }
}
