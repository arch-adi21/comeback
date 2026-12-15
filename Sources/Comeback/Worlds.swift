import SwiftUI
import RealityKit
import AppKit
import ComebackCore

// MARK: colours and copy
extension World {
    /// The colour that goes with the world's look.
    var nsColor: NSColor { let c = style.rgb; return NSColor(red: c.r, green: c.g, blue: c.b, alpha: 1) }
    var color: Color { Color(nsColor: nsColor) }
    static var hero: NSColor { NSColor(red: 1.0, green: 0.82, blue: 0.45, alpha: 1) }
}

enum Mystic {
    static let gold = Color(red: 0.96, green: 0.78, blue: 0.36)
    static let goldDeep = Color(red: 0.72, green: 0.50, blue: 0.16)
    static var reduceMotion: Bool { NSWorkspace.shared.accessibilityDisplayShouldReduceMotion }
    static func tierName(_ i: Int) -> String { ["Awakening", "Gilded", "Ascendant", "Radiant", "Legendary"][min(max(i, 1), 5) - 1] }
}

// MARK: state
final class WorldsModel: ObservableObject {
    /// False while the window is covered, hidden or not the focused window, so everything stops costing CPU/GPU.
    @Published var visible = true
    @Published var banner: String?
    /// 0 = show real levels. 1...5 = preview that tier everywhere.
    /// 0 = show the real stage. 1...5 = preview that growth stage everywhere.
    @Published var previewLevel = 0
    /// Which of the five pictures to show for a level: the real stage, or the one being previewed.
    func stage(for level: Int) -> Int { previewLevel > 0 ? previewLevel : Levels.stage(forLevel: level) }
    @Published var selected: World?
    @Published var creating = false          // the "new world" form is open
    @Published var editing: String?          // id of the world being edited
    @Published var settingsOpen = false
    func closePanels() { selected = nil; creating = false; editing = nil; settingsOpen = false }
    @Published var burst: Date?
    /// Which section is at the top of the scroll view (drives the side rail).
    @Published var section: String? = "hub"
    private var occludedFlag = false
    private var keyFlag = true
    private var levels: [String: Int] = [:]

    func setOccluded(_ o: Bool) { occludedFlag = o; visible = !occludedFlag && keyFlag }
    func setKey(_ k: Bool) { keyFlag = k; visible = !occludedFlag && keyFlag }

    /// One owner for celebrations. The first call only records levels, so opening the window never celebrates.
    func checkLevels(_ game: GameStore, heroName: String = "The Wanderer") {
        let now: [String: Int] = Dictionary(uniqueKeysWithValues:
            World.allCases.map { ($0.rawValue, game.progress($0).level) } + [("hero", Levels.progress(xp: game.totalXP).level)])
        defer { levels = now }
        guard !levels.isEmpty else { return }
        for (k, lv) in now where lv > (levels[k] ?? lv) {
            let name = k == "hero" ? heroName : World(id: k).title
            celebrate("\(name) reached level \(lv)")
        }
    }

    /// A small burst from poking the Wanderer. No banner, no sound.
    func cheer() {
        burst = Date()
        DispatchQueue.main.asyncAfter(deadline: .now() + 2.0) { [weak self] in self?.burst = nil }
    }

    func celebrate(_ text: String) {
        withAnimation(.smooth) { banner = text }
        burst = Date()
        NSSound(named: NSSound.Name("Glass"))?.play()
        DispatchQueue.main.asyncAfter(deadline: .now() + 3.5) { [weak self] in withAnimation(.smooth) { self?.banner = nil } }
        DispatchQueue.main.asyncAfter(deadline: .now() + 2.0) { [weak self] in self?.burst = nil }
    }
}

/// Scroll position lives apart from WorldsModel so only the views that need it redraw while scrolling.
final class ScrollState: ObservableObject { @Published var y: CGFloat = 0 }

