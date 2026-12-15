import Foundation

/// How good a stretch of time was, on the same five steps RescueTime uses. Weights give a 0 to 100 score.
public enum Level: Int, Codable, Comparable, CaseIterable {
    case distracting = 0, personal, neutral, work, deep
    public static func < (a: Level, b: Level) -> Bool { a.rawValue < b.rawValue }
    public var weight: Double { Double(rawValue) * 25 }          // 0, 25, 50, 75, 100
    public var title: String { ["Distracting", "Personal", "Neutral", "Work", "Deep work"][rawValue] }
}

public enum ActivityKind: String, Codable { case normal, idle, meeting }

/// What the app decided about the current moment, and why. The reason is always shown to you.
public struct Judgement: Equatable {
    public var level: Level
    public var kind: ActivityKind
    public var world: World?          // set only when there is evidence (a task or keyword match)
    public var onTask: Bool
    public var reason: String
    public init(level: Level, kind: ActivityKind = .normal, world: World? = nil, onTask: Bool = false, reason: String) {
        self.level = level; self.kind = kind; self.world = world; self.onTask = onTask; self.reason = reason
    }

    /// The coarse label the nudge engine and the older stats use.
    public var category: FocusCategory {
        switch kind {
        case .idle: return .idle
        case .meeting: return .meeting
        case .normal:
            if level >= .work { return .focused }
            if level == .distracting { return .offTask }
            return .neutral
        }
    }
    public var isProductive: Bool { kind == .normal && level >= .work }
}

// MARK: keywords
public enum Keywords {
    static let stop: Set<String> = ["with", "from", "that", "this", "have", "will", "your", "into", "about", "after", "before",
                                     "then", "than", "them", "they", "what", "when", "where", "which", "while", "would", "could",
                                     "should", "make", "does", "done", "task", "work", "meeting", "keep", "track", "send", "check"]

    /// Meaningful words (4+ letters, not filler) from some text, lowercased.
    public static func extract(_ text: String) -> Set<String> {
        let parts = text.lowercased().split { !$0.isLetter && !$0.isNumber }.map(String.init)
        return Set(parts.filter { $0.count >= 4 && !stop.contains($0) })
    }

    /// Words that tell Comeback a window belongs to a world: its keywords, its # names (4+ letters) and the words in its name.
    public static func worldWords(_ info: WorldInfo) -> Set<String> {
        var k = Set(info.keywords.map { $0.lowercased() })
        k.formUnion(info.aliases.filter { $0.count >= 4 })
        k.formUnion(extract(info.name))
        return k
    }
    public static func worldWords(_ w: World) -> Set<String> { worldWords(w.info) }

    /// Keywords per world: its own words plus words from your recent task titles in that world.
    public static func forWorlds(tasks: [TodoTask], worlds: [WorldInfo]? = nil) -> [World: Set<String>] {
        var map: [World: Set<String>] = [:]
        for info in worlds ?? WorldCatalog.shared.active { map[World(id: info.id)] = worldWords(info) }
        for t in tasks.sorted(by: { $0.createdAt > $1.createdAt }).prefix(40) {
            map[t.world, default: []].formUnion(extract(t.title))
        }
        return map.mapValues { $0.filter { $0.count >= 3 } }
    }

    public static func match(_ text: String?, in words: Set<String>) -> String? {
        guard let t = text?.lowercased(), !t.isEmpty else { return nil }
        return words.sorted().first { t.contains($0) }
    }
}

/// The task you are working on: its world and the words that tell you a window belongs to it.
public struct TaskContext: Equatable {
    public var world: World
    public var title: String
    public var keywords: Set<String>
    public init(world: World, title: String, keywords: Set<String>) { self.world = world; self.title = title; self.keywords = keywords }
    public static func from(task: TodoTask?) -> TaskContext? {
        guard let t = task else { return nil }
        var k = Keywords.extract(t.title).union(Keywords.extract(t.tinyStep == TodoTask.defaultTinyStep ? "" : t.tinyStep))
        k.formUnion(Keywords.worldWords(t.world))
        return TaskContext(world: t.world, title: t.title, keywords: k)
    }
}

/// A correction you taught the app. The newest matching rule wins, like ActivityWatch's most specific rule.
public struct UserRule: Codable, Equatable, Identifiable {
    public var id = UUID()
    public var isApp: Bool
    public var pattern: String            // lowercased
    public var level: Level
    public init(isApp: Bool, pattern: String, level: Level) { self.isApp = isApp; self.pattern = pattern.lowercased(); self.level = level }
}

