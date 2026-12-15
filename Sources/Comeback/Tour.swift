import SwiftUI
import ComebackCore

/// The guided first run: six short steps, one idea each, with a real "try it" for the most important one.
/// Skippable at any step; Settings can bring it back.
struct TourCard: View {
    @EnvironmentObject var settings: SettingsStore
    @EnvironmentObject var model: WorldsModel
    @EnvironmentObject var store: TaskStore
    @State private var step = 0
    @State private var line = ""
    @State private var added: String?
    private let last = 5

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack(spacing: 6) {
                ForEach(0...last, id: \.self) { i in
                    Capsule().fill(i <= step ? Mystic.gold : .white.opacity(0.2)).frame(height: 4)
                }
            }
            content
                .id(step)
                .transition(.asymmetric(insertion: .move(edge: .trailing).combined(with: .opacity), removal: .opacity))
            HStack {
                if step > 0 { Button("Back") { go(step - 1) } }
                Spacer()
                Button("Skip tour") { finish() }.buttonStyle(.plain).foregroundStyle(.white.opacity(0.5))
                Button(step == last ? "Finish" : "Next") { step == last ? finish() : go(step + 1) }
                    .buttonStyle(.borderedProminent).tint(Mystic.goldDeep).keyboardShortcut(.defaultAction)
            }
        }
        .padding(24).frame(maxWidth: 500)
        .background(RoundedRectangle(cornerRadius: 22).fill(.black.opacity(0.88)))
        .overlay(RoundedRectangle(cornerRadius: 22).strokeBorder(Mystic.gold.opacity(0.8), lineWidth: 1.2))
        .shadow(color: .black.opacity(0.6), radius: 30)
    }

    private func go(_ n: Int) { withAnimation(.smooth(duration: 0.3)) { step = n } }
    private func finish() { withAnimation(.smooth) { settings.welcomed = true } }        // the permission card follows

    @ViewBuilder private var content: some View {
        switch step {
        case 0:
            page("Welcome to Comeback", "A to-do app that never punishes you for a missed day.",
                 [("hand.wave.fill", "Takes about a minute", "Six short steps. Skip any time; it is in Settings if you want it back."),
                  ("heart.fill", "Nothing ever shrinks", "Miss a day, a week, a month: your progress stays. Coming back earns a bonus."),
                  ("lock.fill", "Private by design", "No account, no network, no tracking. Everything stays on this Mac.")])
        case 1:
            VStack(alignment: .leading, spacing: 12) {
                header("1. Add a task in one line", "Click the bolt in your menu bar (top right), type, press Return.")
                Text("Try it right here:").font(.caption).foregroundStyle(.white.opacity(0.6))
                TextField("write report #work @tomorrow 5pm", text: $line)
                    .textFieldStyle(.roundedBorder).onSubmit(tryIt)
                if let a = added {
                    Label(a, systemImage: "checkmark.circle.fill").font(.caption).foregroundStyle(.green)
                }
                VStack(alignment: .leading, spacing: 4) {
                    cheat("#work", "pick a world")
                    cheat("@tomorrow  @mon  @in 2h", "set when")
                    cheat("/every day  /water  /done", "run an action")
                    cheat("Tab", "completes a suggestion")
                }
            }
        case 2:
            page("2. Worlds are your areas of life", "Each one grows a monument as you do real work there.",
                 [("globe.europe.africa.fill", "Starts with Work and Life", "Add one for each thing you care about, up to eight."),
                  ("plus.circle.fill", "Make it yours", "Press the + card, give it a name and one of hundreds of looks."),
                  ("archivebox.fill", "Removing is safe", "A removed world waits in Settings with its XP until you restore it.")])
        case 3:
            page("3. Your hero levels up with you", "Real actions earn XP. There are 50+ levels and five looks per hero.",
                 [("play.fill", "Starting counts", "Starting a task earns \(XPRules.start) XP, even if you stop after two minutes."),
                  ("checkmark.seal.fill", "Finishing counts more", "Finishing earns \(XPRules.finish) XP. Focused time earns a little more, with daily caps so it stays fair."),
                  ("sparkles", "Pick your hero", "Open Settings (the gear) to choose from over a hundred heroes and name yours.")])
        case 4:
            page("4. Optional: let it notice real work", "Turn on focus tracking and Comeback quietly sees which app you are in.",
                 [("scope", "App names and times only", "Window titles are used to decide, then thrown away."),
                  ("calendar", "Quiet during meetings", "It reads meeting times, never the content."),
                  ("mic.slash.fill", "No microphone, no camera", "Never requested. The next card lets you choose each permission separately.")])
        default:
            page("You are ready", "Where to find things:",
                 [("bolt.fill", "The bolt in the menu bar", "Quick add, today's tasks, a small Focus card."),
                  ("macwindow", "This window", "Press Worlds in the popover, or type /worlds. It shows in the Dock while open."),
                  ("gearshape.fill", "The gear", "Settings: hero, backup and restore, permissions, this tour.")])
        }
    }

    private func tryIt() {
        let text = line.trimmingCharacters(in: .whitespaces); guard !text.isEmpty else { return }
        if case .task(let t) = QuickParser.parse(text) {
            let made = store.add(parsed: t)
            added = "Added \"\(made.title)\" to \(WorldCatalog.shared.info(for: made.world).name). You will find it in the menu bar."
            line = ""
        } else { added = "That one is a reminder or action, so it is not added here. Try a plain task." }
    }

    private func header(_ title: String, _ sub: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title).font(.system(size: 24, weight: .bold, design: .serif)).foregroundStyle(.white)
            Text(sub).font(.system(.callout, design: .serif)).italic().foregroundStyle(.white.opacity(0.65))
        }
    }

    private func cheat(_ code: String, _ what: String) -> some View {
        HStack(spacing: 10) {
            Text(code).font(.system(.caption, design: .monospaced)).foregroundStyle(Mystic.gold)
                .padding(.horizontal, 6).padding(.vertical, 2).background(.white.opacity(0.08), in: RoundedRectangle(cornerRadius: 5))
            Text(what).font(.caption).foregroundStyle(.white.opacity(0.65))
        }
    }

    private func page(_ title: String, _ sub: String, _ tips: [(String, String, String)]) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            header(title, sub)
            ForEach(tips.indices, id: \.self) { i in
                HStack(alignment: .top, spacing: 12) {
                    Image(systemName: tips[i].0).foregroundStyle(Mystic.gold).frame(width: 22)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(tips[i].1).font(.system(.callout, design: .serif).weight(.semibold)).foregroundStyle(.white)
                        Text(tips[i].2).font(.caption).foregroundStyle(.white.opacity(0.6))
                    }
                }
            }
        }
    }
}
