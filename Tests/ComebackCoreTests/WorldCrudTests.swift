import Testing
import Foundation
@testable import ComebackCore

func wtmp(_ n: String = "worlds.json") -> URL {
    FileManager.default.temporaryDirectory.appendingPathComponent("wc-\(UUID().uuidString)/\(n)")
}

@Suite struct WorldCrudTests {
    func store(_ seed: [WorldInfo] = WorldInfo.starter, url: URL = wtmp()) -> WorldStore { WorldStore(fileURL: url, seed: seed, catalog: nil) }

    // ---- World as an id ----
    @Test func aWorldIsSavedAsAPlainStringSoOldFilesLoad() throws {
        let data = try JSONEncoder().encode([World.atlas])
        #expect(String(data: data, encoding: .utf8) == "[\"atlas\"]")
        let back = try JSONDecoder().decode([World].self, from: Data("[\"orbit\",\"work\"]".utf8))
        #expect(back == [.orbit, .work])
        let dec = JSONDecoder(); dec.dateDecodingStrategy = .iso8601                 // the same way the task store reads its file
        let t = try dec.decode(TodoTask.self, from: Data(#"{"id":"7159181D-15D3-408C-913A-6805765214FA","title":"old","world":"atlas","tinyStep":"x","createdAt":"2026-12-15T15:25:11Z"}"#.utf8))
        #expect(t.world == .atlas)
    }
    @Test func theDefaultCatalogKnowsTheFiveWorlds() {
        #expect(World.allCases.map(\.title) == ["Atlas", "Nova", "Orbit", "Work", "Life"])
        #expect(World.match("nov") == .nova)
        #expect(World.atlas.monument == "monument_atlas")
        #expect(WorldCatalog.shared.fallback == .life)
    }
    @Test func aDeletedWorldStillHasASafeName() {
        let ghost = World(id: "gone")
        #expect(ghost.title == "Gone" && ghost.info.archived)
    }

    // ---- create ----
    @Test func newUsersStartWithWorkAndLife() {
        let s = store()
        #expect(s.active.map(\.name) == ["Work", "Life"])
    }
    @Test func creatingAWorldSuggestsAliasesAndPicksALook() throws {
        let s = store()
        let w = try s.add(name: "Side Project")
        #expect(w.id == "side-project" && w.aliases == ["sideproject", "side"])
        #expect(s.active.count == 3)
        #expect(s.active.last?.id == "side-project")
    }
    @Test func idsStayUniqueEvenForSimilarNames() throws {
        let s = store()
        let a = try s.add(name: "Fit Ness", aliases: ["fit1"])
        s.update_helper_archive(a.id)
        let b = try s.add(name: "Fit-Ness", aliases: ["fit2"])           // same slug as the archived one
        #expect(a.id != b.id)
    }
    @Test func nameRules() throws {
        let s = store()
        #expect(throws: WorldError.emptyName) { try s.add(name: "   ") }
        #expect(throws: WorldError.nameTooLong) { try s.add(name: String(repeating: "x", count: 25)) }
        #expect(throws: WorldError.nameTaken("work")) { try s.add(name: "work") }           // case-insensitive
    }
    @Test func aliasRules() throws {
        let s = store()
        #expect(throws: WorldError.aliasInvalid("x")) { try s.add(name: "Health", aliases: ["x"]) }
        #expect(throws: WorldError.aliasTaken("work")) { try s.add(name: "Health", aliases: ["Work"]) }
        let w = try s.add(name: "Health", aliases: ["#Gym!", "fit"])          // cleaned up
        #expect(w.aliases == ["gym", "fit"])
    }
    @Test func autoAliasesQuietlySkipClashes() throws {
        let s = store()
        let w = try s.add(name: "Work Out")                                    // "work" is taken, "workout" is free
        #expect(w.aliases == ["workout"])
    }
    @Test func atMostEightActiveWorlds() throws {
        let s = store()
        for i in 0..<6 { try s.add(name: "World \(i)", aliases: ["w\(i)x"]) }
        #expect(s.active.count == 8)
        #expect(throws: WorldError.tooMany(8)) { try s.add(name: "One more") }
    }

    // ---- update ----
    @Test func renamingKeepsTheIdSoNothingBreaks() throws {
        let s = store()
        try s.update("work", name: "Day job", tagline: "Pays the bills", style: .nova, aliases: ["dayjob", "work"], keywords: ["jira", "Standup", "ab"])
        let w = s.info("work")!
        #expect(w.id == "work" && w.name == "Day job" && w.style == .nova)
        #expect(w.aliases == ["dayjob", "work"] && w.keywords == ["jira", "standup"])      // "ab" is too short to be a keyword
    }
    @Test func updatesAreValidatedAndLeaveTheWorldUntouchedOnError() throws {
        let s = store()
        #expect(throws: WorldError.nameTaken("life")) { try s.update("work", name: "life") }   // echoes what you typed
        #expect(throws: WorldError.aliasTaken("me")) { try s.update("work", aliases: ["me"]) }
        #expect(s.info("work")?.name == "Work")
        #expect(throws: WorldError.notFound) { try s.update("nope", name: "x") }
    }

    // ---- archive and restore ----
    @Test func removingAWorldArchivesItAndKeepsItsData() throws {
        let s = store()
        let w = try s.add(name: "Fitness")
        try s.archive(w.id)
        #expect(s.active.map(\.id) == ["work", "life"] && s.archived.map(\.id) == ["fitness"])
        #expect(s.info("fitness") != nil)
    }
    @Test func theLastWorldCannotBeRemoved() throws {
        let s = store()
        try s.archive("work")
        #expect(throws: WorldError.lastWorld) { try s.archive("life") }
    }
    @Test func restoringHandlesNamesTakenInTheMeantime() throws {
        let s = store()
        let w = try s.add(name: "Fitness")
        try s.archive(w.id)
        try s.add(name: "Gym", aliases: ["fitness"])                           // took #fitness while it was archived
        try s.restore(w.id)
        let back = s.info("fitness")!
        #expect(!back.archived && !back.aliases.contains("fitness") && !back.aliases.isEmpty)
    }
    @Test func restoreRespectsTheLimit() throws {
        let s = store()
        let w = try s.add(name: "Extra", aliases: ["extra1"])
        try s.archive(w.id)
        for i in 0..<6 { try s.add(name: "W\(i)", aliases: ["wx\(i)"]) }
        #expect(throws: WorldError.tooMany(8)) { try s.restore(w.id) }
    }

    // ---- order, saving, catalog ----
    @Test func reorderingChangesTheOrbitOrder() throws {
        let s = store()
        try s.add(name: "Gym", aliases: ["gym"])
        s.move("gym", to: 0)
        #expect(s.active.map(\.id) == ["gym", "work", "life"])
    }
    @Test func everythingSurvivesARestart() throws {
        let url = wtmp()
        let a = store(url: url)
        try a.add(name: "Fitness", tagline: "Move more", style: .orbit)
        try a.archive("work")
        let b = store(url: url)
        #expect(b.all.map(\.id) == a.all.map(\.id))
        #expect(b.info("fitness")?.tagline == "Move more" && b.info("work")?.archived == true)
    }
    @Test func changesAreSentToTheCatalogButNotToTheSharedOneInTests() throws {
        let cat = WorldCatalog()
        let s = WorldStore(fileURL: wtmp(), seed: WorldInfo.starter, catalog: cat)
        try s.add(name: "Fitness")
        #expect(cat.active.map(\.id) == ["work", "life", "fitness"])
        #expect(cat.fallback == World(id: "life"))
        try s.archive("life")
        #expect(cat.fallback == World(id: "work"))                             // no Life: the first world catches untagged tasks
        #expect(World.allCases.count == 5)                                     // the shared catalog was never touched
    }
    @Test func theLegacyFiveSeedKeepsAnExistingInstallationIntact() {
        let s = WorldStore(fileURL: wtmp(), seed: WorldInfo.legacyFive, catalog: nil)
        #expect(s.active.map(\.id) == ["atlas", "nova", "orbit", "work", "life"])
        #expect(s.info("atlas")?.keywords.contains("smpp") == true)
    }

    // ---- tasks follow worlds ----
    @Test func removingAWorldMovesItsOpenTasksAndLeavesFinishedOnesAlone() {
        let t = TaskStore(fileURL: wtmp("t.json"))
        let a = t.add(parsed: ParsedTask(title: "open one", world: World(id: "x")))
        let b = t.add(parsed: ParsedTask(title: "done one", world: World(id: "x")))
        t.complete(b.id)
        #expect(t.reassignOpenTasks(from: World(id: "x"), to: .life) == 1)
        #expect(t.tasks.first { $0.id == a.id }?.world == .life && t.tasks.first { $0.id == b.id }?.world == World(id: "x"))
    }
    @Test func movingATaskNeverCreatesTwoBosses() {
        let t = TaskStore(fileURL: wtmp("t.json"))
        let a = t.add(parsed: ParsedTask(title: "boss a", world: .atlas, isBoss: true))
        let b = t.add(parsed: ParsedTask(title: "boss b", world: .work, isBoss: true))
        t.setWorld(b.id, .atlas)
        #expect(t.tasks.first { $0.id == b.id }?.isBoss == false && t.tasks.first { $0.id == a.id }?.isBoss == true)
    }
    @Test func renamingATask() {
        let t = TaskStore(fileURL: wtmp("t.json"))
        let a = t.add(parsed: ParsedTask(title: "old", world: .life))
        t.rename(a.id, "  new name ")
        t.rename(a.id, "   ")                                                  // blank is ignored
        #expect(t.tasks.first?.title == "new name")
    }

    // ---- the quick bar ----
    @Test func slashWorldCreatesAWorldFromTheQuickBar() throws {
        let ws = store(), ts = TaskStore(fileURL: wtmp("t.json")), rs = ReminderStore(fileURL: wtmp("r.json"))
        #expect(QuickParser.parse("/world add Fitness") == .action(.addWorld(name: "Fitness")))
        #expect(QuickParser.parse("/world Side project") == .action(.addWorld(name: "Side project")))
        let fb = QuickRunner.run(QuickParser.parse("/world Fitness"), tasks: ts, reminders: rs, worlds: ws)
        #expect(fb.ok && fb.message.contains("#fitness") && ws.info("fitness") != nil)
        let again = QuickRunner.run(QuickParser.parse("/world fitness"), tasks: ts, reminders: rs, worlds: ws)
        #expect(!again.ok && again.message.contains("already"))
        guard case .invalid = QuickParser.parse("/world") else { Issue.record("needs a name"); return }
    }

    // ---- keywords come from world data ----
    @Test func aCustomWorldsKeywordsTeachTheClassifier() {
        let fitness = WorldInfo(id: "fitness", name: "Fitness", aliases: ["fitness", "gym"], keywords: ["marathon", "workout"], style: .life)
        let words = Keywords.forWorlds(tasks: [], worlds: [fitness])
        #expect(words[World(id: "fitness")]?.contains("marathon") == true && words[World(id: "fitness")]?.contains("fitness") == true)
        var ctx = ActivityContext(); ctx.worldKeywords = words
        let j = ActivityClassifier().judge(app: "Safari", title: "Marathon training plan", idleSeconds: 0, context: ctx)
        #expect(j.world == World(id: "fitness") && j.level >= .work)
    }
}

extension WorldStore {
    /// Test helper: archive without asserting.
    func update_helper_archive(_ id: String) { try? archive(id) }
}

@Suite struct BackupTests {
    func makeData() throws -> URL {
        let d = FileManager.default.temporaryDirectory.appendingPathComponent("bk-\(UUID().uuidString)/data")
        try FileManager.default.createDirectory(at: d, withIntermediateDirectories: true)
        try "[1]".write(to: d.appendingPathComponent("tasks.json"), atomically: true, encoding: .utf8)
        try "[2]".write(to: d.appendingPathComponent("game.json"), atomically: true, encoding: .utf8)
        try #"{"sensingEnabled":true}"#.write(to: d.appendingPathComponent("settings.json"), atomically: true, encoding: .utf8)
        return d
    }
    func parent() throws -> URL {
        let p = FileManager.default.temporaryDirectory.appendingPathComponent("bkp-\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: p, withIntermediateDirectories: true); return p
    }

    @Test func exportCopiesOnlyTheDataFiles() throws {
        let data = try makeData(); try "junk".write(to: data.appendingPathComponent("notes.txt"), atomically: true, encoding: .utf8)
        let out = try Backup.export(dataDir: data, to: try parent())
        let names = try FileManager.default.contentsOfDirectory(atPath: out.path).sorted()
        #expect(names == ["game.json", "settings.json", "tasks.json"])
        #expect(try Backup.validate(out).count == 3)
    }
    @Test func aFolderWithoutDataIsNotABackup() throws {
        let p = try parent()
        #expect(throws: Backup.BackupError.self) { try Backup.validate(p) }
    }
    @Test func aDamagedBackupChangesNothing() throws {
        let data = try makeData(), p = try parent()
        let bad = try Backup.export(dataDir: data, to: p)
        try "{not json".write(to: bad.appendingPathComponent("tasks.json"), atomically: true, encoding: .utf8)
        #expect(throws: Backup.BackupError.self) { try Backup.restore(from: bad, to: data) }
        #expect(try String(contentsOf: data.appendingPathComponent("tasks.json"), encoding: .utf8) == "[1]")
    }
    @Test func restoreReplacesDataAndKeepsASafetyCopy() throws {
        let data = try makeData()
        let backup = try Backup.export(dataDir: data, to: try parent())
        try "[99]".write(to: data.appendingPathComponent("tasks.json"), atomically: true, encoding: .utf8)     // changed since
        try "[5]".write(to: data.appendingPathComponent("reminders.json"), atomically: true, encoding: .utf8)   // not in the backup
        let safety = try Backup.restore(from: backup, to: data)
        #expect(try String(contentsOf: data.appendingPathComponent("tasks.json"), encoding: .utf8) == "[1]")
        #expect(!FileManager.default.fileExists(atPath: data.appendingPathComponent("reminders.json").path))    // that part starts fresh
        #expect(try String(contentsOf: safety.appendingPathComponent("tasks.json"), encoding: .utf8) == "[99]")  // the "before" state is kept
        #expect(try String(contentsOf: safety.appendingPathComponent("reminders.json"), encoding: .utf8) == "[5]")
    }
}

@Suite struct ProfileSettingsTests {
    @Test func anExistingInstallationCountsAsWelcomedAndANewOneDoesNot() throws {
        let fresh = SettingsStore(fileURL: wtmp("s.json"))
        #expect(fresh.welcomed == false && fresh.heroName == "The Wanderer")
        let url = wtmp("s2.json")
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try #"{"places":{"homeNetworks":[],"officeNetworks":[]},"sensingEnabled":true}"#.write(to: url, atomically: true, encoding: .utf8)
        let old = SettingsStore(fileURL: url)
        #expect(old.welcomed == true && old.heroName == "The Wanderer")
    }
    @Test func theHeroCanBeRenamedAndItSticks() {
        let url = wtmp("s3.json")
        let a = SettingsStore(fileURL: url); a.heroName = "Nova"; a.welcomed = true
        let b = SettingsStore(fileURL: url)
        #expect(b.heroName == "Nova" && b.welcomed)
    }
}
