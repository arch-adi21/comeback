import Foundation

/// The ready-made 3D looks a world can have. Each one is a monument made in Blender with five tiers.
public enum MonumentStyle: String, Codable, CaseIterable, Identifiable {
    case atlas, nova, orbit, work, life
    public var id: String { rawValue }
    public var title: String {
        switch self {
        case .atlas: return "Violet gate"
        case .nova: return "Amber prism spire"
        case .orbit: return "Teal arcane tree"
        case .work: return "Azure clockwork tower"
        case .life: return "Jade moon garden"
        }
    }
    /// The colour that goes with the look (red, green, blue, 0 to 1).
    public var rgb: (r: Double, g: Double, b: Double) {
        switch self {
        case .atlas: return (0.62, 0.38, 0.98)
        case .nova: return (1.00, 0.56, 0.18)
        case .orbit: return (0.16, 0.86, 0.80)
        case .work: return (0.30, 0.55, 1.00)
        case .life: return (0.55, 0.80, 0.55)
        }
    }
    public var assetName: String { "monument_\(rawValue)" }
}

/// Everything about one world. Saved in worlds.json.
public struct WorldInfo: Codable, Equatable, Identifiable {
    public var id: String
    public var name: String
    public var tagline: String
    /// What you type after # to pick this world, e.g. ["fitness", "gym"].
    public var aliases: [String]
    /// Optional words that tell Comeback a window belongs here, e.g. ["invoice", "tax"].
    public var keywords: [String]
    /// Which look this world has: "legacy/atlas" for the hand-made monuments, or an id from the catalog like "towers-007".
    public var lookID: String
    public var archived: Bool
    public var order: Int

    public init(id: String, name: String, tagline: String = "", aliases: [String], keywords: [String] = [],
                lookID: String, archived: Bool = false, order: Int = 0) {
        self.id = id; self.name = name; self.tagline = tagline; self.aliases = aliases; self.keywords = keywords
        self.lookID = lookID; self.archived = archived; self.order = order
    }
    /// Convenience for the five hand-made looks.
    public init(id: String, name: String, tagline: String = "", aliases: [String], keywords: [String] = [],
                style: MonumentStyle, archived: Bool = false, order: Int = 0) {
        self.init(id: id, name: name, tagline: tagline, aliases: aliases, keywords: keywords, lookID: "legacy/\(style.rawValue)", archived: archived, order: order)
    }

    /// The hand-made style, when this world uses one. Used for its colour and pictures.
    public var style: MonumentStyle { MonumentStyle(rawValue: lookID.replacingOccurrences(of: "legacy/", with: "")) ?? .life }

    /// The accent colour for this world's look.
    public var accentRGB: (r: Double, g: Double, b: Double) {
        if lookID.hasPrefix("legacy/") { return style.rgb }
        if let a = LookCatalog.shared.entry(lookID)?.accent, a.count == 3 { return (a[0], a[1], a[2]) }
        return MonumentStyle.life.rgb
    }

    enum CodingKeys: String, CodingKey { case id, name, tagline, aliases, keywords, style, lookID, archived, order }
    /// Older files stored a `style`; they become the matching legacy look.
    public init(from d: Decoder) throws {
        let c = try d.container(keyedBy: CodingKeys.self)
        id = try c.decode(String.self, forKey: .id)
        name = try c.decode(String.self, forKey: .name)
        tagline = try c.decodeIfPresent(String.self, forKey: .tagline) ?? ""
        aliases = try c.decode([String].self, forKey: .aliases)
        keywords = try c.decodeIfPresent([String].self, forKey: .keywords) ?? []
        if let l = try c.decodeIfPresent(String.self, forKey: .lookID) { lookID = l }
        else { lookID = "legacy/" + ((try c.decodeIfPresent(MonumentStyle.self, forKey: .style))?.rawValue ?? "life") }
        archived = try c.decodeIfPresent(Bool.self, forKey: .archived) ?? false
        order = try c.decodeIfPresent(Int.self, forKey: .order) ?? 0
    }
    public func encode(to e: Encoder) throws {
        var c = e.container(keyedBy: CodingKeys.self)
        try c.encode(id, forKey: .id); try c.encode(name, forKey: .name); try c.encode(tagline, forKey: .tagline)
        try c.encode(aliases, forKey: .aliases); try c.encode(keywords, forKey: .keywords); try c.encode(lookID, forKey: .lookID)
        try c.encode(archived, forKey: .archived); try c.encode(order, forKey: .order)
    }