/// The slow orbit. It only ticks while visible, and stops when you point at a world.
final class OrbitClock: ObservableObject {
    @Published var angle: Double = -0.6
    private var timer: Timer?
    /// Stops while you point at a world, or while one is selected.
    var hover = false { didSet { refresh() } }
    var held = false { didSet { refresh() } }
    var running = false { didSet { refresh() } }
    private func refresh() {
        let should = running && !hover && !held && !Mystic.reduceMotion
        if should, timer == nil {
            timer = Timer.scheduledTimer(withTimeInterval: 1.0 / 15.0, repeats: true) { [weak self] _ in
                self?.angle += (1.0 / 15.0) * 2 * .pi / 150          // one revolution every 2.5 minutes: 15 fps is plenty
            }
            timer?.tolerance = 0.02
        } else if !should { timer?.invalidate(); timer = nil }
    }
}

// MARK: window
final class WorldsWindowController: NSObject, NSWindowDelegate {
    static let shared = WorldsWindowController()
    var makeRoot: (() -> AnyView)?
    private var window: NSWindow?
    private var observers: [NSObjectProtocol] = []

    func show() {
        if let w = window { w.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true); return }
        guard let makeRoot = makeRoot else { return }
        let model = WorldsModel()
        let w = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1120, height: 780),
                         styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
                         backing: .buffered, defer: false)
        w.title = "Comeback"
        w.titlebarAppearsTransparent = true
        w.titleVisibility = .hidden
        w.isReleasedWhenClosed = false
        w.minSize = NSSize(width: 760, height: 560)
        w.delegate = self
        let ss = ScrollState()
        let clock = OrbitClock()
        w.contentView = NSHostingView(rootView: makeRoot().environmentObject(model).environmentObject(ss).environment(\.scrollState, ss).environmentObject(clock).environment(\.orbitClock, clock))
        w.center()
        let nc = NotificationCenter.default
        observers = [
            nc.addObserver(forName: NSWindow.didChangeOcclusionStateNotification, object: w, queue: .main) { [weak model, weak w] _ in
                model?.setOccluded(!(w?.occlusionState.contains(.visible) ?? false)) },
            nc.addObserver(forName: NSWindow.didBecomeKeyNotification, object: w, queue: .main) { [weak model] _ in model?.setKey(true) },
            nc.addObserver(forName: NSWindow.didResignKeyNotification, object: w, queue: .main) { [weak model] _ in model?.setKey(false) },
        ]
        window = w
        Task { @MainActor in ModelLibrary.shared.preload(["hero"]) }      // only when the window opens; a picture shows until it is ready
        NSApp.setActivationPolicy(.regular)            // a normal app while its window is open: Dock icon and Cmd+Tab
        NSApp.activate(ignoringOtherApps: true)
        w.makeKeyAndOrderFront(nil)
    }

    func windowWillClose(_ notification: Notification) {
        observers.forEach { NotificationCenter.default.removeObserver($0) }; observers = []
        window?.contentView = nil
        window = nil
        // Nothing 3D or picture-heavy stays in memory while the window is closed: the app goes back to a small menu bar footprint.
        Task { @MainActor in ModelLibrary.shared.unload() }
        LookImages.purge(); PreviewImages.purge(); Thumbs.purge()
        NSApp.setActivationPolicy(.accessory)          // back to the quiet menu bar helper
    }
}

// MARK: shared pieces
struct GoldBar: View {
    let value: Double
    let color: Color
    var body: some View {
        GeometryReader { g in
            ZStack(alignment: .leading) {
                Capsule().fill(.black.opacity(0.5))
                Capsule()
                    .fill(LinearGradient(colors: [Mystic.goldDeep, Mystic.gold, color], startPoint: .leading, endPoint: .trailing))
                    .frame(width: max(10, g.size.width * min(max(value, 0), 1)))
            }
            .overlay(Capsule().strokeBorder(Mystic.gold.opacity(0.35), lineWidth: 0.8))
        }
        .frame(height: 9)
        .animation(.smooth(duration: 0.6), value: value)
    }
}

