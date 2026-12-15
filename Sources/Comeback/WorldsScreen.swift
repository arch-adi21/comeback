import SwiftUI
import ComebackCore

/// The Worlds window: a hub at the top, then Worlds, Journey and Insights as you scroll.
struct WorldsView: View {
    @EnvironmentObject var game: GameStore
    @EnvironmentObject var store: TaskStore
    @EnvironmentObject var model: WorldsModel
    @EnvironmentObject var worlds: WorldStore
    @EnvironmentObject var settings: SettingsStore
    @Environment(\.scrollState) private var scrollRef            // writes only: this view does not redraw on every scroll tick
    private let sections: [(id: String, title: String)] = [("hub", "Hub"), ("worlds", "Worlds"), ("journey", "Journey"), ("insights", "Insights")]

    var body: some View {
        GeometryReader { g in
            let hubH = min(max(g.size.height * 0.94, 600), 860)
            ZStack {
                MysticBackdrop()
                ScrollView(.vertical, showsIndicators: false) {
                    VStack(spacing: 0) {
                        HubSection(size: CGSize(width: g.size.width, height: hubH)).id("hub")
                        sectionWorlds(width: g.size.width).id("worlds")
                        sectionJourney.id("journey")
                        sectionInsights.id("insights")
                        footer
                    }
                    .frame(width: g.size.width)
                    .scrollTargetLayout()
                }
                .scrollPosition(id: $model.section, anchor: .top)
                .onScrollGeometryChange(for: CGFloat.self) { $0.contentOffset.y } action: { _, y in scrollRef.y = y }

                rail.frame(maxWidth: .infinity, alignment: .trailing).padding(.trailing, 14)

                if drawerOpen {
                    Color.black.opacity(0.5).ignoresSafeArea()
                        .onTapGesture { withAnimation(.smooth) { model.closePanels() } }
                        .transition(.opacity)
                    drawer
                        .id(drawerKey)
                        .frame(width: min(410, g.size.width * 0.94))
                        .frame(maxWidth: .infinity, alignment: .trailing)
                        .transition(.move(edge: .trailing))
                }
                if !settings.welcomed && !drawerOpen {
                    Color.black.opacity(0.4).ignoresSafeArea().transition(.opacity)
                    WelcomeCard().transition(.scale(scale: 0.95).combined(with: .opacity))
                }
                if settings.welcomed && !settings.setupDone && !drawerOpen {
                    Color.black.opacity(0.4).ignoresSafeArea().transition(.opacity)
                    SetupCard().transition(.scale(scale: 0.95).combined(with: .opacity))
                }
                if let b = model.banner { banner(b) }
            }
        }
        .preferredColorScheme(.dark)
        .onAppear { model.checkLevels(game, heroName: settings.heroName) }
        .onChange(of: game.events.count) { _, _ in model.checkLevels(game, heroName: settings.heroName) }
    }

    private var drawerOpen: Bool { model.selected != nil || model.creating || model.editing != nil || model.settingsOpen }
    private var drawerKey: String { model.settingsOpen ? "settings" : (model.creating ? "new" : (model.editing.map { "edit-\($0)" } ?? "view-\(model.selected?.id ?? "")")) }

    @ViewBuilder private var drawer: some View {
        if model.settingsOpen { SettingsDrawer() }
        else if model.creating { WorldEditorDrawer(editing: nil, worlds: worlds) }
        else if let id = model.editing { WorldEditorDrawer(editing: id, worlds: worlds) }
        else if let w = model.selected { WorldDrawer(world: w) }
    }

