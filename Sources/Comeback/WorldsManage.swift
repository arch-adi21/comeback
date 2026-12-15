import SwiftUI
import AppKit
import ComebackCore

// MARK: add card
struct AddWorldCard: View {
    @EnvironmentObject var model: WorldsModel
    var body: some View {
        Button { withAnimation(.smooth) { model.closePanels(); model.creating = true } } label: {
            VStack(spacing: 8) {
                Image(systemName: "plus").font(.system(size: 30, weight: .light)).foregroundStyle(Mystic.gold)
                Text("Add a world").font(.system(size: 17, weight: .bold, design: .serif)).foregroundStyle(.white)
                Text("Anything you work on or care about").font(.system(.caption, design: .serif)).italic().foregroundStyle(.white.opacity(0.55))
                    .multilineTextAlignment(.center)
            }
            .frame(maxWidth: .infinity).frame(height: 300)
            .overlay(RoundedRectangle(cornerRadius: 20).strokeBorder(Mystic.gold.opacity(0.4), style: StrokeStyle(lineWidth: 1.2, dash: [6, 5])))
            .contentShape(RoundedRectangle(cornerRadius: 20))
        }
        .buttonStyle(.plain)
        .accessibilityLabel("Add a world")
    }
}

// MARK: editor (create and edit in one simple form)
final class EditorForm: ObservableObject {
    @Published var name = ""
    @Published var tagline = ""
    @Published var aliases = ""
    @Published var keywords = ""
    @Published var lookID: String = "legacy/life"
    @Published var error: String?
    @Published var confirmingRemove = false
    @Published var moveTo = ""

    init(editing info: WorldInfo?, defaultLook: String) {
        if let i = info {
            name = i.name; tagline = i.tagline; aliases = i.aliases.joined(separator: ", ")
            keywords = i.keywords.joined(separator: ", "); lookID = i.lookID
        } else { lookID = defaultLook }
    }
    static func list(_ text: String) -> [String] {
        text.split { $0 == "," || $0 == " " || $0 == "\n" }.map { String($0).trimmingCharacters(in: CharacterSet(charactersIn: "# ")) }.filter { !$0.isEmpty }
    }
}

struct WorldEditorDrawer: View {
    let editing: String?
    @EnvironmentObject var worlds: WorldStore
    @EnvironmentObject var store: TaskStore
    @EnvironmentObject var model: WorldsModel
    @StateObject private var form: EditorForm

    init(editing: String?, worlds: WorldStore) {
        self.editing = editing
        _form = StateObject(wrappedValue: EditorForm(editing: editing.flatMap { worlds.info($0) },
                                                     defaultLook: LookCatalog.shared.suggestWorldLook(for: "", avoiding: Set(worlds.active.map(\.lookID)))))
    }

    private var info: WorldInfo? { editing.flatMap { worlds.info($0) } }
    private var openCount: Int { editing.map { id in store.openTasks.filter { $0.world.id == id }.count } ?? 0 }
    private var others: [WorldInfo] { worlds.active.filter { $0.id != editing } }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                HStack {
                    Text(editing == nil ? "New world" : "Edit \(info?.name ?? "world")")
                        .font(.system(size: 28, weight: .bold, design: .serif)).foregroundStyle(.white)
                    Spacer()
                    Button { withAnimation(.smooth) { model.closePanels() } } label: { Image(systemName: "xmark.circle.fill").font(.title2).foregroundStyle(.white.opacity(0.6)) }
                        .buttonStyle(.plain).help("Close")
                }
                field("NAME", "For example: Fitness, My startup, Studies", $form.name)
                field("ONE LINE ABOUT IT (OPTIONAL)", "What this world is for", $form.tagline)

                label("LOOK")
                LookPickerView(kind: "world", selection: $form.lookID,
                               usedByOthers: Set(worlds.active.filter { $0.id != editing }.map(\.lookID)))