struct Medallion: View {
    let level: Int
    let color: Color
    var size: CGFloat = 40
    var body: some View {
        ZStack {
            Circle().fill(RadialGradient(colors: [Mystic.gold, Mystic.goldDeep], center: .topLeading, startRadius: 2, endRadius: size))
            Circle().strokeBorder(color.opacity(0.9), lineWidth: 2).padding(5)
            Text("\(level)").font(.system(size: size * 0.42, weight: .heavy, design: .serif)).foregroundStyle(Color(red: 0.12, green: 0.07, blue: 0.02))
        }
        .frame(width: size, height: size)
    }
}

/// Restrained panel: near-black glass and one hairline gold border. No animation.
struct MysticPanel<Content: View>: View {
    let accent: Color
    @ViewBuilder let content: () -> Content
    var body: some View {
        content()
            .padding(16)
            .background(RoundedRectangle(cornerRadius: 20).fill(.black.opacity(0.42)))
            .background(RoundedRectangle(cornerRadius: 20).fill(LinearGradient(colors: [accent.opacity(0.10), .clear], startPoint: .top, endPoint: .bottom)))
            .overlay(RoundedRectangle(cornerRadius: 20)
                .strokeBorder(LinearGradient(colors: [Mystic.gold.opacity(0.85), accent.opacity(0.25), Mystic.goldDeep.opacity(0.7)],
                                             startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 1))
    }
}

// MARK: backdrop with scroll parallax
struct MysticBackdrop: View {
    @EnvironmentObject var scroll: ScrollState
    private static let glyphs = Array("\u{16A0}\u{16A2}\u{16A6}\u{16A8}\u{16B1}\u{16B2}\u{16B7}\u{16B9}\u{16BA}\u{16BE}\u{16C1}\u{16C3}\u{16C7}\u{16CA}")

