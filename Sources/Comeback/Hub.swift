import SwiftUI
import ComebackCore

private struct ScrollStateKey: EnvironmentKey { static let defaultValue = ScrollState() }
extension EnvironmentValues {
    /// A non-observing handle, so the root view can write the scroll position without redrawing on every scroll tick.
    var scrollState: ScrollState {
        get { self[ScrollStateKey.self] }
        set { self[ScrollStateKey.self] = newValue }
    }
}

private struct OrbitClockKey: EnvironmentKey { static let defaultValue = OrbitClock() }
extension EnvironmentValues {
    var orbitClock: OrbitClock {
        get { self[OrbitClockKey.self] }
        set { self[OrbitClockKey.self] = newValue }
    }
}

/// The hub: the Wanderer stands in the centre, your worlds orbit him. Worlds behind him pass behind, worlds in front pass in front.
struct HubSection: View {
    let size: CGSize
    @EnvironmentObject var game: GameStore
    @EnvironmentObject var store: TaskStore
    @EnvironmentObject var model: WorldsModel
    @EnvironmentObject var scroll: ScrollState
    @EnvironmentObject var worlds: WorldStore
    @EnvironmentObject var settings: SettingsStore
    @Environment(\.orbitClock) private var orbit        // not observed: the hub must not redraw on every orbit tick

    var body: some View {
        let p = Levels.progress(xp: game.totalXP)
        let shown = model.stage(for: p.level)
        let y = Double(scroll.y)
        let prog = min(max(y / Double(size.height * 0.85), 0), 1)          // 0 at the top, 1 once the hub has scrolled away
        let cx = size.width / 2
        let heroH = min(size.height * 0.60, 500)
        let heroY = size.height * 0.46 + y * 0.30                         // the hero lags the scroll: parallax
        let rx = min(size.width * 0.40, 470) * (1 + 0.45 * prog)
        let ry = rx * 0.27
        let orbitY = heroY + heroH * 0.30 + y * 0.12
        let live = model.visible && y < Double(size.height) * 0.8

        ZStack {
            // orbit path
            Ellipse().stroke(Mystic.gold.opacity(0.20 * (1 - prog)), lineWidth: 1)
                .frame(width: rx * 2, height: ry * 2).position(x: cx, y: orbitY)

            // worlds behind the hero
            OrbitLayer(front: false, rx: rx, ry: ry, cx: cx, orbitY: orbitY, fade: 1 - prog)

            // the hero, live
            VStack(spacing: 4) {
                HeroStage(look: settings.heroLook, stage: shown, live: live, height: heroH, lines: { heroLines(Levels.progress(xp: game.totalXP)) }, onCheer: { model.cheer() })
                    .frame(width: min(size.width * 0.62, 480))
                Text(settings.heroName).font(.system(size: 26, weight: .bold, design: .serif)).foregroundStyle(.white)
                Text("\(Levels.rank(forLevel: p.level))  \u{00B7}  Level \(p.level)\(Levels.stars(forLevel: p.level) > 0 ? "  " + String(repeating: "\u{2605}", count: min(Levels.stars(forLevel: p.level), 6)) : "")  \u{00B7}  \(p.xpToNext) XP to next")
                    .font(.system(.callout, design: .serif)).foregroundStyle(.white.opacity(0.65))
                GoldBar(value: p.fraction, color: Color(nsColor: World.hero)).frame(width: 220)
            }
            .opacity(1 - min(1, prog * 1.6))                 // fades as the hub scrolls away, so nothing is left hanging
            .position(x: cx, y: heroY + 40)
            .zIndex(1)

            // worlds in front of the hero
            OrbitLayer(front: true, rx: rx, ry: ry, cx: cx, orbitY: orbitY, fade: 1 - prog)

            header.padding(.leading, 28).padding(.trailing, 48).padding(.top, 38).frame(maxHeight: .infinity, alignment: .top)
            if let s = model.burst, !Mystic.reduceMotion { ConfettiBurst(start: s, color: Mystic.gold) }
            scrollHint(opacity: 1 - prog * 3).frame(maxHeight: .infinity, alignment: .bottom).padding(.bottom, 18)
        }
        .frame(width: size.width, height: size.height)
        .clipped()
        .onAppear { orbit.running = model.visible }
        .onChange(of: model.visible) { _, v in orbit.running = v }
        .onChange(of: model.selected) { _, s in orbit.held = s != nil }
    }

