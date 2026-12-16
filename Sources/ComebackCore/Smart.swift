import Foundation

// MARK: how a task gets counted

/// How Comeback decides a task really happened. Each kind uses different evidence, because "I slept" and "I studied"
/// leave different traces on a Mac.
public enum SmartKind: String, Codable, CaseIterable {
    case sleep      // a long night-time stretch with no use of the Mac (whether it was open, closed or off)
    case nap        // the same, a short stretch in the afternoon
    case focus      // minutes of real use of the right apps (study, reading, writing, coding...)
    case away       // a stretch away from the Mac, then one tap to confirm (walk, workout, cooking...)
    case count      // tap to add one (glasses of water, pills, sets)
    case honor      // only you can say (call mum, pay rent). No guessing.

    public var title: String { ["Sleep", "Nap", "Focused time", "Away, then confirm", "Count taps", "My word"][Self.allCases.firstIndex(of: self)!] }
    public var symbol: String { ["bed.double.fill", "powersleep", "timer", "figure.walk", "plus.circle", "hand.thumbsup"][Self.allCases.firstIndex(of: self)!] }
    public var how: String {
        switch self {
        case .sleep: return "Counted from the longest night stretch you did not touch this Mac"
        case .nap: return "Counted from an afternoon stretch away from this Mac"
        case .focus: return "Counted from minutes spent in the right apps"
        case .away: return "Counted when you were away from the Mac, after you confirm"
        case .count: return "Counted when you tap +1"
        case .honor: return "Counted when you say it is done"
        }
    }
}

public enum Verification: String, Codable { case none, auto, confirmed, selfReported }

/// The counting rule and progress that travel with a task.
public struct SmartSpec: Codable, Equatable {
    public var entryID: String
    public var kind: SmartKind
    public var targetMinutes = 0
    public var targetCount = 0
    public var progressSeconds = 0.0
    public var progressCount = 0
    /// Finished focus sessions of at least 10 minutes (seconds). Several sessions beat one long one for learning.
    public var blocks: [Double] = []
    public var evidence: String?
    public var verification: Verification = .none
    /// True when you picked the rule yourself; it is never replaced by a guess.
    public var userChosen = false

    public init(entryID: String, kind: SmartKind, targetMinutes: Int = 0, targetCount: Int = 0, userChosen: Bool = false) {
        self.entryID = entryID; self.kind = kind; self.targetMinutes = targetMinutes; self.targetCount = targetCount; self.userChosen = userChosen
    }

    public func fresh() -> SmartSpec {
        SmartSpec(entryID: entryID, kind: kind, targetMinutes: targetMinutes, targetCount: targetCount, userChosen: userChosen)
    }

    public var minutes: Int { Int(progressSeconds / 60) }
    public var isMet: Bool {
        switch kind {
        case .focus, .away: return targetMinutes > 0 && progressSeconds >= Double(targetMinutes * 60)
        case .count: return targetCount > 0 && progressCount >= targetCount
        default: return false
        }
    }
    /// Short progress text for the task row, or nil when there is nothing to show.
    public var progressText: String? {
        switch kind {
        case .focus: return targetMinutes > 0 ? "\(minutes)/\(targetMinutes) min" : nil
        case .count: return targetCount > 0 ? "\(progressCount)/\(targetCount)" : nil
        default: return evidence
        }
    }
}

// MARK: the catalog

public struct SmartEntry: Equatable {
    public let id: String
    public let name: String
    public let symbol: String
    public let words: [String]          // whole words or phrases in the task title that select this entry
    public let kind: SmartKind
    public let minutes: Int             // target for focus/away; the minimum for away
    public let count: Int               // target for count
    public let apps: [String]           // app names (lowercase fragments) that count as evidence
    public let titleWords: [String]     // window title fragments that count as evidence
    public let idleTolerance: Double    // seconds without input that still count (reading and lectures involve little typing)
    public let hours: ClosedRange<Int>  // plausible hours of the day (away tasks only ask inside them)
}