                let auto = WorldStore.suggestedAliases(for: form.name)
                field("# NAMES FOR ADDING TASKS (OPTIONAL)", auto.isEmpty ? "Separate with commas" : "Leave empty to use #\(auto.joined(separator: " #"))", $form.aliases)
                field("KEYWORDS (OPTIONAL)", "Words that tell Comeback a window belongs here, e.g. invoice, tax", $form.keywords)

                if let e = form.error { Text(e).font(.callout).foregroundStyle(.orange) }

                HStack {
                    Button(editing == nil ? "Create world" : "Save") { save() }
                        .buttonStyle(.borderedProminent).tint(Mystic.goldDeep).keyboardShortcut(.defaultAction)
                    Button("Cancel") { withAnimation(.smooth) { model.closePanels() } }
                }

                if editing != nil { removeSection }
            }
            .padding(.horizontal, 22).padding(.bottom, 22).padding(.top, 44)
        }
        .scrollIndicators(.hidden)
        .background(Color(red: 0.045, green: 0.035, blue: 0.09).ignoresSafeArea())
        .overlay(alignment: .leading) { Rectangle().fill(Mystic.gold.opacity(0.45)).frame(width: 1).ignoresSafeArea() }
        .shadow(color: .black.opacity(0.6), radius: 28, x: -10)
        .onAppear { if form.moveTo.isEmpty { form.moveTo = (others.first { $0.id == "life" } ?? others.first)?.id ?? "" } }
    }

    // MARK: remove (archive) with a clear safety net
    @ViewBuilder private var removeSection: some View {
        Divider().overlay(Mystic.gold.opacity(0.25))
        if !form.confirmingRemove {
            Button("Remove this world\u{2026}", role: .destructive) { form.confirmingRemove = true }
        } else if others.isEmpty {
            Text("This is your only world, so it can not be removed. Add another first.").font(.callout).foregroundStyle(.orange)
        } else {
            VStack(alignment: .leading, spacing: 8) {
                Text("Nothing is lost.").font(.system(.headline, design: .serif)).foregroundStyle(.white)
                Text("Its XP stays in your total and the world can be restored from Settings.").font(.callout).foregroundStyle(.white.opacity(0.65))
                if openCount > 0 {
                    Picker("Move its \(openCount) open task\(openCount == 1 ? "" : "s") to", selection: $form.moveTo) {
                        ForEach(others) { Text($0.name).tag($0.id) }
                    }
                }
                HStack {
                    Button("Remove world", role: .destructive) { remove() }
                    Button("Keep it") { form.confirmingRemove = false }
                }
            }
            .padding(12).background(.black.opacity(0.3), in: RoundedRectangle(cornerRadius: 12))
        }
    }

    private func label(_ s: String) -> some View {
        Text(s).font(.system(size: 11, weight: .semibold, design: .serif)).tracking(3).foregroundStyle(Mystic.gold)
    }
    private func field(_ title: String, _ hint: String, _ text: Binding<String>) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            label(title)
            TextField(hint, text: text).textFieldStyle(.roundedBorder)
        }
    }

    private func save() {
        do {
            let al = EditorForm.list(form.aliases)
            let kw = EditorForm.list(form.keywords)
            if let id = editing {
                try worlds.update(id, name: form.name, tagline: form.tagline, lookID: form.lookID, aliases: al.isEmpty ? (info?.aliases ?? []) : al, keywords: kw)
                withAnimation(.smooth) { model.editing = nil; model.selected = World(id: id) }
            } else {
                let w = try worlds.add(name: form.name, tagline: form.tagline, lookID: form.lookID, aliases: al.isEmpty ? nil : al, keywords: kw)
                withAnimation(.smooth) { model.creating = false; model.selected = World(id: w.id) }
            }
        } catch { form.error = (error as? WorldError)?.errorDescription ?? error.localizedDescription }
    }

    private func remove() {
        guard let id = editing, let to = others.first(where: { $0.id == form.moveTo }) ?? others.first else { return }
        do {
            try worlds.archive(id)
            store.reassignOpenTasks(from: World(id: id), to: World(id: to.id))
            withAnimation(.smooth) { model.closePanels() }
        } catch { form.error = (error as? WorldError)?.errorDescription ?? error.localizedDescription }
    }
}

// MARK: settings
final class SettingsForm: ObservableObject {
    @Published var message: String?
    @Published var lastBackup: URL?
    @Published var pendingRestore: URL?
    @Published var error: String?
}