public struct ActivityContext {
    public var activeTask: TaskContext?
    public var worldKeywords: [World: Set<String>]
    public var inMeeting: Bool
    public var userRules: [UserRule]
    public init(activeTask: TaskContext? = nil, worldKeywords: [World: Set<String>] = [:], inMeeting: Bool = false, userRules: [UserRule] = []) {
        self.activeTask = activeTask; self.worldKeywords = worldKeywords; self.inMeeting = inMeeting; self.userRules = userRules
    }
}

public struct SuggestedRule: Equatable {
    public var isApp: Bool
    public var pattern: String
    public var label: String { isApp ? "the app \u{201C}\(pattern)\u{201D}" : "\u{201C}\(pattern)\u{201D} in titles" }
}

public struct ActivityClassifier {
    public var idleAfter: TimeInterval = 120
    public var ignoredApps: [String] = ["comeback", "securityagent", "loginwindow", "usernotificationcenter", "notification center",
                                         "coreservicesuiagent", "control center", "dock", "windowserver"]
    public init() {}

    public func isIgnored(app: String) -> Bool { ignoredApps.contains(app.lowercased()) }

    // MARK: judge
    public func judge(app: String, title: String?, idleSeconds: TimeInterval, context: ActivityContext = ActivityContext()) -> Judgement {
        let a = app.lowercased(), t = (title ?? "").lowercased()

        // No input for a while normally means away. But watching a video also means no input, and that should not hide
        // behind "away": a video site stays judged (distracting, or learning) for up to 30 minutes of watching.
        let watching = idleSeconds < 30 * 60 && Rules.watchingWords.contains { t.contains($0) || a.contains($0) }
        if idleSeconds >= idleAfter && !context.inMeeting && !watching {
            return Judgement(level: .neutral, kind: .idle, reason: "Away from the keyboard")
        }
        if context.inMeeting {
            return Judgement(level: .work, kind: .meeting, reason: "In a meeting")
        }

        // 1. your own corrections (newest first)
        for r in context.userRules.reversed() {
            if r.isApp ? (a == r.pattern) : t.contains(r.pattern) {
                return finish(Judgement(level: r.level, reason: "Your rule: \(r.isApp ? "app" : "title") \u{201C}\(r.pattern)\u{201D} is \(r.level.title.lowercased())"),
                              title: t, app: a, context: context, allowUpgrade: false)
            }
        }

        // 2. built-in knowledge: specific title patterns beat app names
        var base: Judgement
        let learning = Rules.learningWords.contains { t.contains($0) }
        if let hit = Rules.titleRules.first(where: { $0.words.contains { t.contains($0) } }) {
            if hit.level == .distracting && learning && Rules.videoSites.contains(where: { t.contains($0) }) {
                base = Judgement(level: .neutral, reason: "Learning video, not counted against you")
            } else {
                base = Judgement(level: hit.level, reason: hit.why)
            }
        } else if let hit = Rules.appRules.first(where: { $0.words.contains { a == $0 || a.contains($0) } }) {
            base = Judgement(level: hit.level, reason: hit.why)
        } else {
            base = Judgement(level: .neutral, reason: Rules.browsers.contains { a.contains($0) } ? "Browsing, nothing recognised yet" : "Not sorted yet")
        }
        return finish(base, title: t, app: a, context: context, allowUpgrade: true)
    }

    /// Task and world evidence can lift neutral or personal time to work. It never rescues distracting time.
    private func finish(_ j: Judgement, title t: String, app a: String, context: ActivityContext, allowUpgrade: Bool) -> Judgement {
        var j = j
        guard allowUpgrade, j.level != .distracting else { return j }
        if let task = context.activeTask, let kw = Keywords.match(t + " " + a, in: task.keywords) {
            j.level = max(j.level, .work); j.world = task.world; j.onTask = true
            j.reason = "Matches your task \u{201C}\(task.title)\u{201D} (\(kw))"
            return j
        }
        if j.level <= .neutral {
            for (w, words) in context.worldKeywords.sorted(by: { $0.key.rawValue < $1.key.rawValue }) {
                if let kw = Keywords.match(t, in: words.filter { $0.count >= 4 }) {
                    j.level = max(j.level, .work); j.world = w
                    j.reason = "Looks like \(w.title) work (\(kw))"
                    return j
                }
            }
        }
        return j
    }