public enum SmartCatalog {
    private static func e(_ id: String, _ name: String, _ symbol: String, _ words: [String], _ kind: SmartKind,
                          min: Int = 0, count: Int = 0, apps: [String] = [], titles: [String] = [], idle: Double = 90,
                          hours: ClosedRange<Int> = 6...22) -> SmartEntry {
        SmartEntry(id: id, name: name, symbol: symbol, words: words, kind: kind, minutes: min, count: count,
                   apps: apps, titleWords: titles, idleTolerance: idle, hours: hours)
    }

    static let readApps = ["books", "kindle", "preview", "skim", "pdf expert", "zotero", "readwise", "reader", "calibre", "adobe acrobat"]
    static let studyApps = readApps + ["anki", "notion", "obsidian", "goodnotes", "notability", "onenote", "quizlet", "duolingo", "remnote", "logseq", "bear", "ulysses", "pages", "word"]
    static let learnTitles = ["lecture", "tutorial", "course", "coursera", "udemy", "khan academy", "edx", "lesson", "chapter", "textbook", "flashcard", "exam", "revision", "homework", "study", "leetcode", "docs", "documentation", "wikipedia", "paper", "pdf", "duolingo"]
    static let codeApps = ["xcode", "visual studio", "code", "terminal", "iterm", "warp", "cursor", "intellij", "pycharm", "webstorm", "android studio", "sublime", "nova", "zed", "vim", "emacs"]
    static let writeApps = ["pages", "word", "google docs", "notion", "obsidian", "bear", "ulysses", "scrivener", "ia writer", "drafts", "typora", "textedit", "notes"]
    static let designApps = ["figma", "sketch", "photoshop", "illustrator", "affinity", "canva", "blender", "procreate", "after effects", "premiere", "final cut", "davinci"]
    static let mailApps = ["mail", "outlook", "spark", "superhuman", "gmail", "airmail"]
    static let moneyApps = ["numbers", "excel", "quicken", "ynab", "monarch", "mint", "copilot"]
    static let musicApps = ["garageband", "logic", "ableton", "fl studio", "reaper", "flowkey", "simply piano", "yousician"]