    // MARK: sections
    private func sectionHeader(_ n: String, _ title: String, _ sub: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack(spacing: 10) {
                Text(n).font(.system(size: 13, weight: .semibold, design: .serif)).tracking(3).foregroundStyle(Mystic.gold)
                Rectangle().fill(Mystic.gold.opacity(0.3)).frame(height: 1)
            }
            Text(title).font(.system(size: 30, weight: .bold, design: .serif)).foregroundStyle(.white)
            Text(sub).font(.system(.callout, design: .serif)).foregroundStyle(.white.opacity(0.6))
        }
    }

    private func reveal<V: View>(_ v: V) -> some View {
        v.scrollTransition(.animated(.smooth(duration: 0.45)).threshold(.visible(0.12))) { c, ph in
            c.opacity(ph.isIdentity ? 1 : 0).offset(y: ph.isIdentity ? 0 : 26 * ph.value).scaleEffect(ph.isIdentity ? 1 : 0.985)
        }
    }

    private enum Tile: Hashable { case world(World), add }

    private func sectionWorlds(width: CGFloat) -> some View {
        let inner = width - 76
        let cols = inner >= 1040 ? 5 : (inner >= 700 ? 3 : 2)
        let cardW = (inner - 16 * CGFloat(cols - 1)) / CGFloat(cols)
        var tiles: [Tile] = worlds.active.map { .world(World(id: $0.id)) }
        if worlds.active.count < WorldStore.maxActive { tiles.append(.add) }
        let rows: [[Tile]] = stride(from: 0, to: tiles.count, by: cols).map { Array(tiles[$0..<min($0 + cols, tiles.count)]) }
        return VStack(alignment: .leading, spacing: 18) {
            sectionHeader("I", "Your worlds", "Each world grows its own monument. Tap one to see its tiers and what is open in it.")
            VStack(spacing: 16) {
                ForEach(rows.indices, id: \.self) { r in
                    HStack(alignment: .top, spacing: 16) {
                        ForEach(rows[r], id: \.self) { t in
                            switch t {
                            case .world(let w): reveal(WorldCardView(world: w)).frame(width: cardW)
                            case .add: reveal(AddWorldCard()).frame(width: cardW)
                            }
                        }
                    }
                    .frame(maxWidth: .infinity)
                }
            }
        }
        .padding(.leading, 28).padding(.trailing, 48).padding(.top, 30).padding(.bottom, 60)
    }

    private var sectionJourney: some View {
        let p = Levels.progress(xp: game.totalXP)
        let nowStage = model.stage(for: p.level)
        return VStack(alignment: .leading, spacing: 18) {
            HStack(alignment: .bottom) {
                sectionHeader("II", "\(settings.heroName)\u{2019}s journey", "\(Levels.rank(forLevel: p.level)), level \(p.level). Five stages across 50 levels, then stars. Nothing is ever taken back.")
                VStack(alignment: .trailing, spacing: 4) {
                    Text("PREVIEW STAGES").font(.system(size: 10, weight: .semibold, design: .serif)).tracking(3).foregroundStyle(.white.opacity(0.45))
                    Picker("", selection: $model.previewLevel) {
                        Text("Real").tag(0)
                        ForEach(1...5, id: \.self) { Text("\($0)").tag($0) }
                    }
                    .pickerStyle(.segmented).labelsHidden().frame(width: 230)
                }
            }
            reveal(HStack(alignment: .top, spacing: 12) {
                ForEach(1...5, id: \.self) { t in
                    let unlocked = p.level >= Levels.stageLevels[t - 1] || model.previewLevel >= t
                    VStack(spacing: 6) {
                        LookPicture(lookID: settings.heroLook, stage: t, color: Mystic.gold)
                            .frame(height: 150)
                            .saturation(unlocked ? 1 : 0).opacity(unlocked ? 1 : 0.28)
                            .overlay { if !unlocked { Image(systemName: "lock.fill").font(.title3).foregroundStyle(.white.opacity(0.6)) } }
                        Text(Levels.stageName(t)).font(.system(.callout, design: .serif).weight(.semibold)).foregroundStyle(.white.opacity(unlocked ? 1 : 0.45))
                        Text("Level \(Levels.stageLevels[t - 1])").font(.caption2).foregroundStyle(.white.opacity(0.5))
                    }
                    .padding(10).frame(maxWidth: .infinity)
                    .background(RoundedRectangle(cornerRadius: 16).fill(.black.opacity(nowStage == t ? 0.5 : 0.28)))
                    .overlay(RoundedRectangle(cornerRadius: 16).strokeBorder(nowStage == t ? Mystic.gold : Mystic.gold.opacity(0.15), lineWidth: nowStage == t ? 1.5 : 1))
                }
            })
            // ranks: a new title every five levels, so there is always a next name to reach
            reveal(ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(Array(Levels.ranks.enumerated()), id: \.offset) { i, name in
                        let reached = p.level >= max(i * 5, 1)
                        VStack(spacing: 1) {
                            Text(name).font(.system(.caption, design: .serif).weight(.semibold))
                            Text(i == 0 ? "Level 1" : (i == Levels.ranks.count - 1 ? "Level 50 \u{2605}" : "Level \(i * 5)")).font(.system(size: 9))
                        }
                        .padding(.horizontal, 10).padding(.vertical, 6)
                        .foregroundStyle(reached ? Mystic.gold : .white.opacity(0.4))
                        .background(Capsule().fill(.black.opacity(reached ? 0.45 : 0.25)))
                        .overlay(Capsule().strokeBorder(Mystic.gold.opacity(reached ? 0.6 : 0.15), lineWidth: 1))
                    }
                }
            })
        }
        .padding(.leading, 28).padding(.trailing, 48).padding(.bottom, 60)
    }

    private var sectionInsights: some View {
        VStack(alignment: .leading, spacing: 18) {
            sectionHeader("III", "Insights", "What is actually going on, and the one thing worth doing next.")
            reveal(InsightsPanel())
        }
        .padding(.leading, 28).padding(.trailing, 48).padding(.bottom, 40)
    }

    private var footer: some View {
        Text("Nothing here ever shrinks. A quiet world just rests until you come back.")
            .font(.system(.caption, design: .serif)).italic().foregroundStyle(.white.opacity(0.4))
            .frame(maxWidth: .infinity).padding(.bottom, 28)
    }

    // MARK: side rail (where am I, jump to)
    private var rail: some View {
        VStack(alignment: .trailing, spacing: 4) {
            ForEach(sections, id: \.id) { s in
                let on = (model.section ?? "hub") == s.id
                Button { withAnimation(.smooth(duration: 0.6)) { model.section = s.id } } label: {
                    Circle().fill(on ? Mystic.gold : Color.white.opacity(0.3)).frame(width: on ? 10 : 6, height: on ? 10 : 6)
                        .frame(width: 22, height: 22).contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .help(s.title)
            }
        }
        .animation(.smooth(duration: 0.25), value: model.section)
    }

    private func banner(_ text: String) -> some View {
        Text(text)
            .font(.system(size: 22, weight: .bold, design: .serif)).foregroundStyle(Mystic.gold)
            .padding(.horizontal, 26).padding(.vertical, 12)
            .background(.black.opacity(0.75), in: Capsule())
            .overlay(Capsule().strokeBorder(Mystic.gold, lineWidth: 1.2))
            .transition(.scale(scale: 0.8).combined(with: .opacity))
            .frame(maxHeight: .infinity, alignment: .top).padding(.top, 56)
    }
}