    var body: some View {
        let y = Double(scroll.y)
        ZStack {
            LinearGradient(colors: [Color(red: 0.03, green: 0.02, blue: 0.08), Color(red: 0.09, green: 0.05, blue: 0.17), Color(red: 0.04, green: 0.03, blue: 0.09)],
                           startPoint: .top, endPoint: .bottom)
            GeometryReader { g in
                ZStack {
                    // far layer: slow mist
                    ForEach(0..<4, id: \.self) { i in
                        let k = Double(i)
                        Ellipse()
                            .fill(RadialGradient(colors: [Color(hue: 0.72 + k * 0.04, saturation: 0.5, brightness: 0.7).opacity(0.14), .clear],
                                                 center: .center, startRadius: 0, endRadius: 280))
                            .frame(width: 620, height: 340)
                            .position(x: g.size.width * (0.2 + 0.2 * k), y: 220 + 520 * k - y * 0.12)
                    }
                    // near layer: a few runes that drift faster than the mist
                    ForEach(0..<12, id: \.self) { i in
                        let k = Double(i)
                        Text(String(Self.glyphs[i % Self.glyphs.count]))
                            .font(.custom("Apple Symbols", size: 20 + CGFloat(i % 3) * 8))
                            .foregroundStyle(Mystic.gold.opacity(0.10 + 0.04 * Double(i % 3)))
                            .position(x: g.size.width * (0.06 + 0.88 * ((k * 0.618).truncatingRemainder(dividingBy: 1))),
                                      y: 140 + 330 * k - y * (0.3 + 0.1 * Double(i % 3)))
                    }
                }
            }
            RadialGradient(colors: [.clear, .black.opacity(0.5)], center: .center, startRadius: 280, endRadius: 820)
        }
        .ignoresSafeArea()
        .allowsHitTesting(false)
    }
}

// MARK: pictures
/// Pre-rendered pictures of each model at each tier (made in Blender), bundled at Resources/Previews.
enum PreviewImages {
    private static let cache: NSCache<NSString, NSImage> = { let c = NSCache<NSString, NSImage>(); c.totalCostLimit = 24 * 1024 * 1024; return c }()
    static func image(_ name: String, tier: Int) -> NSImage? {
        let key = "\(name)_t\(min(max(tier, 1), 5))"
        if let c = cache.object(forKey: key as NSString) { return c }
        guard let url = Bundle.main.url(forResource: key, withExtension: "png", subdirectory: "Previews"),
              let img = NSImage(contentsOf: url) else { return nil }
        cache.setObject(img, forKey: key as NSString, cost: Int(img.size.width * img.size.height * 4))
        return img
    }
    static func purge() { cache.removeAllObjects() }
}

/// Pictures of the generated looks (Resources/Looks/<id>_s<stage>.webp), cached.
enum LookImages {
    private static let cache: NSCache<NSString, NSImage> = { let c = NSCache<NSString, NSImage>(); c.totalCostLimit = 32 * 1024 * 1024; return c }()
    static func purge() { cache.removeAllObjects() }
    static func image(_ id: String, stage: Int) -> NSImage? {
        let key = "\(id)_s\(min(max(stage, 1), 5))"
        if let c = cache.object(forKey: key as NSString) { return c }
        guard let url = Bundle.main.url(forResource: key, withExtension: "webp", subdirectory: "Looks"), let img = NSImage(contentsOf: url) else { return nil }
        cache.setObject(img, forKey: key as NSString, cost: Int(img.size.width * img.size.height * 4))
        return img
    }
}

/// One picture of a look at a growth stage (1 ... 5). Works for the hand-made looks and every generated one.
struct LookPicture: View {
    let lookID: String
    let stage: Int
    let color: Color
    var body: some View {
        if let img = Self.image(lookID, stage) {
            Image(nsImage: img).resizable().scaledToFit()
        } else {
            Image(systemName: "diamond.fill").font(.system(size: 30)).foregroundStyle(color.opacity(0.35))
        }
    }
    static func image(_ id: String, _ stage: Int) -> NSImage? {
        if id.hasPrefix("legacy/") {
            let n = String(id.dropFirst("legacy/".count))
            return PreviewImages.image(n == "hero" ? "hero" : "monument_\(n)", tier: stage)
        }
        return LookImages.image(id, stage: stage)
    }
}

// MARK: live 3D (only the Wanderer)
final class StageBox: ObservableObject {
    var spinner: Entity?
    var modelRoot: Entity?
    var appliedLevel = 0
    @Published var ready = false
    /// The 3D scene only runs while the pointer is on the hero (or just was). Otherwise its identical picture is shown and the
    /// GPU sits idle: an open window costs almost nothing.
    @Published var awake = false
    var sleepWork: DispatchWorkItem?
    // mouse interaction (read by the 20 fps update, so these are plain vars)
    var yaw: Float = 0
    var pitch: Float = 0
    var zoom: Float = 1
    var baseZoom: Float = 1
    var lastT: Double = 0
    var resumeAt: Double = 0
    var reactAt: Double = -10
    var dragging = false
    var lastDX: CGFloat = 0
    var lastDY: CGFloat = 0
}

/// What the Wanderer says when you click him.
final class HeroTalk: ObservableObject {
    @Published var speech: String?
    @Published var touched = UserDefaults.standard.bool(forKey: "heroTouched")
    private var index = 0
    private var timer: Timer?