    /// Common tasks, grouped like the US Bureau of Labor Statistics time-use categories (personal care, household, eating, caring,
    /// work, education, shopping, socialising and leisure, sports and exercise, civic and religious, travel).
    public static let entries: [SmartEntry] = [
        // personal care
        e("sleep", "Sleep", "bed.double.fill", ["sleep", "sleeping", "go to bed", "bedtime", "lights out", "get some rest", "night sleep", "sleep early"], .sleep, min: 360),
        e("nap", "Nap", "powersleep", ["nap", "power nap", "siesta", "afternoon rest"], .nap, min: 20),
        e("wake", "Wake up", "alarm.fill", ["wake up", "wakeup", "get up", "rise and shine"], .honor),
        e("shower", "Shower", "shower.fill", ["shower", "bath", "bathe"], .honor),
        e("teeth", "Brush teeth", "mouth.fill", ["brush teeth", "brush my teeth", "floss", "dental care"], .honor),
        e("skincare", "Skincare", "face.smiling", ["skincare", "skin care", "moisturise", "moisturize", "sunscreen"], .honor),
        e("meds", "Medication", "pills.fill", ["medication", "medicine", "meds", "take pills", "tablet", "insulin", "inhaler", "birth control"], .honor),
        e("vitamins", "Vitamins", "pills", ["vitamin", "vitamins", "supplement", "supplements", "omega", "creatine"], .honor),
        e("meditate", "Meditate", "figure.mind.and.body", ["meditate", "meditation", "mindfulness", "breathwork", "breathing exercise"], .away, min: 10),
        e("journal", "Journal", "book.closed", ["journal", "journaling", "gratitude", "diary", "morning pages"], .focus, min: 10, apps: writeApps + ["day one", "journal"], idle: 180),
        e("haircut", "Haircut", "scissors", ["haircut", "barber", "salon", "hair appointment"], .honor),
        e("doctor", "Doctor or dentist", "stethoscope", ["doctor", "dentist", "checkup", "check-up", "physio", "therapy", "therapist", "appointment"], .honor),
        // eating
        e("breakfast", "Breakfast", "cup.and.saucer.fill", ["breakfast"], .honor),
        e("lunch", "Lunch", "fork.knife", ["lunch"], .away, min: 10, hours: 11...15),
        e("dinner", "Dinner", "fork.knife", ["dinner", "supper"], .away, min: 10, hours: 17...22),
        e("cook", "Cook", "frying.pan", ["cook", "cooking", "bake", "baking", "make dinner", "prepare dinner"], .away, min: 15, hours: 6...22),
        e("mealprep", "Meal prep", "takeoutbag.and.cup.and.straw", ["meal prep", "prep meals", "batch cook"], .away, min: 30),
        e("water", "Drink water", "drop.fill", ["drink water", "water", "hydrate", "glasses of water"], .count, count: 8),
        e("coffee", "Coffee", "cup.and.saucer", ["coffee", "tea break"], .honor),
        // household
        e("laundry", "Laundry", "washer", ["laundry", "wash clothes", "fold clothes", "ironing", "iron clothes"], .away, min: 10),
        e("dishes", "Dishes", "sink", ["dishes", "wash dishes", "dishwasher", "kitchen cleanup"], .away, min: 10),
        e("clean", "Clean", "sparkles", ["clean", "cleaning", "vacuum", "mop", "dust", "tidy", "tidy up", "declutter", "organise room", "organize room"], .away, min: 15),
        e("trash", "Take out the trash", "trash", ["trash", "garbage", "recycling", "take out bins"], .honor),
        e("plants", "Water the plants", "leaf", ["water plants", "water the plants", "garden", "gardening", "mow", "mowing"], .away, min: 10, hours: 6...20),
        e("groceries", "Groceries", "cart", ["groceries", "grocery", "supermarket", "buy milk", "shopping list", "farmers market"], .away, min: 20, hours: 8...21),
        e("errand", "Errand", "figure.walk.motion", ["errand", "errands", "post office", "pick up parcel", "pickup", "drop off", "return package"], .away, min: 15, hours: 8...20),
        e("repairs", "Fix or repair", "wrench.and.screwdriver", ["repair", "fix the", "plumber", "assemble", "diy", "car wash", "service the car"], .away, min: 20),
        e("pack", "Pack", "suitcase", ["pack", "packing", "pack bag", "pack for"], .away, min: 15),
        // caring
        e("callfamily", "Call family or a friend", "phone.fill", ["call mum", "call mom", "call dad", "call parents", "call grandma", "call grandpa", "call family", "call a friend", "call friend", "phone call", "catch up with"], .honor),
        e("kids", "Time with kids", "figure.2.and.child.holdinghands", ["kids", "children", "play with", "bedtime story", "school pickup", "homework help", "bath the baby"], .away, min: 20),
        e("walkdog", "Walk the dog", "dog.fill", ["walk the dog", "walk dog", "dog walk", "walk my dog"], .away, min: 15, hours: 5...22),
        e("pets", "Feed or care for pets", "pawprint.fill", ["feed the cat", "feed the dog", "feed pets", "litter", "vet", "groom the dog", "pet care"], .honor),
        // work
        e("email", "Email", "envelope.fill", ["email", "emails", "inbox", "inbox zero", "reply to", "respond to"], .focus, min: 15, apps: mailApps),
        e("code", "Code", "chevron.left.forwardslash.chevron.right", ["code", "coding", "program", "programming", "implement", "refactor", "debug", "fix bug", "pull request", "pr review", "code review", "deploy", "write tests", "unit tests"], .focus, min: 30, apps: codeApps, titles: ["pull request", "github", "gitlab", "stack overflow"]),
        e("write", "Write", "pencil.line", ["write", "writing", "draft", "blog post", "article", "essay", "report", "proposal", "newsletter", "script", "chapter", "thesis", "dissertation", "paper", "cover letter", "documentation", "docs"], .focus, min: 30, apps: writeApps, titles: ["google docs", "draft"], idle: 150),
        e("design", "Design", "paintbrush.pointed", ["design", "mockup", "wireframe", "prototype", "logo", "slides design", "illustration", "edit video", "video edit", "render"], .focus, min: 30, apps: designApps),
        e("slides", "Slides or presentation", "rectangle.on.rectangle", ["slides", "presentation", "deck", "pitch deck", "keynote", "powerpoint"], .focus, min: 30, apps: ["keynote", "powerpoint", "google slides", "pitch", "canva", "figma"], titles: ["google slides"]),
        e("plan", "Plan", "list.bullet.clipboard", ["plan", "planning", "roadmap", "weekly review", "review the week", "prioritise", "prioritize", "agenda", "todo list", "to-do list"], .focus, min: 15, apps: writeApps + ["miro", "linear", "jira", "trello", "asana", "todoist", "things", "omnifocus", "notion", "calendar", "fantastical"]),
        e("research", "Research", "magnifyingglass", ["research", "investigate", "look into", "compare options", "market research", "competitor"], .focus, min: 30, apps: ["safari", "chrome", "firefox", "arc", "brave", "edge"] + readApps, titles: ["google", "wikipedia", "docs", "paper", "pdf"]),
        e("meetprep", "Prepare for a meeting", "person.3", ["prepare for meeting", "meeting prep", "prep for", "prepare agenda", "interview prep", "prepare interview"], .focus, min: 15, apps: writeApps + ["keynote", "powerpoint", "slack"]),
        e("invoice", "Invoice or accounts", "doc.text", ["invoice", "invoices", "bookkeeping", "expenses", "reconcile", "payroll", "timesheet"], .focus, min: 15, apps: moneyApps + ["quickbooks", "xero", "freshbooks", "zoho"], titles: ["invoice", "quickbooks", "xero"]),
        e("sales", "Outreach or follow-ups", "paperplane", ["follow up", "follow-up", "cold email", "outreach", "linkedin messages", "send proposals"], .focus, min: 20, apps: mailApps + ["linkedin", "hubspot", "salesforce", "slack"], titles: ["linkedin", "hubspot", "salesforce"]),
        e("meeting", "Meeting", "video.fill", ["meeting", "standup", "stand-up", "one on one", "1:1", "call with", "interview", "demo"], .honor),
        // education
        e("study", "Study", "book.fill", ["study", "studying", "revise", "revision", "learn", "learning", "homework", "coursework", "exam prep", "prepare for exam", "assignment", "lecture", "tutorial", "course", "class notes", "make notes", "take notes"], .focus, min: 30, apps: studyApps, titles: learnTitles, idle: 240),
        e("read", "Read", "book", ["read", "reading", "read a book", "novel", "kindle", "read a paper", "read article", "chapter of"], .focus, min: 20, apps: readApps, titles: ["chapter", "pdf", "kindle"], idle: 420),
        e("flashcards", "Flashcards", "rectangle.stack", ["flashcards", "anki", "spaced repetition", "vocab", "vocabulary"], .focus, min: 10, apps: ["anki", "quizlet", "remnote", "brainscape"], titles: ["anki", "quizlet"]),
        e("language", "Practise a language", "character.bubble", ["duolingo", "language practice", "practice spanish", "practice french", "practice german", "practice japanese", "practice hindi", "speaking practice", "learn spanish", "learn french", "learn german", "learn japanese", "learn hindi", "ielts", "toefl"], .focus, min: 15, apps: ["duolingo", "anki", "babbel", "memrise", "busuu", "hellotalk", "italki"], titles: ["duolingo", "babbel", "language"]),
        e("coursework", "Online course", "graduationcap", ["online course", "watch lecture", "course video", "udemy", "coursera", "nptel", "mooc", "bootcamp"], .focus, min: 30, apps: studyApps, titles: learnTitles, idle: 900),
        e("practice-code", "Practice coding", "terminal", ["leetcode", "hackerrank", "codeforces", "practice dsa", "dsa", "algorithms", "kata", "advent of code"], .focus, min: 30, apps: codeApps, titles: ["leetcode", "hackerrank", "codeforces", "codewars", "advent of code"]),
        e("music", "Practise an instrument", "music.note", ["practice guitar", "practice piano", "practise guitar", "practise piano", "play guitar", "play piano", "violin", "drums practice", "instrument", "singing practice", "vocal practice"], .away, min: 15, hours: 7...22),
        e("music-app", "Make music", "music.quarternote.3", ["produce music", "record music", "mix track", "compose", "beat making", "songwriting"], .focus, min: 30, apps: musicApps),
        // shopping and money
        e("budget", "Budget or finances", "indianrupeesign.circle", ["budget", "finances", "track spending", "savings", "investments", "portfolio", "mutual fund", "sip"], .focus, min: 15, apps: moneyApps, titles: ["budget", "zerodha", "groww", "fidelity", "vanguard", "bank"]),
        e("taxes", "Taxes or paperwork", "doc.plaintext", ["taxes", "tax return", "itr", "gst", "paperwork", "forms", "visa", "passport application", "insurance claim"], .focus, min: 20, apps: readApps + ["numbers", "excel"], titles: ["tax", "income tax", "gst", "visa", "form"]),
        e("pay", "Pay a bill", "creditcard", ["pay rent", "pay bill", "pay bills", "pay emi", "pay loan", "pay credit card", "electricity bill", "pay tax", "send money", "transfer money"], .honor),
        e("shop", "Order or buy", "bag", ["buy", "order", "book tickets", "book flight", "book hotel", "reserve", "renew", "subscribe", "cancel subscription"], .honor),
        // social and leisure
        e("friends", "See friends", "person.2.fill", ["meet friends", "see friends", "hang out", "dinner with", "lunch with", "coffee with", "party", "date night", "visit"], .away, min: 45, hours: 9...23),
        e("hobby", "Hobby", "paintpalette", ["hobby", "draw", "drawing", "sketch", "paint", "painting", "knit", "knitting", "craft", "puzzle", "lego", "photography", "photo walk"], .away, min: 20, hours: 7...23),
        e("movie", "Movie or show", "tv", ["movie", "watch a movie", "watch show", "series", "netflix", "film night"], .away, min: 40, hours: 12...24),
        e("game", "Play a game", "gamecontroller", ["play game", "gaming", "play chess", "chess", "board game", "video game"], .honor),
        e("relax", "Relax, screen-free", "leaf.fill", ["relax", "unwind", "screen-free", "screen free", "digital detox", "no phone", "disconnect", "take a break", "take a rest"], .away, min: 20),
        e("social", "Post or share", "megaphone", ["post on", "linkedin post", "tweet", "share update", "publish", "newsletter send", "youtube upload", "upload video"], .honor),
        // sports and exercise
        e("gym", "Gym", "dumbbell.fill", ["gym", "workout", "work out", "lift weights", "weights", "strength training", "weight training", "crossfit", "training session"], .away, min: 25, hours: 5...23),
        e("run", "Run", "figure.run", ["go for a run", "morning run", "evening run", "run 5k", "running", "jog", "jogging", "5k", "10k", "marathon", "sprint training"], .away, min: 15, hours: 4...23),
        e("walk", "Walk", "figure.walk", ["walk", "walking", "stroll", "go for a walk", "steps", "10000 steps", "10,000 steps", "walk outside", "fresh air"], .away, min: 15, hours: 5...23),
        e("yoga", "Yoga or stretching", "figure.yoga", ["yoga", "stretch", "stretching", "mobility", "pilates", "foam roll"], .away, min: 10, hours: 5...23),
        e("cycle", "Cycle", "bicycle", ["cycle", "cycling", "bike ride", "bicycle", "spin class"], .away, min: 20, hours: 4...23),
        e("swim", "Swim", "figure.pool.swim", ["swim", "swimming", "pool", "laps"], .away, min: 20, hours: 5...23),
        e("sport", "Play a sport", "sportscourt", ["football", "soccer", "cricket", "basketball", "tennis", "badminton", "squash", "golf", "volleyball", "table tennis", "hockey", "play sports", "martial arts", "boxing", "karate", "climbing", "hike", "hiking", "trek"], .away, min: 30, hours: 5...23),
        e("pushups", "Push-ups or quick exercise", "figure.strengthtraining.traditional", ["pushups", "push-ups", "push ups", "squats", "plank", "sit-ups", "situps", "burpees", "skipping rope", "jumping jacks"], .count, count: 3),
        e("stand", "Stand up and move", "figure.stand", ["stand up", "move around", "stand and stretch", "take a movement break", "eye break"], .count, count: 4),
        // civic, religious, volunteering
        e("pray", "Pray or reflect", "hands.sparkles", ["pray", "prayer", "puja", "namaz", "church", "temple", "mosque", "worship", "devotion", "gurdwara"], .honor),
        e("volunteer", "Volunteer", "heart.fill", ["volunteer", "volunteering", "charity", "donate", "community service"], .away, min: 30),
        e("vote", "Civic duty", "checkmark.seal", ["vote", "voting", "register to vote", "jury duty"], .honor),
        // travel
        e("commute", "Commute or travel", "car.fill", ["commute", "drive to", "drive home", "travel to", "flight", "airport", "catch the train", "take the train", "road trip", "take the bus"], .away, min: 15, hours: 4...24),
        // digital hygiene
        e("backup", "Backup or update", "externaldrive", ["backup", "back up", "update software", "update mac", "clear storage", "organise files", "organize files", "clean downloads", "desktop cleanup"], .focus, min: 10, apps: ["finder", "time machine", "system settings", "app store", "terminal"]),
        // more everyday tasks
        e("makebed", "Make the bed", "bed.double", ["make bed", "make the bed", "tidy bed"], .honor),
        e("routine", "Morning or evening routine", "sunrise.fill", ["morning routine", "evening routine", "night routine", "daily routine", "get ready"], .honor),
        e("deskclean", "Tidy the desk", "desktopcomputer", ["tidy desk", "clean desk", "organise desk", "organize desk", "clean workspace"], .away, min: 10),
        e("news", "Read the news", "newspaper", ["read news", "news", "catch up on news", "newsletter", "read newsletter"], .focus, min: 10, apps: ["news", "reeder", "feedly", "newsletter", "safari", "chrome", "arc"], titles: ["news", "times", "bbc", "hindu", "guardian", "reuters"], idle: 240),
        e("podcast", "Listen to a podcast", "headphones", ["podcast", "audiobook", "listen to"], .away, min: 20),
        e("braindump", "Brain dump", "brain.head.profile", ["brain dump", "brainstorm", "mind map", "capture ideas", "idea dump"], .focus, min: 10, apps: writeApps + ["miro", "heptabase", "excalidraw", "whimsical"]),
        e("resume", "Update CV or portfolio", "person.text.rectangle", ["update cv", "update resume", "update my cv", "portfolio", "linkedin profile", "update profile"], .focus, min: 20, apps: writeApps + ["figma", "canva"], titles: ["resume", "cv", "portfolio", "linkedin"]),
        e("jobs", "Apply for jobs", "briefcase", ["apply for jobs", "job applications", "job search", "apply to", "send applications"], .focus, min: 20, apps: mailApps + ["safari", "chrome", "arc", "firefox"], titles: ["linkedin", "indeed", "naukri", "glassdoor", "careers", "apply"]),
        e("interviewprac", "Practise for an interview", "person.wave.2", ["mock interview", "practice interview", "interview practice", "rehearse", "practice pitch", "practice presentation", "practice speech"], .away, min: 15),
        e("networking", "Network or coffee chat", "person.2.wave.2", ["networking", "coffee chat", "meet a client", "client meeting", "client visit", "site visit", "networking event"], .away, min: 30, hours: 8...22),
        e("photos", "Sort photos", "photo.on.rectangle", ["sort photos", "organise photos", "organize photos", "backup photos", "edit photos"], .focus, min: 15, apps: ["photos", "lightroom", "photoshop", "pixelmator", "affinity", "capture one", "finder"]),
        e("review", "Review or proofread", "checkmark.rectangle", ["review", "proofread", "audit"], .focus, min: 20, apps: writeApps + codeApps + ["figma", "preview", "github", "slack"], titles: ["pull request", "review", "docs"]),
        e("data", "Analyse data", "chart.bar.xaxis", ["analyse data", "analyze data", "spreadsheet", "dashboard", "analytics", "sql", "data cleaning", "pivot"], .focus, min: 30, apps: moneyApps + ["tableau", "power bi", "jupyter", "datagrip", "tableplus", "google sheets"], titles: ["sheets", "dashboard", "analytics", "jupyter"]),
        e("marketing", "Marketing work", "megaphone.fill", ["marketing", "seo", "social media", "content calendar", "campaign", "ads", "linkedin content"], .focus, min: 30, apps: designApps + writeApps + ["buffer", "hootsuite", "hubspot", "mailchimp", "ahrefs", "semrush", "analytics"], titles: ["seo", "ads", "analytics", "campaign"]),
        e("support", "Customer support", "bubble.left.and.bubble.right", ["customer support", "support tickets", "answer customers", "reply to customers", "helpdesk"], .focus, min: 20, apps: mailApps + ["slack", "zendesk", "intercom", "freshdesk", "front", "crisp"], titles: ["zendesk", "intercom", "ticket"]),
        e("learn-ai", "Learn a tool", "sparkle.magnifyingglass", ["learn excel", "learn figma", "learn python", "learn swift", "learn sql", "learn react", "learn blender", "learn photoshop", "learn ai"], .focus, min: 30, apps: studyApps + codeApps + designApps, titles: learnTitles, idle: 240),
    ]