    // MARK: starting sets
    /// The five worlds an existing installation already has, so nothing changes for it.
    public static let legacyFive: [WorldInfo] = [
        WorldInfo(id: "atlas", name: "Atlas", tagline: "The SMS switch", aliases: ["atlas"], keywords: ["smpp", "sms", "dlt", "sender", "routing"], style: .atlas, order: 0),
        WorldInfo(id: "nova", name: "Nova", tagline: "Colour, seen differently", aliases: ["nova", "nov"], keywords: ["colour", "color"], style: .nova, order: 1),
        WorldInfo(id: "orbit", name: "Orbit", tagline: "Building the next thing", aliases: ["orbit", "orb"], keywords: [], style: .orbit, order: 2),
        WorldInfo(id: "work", name: "Work", tagline: "The day job", aliases: ["work", "job"], keywords: [], style: .work, order: 3),
        WorldInfo(id: "life", name: "Life", tagline: "Everything else", aliases: ["life", "me"], keywords: [], style: .life, order: 4),
    ]

    /// What a brand-new user starts with: two worlds, easy to add to.
    public static let starter: [WorldInfo] = [
        WorldInfo(id: "work", name: "Work", tagline: "Your job or main project", aliases: ["work", "job"], style: .work, order: 0),
        WorldInfo(id: "life", name: "Life", tagline: "Everything else", aliases: ["life", "me"], style: .life, order: 1),
    ]
}

/// A world is just an id. Its name, colour and look are looked up in the catalog, so worlds can be created and renamed.
/// It is saved as a plain string, so older files ("atlas") load as they always did.
public struct World: Hashable, Codable, Identifiable, CustomStringConvertible {
    public let id: String
    public var rawValue: String { id }
    public init(id: String) { self.id = id }
    public init(rawValue: String) { self.id = rawValue }

    public init(from decoder: Decoder) throws { id = try decoder.singleValueContainer().decode(String.self) }
    public func encode(to encoder: Encoder) throws { var c = encoder.singleValueContainer(); try c.encode(id) }
    public var description: String { id }

    // the five worlds an existing installation has (also used by tests and migration)
    public static let atlas = World(id: "atlas")
    public static let nova = World(id: "nova")
    public static let orbit = World(id: "orbit")
    public static let work = World(id: "work")
    public static let life = World(id: "life")

    public var info: WorldInfo { WorldCatalog.shared.info(for: self) }
    public var title: String { info.name }
    public var tagline: String { info.tagline }
    public var aliases: [String] { info.aliases }
    public var style: MonumentStyle { info.style }
    public var monument: String { info.style.assetName }
    public var lookID: String { info.lookID }

    /// The worlds that are active right now, in order.
    public static var allCases: [World] { WorldCatalog.shared.active.map { World(id: $0.id) } }

    public static func match(_ alias: String) -> World? {
        let a = alias.lowercased()
        return WorldCatalog.shared.active.first { $0.aliases.contains(a) }.map { World(id: $0.id) }
    }
}

/// The shared lookup for world details. The app loads it from worlds.json at launch. Until then (and in tests) it holds the
/// five default worlds, so everything works out of the box.
public final class WorldCatalog {
    public static let shared = WorldCatalog()
    private struct Snapshot {
        let all: [WorldInfo]; let active: [WorldInfo]; let byID: [String: WorldInfo]; let fallback: World
        init(_ list: [WorldInfo]) {
            all = list.sorted { $0.order < $1.order }
            active = all.filter { !$0.archived }
            byID = Dictionary(all.map { ($0.id, $0) }, uniquingKeysWith: { a, _ in a })
            fallback = World(id: (active.first { $0.id == "life" } ?? active.first)?.id ?? "life")
        }
    }
    private let lock = NSLock()
    private var snap = Snapshot(WorldInfo.legacyFive)

    public init() {}

    private var current: Snapshot { lock.lock(); defer { lock.unlock() }; return snap }
    public func set(_ new: [WorldInfo]) { let s = Snapshot(new); lock.lock(); snap = s; lock.unlock() }      // sorted and indexed once per change
    public var all: [WorldInfo] { current.all }
    public var active: [WorldInfo] { current.active }

    /// O(1): this runs for every title, colour and look a screen draws.
    public func info(for w: World) -> WorldInfo {
        current.byID[w.id]
            ?? WorldInfo(id: w.id, name: w.id.prefix(1).uppercased() + w.id.dropFirst(), tagline: "", aliases: [w.id], style: .life, archived: true)
    }

