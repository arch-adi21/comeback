import Foundation

/// How hard something should shout. Typed as `!` (loud) or `!!` (relentless), or picked with the bell button when you add it.
public enum AlarmLevel: Int, Codable, CaseIterable, Comparable {
    case off = 0, loud, relentless
    public static func < (a: AlarmLevel, b: AlarmLevel) -> Bool { a.rawValue < b.rawValue }
    public var title: String { ["Normal", "Loud alarm", "Relentless alarm"][rawValue] }
    public var symbol: String { ["bell", "bell.badge.fill", "alarm.waves.left.and.right.fill"][rawValue] }
    public var marker: String { ["", "!", "!!"][rawValue] }
    /// Next state of the bell button.
    public var next: AlarmLevel { AlarmLevel(rawValue: (rawValue + 1) % 3) ?? .off }
}

/// What alarms sound like and how long they keep going. Saved in settings.json.
public struct AlarmPrefs: Codable, Equatable {
    public var soundID = "smoke"
    public var snoozeMinutes = 5
    public var maxMinutes = 10                 // it stops by itself after this, so a forgotten alarm never rings all day
    public var rampSeconds = 45                // volume climbs from 35% to full over this long
    public var raiseSystemVolume = true        // bring the Mac's volume up (and unmute) while it rings, then put it back
    public var systemVolume = 85               // percent
    public var challenge = true                // relentless only: type a word to stop it
    public init() {}

    enum CodingKeys: String, CodingKey { case soundID, snoozeMinutes, maxMinutes, rampSeconds, raiseSystemVolume, systemVolume, challenge }
    public init(from d: Decoder) throws {
        let c = try d.container(keyedBy: CodingKeys.self)
        soundID = try c.decodeIfPresent(String.self, forKey: .soundID) ?? "smoke"
        snoozeMinutes = try c.decodeIfPresent(Int.self, forKey: .snoozeMinutes) ?? 5
        maxMinutes = try c.decodeIfPresent(Int.self, forKey: .maxMinutes) ?? 10
        rampSeconds = try c.decodeIfPresent(Int.self, forKey: .rampSeconds) ?? 45
        raiseSystemVolume = try c.decodeIfPresent(Bool.self, forKey: .raiseSystemVolume) ?? true
        systemVolume = try c.decodeIfPresent(Int.self, forKey: .systemVolume) ?? 85
        challenge = try c.decodeIfPresent(Bool.self, forKey: .challenge) ?? true
    }
}

/// One ringing alarm. Pure logic: volume ramp, limits, the stop-word.
public struct AlarmSession: Equatable {
    public var id: String
    public var title: String
    public var level: AlarmLevel
    public var startedAt: Date
    public var snoozes = 0
    public var word: String

    public static let words = ["AWAKE", "READY", "UP", "NOW", "GO"]
    public init(id: String, title: String, level: AlarmLevel, startedAt: Date, word: String? = nil) {
        self.id = id; self.title = title; self.level = level; self.startedAt = startedAt
        self.word = word ?? AlarmSession.words.randomElement()!
    }

    /// 0.35 rising to 1.0 across `rampSeconds` (loud starts a little higher, 0.5). The system volume is a separate setting.
    public func volume(now: Date, prefs: AlarmPrefs) -> Float {
        let start: Float = level == .relentless ? 0.35 : 0.5
        let t = max(0, now.timeIntervalSince(startedAt))
        guard prefs.rampSeconds > 0 else { return 1 }
        return min(1, start + (1 - start) * Float(t / Double(prefs.rampSeconds)))
    }
    public func expired(now: Date, prefs: AlarmPrefs) -> Bool { now.timeIntervalSince(startedAt) > Double(prefs.maxMinutes * 60) }
    /// Relentless alarms can be snoozed only a few times; loud ones nearly always.
    public var maxSnoozes: Int { level == .relentless ? 3 : 10 }
    public var canSnooze: Bool { snoozes < maxSnoozes }
    public func challengeOK(_ typed: String) -> Bool { typed.trimmingCharacters(in: .whitespaces).uppercased() == word }
    /// Whether this alarm needs the stop-word.
    public func needsChallenge(prefs: AlarmPrefs) -> Bool { level == .relentless && prefs.challenge }
}

public struct AlarmSound: Identifiable, Equatable {
    public let id: String
    public let name: String
    public let blurb: String
    /// nil for the synthesized sounds; a macOS system sound name otherwise.
    public let system: String?
}

public enum AlarmSounds {
    public static let all: [AlarmSound] = [
        AlarmSound(id: "smoke", name: "Smoke detector", blurb: "Three piercing beeps, a pause, again (the standard evacuation pattern)", system: nil),
        AlarmSound(id: "klaxon", name: "Klaxon", blurb: "Two harsh alternating tones, like a submarine", system: nil),
        AlarmSound(id: "siren", name: "Siren", blurb: "A wailing sweep up and down", system: nil),
        AlarmSound(id: "digital", name: "Bedside beeper", blurb: "Fast digital beep-beep-beep-beep", system: nil),
        AlarmSound(id: "buzzer", name: "Buzzer", blurb: "A rude low buzz, on and off", system: nil),
        AlarmSound(id: "bells", name: "Alarm bells", blurb: "Frantic clanging, like an old school bell", system: nil),
        AlarmSound(id: "foghorn", name: "Foghorn", blurb: "A deep ship horn, impossible to sleep through", system: nil),
        AlarmSound(id: "mac-sosumi", name: "Mac: Sosumi", blurb: "The classic Mac chirp, on repeat", system: "Sosumi"),
        AlarmSound(id: "mac-basso", name: "Mac: Basso", blurb: "A low thud, on repeat", system: "Basso"),
        AlarmSound(id: "mac-funk", name: "Mac: Funk", blurb: "A funky bleep, on repeat", system: "Funk"),
        AlarmSound(id: "mac-hero", name: "Mac: Hero", blurb: "A fanfare, on repeat", system: "Hero"),
    ]
    public static func sound(_ id: String) -> AlarmSound { all.first { $0.id == id } ?? all[0] }

