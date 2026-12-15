import Testing
import Foundation
@testable import ComebackCore

@Suite struct LookCatalogTests {
    func sample() -> [LookEntry] {
        (0..<12).map { i in
            LookEntry(id: "towers-\(String(format: "%03d", i))", name: "Spire \(i)", family: "towers", kind: "world",
                      tags: ["tower", i % 2 == 0 ? "ember" : "jade"], accent: [0.9, 0.3, 0.1], palette: i % 2 == 0 ? "Ember" : "Jade")
        } + (0..<6).map { i in
            LookEntry(id: "mages-\(String(format: "%03d", i))", name: "Mage \(i)", family: "mages", kind: "avatar", tags: ["mage"], accent: [0.4, 0.4, 1.0])
        }
    }

    @Test func theHandMadeLooksAreAlwaysThere() {
        let c = LookCatalog()
        #expect(c.worlds.count == 5 && c.avatars.map(\.id) == ["legacy/hero"])
        #expect(c.entry("legacy/atlas")?.isLegacy == true)
    }
    @Test func loadingAddsGeneratedLooksWithoutLosingTheHandMadeOnes() {
        let c = LookCatalog(); c.load(sample())
        #expect(c.worlds.count == 5 + 12 && c.avatars.count == 1 + 6)
        #expect(c.families == ["signature", "towers", "mages"])
        #expect(c.entry("towers-003")?.name == "Spire 3")
    }
    @Test func searchFiltersByKindFamilyAndText() {
        let c = LookCatalog(); c.load(sample())
        #expect(c.search(kind: "avatar").count == 7)
        #expect(c.search(kind: "world", family: "towers").count == 12)
        #expect(c.search(kind: "world", text: "ember").count == 6)                  // tag and palette match
        #expect(c.search(kind: "world", family: "towers", text: "spire 7").map(\.id) == ["towers-007"])
        #expect(c.search(kind: "world", text: "nothing like this").isEmpty)
    }
    @Test func aNewWorldGetsALookNobodyElseUses() {
        let c = LookCatalog(); c.load(sample())
        var used = Set<String>()
        for n in ["Fitness", "Studies", "Garden", "Music", "Travel", "Money", "Family", "Reading"] {
            let l = c.suggestWorldLook(for: n, avoiding: used)
            #expect(!used.contains(l)); used.insert(l)
        }
        #expect(c.suggestWorldLook(for: "Fitness", avoiding: []) == c.suggestWorldLook(for: "Fitness", avoiding: []))     // same name, same look
    }
    @Test func whenEveryLookIsTakenItStillAnswers() {
        let c = LookCatalog()
        let all = Set(c.worlds.map(\.id))
        #expect(all.contains(c.suggestWorldLook(for: "x", avoiding: all)))
    }
    @Test func catalogLoadsFromAJsonFile() throws {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("cat-\(UUID().uuidString)/catalog.json")
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try JSONEncoder().encode(sample()).write(to: url)
        let c = LookCatalog(); c.load(from: url)
        #expect(c.worlds.count == 17)
        let bad = LookCatalog(); bad.load(from: url.deletingLastPathComponent().appendingPathComponent("missing.json"))
        #expect(bad.worlds.count == 5)                                               // a missing file changes nothing
    }

    // ---- worlds point at looks ----
    @Test func oldWorldFilesWithAStyleBecomeLegacyLooks() throws {
        let old = #"{"id":"atlas","name":"Atlas","tagline":"x","aliases":["atlas"],"keywords":[],"style":"atlas","archived":false,"order":0}"#
        let w = try JSONDecoder().decode(WorldInfo.self, from: Data(old.utf8))
        #expect(w.lookID == "legacy/atlas" && w.style == .atlas)
        let back = try JSONDecoder().decode(WorldInfo.self, from: JSONEncoder().encode(w))
        #expect(back == w)
    }
    @Test func accentColourComesFromTheLook() {
        let hand = WorldInfo(id: "a", name: "A", aliases: ["a1"], style: .orbit)
        #expect(hand.accentRGB.g == MonumentStyle.orbit.rgb.g)
        LookCatalog.shared.load(sample())
        defer { LookCatalog.shared.load([]) }
        let gen = WorldInfo(id: "b", name: "B", aliases: ["b1"], lookID: "towers-002")
        #expect(gen.accentRGB.r == 0.9 && gen.accentRGB.b == 0.1)
    }
    @Test func newWorldsGetDifferentCatalogLooksAndYouCanChooseOrChange() throws {
        let cat = LookCatalog(); cat.load(sample())
        let store = WorldStore(fileURL: FileManager.default.temporaryDirectory.appendingPathComponent("lk-\(UUID().uuidString)/w.json"),
                               seed: WorldInfo.starter, catalog: nil)
        // the shared catalog decides the auto pick, so load the same entries there for this check
        LookCatalog.shared.load(sample()); defer { LookCatalog.shared.load([]) }
        let a = try store.add(name: "Fitness"), b = try store.add(name: "Studies"), c = try store.add(name: "Garden")
        #expect(Set([a.lookID, b.lookID, c.lookID]).count == 3 && !["legacy/work", "legacy/life"].contains(a.lookID))
        let chosen = try store.add(name: "Music", lookID: "towers-005")
        #expect(chosen.lookID == "towers-005")
        try store.update(chosen.id, lookID: "mages-001")
        #expect(store.info("music")?.lookID == "mages-001")
        _ = cat
    }

    // ---- the hero avatar ----
    @Test func theHeroLookDefaultsToTheOriginalAndSticks() {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("hl-\(UUID().uuidString)/s.json")
        let a = SettingsStore(fileURL: url)
        #expect(a.heroLook == "legacy/hero")
        a.heroLook = "mages-004"
        #expect(SettingsStore(fileURL: url).heroLook == "mages-004")
    }
}
