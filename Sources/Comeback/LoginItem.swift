import ServiceManagement
import SwiftUI

/// Start at login, quietly in the menu bar. Registered once (you approved it); you can switch it off any time.
enum LoginItem {
    static var enabled: Bool { SMAppService.mainApp.status == .enabled }

    static func set(_ on: Bool) {
        do {
            if on { try SMAppService.mainApp.register() } else { try SMAppService.mainApp.unregister() }
        } catch {
            NSLog("Comeback: login item change failed: \(error.localizedDescription)")
        }
    }

    /// First launch after you approved it. Never re-enables it after you turn it off.
    static func enableOnFirstRun() {
        let key = "loginItemSetupDone"
        guard !UserDefaults.standard.bool(forKey: key) else { return }
        UserDefaults.standard.set(true, forKey: key)
        set(true)
    }
}

final class StartupState: ObservableObject {
    @Published var loginOn = LoginItem.enabled
    func setLogin(_ on: Bool) { LoginItem.set(on); loginOn = LoginItem.enabled }
}