struct SettingsDrawer: View {
    @EnvironmentObject var worlds: WorldStore
    @EnvironmentObject var settings: SettingsStore
    @EnvironmentObject var rules: RuleStore
    @EnvironmentObject var hub: SensorHub
    @EnvironmentObject var model: WorldsModel
    @StateObject private var form = SettingsForm()
    private let dataDir = TaskStore.defaultURL().deletingLastPathComponent()

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                HStack {
                    Text("Settings").font(.system(size: 28, weight: .bold, design: .serif)).foregroundStyle(.white)
                    Spacer()
                    Button { withAnimation(.smooth) { model.closePanels() } } label: { Image(systemName: "xmark.circle.fill").font(.title2).foregroundStyle(.white.opacity(0.6)) }
                        .buttonStyle(.plain).help("Close")
                }

                section("PERMISSIONS") {
                    Text("Comeback asks only for what it needs, and everything stays on this Mac.").font(.caption).foregroundStyle(.white.opacity(0.5))
                    Button("Review permissions and setup") { withAnimation(.smooth) { model.closePanels(); settings.setupDone = false } }
                }

                section("YOUR HERO") {
                    TextField("Name", text: $settings.heroName).textFieldStyle(.roundedBorder)
                    LookPickerView(kind: "avatar", selection: $settings.heroLook)
                    Text("Your hero grows through five stages as your total XP grows. The original Wanderer is the only one that turns in 3D; the rest tilt when you drag them.")
                        .font(.caption).foregroundStyle(.white.opacity(0.5))
                }

                section("ARCHIVED WORLDS") {
                    if worlds.archived.isEmpty {
                        Text("None. When you remove a world it waits here, with its XP, until you restore it.").font(.caption).foregroundStyle(.white.opacity(0.5))
                    }
                    ForEach(worlds.archived) { w in
                        HStack {
                            Text(w.name).foregroundStyle(.white)
                            Spacer()
                            Button("Restore") {
                                do { try worlds.restore(w.id); form.error = nil } catch { form.error = (error as? WorldError)?.errorDescription }
                            }
                            .controlSize(.small)
                        }
                    }
                }

                section("WHAT YOU TAUGHT COMEBACK") {
                    if rules.rules.isEmpty {
                        Text("Nothing yet. When Comeback judges something wrong, press Teach in the Focus card.").font(.caption).foregroundStyle(.white.opacity(0.5))
                    }
                    ForEach(rules.rules) { r in
                        HStack {
                            Text("\(r.isApp ? "App" : "Title") \u{201C}\(r.pattern)\u{201D} is \(r.level.title.lowercased())").font(.callout).foregroundStyle(.white.opacity(0.85))
                            Spacer()
                            Button { rules.remove(r.id) } label: { Image(systemName: "trash") }.buttonStyle(.plain).foregroundStyle(.white.opacity(0.55)).help("Forget this")
                        }
                    }
                }

                section("YOUR DATA") {
                    Text("Everything lives in files on this Mac. No account, no cloud.").font(.caption).foregroundStyle(.white.opacity(0.55))
                    HStack {
                        Button("Back up\u{2026}") { backUp() }
                        Button("Restore\u{2026}") { chooseRestore() }
                        Button("Show data folder") { NSWorkspace.shared.open(dataDir) }
                    }
                    if let u = form.pendingRestore {
                        VStack(alignment: .leading, spacing: 6) {
                            Text("Replace your current data with this backup?").font(.callout.weight(.semibold)).foregroundStyle(.white)
                            Text("\(u.lastPathComponent). A safety copy of what you have now is kept, and Comeback restarts.").font(.caption).foregroundStyle(.white.opacity(0.6))
                            HStack {
                                Button("Restore and restart", role: .destructive) { doRestore(u) }
                                Button("Cancel") { form.pendingRestore = nil }
                            }
                        }
                        .padding(10).background(.black.opacity(0.3), in: RoundedRectangle(cornerRadius: 10))
                    }
                    if let m = form.message { Text(m).font(.caption).foregroundStyle(.green) }
                    if let b = form.lastBackup { Button("Show backup in Finder") { NSWorkspace.shared.activateFileViewerSelecting([b]) }.controlSize(.small) }
                }

                section("PRIVACY") {
                    Text("Window titles are used to judge what you are doing, then discarded. Only app names, levels and seconds are saved. Nothing is sent anywhere.")
                        .font(.caption).foregroundStyle(.white.opacity(0.55))
                }