    /// What he says, in order, as you click him. The first is always the most useful thing to do.
    private func heroLines(_ p: WorldProgress) -> [String] {
        let now = Date()
        let last = Dictionary(uniqueKeysWithValues: worlds.all.map { World(id: $0.id) }.compactMap { w in game.lastActivity(w).map { (w, $0) } })
        let step = Insights.nextStep(tasks: store.tasks, lastActivity: last,
                                     winsThisWeek: game.winsThisWeek(), now: now)
        let wins = store.winsToday()
        let flame = game.streak
        return [
            step,
            wins == 0 ? "No wins yet today. Starting for two minutes counts as one." : "\(wins) win\(wins == 1 ? "" : "s") today. Starting counts, not just finishing.",
            flame.weeks > 0 ? "Your flame has burned \(flame.weeks) week\(flame.weeks == 1 ? "" : "s"). A missed day will not put it out." : "A flame starts with three wins in a week.",
            "Level \(p.level). \(p.xpToNext) XP to my next piece of gear.",
            "Missed days cost nothing here. I am always still here.",
        ]
    }

    // MARK: chrome
    private var header: some View {
        let s = game.streak
        return HStack(alignment: .top) {
            VStack(alignment: .leading, spacing: 2) {
                Text("YOUR WORLDS").font(.system(size: 13, weight: .semibold, design: .serif)).tracking(5).foregroundStyle(Mystic.gold)
                Text("\(game.totalXP) XP  \u{00B7}  \(store.winsToday()) wins today")
                    .font(.system(.callout, design: .serif)).foregroundStyle(.white.opacity(0.7))
            }
            Spacer(minLength: 12)
            Button { withAnimation(.smooth) { model.closePanels(); model.settingsOpen = true } } label: {
                Image(systemName: "gearshape.fill").font(.title3).foregroundStyle(Mystic.gold.opacity(0.8))
            }
            .buttonStyle(.plain).help("Settings")
            VStack(alignment: .trailing, spacing: 2) {
                Label(s.weeks == 0 ? "Light the flame this week" : "\(s.weeks)-week flame", systemImage: "flame.fill")
                    .font(.system(.headline, design: .serif)).foregroundStyle(.orange)
                Text(s.freezes > 0 ? "\(s.freezes) ward\(s.freezes == 1 ? "" : "s") banked" : "3 wins a week keeps it burning")
                    .font(.caption).foregroundStyle(.white.opacity(0.55))
            }
        }
    }

    private func scrollHint(opacity: Double) -> some View {
        VStack(spacing: 2) {
            Text("SCROLL").font(.system(size: 10, weight: .semibold, design: .serif)).tracking(4)
            Image(systemName: "chevron.compact.down")
        }
        .foregroundStyle(Mystic.gold.opacity(0.6 * max(0, opacity)))
    }
}


/// The orbiting worlds. Only this view listens to the orbit clock.
struct OrbitLayer: View {
    let front: Bool
    let rx: CGFloat, ry: CGFloat, cx: CGFloat, orbitY: CGFloat
    let fade: Double
    @EnvironmentObject var orbit: OrbitClock
    @EnvironmentObject var game: GameStore
    @EnvironmentObject var model: WorldsModel
    @EnvironmentObject var worlds: WorldStore
    private var order: [World] { worlds.active.map { World(id: $0.id) } }

    var body: some View {
        ZStack {
            ForEach(Array(order.enumerated()), id: \.element) { i, w in
                let t = orbit.angle + 2 * .pi * Double(i) / Double(order.count)
                let depth = (sin(t) + 1) / 2                                  // 1 = in front of the hero
                if (depth >= 0.5) == front {
                    satellite(w, x: cos(t) * Double(rx), y: sin(t) * Double(ry), depth: depth)
                }
            }
        }
    }

    private func satellite(_ w: World, x: Double, y: Double, depth: Double) -> some View {
        let p = game.progress(w)
        let tier = model.stage(for: p.level)
        let scale = 0.62 + 0.38 * depth
        return Button { withAnimation(.smooth) { model.selected = (model.selected == w ? nil : w) } } label: {
            VStack(spacing: 3) {
                ZStack {
                    Circle().fill(.black.opacity(0.6))
                    Circle().fill(RadialGradient(colors: [w.color.opacity(0.32), .clear], center: .center, startRadius: 0, endRadius: 70))
                    LookPicture(lookID: w.lookID, stage: tier, color: w.color).padding(10)
                    Circle().strokeBorder(Mystic.gold.opacity(model.selected == w ? 1 : 0.45), lineWidth: model.selected == w ? 2 : 1)
                    Circle().trim(from: 0, to: p.fraction).stroke(w.color, style: StrokeStyle(lineWidth: 3, lineCap: .round))
                        .rotationEffect(.degrees(-90)).padding(-5)
                }
                .frame(width: 116, height: 116)
                Text(w.title).font(.system(size: 13, weight: .semibold, design: .serif)).foregroundStyle(.white)
                Text("Level \(p.level)").font(.caption2).foregroundStyle(.white.opacity(0.6))
            }
            .scaleEffect(scale)
            .opacity((0.55 + 0.45 * depth) * fade)
        }
        .buttonStyle(.plain)
        .onHover { orbit.hover = $0 }
        .position(x: cx + x, y: orbitY + y)
        .allowsHitTesting(fade > 0.3)
        .accessibilityLabel("\(w.title), level \(p.level)")
    }
}