    func next(_ lines: [String]) {
        guard !lines.isEmpty else { return }
        say(lines[index % lines.count]); index += 1
        if !touched { touched = true; UserDefaults.standard.set(true, forKey: "heroTouched") }
    }
    func say(_ text: String) {
        withAnimation(.smooth(duration: 0.25)) { speech = text }
        timer?.invalidate()
        timer = Timer.scheduledTimer(withTimeInterval: 5, repeats: false) { [weak self] _ in withAnimation(.smooth) { self?.speech = nil } }
    }
}

/// Wobble for a picture-only avatar while you drag it. It springs back when you let go.
final class StaticTilt: ObservableObject {
    @Published var yaw = 0.0
    @Published var pitch = 0.0
    @Published var hop = 0.0
    var lastDX: CGFloat = 0
    var lastDY: CGFloat = 0
}

struct HeroStage: View {
    let look: String            // "legacy/hero" is the live 3D Wanderer; any other look is a picture
    let stage: Int
    let live: Bool
    let height: CGFloat
    let lines: () -> [String]           // evaluated only when you click, never while scrolling
    let onCheer: () -> Void
    @StateObject private var box = StageBox()
    @StateObject private var talk = HeroTalk()
    @StateObject private var tilt = StaticTilt()

    private var isLiveModel: Bool { look == "legacy/hero" }

    var body: some View {
        ZStack(alignment: .top) {
            if isLiveModel { liveModel } else { staticAvatar }
            if let text = talk.speech {
                Text(text)
                    .font(.system(.callout, design: .serif)).foregroundStyle(.white)
                    .multilineTextAlignment(.center)
                    .padding(.horizontal, 14).padding(.vertical, 10)
                    .background(.black.opacity(0.8), in: RoundedRectangle(cornerRadius: 14))
                    .overlay(RoundedRectangle(cornerRadius: 14).strokeBorder(Mystic.gold.opacity(0.8), lineWidth: 1))
                    .frame(maxWidth: 320)
                    .transition(.scale(scale: 0.85, anchor: .bottom).combined(with: .opacity))
                    .padding(.top, 4)
            }
        }
        .frame(height: height)
        .contentShape(Rectangle())
        // drag to turn him, pinch to zoom, click to talk, double-click to cheer, right-click for more
        .gesture(DragGesture(minimumDistance: 4)
            .onChanged { v in
                if isLiveModel {
                    wake(); box.dragging = true
                    box.yaw += Float(v.translation.width - box.lastDX) * 0.012
                    box.pitch = min(max(box.pitch + Float(v.translation.height - box.lastDY) * 0.006, -0.45), 0.45)
                    box.lastDX = v.translation.width; box.lastDY = v.translation.height
                } else {
                    tilt.yaw = max(-38, min(38, Double(v.translation.width) * 0.35))
                    tilt.pitch = max(-14, min(14, Double(v.translation.height) * -0.12))
                }
                NSCursor.closedHand.set()
            }
            .onEnded { _ in
                box.dragging = false; box.lastDX = 0; box.lastDY = 0; scheduleSleep()
                box.resumeAt = Date().timeIntervalSinceReferenceDate + 3
                withAnimation(.spring(response: 0.6, dampingFraction: 0.5)) { tilt.yaw = 0; tilt.pitch = 0 }
                NSCursor.openHand.set()
            })
        .gesture(MagnifyGesture()
            .onChanged { box.zoom = min(max(box.baseZoom * Float($0.magnification), 0.7), 1.6) }
            .onEnded { _ in box.baseZoom = box.zoom })
        .onTapGesture { react(); talk.next(lines()) }
        .simultaneousGesture(TapGesture(count: 2).onEnded { onCheer() })
        .onHover { inside in
            if inside { NSCursor.openHand.set(); wake() } else { NSCursor.arrow.set(); scheduleSleep() }
        }
        .contextMenu {
            Button("What should I do next?") { react(); talk.say(lines().first ?? "Pick one small thing.") }
            Button("Cheer") { onCheer() }
            Divider()
            Button("Reset view") { box.yaw = 0; box.pitch = 0; box.zoom = 1; box.baseZoom = 1; tilt.yaw = 0; tilt.pitch = 0 }
        }
        .overlay(alignment: .bottom) {
            if !talk.touched {
                Text("Drag to turn  \u{00B7}  click to talk")
                    .font(.system(size: 11, weight: .medium, design: .serif)).foregroundStyle(Mystic.gold.opacity(0.85))
                    .padding(.horizontal, 10).padding(.vertical, 4).background(.black.opacity(0.5), in: Capsule())
            }
        }
        .onChange(of: live) { _, now in if !now { box.ready = false; box.awake = false } }
    }