                section("HELP") {
                    Button("Show the welcome card again") { settings.welcomed = false; withAnimation(.smooth) { model.closePanels() } }
                }

                if let e = form.error { Text(e).font(.callout).foregroundStyle(.orange) }
            }
            .padding(.horizontal, 22).padding(.bottom, 26).padding(.top, 44)
        }
        .scrollIndicators(.hidden)
        .background(Color(red: 0.045, green: 0.035, blue: 0.09).ignoresSafeArea())
        .overlay(alignment: .leading) { Rectangle().fill(Mystic.gold.opacity(0.45)).frame(width: 1).ignoresSafeArea() }
        .shadow(color: .black.opacity(0.6), radius: 28, x: -10)
    }

    private func section<C: View>(_ title: String, @ViewBuilder _ content: () -> C) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(title).font(.system(size: 11, weight: .semibold, design: .serif)).tracking(3).foregroundStyle(Mystic.gold)
            content()
        }
    }

    private func pickFolder(_ prompt: String) -> URL? {
        let p = NSOpenPanel()
        p.canChooseDirectories = true; p.canChooseFiles = false; p.canCreateDirectories = true
        p.prompt = prompt
        return p.runModal() == .OK ? p.url : nil
    }

    private func backUp() {
        guard let parent = pickFolder("Back up here") else { return }
        do {
            form.lastBackup = try Backup.export(dataDir: dataDir, to: parent)
            form.message = "Backed up to \(form.lastBackup!.lastPathComponent)"; form.error = nil
        } catch { form.error = error.localizedDescription }
    }

    private func chooseRestore() {
        guard let folder = pickFolder("Use this backup") else { return }
        do { _ = try Backup.validate(folder); form.pendingRestore = folder; form.error = nil; form.message = nil }
        catch { form.error = error.localizedDescription }
    }

    private func doRestore(_ folder: URL) {
        do { try Backup.restore(from: folder, to: dataDir); hub.relaunch() }
        catch { form.error = error.localizedDescription; form.pendingRestore = nil }
    }
}

// MARK: welcome (first run)
struct WelcomeCard: View {
    @EnvironmentObject var settings: SettingsStore
    @EnvironmentObject var model: WorldsModel
    @EnvironmentObject var worlds: WorldStore

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("Welcome to Comeback").font(.system(size: 26, weight: .bold, design: .serif)).foregroundStyle(.white)
            Text("A to-do app that never punishes you for a missed day.").font(.system(.callout, design: .serif)).italic().foregroundStyle(.white.opacity(0.65))
            tip("bolt.fill", "Add tasks from the bolt in your menu bar", "Type, press Return. Use #world, @when and /action to go faster.")
            tip("diamond.fill", "Your worlds grow as you do real work", "Starting a task for two minutes already counts. Nothing ever shrinks.")
            tip("plus.circle.fill", "Make it yours", "Add a world for each thing you care about. Rename or remove them any time; nothing is ever lost.")
            HStack {
                Button("Add my first world") { settings.welcomed = true; withAnimation(.smooth) { model.closePanels(); model.creating = true } }
                    .buttonStyle(.borderedProminent).tint(Mystic.goldDeep)
                Button("Got it") { withAnimation(.smooth) { settings.welcomed = true } }
            }
        }
        .padding(22).frame(maxWidth: 440)
        .background(RoundedRectangle(cornerRadius: 22).fill(.black.opacity(0.85)))
        .overlay(RoundedRectangle(cornerRadius: 22).strokeBorder(Mystic.gold.opacity(0.8), lineWidth: 1.2))
        .shadow(color: .black.opacity(0.6), radius: 30)
    }

    private func tip(_ symbol: String, _ title: String, _ body: String) -> some View {
        HStack(alignment: .top, spacing: 12) {
            Image(systemName: symbol).foregroundStyle(Mystic.gold).frame(width: 22)
            VStack(alignment: .leading, spacing: 2) {
                Text(title).font(.system(.callout, design: .serif).weight(.semibold)).foregroundStyle(.white)
                Text(body).font(.caption).foregroundStyle(.white.opacity(0.6))
            }
        }
    }
}