    public static let sampleRate = 44100.0

    /// One loop of a synthesized sound, mono, -1...1. All sounds are generated here from simple maths, so there is nothing to license.
    public static func samples(_ id: String) -> [Float]? {
        guard var x = raw(id), !x.isEmpty else { return nil }
        let peak = x.map { abs($0) }.max() ?? 1
        let gain: Float = peak > 0 ? 0.85 / peak : 1                    // every sound is equally loud, and never clips
        let edge = Int(0.006 * sampleRate)                                // a 6 ms fade at both ends, so looping never clicks
        for i in x.indices {
            var g = gain
            if i < edge { g *= Float(i) / Float(edge) }
            if x.count - 1 - i < edge { g *= Float(x.count - 1 - i) / Float(edge) }
            x[i] *= g
        }
        return x
    }

    static func raw(_ id: String) -> [Float]? {
        switch id {
        case "smoke":   // ISO 8201 "temporal three": beep 0.5 s, gap 0.5 s, three times, then 1.5 s of quiet. 3.1 kHz.
            var o: [Float] = []
            for _ in 0..<3 { o += tone(3100, 0.5, harmonics: [1, 0.35]); o += silence(0.5) }
            return o + silence(1.0)
        case "klaxon":
            var o: [Float] = []
            for _ in 0..<2 { o += tone(440, 0.3, harmonics: [1, 0, 0.5, 0, 0.3]); o += tone(554, 0.3, harmonics: [1, 0, 0.5, 0, 0.3]) }
            return o
        case "siren":
            return sweep(from: 650, to: 1500, seconds: 1.6) + sweep(from: 1500, to: 650, seconds: 1.6)
        case "digital":
            var o: [Float] = []
            for _ in 0..<4 { o += tone(2000, 0.12, harmonics: [1, 0.2]); o += silence(0.08) }
            return o + silence(0.6)
        case "buzzer":
            var o: [Float] = []
            for _ in 0..<3 { o += tone(110, 0.45, harmonics: [1, 0.6, 0.5, 0.4, 0.3, 0.25]); o += silence(0.2) }
            return o
        case "bells":
            var o: [Float] = []
            for _ in 0..<10 { o += bell(freq: 1180, seconds: 0.3) }
            return o + silence(0.4)
        case "foghorn":
            return tone(98, 1.5, harmonics: [1, 0.7, 0.5, 0.35, 0.2], attack: 0.12, release: 0.3)
                 .enumerated().map { $0.element * (0.8 + 0.2 * Float(sin(2 * Double.pi * 7 * Double($0.offset) / sampleRate))) }
                 + silence(0.5)
        default: return nil
        }
    }

    static func silence(_ s: Double) -> [Float] { [Float](repeating: 0, count: Int(s * sampleRate)) }

    static func tone(_ freq: Double, _ seconds: Double, harmonics: [Double], attack: Double = 0.006, release: Double = 0.012) -> [Float] {
        let n = Int(seconds * sampleRate)
        let norm = harmonics.reduce(0, +)
        return (0..<n).map { i in
            let t = Double(i) / sampleRate
            var v = 0.0
            for (k, a) in harmonics.enumerated() { v += a * sin(2 * Double.pi * freq * Double(k + 1) * t) }
            let env = min(1, t / attack, (seconds - t) / release)
            return Float(0.9 * v / max(norm, 1) * max(0, env))
        }
    }

    static func sweep(from a: Double, to b: Double, seconds: Double) -> [Float] {
        let n = Int(seconds * sampleRate)
        var phase = 0.0
        return (0..<n).map { i in
            let f = a + (b - a) * Double(i) / Double(n)
            phase += 2 * Double.pi * f / sampleRate
            let v = sin(phase) + 0.5 * sin(2 * phase) + 0.25 * sin(3 * phase)
            return Float(0.55 * v)
        }
    }

    /// A struck bell: a few inharmonic partials with a fast decay.
    static func bell(freq: Double, seconds: Double) -> [Float] {
        let n = Int(seconds * sampleRate)
        let partials: [(Double, Double)] = [(1, 1), (2.76, 0.6), (5.4, 0.35), (8.93, 0.2)]
        return (0..<n).map { i in
            let t = Double(i) / sampleRate
            var v = 0.0
            for (r, a) in partials { v += a * sin(2 * Double.pi * freq * r * t) * exp(-t * (8 + 6 * r)) }
            return Float(0.7 * v * min(1, t / 0.002))
        }
    }
}