// MARK: world card (section I)
struct WorldCardView: View {
    @EnvironmentObject var worlds: WorldStore
    @EnvironmentObject var game: GameStore
    @EnvironmentObject var store: TaskStore
    @EnvironmentObject var model: WorldsModel
    let world: World

    var body: some View {
        let p = game.progress(world)
        let tier = model.stage(for: p.level)
        let resting = game.lastActivity(world).map { Date().timeIntervalSince($0) > 3 * 86400 } ?? (game.xp(world) == 0)
        Button { withAnimation(.smooth) { model.selected = world } } label: {
            MysticPanel(accent: world.color) {
                VStack(alignment: .leading, spacing: 8) {
                    LookPicture(lookID: world.lookID, stage: tier, color: world.color)
                        .frame(maxWidth: .infinity).frame(height: 180)
                        .background { Circle().fill(RadialGradient(colors: [world.color.opacity(resting ? 0.14 : 0.30), .clear], center: .center, startRadius: 0, endRadius: 110)).frame(width: 240, height: 240) }
                        .opacity(resting ? 0.85 : 1)
                    HStack(alignment: .center) {
                        VStack(alignment: .leading, spacing: 0) {
                            Text(world.title).font(.system(size: 20, weight: .bold, design: .serif)).foregroundStyle(.white).lineLimit(1)
                            Text("\(Levels.rank(forLevel: p.level))  \u{00B7}  \(world.tagline)").font(.system(.caption, design: .serif)).italic().foregroundStyle(.white.opacity(0.55)).lineLimit(1)
                        }
                        Spacer(minLength: 6)
                        Medallion(level: p.level, color: world.color)
                    }
                    GoldBar(value: p.fraction, color: world.color)
                    HStack {
                        Text("\(p.xp) XP").font(.caption2).foregroundStyle(.white.opacity(0.7))
                        Spacer()
                        Text(resting ? "resting, waiting for you" : "\(p.xpToNext) to level \(p.level + 1)").font(.caption2).foregroundStyle(.white.opacity(0.55)).lineLimit(1)
                    }
                    if let b = store.openTasks.first(where: { $0.world == world && $0.isBoss }) {
                        HStack(spacing: 6) {
                            Image(systemName: "star.fill").foregroundStyle(.yellow).font(.caption)
                            Text("Boss: \(b.title)").font(.caption).foregroundStyle(.white.opacity(0.85)).lineLimit(1)
                            Spacer()
                            Text("\(Int(BossHealth.fraction(of: b) * 100))%").font(.caption2).foregroundStyle(.white.opacity(0.6))
                        }
                    }
                }
            }
        }
        .buttonStyle(.plain)
        .accessibilityLabel("\(world.title), level \(p.level). Opens details.")
    }
}

