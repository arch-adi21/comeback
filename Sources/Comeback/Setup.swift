import SwiftUI
import UserNotifications
import EventKit
import CoreLocation
import ComebackCore

/// Reads the current state of the notification permission (the others live on SensorHub).
final class SetupState: ObservableObject {
    @Published var notificationsOK = false
    @Published var loginOn = LoginItem.enabled
    private var timer: Timer?

    func start(_ hub: SensorHub) {
        poll(hub)
        timer = Timer.scheduledTimer(withTimeInterval: 1.5, repeats: true) { [weak self, weak hub] _ in
            guard let self, let hub else { return }; self.poll(hub)
        }
        timer?.tolerance = 0.5
    }
    func stop() { timer?.invalidate(); timer = nil }

    /// macOS does not announce a grant made in System Settings, so the card checks while it is open.
    private func poll(_ hub: SensorHub) {
        hub.accessibilityOK = AXIsProcessTrusted()
        hub.refreshContext()
        UNUserNotificationCenter.current().getNotificationSettings { s in
            let ok = s.authorizationStatus == .authorized || s.authorizationStatus == .provisional
            DispatchQueue.main.async { if self.notificationsOK != ok { self.notificationsOK = ok } }
        }
        let l = LoginItem.enabled
        if loginOn != l { loginOn = l }
    }
}

/// First run: one place to grant (or skip) each permission, with the reason in plain words. Nothing is required.
struct SetupCard: View {
    @EnvironmentObject var settings: SettingsStore
    @EnvironmentObject var hub: SensorHub
    @StateObject private var state = SetupState()
    private let events = EKEventStore()
    private let loc = CLLocationManager()

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("Set up Comeback").font(.system(size: 26, weight: .bold, design: .serif)).foregroundStyle(.white)
            Text("Everything here is optional, stays on this Mac, and can be changed later in Settings.")
                .font(.system(.callout, design: .serif)).italic().foregroundStyle(.white.opacity(0.65))

            row("Notifications", "Gentle reminders for tasks that are due.", state.notificationsOK) {
                UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in }
            }
            row("Calendar", "Reads meeting times only, so reminders stay quiet during calls.", hub.calendarOK) {
                events.requestFullAccessToEvents { _, _ in DispatchQueue.main.async { hub.refreshContext() } }
            }
            row("Wi-Fi name (Location)", "Tells office from home. The name never leaves this Mac.", hub.locationOK) {
                loc.requestWhenInUseAuthorization()
            }
            row("Window titles (Accessibility)", "Lets Comeback tell real work from distraction. Titles are never stored.", hub.accessibilityOK) {
                hub.openAccessibilitySettings()
            }
            if hub.accessibilityOK == false {
                Text("After allowing Accessibility, macOS may ask Comeback to restart once. Use the menu bar icon to reopen it.")
                    .font(.caption).foregroundStyle(.white.opacity(0.45))
            }
            HStack(alignment: .top, spacing: 12) {
                Image(systemName: state.loginOn ? "checkmark.circle.fill" : "power.circle").foregroundStyle(state.loginOn ? .green : Mystic.gold).frame(width: 22)
                VStack(alignment: .leading, spacing: 2) {
                    Text("Open at login").font(.system(.callout, design: .serif).weight(.semibold)).foregroundStyle(.white)
                    Text("Starts quietly in the menu bar so you never have to remember.").font(.caption).foregroundStyle(.white.opacity(0.6))
                }
                Spacer()
                Toggle("", isOn: Binding(get: { state.loginOn }, set: { LoginItem.set($0); state.loginOn = LoginItem.enabled })).labelsHidden()
            }
            Text("Microphone and camera are never requested. An optional setting can read only their on/off state to spot calls.")
                .font(.caption).foregroundStyle(.white.opacity(0.45))

            HStack {
                Button("Allow everything above") {
                    hub.turnOn()                                  // asks calendar, location, notifications and opens the Accessibility prompt
                }
                .buttonStyle(.borderedProminent).tint(Mystic.goldDeep)
                Button("Done") { withAnimation(.smooth) { settings.setupDone = true } }
                Spacer()
                Button("Skip") { withAnimation(.smooth) { settings.setupDone = true } }.buttonStyle(.plain).foregroundStyle(.white.opacity(0.5))
            }
        }
        .padding(22).frame(maxWidth: 480)
        .background(RoundedRectangle(cornerRadius: 22).fill(.black.opacity(0.88)))
        .overlay(RoundedRectangle(cornerRadius: 22).strokeBorder(Mystic.gold.opacity(0.8), lineWidth: 1.2))
        .shadow(color: .black.opacity(0.6), radius: 30)
        .onAppear { state.start(hub) }
        .onDisappear { state.stop() }
    }

    private func row(_ title: String, _ why: String, _ granted: Bool, ask: @escaping () -> Void) -> some View {
        HStack(alignment: .top, spacing: 12) {
            Image(systemName: granted ? "checkmark.circle.fill" : "circle.dashed").foregroundStyle(granted ? .green : Mystic.gold).frame(width: 22)
            VStack(alignment: .leading, spacing: 2) {
                Text(title).font(.system(.callout, design: .serif).weight(.semibold)).foregroundStyle(.white)
                Text(why).font(.caption).foregroundStyle(.white.opacity(0.6))
            }
            Spacer()
            if !granted { Button("Allow", action: ask).controlSize(.small) }
        }
    }
}