    /// Where a task goes when you give it no #world: Life if it exists, otherwise the first active world.
    public var fallback: World { current.fallback }
}

public enum WorldError: LocalizedError, Equatable {
    case emptyName, nameTooLong, nameTaken(String), aliasInvalid(String), aliasTaken(String), tooMany(Int), lastWorld, notFound

    public var errorDescription: String? {
        switch self {
        case .emptyName: return "Give the world a name."
        case .nameTooLong: return "Keep the name under 25 characters."
        case .nameTaken(let n): return "You already have a world called \u{201C}\(n)\u{201D}."
        case .aliasInvalid(let a): return "\u{201C}\(a)\u{201D} is not a valid # name. Use 2 to 20 letters or numbers."
        case .aliasTaken(let a): return "#\(a) already belongs to another world."
        case .tooMany(let n): return "That is the maximum of \(n) worlds. Remove one first."
        case .lastWorld: return "Keep at least one world."
        case .notFound: return "That world no longer exists."
        }
    }
}

/// Create, read, update, archive and restore worlds. Saved to worlds.json.
/// "Delete" never loses anything: a removed world is archived, its XP stays in your total, and you can restore it.
public final class WorldStore: ObservableObject {
    public static let maxActive = 8
    @Published public private(set) var all: [WorldInfo] = []
    private let fileURL: URL
    private let catalog: WorldCatalog?

    public static func defaultURL() -> URL {
        TaskStore.defaultURL().deletingLastPathComponent().appendingPathComponent("worlds.json")
    }

    /// `seed` is used only when there is no worlds.json yet. `catalog` receives every change (the app passes the shared one).
    public init(fileURL: URL = WorldStore.defaultURL(), seed: [WorldInfo] = WorldInfo.starter, catalog: WorldCatalog? = nil) {
        self.fileURL = fileURL; self.catalog = catalog
        if let data = try? Data(contentsOf: fileURL), let list = try? JSONDecoder().decode([WorldInfo].self, from: data), !list.isEmpty {
            all = list.sorted { $0.order < $1.order }
        } else {
            all = seed
            save()
        }
        catalog?.set(all)
    }

    public var active: [WorldInfo] { all.filter { !$0.archived } }
    public var archived: [WorldInfo] { all.filter { $0.archived } }
    public func info(_ id: String) -> WorldInfo? { all.first { $0.id == id } }

    // MARK: name and alias rules
    public static func normalizeAlias(_ raw: String) -> String {
        String(raw.lowercased().filter { $0.isLetter || $0.isNumber })
    }

    /// What gets suggested from a name: the whole name squeezed together, and its first word.
    public static func suggestedAliases(for name: String) -> [String] {
        let words = name.split { !$0.isLetter && !$0.isNumber }.map { normalizeAlias(String($0)) }.filter { !$0.isEmpty }
        var out: [String] = []
        let whole = words.joined()
        if whole.count >= 2 { out.append(String(whole.prefix(20))) }
        if words.count > 1, let first = words.first, first.count >= 3, !out.contains(first) { out.append(first) }
        return out
    }

    private func slug(_ name: String) -> String {
        let base = name.lowercased().split { !$0.isLetter && !$0.isNumber }.joined(separator: "-")
        let root = base.isEmpty ? "world" : base
        var id = root, n = 2
        while all.contains(where: { $0.id == id }) { id = "\(root)-\(n)"; n += 1 }
        return id
    }

    private func checkedAliases(_ aliases: [String], excluding id: String?) throws -> [String] {
        var out: [String] = []
        for raw in aliases {
            let a = WorldStore.normalizeAlias(raw)
            guard (2...20).contains(a.count) else { throw WorldError.aliasInvalid(raw) }
            if active.contains(where: { $0.id != id && $0.aliases.contains(a) }) { throw WorldError.aliasTaken(a) }
            if !out.contains(a) { out.append(a) }
        }
        return out
    }

    private func checkedName(_ raw: String, excluding id: String?) throws -> String {
        let n = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !n.isEmpty else { throw WorldError.emptyName }
        guard n.count <= 24 else { throw WorldError.nameTooLong }
        if all.contains(where: { $0.id != id && $0.name.lowercased() == n.lowercased() }) { throw WorldError.nameTaken(n) }
        return n
    }

    private func cleanKeywords(_ k: [String]) -> [String] {
        var seen = Set<String>(); var out: [String] = []
        for w in k.map({ $0.lowercased().trimmingCharacters(in: .whitespacesAndNewlines) }) where w.count >= 3 && !seen.contains(w) {
            seen.insert(w); out.append(w)
        }
        return out
    }