    // MARK: teaching
    /// What a correction would be saved as. Browsers are judged by the site name in the title, other apps by app name.
    public static func suggestedRule(app: String, title: String?) -> SuggestedRule {
        let a = app.lowercased()
        if Rules.browsers.contains(where: { a.contains($0) }), let t = title, !t.isEmpty {
            let seps = [" - ", " \u{2014} ", " \u{2013} ", " | ", " \u{00B7} ", " / "]
            var last = t
            for s in seps { if let r = last.range(of: s, options: .backwards) { last = String(last[r.upperBound...]) } }
            last = last.trimmingCharacters(in: .whitespaces)
            // A one- or two-letter site name would match far too much, so it falls back to the app.
            if last.count >= 3 && last.count <= 40 { return SuggestedRule(isApp: false, pattern: last.lowercased()) }
        }
        return SuggestedRule(isApp: true, pattern: a)
    }
}

/// Built-in knowledge, as plain data. Order matters: the first match wins.
public enum Rules {
    public struct Rule { let words: [String]; let level: Level; let why: String }

    public static let browsers = ["safari", "chrome", "arc", "firefox", "edge", "brave", "opera", "vivaldi"]
    static let learningWords = ["tutorial", "course", "lecture", "how to", "how-to", "walkthrough", "conference", "documentation",
                                "explained", "crash course", "workshop", "masterclass", "webinar", "keynote", "deep dive", "talk"]
    static let videoSites = ["youtube", "udemy", "coursera", "vimeo", "skillshare"]
    /// Places where you can be present without touching the keyboard.
    static let watchingWords = ["youtube", "netflix", "prime video", "hotstar", "disney+", "twitch", "vimeo", "udemy", "coursera", "skillshare"]

    static let titleRules: [Rule] = [
        Rule(words: ["github", "gitlab", "bitbucket", "stack overflow", "stackoverflow", "pull request", "merge request"], level: .deep, why: "Code and engineering sites"),
        Rule(words: ["developer.apple", "developer.mozilla", "mdn web docs", "docs.", "documentation", "api reference", "readthedocs"], level: .work, why: "Documentation"),
        Rule(words: ["jira", "confluence", "linear", "notion", "figma", "miro", "asana", "trello", "clickup"], level: .work, why: "Work tools"),
        Rule(words: ["google docs", "google sheets", "google slides", "office 365", "sharepoint", "onedrive", "overleaf"], level: .work, why: "Documents"),
        Rule(words: ["aws console", "cloud console", "azure portal", "grafana", "datadog", "sentry", "cloudwatch"], level: .work, why: "Cloud and monitoring consoles"),
        Rule(words: ["netflix", "prime video", "hotstar", "disney+", "twitch", "9gag", "tiktok", "youtube"], level: .distracting, why: "Video and streaming"),
        Rule(words: ["instagram", "facebook", "reddit", "twitter", "x.com", "/ x", "linkedin feed"], level: .distracting, why: "Social feeds"),
        Rule(words: ["amazon", "flipkart", "myntra", "swiggy", "zomato", "ebay"], level: .personal, why: "Shopping and food"),
        Rule(words: ["times of india", "hindustan times", "ndtv", "bbc news", "cnn", "the hindu", "news"], level: .personal, why: "News"),
        Rule(words: ["gmail", "outlook", "inbox", "mail"], level: .neutral, why: "Email: communication"),
    ]

    static let appRules: [Rule] = [
        Rule(words: ["xcode", "terminal", "iterm", "ghostty", "warp", "visual studio code", "code", "cursor", "pycharm", "intellij",
                     "webstorm", "android studio", "sublime", "nova", "zed", "vim", "emacs", "docker", "postman", "tableplus", "dbeaver", "claude"],
             level: .deep, why: "Coding and engineering tools"),
        Rule(words: ["figma", "blender", "sketch", "affinity", "photoshop", "illustrator", "after effects", "final cut", "davinci"], level: .deep, why: "Creative tools"),
        Rule(words: ["notion", "obsidian", "pages", "numbers", "keynote", "word", "excel", "powerpoint", "preview", "calendar", "reminders", "notes", "linear"],
             level: .work, why: "Writing, planning and documents"),
        Rule(words: ["slack", "microsoft teams", "teams", "zoom", "mail", "outlook"], level: .neutral, why: "Communication"),
        Rule(words: ["whatsapp", "telegram", "messages", "discord", "photos", "music", "spotify", "podcasts", "books"], level: .personal, why: "Personal apps"),
        Rule(words: ["steam", "epic games", "minecraft", "league of legends", "valorant", "netflix", "tiktok", "instagram"], level: .distracting, why: "Games and entertainment"),
        Rule(words: ["finder", "system settings", "system preferences", "activity monitor", "app store"], level: .neutral, why: "System"),
    ]
}