    private func wake() {
        box.sleepWork?.cancel(); box.sleepWork = nil
        if isLiveModel && !box.awake { box.awake = true }
    }

    private func scheduleSleep() {
        box.sleepWork?.cancel()
        let w = DispatchWorkItem { [box] in
            guard !box.dragging else { return }
            box.ready = false; box.awake = false
        }
        box.sleepWork = w
        DispatchQueue.main.asyncAfter(deadline: .now() + 2.5, execute: w)
    }

    private func react() {
        wake()
        box.reactAt = Date().timeIntervalSinceReferenceDate
        withAnimation(.interpolatingSpring(stiffness: 300, damping: 9)) { tilt.hop = 1 }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { withAnimation(.smooth(duration: 0.3)) { tilt.hop = 0 } }
    }

    // MARK: a picture avatar: floats gently, tilts when dragged, hops when clicked
    @ViewBuilder private var staticAvatar: some View {
        let entry = LookCatalog.shared.entry(look)
        let accent = entry.map { Color(red: $0.accent[0], green: $0.accent[1], blue: $0.accent[2]) } ?? Mystic.gold
        ZStack {
            LookPicture(lookID: look, stage: stage, color: accent)
                .shadow(color: accent.opacity(0.4), radius: 18)
                .rotation3DEffect(.degrees(tilt.yaw), axis: (x: 0, y: 1, z: 0), perspective: 0.5)
                .rotation3DEffect(.degrees(tilt.pitch), axis: (x: 1, y: 0, z: 0), perspective: 0.5)
                .scaleEffect(1 + 0.06 * tilt.hop)
                .offset(y: -22 * tilt.hop)
                .modifier(Floating(active: live && !Mystic.reduceMotion))
        }
        .frame(maxWidth: .infinity)
    }

    // MARK: the original Wanderer, live in 3D
    @ViewBuilder private var liveModel: some View {
        // The picture shows at once. The live model fades in over it when it is ready: no waiting, no blank.
        LookPicture(lookID: look, stage: stage, color: Mystic.gold)
            .opacity(live && box.awake && box.ready ? 0 : 1)
        if live && box.awake {
            TimelineView(.periodic(from: .now, by: Mystic.reduceMotion ? 3600 : 1.0 / 20.0)) { ctx in
                RealityView { content in
                    content.camera = .virtual
                    let root = await StageScene.build(model: "hero", world: .life, level: stage, accent: World.hero)
                    box.spinner = root.findEntity(named: "spinner")
                    box.modelRoot = root.findEntity(named: "modelRoot")
                    box.appliedLevel = stage
                    content.add(root)
                    withAnimation(.easeInOut(duration: 0.4)) { box.ready = true }
                } update: { _ in
                    if box.appliedLevel != stage, let m = box.modelRoot {       // new stage: switch parts, no rebuild
                        ModelLibrary.applyTiers(m, level: min(max(stage, 1), 5)); box.appliedLevel = stage
                    }
                    guard let s = box.spinner else { return }
                    let t = ctx.date.timeIntervalSinceReferenceDate
                    let dt = Float(min(max(t - box.lastT, 0), 0.2)); box.lastT = t
                    if !box.dragging && t > box.resumeAt && !Mystic.reduceMotion { box.yaw += 0.30 * dt }
                    s.orientation = simd_quatf(angle: box.yaw, axis: SIMD3<Float>(0, 1, 0)) * simd_quatf(angle: box.pitch, axis: SIMD3<Float>(1, 0, 0))
                    let r = t - box.reactAt
                    var hop: Float = 0, pulse: Float = 1
                    if r < 0.7 { let k = Float(r / 0.7); hop = sin(k * .pi) * 0.12; pulse = 1 + 0.05 * sin(k * .pi) }
                    s.position.y = (Mystic.reduceMotion ? 0 : Float(sin(t * 1.1) * 0.02)) + hop
                    s.scale = SIMD3<Float>(repeating: box.zoom * pulse)
                }
            }
            .opacity(box.ready ? 1 : 0)
        }
    }
}

/// A slow up-and-down float, drawn only while the window is live.
struct Floating: ViewModifier {
    let active: Bool
    func body(content: Content) -> some View {
        if active {
            TimelineView(.periodic(from: .now, by: 1.0 / 20.0)) { ctx in
                content.offset(y: CGFloat(sin(ctx.date.timeIntervalSinceReferenceDate * 1.3) * 6))
            }
        } else { content }
    }
}

/// Loads exported Blender models from the app bundle (Resources/Models/<name>.usdz). Preloaded at launch.
@MainActor
final class ModelLibrary {
    static let shared = ModelLibrary()
    private var cache: [String: Entity] = [:]