// MARK: detail drawer
struct WorldDrawer: View {
    let world: World
    @EnvironmentObject var worlds: WorldStore
    @EnvironmentObject var game: GameStore
    @EnvironmentObject var store: TaskStore
    @EnvironmentObject var model: WorldsModel

    var body: some View {
        let p = game.progress(world)
        let tasks = store.openTasks.filter { $0.world == world }
        let tier = model.stage(for: p.level)
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                HStack(alignment: .top) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(world.title).font(.system(size: 30, weight: .bold, design: .serif)).foregroundStyle(.white)
                        Text(world.tagline).font(.system(.callout, design: .serif)).italic().foregroundStyle(.white.opacity(0.6))
                    }
                    Spacer()
                    Button { withAnimation(.smooth) { model.selected = nil; model.editing = world.id } } label: { Image(systemName: "pencil.circle.fill").font(.title2).foregroundStyle(.white.opacity(0.6)) }
                        .buttonStyle(.plain).help("Edit or remove this world")
                    Button { withAnimation(.smooth) { model.selected = nil } } label: { Image(systemName: "xmark.circle.fill").font(.title2).foregroundStyle(.white.opacity(0.6)) }
                        .buttonStyle(.plain).help("Close")
                }
                LookPicture(lookID: world.lookID, stage: tier, color: world.color)
                    .frame(maxWidth: .infinity).frame(height: 240)
                    .background { Circle().fill(RadialGradient(colors: [world.color.opacity(0.35), .clear], center: .center, startRadius: 0, endRadius: 150)).frame(width: 320, height: 320) }
                HStack(spacing: 12) {
                    Medallion(level: p.level, color: world.color, size: 52)
                    VStack(alignment: .leading, spacing: 4) {
                        GoldBar(value: p.fraction, color: world.color)
                        Text("\(p.xp) XP  \u{00B7}  \(p.xpToNext) to level \(p.level + 1)").font(.caption).foregroundStyle(.white.opacity(0.65))
                    }
                }
                label("TIERS")
                HStack(spacing: 8) {
                    ForEach(1...5, id: \.self) { t in
                        let unlocked = p.level >= Levels.stageLevels[t - 1]
                        VStack(spacing: 3) {
                            LookPicture(lookID: world.lookID, stage: t, color: world.color).frame(height: 54)
                                .saturation(unlocked ? 1 : 0).opacity(unlocked ? 1 : 0.28)
                            Text(unlocked ? Levels.stageName(t) : "Lv \(Levels.stageLevels[t - 1])").font(.system(size: 9, design: .serif)).foregroundStyle(.white.opacity(unlocked ? 0.85 : 0.4)).lineLimit(1)
                        }
                        .frame(maxWidth: .infinity)
                    }
                }
                if let b = tasks.first(where: { $0.isBoss }) {
                    label("BOSS")
                    VStack(alignment: .leading, spacing: 4) {
                        HStack { Image(systemName: "star.fill").foregroundStyle(.yellow); Text(b.title).foregroundStyle(.white).lineLimit(2) }
                        ProgressView(value: BossHealth.fraction(of: b)).tint(.red)
                        Text(b.startedAt == nil ? "Start it for 2 minutes to hit it for 30%." : "Every focused minute weakens it. Triple XP when it falls.")
                            .font(.caption2).foregroundStyle(.white.opacity(0.55))
                    }
                    .padding(10).background(.black.opacity(0.3), in: RoundedRectangle(cornerRadius: 12))
                }
                label("OPEN IN \(world.title.uppercased())  \u{00B7}  \(tasks.count)")
                if tasks.isEmpty {
                    Text("Nothing open here. Add one from the menu bar, for example: ship the fix #\(world.aliases[0]) @tomorrow")
                        .font(.system(.callout, design: .serif)).foregroundStyle(.white.opacity(0.55))
                } else {
                    ForEach(tasks.prefix(8)) { t in
                        HStack(spacing: 10) {
                            Button { store.complete(t.id) } label: { Image(systemName: "circle").foregroundStyle(.white.opacity(0.7)) }.buttonStyle(.plain).help("Mark done")
                            VStack(alignment: .leading, spacing: 1) {
                                Text(t.title).foregroundStyle(.white).lineLimit(2)
                                Text(t.tinyStep).font(.caption2).foregroundStyle(.white.opacity(0.5)).lineLimit(1)
                            }
                            Spacer(minLength: 6)
                            if t.startedAt == nil { Button("Start 2 min") { store.start(t.id) }.controlSize(.small) }
                            else { Label("Started", systemImage: "checkmark").font(.caption).foregroundStyle(.green) }
                        }
                        .padding(10).background(.black.opacity(0.28), in: RoundedRectangle(cornerRadius: 12))
                    }
                }
            }
            .padding(.horizontal, 22).padding(.bottom, 22).padding(.top, 44)       // clears the window buttons
        }
        .scrollIndicators(.hidden)
        // Solid, so nothing from the hub shows through and the drawer stays clean.
        .background(Color(red: 0.045, green: 0.035, blue: 0.09).ignoresSafeArea())
        .overlay(alignment: .leading) { Rectangle().fill(Mystic.gold.opacity(0.45)).frame(width: 1).ignoresSafeArea() }
        .shadow(color: .black.opacity(0.6), radius: 28, x: -10)
    }

    private func label(_ s: String) -> some View {
        Text(s).font(.system(size: 11, weight: .semibold, design: .serif)).tracking(3).foregroundStyle(Mystic.gold)
    }
}
