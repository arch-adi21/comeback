import Foundation

/// Plain-folder backups of everything Comeback keeps. No account, no cloud: just files you can copy anywhere.
public enum Backup {
    public static let files = ["tasks.json", "tasks-archive.json", "game.json", "game.log", "focus.json", "settings.json", "reminders.json", "rules.json", "worlds.json"]

    public enum BackupError: LocalizedError {
        case notABackup, unreadable(String)
        public var errorDescription: String? {
            switch self {
            case .notABackup: return "That folder does not look like a Comeback backup."
            case .unreadable(let f): return "\(f) in that backup is damaged, so nothing was changed."
            }
        }
    }

    private static func stamp(_ d: Date) -> String {
        let f = DateFormatter(); f.dateFormat = "yyyy-MM-dd HHmm"; return f.string(from: d)
    }

    /// Copies the data files into a new folder inside `parent`. Returns that folder.
    @discardableResult
    public static func export(dataDir: URL, to parent: URL, now: Date = Date()) throws -> URL {
        let fm = FileManager.default
        let dest = parent.appendingPathComponent("Comeback Backup \(stamp(now))", isDirectory: true)
        try fm.createDirectory(at: dest, withIntermediateDirectories: true)
        for f in files {
            let src = dataDir.appendingPathComponent(f)
            if fm.fileExists(atPath: src.path) {
                let target = dest.appendingPathComponent(f)
                if fm.fileExists(atPath: target.path) { try fm.removeItem(at: target) }
                try fm.copyItem(at: src, to: target)
            }
        }
        return dest
    }

    /// Checks a folder is a usable backup. Returns the data files it contains.
    public static func validate(_ folder: URL) throws -> [String] {
        let fm = FileManager.default
        let present = files.filter { fm.fileExists(atPath: folder.appendingPathComponent($0).path) }
        guard present.contains(where: { ["tasks.json", "game.json", "worlds.json"].contains($0) }) else { throw BackupError.notABackup }
        for f in present where f.hasSuffix(".json") {            // the journal (game.log) is lines, not one JSON document
            guard let data = try? Data(contentsOf: folder.appendingPathComponent(f)),
                  (try? JSONSerialization.jsonObject(with: data)) != nil else { throw BackupError.unreadable(f) }
        }
        return present
    }

    /// Replaces the current data with a backup. The current data is saved first into `dataDir/before-restore <time>`,
    /// so a restore can itself be undone. The app should be restarted afterwards.
    @discardableResult
    public static func restore(from folder: URL, to dataDir: URL, now: Date = Date()) throws -> URL {
        let present = try validate(folder)
        let fm = FileManager.default
        let safety = try export(dataDir: dataDir, to: dataDir, now: now)
        let named = dataDir.appendingPathComponent("before-restore \(stamp(now))", isDirectory: true)
        if fm.fileExists(atPath: named.path) { try? fm.removeItem(at: named) }
        try fm.moveItem(at: safety, to: named)
        for f in files {
            let target = dataDir.appendingPathComponent(f)
            if present.contains(f) {
                if fm.fileExists(atPath: target.path) { try fm.removeItem(at: target) }
                try fm.copyItem(at: folder.appendingPathComponent(f), to: target)
            } else if fm.fileExists(atPath: target.path) {
                try fm.removeItem(at: target)            // the backup did not have it: start that part fresh
            }
        }
        return named
    }
}