    func load(_ name: String) async -> Entity? {
        if let c = cache[name] { return c.clone(recursive: true) }
        guard let url = Bundle.main.url(forResource: name, withExtension: "usdz", subdirectory: "Models") else { return nil }
        do {
            let e = try await Entity(contentsOf: url)
            cache[name] = e
            return e.clone(recursive: true)
        } catch {
            NSLog("Comeback: could not load model \(name): \(error.localizedDescription)")
            return nil
        }
    }

    func preload(_ names: [String]) { Task { for n in names { _ = await load(n) } } }

    /// Frees the 3D model memory. Called when the Worlds window closes; the model reloads in a moment next time, and a picture
    /// is shown while it does.
    func unload() { cache.removeAll() }

    /// Shows tier groups up to `level` (children named tier1 ... tier5). Higher tiers stay hidden.
    static func applyTiers(_ e: Entity, level: Int) {
        for child in e.children {
            let n = child.name.lowercased()
            if n.hasPrefix("tier"), let k = Int(n.dropFirst(4).prefix { $0.isNumber }) { child.isEnabled = k <= level }
            applyTiers(child, level: level)
        }
    }
}

@MainActor
enum StageScene {
    static func build(model: String, world: World, level: Int, accent: NSColor) async -> Entity {
        let root = Entity()
        let spinner = Entity(); spinner.name = "spinner"
        if let e = await ModelLibrary.shared.load(model) {
            // Fit with every tier visible so the size stays constant while tiers appear.
            let b = e.visualBounds(relativeTo: nil)
            e.scale = SIMD3<Float>(repeating: 1.0 / max(b.extents.y, 0.001))
            let b2 = e.visualBounds(relativeTo: nil)
            e.position = -b2.center
            let holder = Entity(); holder.name = "modelRoot"
            holder.addChild(e)
            ModelLibrary.applyTiers(holder, level: min(max(level, 1), 5))
            spinner.addChild(holder)
        }
        root.addChild(spinner)

        let key = Entity()
        key.components.set(DirectionalLightComponent(color: .white, intensity: 2600, isRealWorldProxy: false))
        key.look(at: .zero, from: SIMD3<Float>(1, 1.6, 1.6), relativeTo: nil)
        root.addChild(key)
        let rim = Entity()
        rim.components.set(DirectionalLightComponent(color: accent, intensity: 1800, isRealWorldProxy: false))
        rim.look(at: .zero, from: SIMD3<Float>(-1.5, 0.6, -1.2), relativeTo: nil)
        root.addChild(rim)
        let glow = Entity()
        glow.components.set(PointLightComponent(color: accent, intensity: 14000, attenuationRadius: 3.5))
        glow.position = SIMD3<Float>(0, 0.1, 1.0)
        root.addChild(glow)
        let cam = Entity()
        cam.components.set(PerspectiveCameraComponent())
        cam.look(at: SIMD3<Float>(0, 0.02, 0), from: SIMD3<Float>(0, 0.18, 2.05), relativeTo: nil)
        root.addChild(cam)
        return root
    }
}