    /// The best match for a task title: the entry with the longest matching word or phrase. Nil when nothing fits (a plain task).
    public static func match(title: String) -> SmartEntry? {
        let t = " " + title.lowercased().map { $0.isLetter || $0.isNumber || $0 == "-" || $0 == "'" || $0 == ":" || $0 == "," ? String($0) : " " }.joined()
            .split(separator: " ").joined(separator: " ") + " "
        var best: (SmartEntry, Int)?
        for entry in entries {
            for w in entry.words where t.contains(" \(w) ") {
                if best == nil || w.count > best!.1 { best = (entry, w.count) }
            }
        }
        return best?.0
    }

    public static func entry(_ id: String) -> SmartEntry? { entries.first { $0.id == id } }

    /// A starting rule for a new task, or nil for a plain task.
    public static func spec(forTitle title: String) -> SmartSpec? {
        guard let m = match(title: title) else { return nil }
        return SmartSpec(entryID: m.id, kind: m.kind, targetMinutes: m.minutes, targetCount: m.count)
    }

    /// A rule you chose by hand for any task, using that kind's sensible defaults.
    public static func spec(forTitle title: String, kind: SmartKind) -> SmartSpec {
        if let m = match(title: title), m.kind == kind {
            return SmartSpec(entryID: m.id, kind: kind, targetMinutes: m.minutes, targetCount: m.count, userChosen: true)
        }
        let defaults: [SmartKind: (Int, Int)] = [.sleep: (360, 0), .nap: (20, 0), .focus: (30, 0), .away: (15, 0), .count: (0, 3), .honor: (0, 0)]
        let d = defaults[kind] ?? (0, 0)
        return SmartSpec(entryID: "custom-\(kind.rawValue)", kind: kind, targetMinutes: d.0, targetCount: d.1, userChosen: true)
    }

    /// One short line telling you how a title will be counted (shown while you type).
    public static func hint(forTitle title: String) -> String? {
        guard let s = spec(forTitle: title), let e = entry(s.entryID) else { return nil }
        switch s.kind {
        case .sleep: return "\(e.name) counts from when you stop using this Mac overnight"
        case .nap: return "\(e.name) counts from an afternoon stretch away from this Mac"
        case .focus: return "\(e.name) counts from \(s.targetMinutes) min in the right apps"
        case .away: return "\(e.name): I will ask after you have been away \(s.targetMinutes)+ min"
        case .count: return "\(e.name): tap +1 up to \(s.targetCount)"
        case .honor: return nil
        }
    }
}