    // MARK: create
    @discardableResult
    public func add(name: String, tagline: String = "", style: MonumentStyle? = nil, lookID: String? = nil, aliases: [String]? = nil, keywords: [String] = []) throws -> WorldInfo {
        guard active.count < WorldStore.maxActive else { throw WorldError.tooMany(WorldStore.maxActive) }
        let clean = try checkedName(name, excluding: nil)
        var wanted = aliases ?? WorldStore.suggestedAliases(for: clean)
        if aliases == nil { wanted = wanted.filter { a in !active.contains { $0.aliases.contains(a) } } }       // auto aliases quietly skip clashes
        if wanted.isEmpty { throw WorldError.aliasTaken(WorldStore.normalizeAlias(clean)) }
        let al = try checkedAliases(wanted, excluding: nil)
        // every new world gets its own look: one you chose, or a catalog look nobody else is using
        let chosen = lookID ?? style.map { "legacy/\($0.rawValue)" } ?? LookCatalog.shared.suggestWorldLook(for: clean, avoiding: Set(active.map(\.lookID)))
        let info = WorldInfo(id: slug(clean), name: clean, tagline: tagline.trimmingCharacters(in: .whitespacesAndNewlines), aliases: al,
                             keywords: cleanKeywords(keywords), lookID: chosen, order: (all.map(\.order).max() ?? -1) + 1)
        all.append(info); commit()
        return info
    }

    // MARK: update
    public func update(_ id: String, name: String? = nil, tagline: String? = nil, style: MonumentStyle? = nil, lookID: String? = nil,
                       aliases: [String]? = nil, keywords: [String]? = nil) throws {
        guard let i = all.firstIndex(where: { $0.id == id }) else { throw WorldError.notFound }
        var w = all[i]
        if let n = name { w.name = try checkedName(n, excluding: id) }
        if let t = tagline { w.tagline = t.trimmingCharacters(in: .whitespacesAndNewlines) }
        if let s = style { w.lookID = "legacy/\(s.rawValue)" }
        if let l = lookID { w.lookID = l }
        if let a = aliases {
            let al = try checkedAliases(a, excluding: id)
            guard !al.isEmpty else { throw WorldError.aliasInvalid("") }
            w.aliases = al
        }
        if let k = keywords { w.keywords = cleanKeywords(k) }
        all[i] = w; commit()
    }

    // MARK: archive and restore
    /// Hides a world. The caller moves its open tasks first (TaskStore.reassignOpenTasks). XP and history are kept.
    public func archive(_ id: String) throws {
        guard let i = all.firstIndex(where: { $0.id == id }) else { throw WorldError.notFound }
        guard !all[i].archived else { return }
        guard active.count > 1 else { throw WorldError.lastWorld }
        all[i].archived = true; commit()
    }

    public func restore(_ id: String) throws {
        guard let i = all.firstIndex(where: { $0.id == id }) else { throw WorldError.notFound }
        guard all[i].archived else { return }
        guard active.count < WorldStore.maxActive else { throw WorldError.tooMany(WorldStore.maxActive) }
        // its # names may have been taken meanwhile; drop the clashing ones, and keep at least its own name
        let free = all[i].aliases.filter { a in !active.contains { $0.aliases.contains(a) } }
        all[i].aliases = free.isEmpty ? [WorldStore.normalizeAlias(all[i].name) + "2"] : free
        all[i].archived = false
        all[i].order = (all.map(\.order).max() ?? 0) + 1
        commit()
    }

    /// Moves an active world to a new position among the active worlds.
    public func move(_ id: String, to index: Int) {
        var act = active
        guard let from = act.firstIndex(where: { $0.id == id }) else { return }
        let item = act.remove(at: from)
        act.insert(item, at: min(max(index, 0), act.count))
        for (n, w) in act.enumerated() { if let j = all.firstIndex(where: { $0.id == w.id }) { all[j].order = n } }
        // archived worlds sort after the active ones
        var next = act.count
        for w in all where w.archived { if let j = all.firstIndex(where: { $0.id == w.id }) { all[j].order = next; next += 1 } }
        commit()
    }

    private func commit() {
        all.sort { $0.order < $1.order }
        save()
        catalog?.set(all)
    }

    private func save() {
        let enc = JSONEncoder(); enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        guard let data = try? enc.encode(all) else { return }
        try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: fileURL, options: [.atomic])
    }
}
