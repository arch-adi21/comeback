import SwiftUI
import Charts
import ComebackCore

/// The "what is actually going on" panel: next best step, today's focus, XP this week, 14-day wins.
struct InsightsPanel: View {
    @EnvironmentObject var game: GameStore
    @EnvironmentObject var store: TaskStore
    @EnvironmentObject var tracker: FocusTracker
    @EnvironmentObject var worlds: WorldStore

    var body: some View {
        let now = Date()
        let trend = Insights.scoreTrend(days: tracker.days, now: now)
        let today = tracker.today
        let sum = Insights.focusSummary(today)
        let best = Insights.bestWindow(days: tracker.days)
        let hourly = Insights.hourlyPulse(days: tracker.days)
        let wins = game.winsByDay(days: 14)
        let xp = game.xpByDay(days: 7)
        let last = Dictionary(uniqueKeysWithValues: worlds.all.map { World(id: $0.id) }.compactMap { w in game.lastActivity(w).map { (w, $0) } })
        let step = Insights.nextStep(tasks: store.tasks, lastActivity: last,
                                     winsThisWeek: game.winsThisWeek(), now: now)
        MysticPanel(accent: Mystic.gold) {
            VStack(alignment: .leading, spacing: 14) {
                HStack(alignment: .top, spacing: 10) {
                    Image(systemName: "lightbulb.max.fill").font(.title2).foregroundStyle(Mystic.gold)
                        .shadow(color: Mystic.gold, radius: 8)
                    VStack(alignment: .leading, spacing: 2) {
                        Text("NEXT BEST STEP").font(.system(size: 11, weight: .semibold, design: .serif)).tracking(4).foregroundStyle(Mystic.gold)
                        Text(step).font(.system(.title3, design: .serif)).foregroundStyle(.white).fixedSize(horizontal: false, vertical: true)
                    }
                }
                Divider().overlay(Mystic.gold.opacity(0.25))
                ViewThatFits(in: .horizontal) {
                    HStack(alignment: .top, spacing: 24) {
                        focus(trend, today, sum, best, hourly).frame(maxWidth: .infinity, alignment: .topLeading)
                        week(xp).frame(maxWidth: .infinity, alignment: .topLeading)
                        strip(wins).frame(maxWidth: .infinity, alignment: .topLeading)
                    }
                    VStack(alignment: .leading, spacing: 18) { focus(trend, today, sum, best, hourly); week(xp); strip(wins) }
                }
            }
        }
    }

    private func label(_ s: String) -> some View {
        Text(s).font(.system(size: 11, weight: .semibold, design: .serif)).tracking(3).foregroundStyle(.white.opacity(0.55))
    }

    // MARK: focus today
    private func focus(_ trend: ScoreTrend, _ d: DayStats, _ sum: FocusSummary, _ best: BestWindow?, _ hourly: [(hour: Int, pulse: Double)]) -> some View {
        let top = Insights.topApps(d, count: 4)
        let maxSec = max(top.first?.seconds ?? 1, 1)
        let score = sum.score
        return VStack(alignment: .leading, spacing: 10) {
            label("FOCUS TODAY")
            HStack(spacing: 14) {
                ZStack {
                    Circle().stroke(.white.opacity(0.1), lineWidth: 10)
                    Circle().trim(from: 0, to: (score ?? 0) / 100)
                        .stroke(AngularGradient(colors: [Mystic.goldDeep, Mystic.gold, .green], center: .center),
                                style: StrokeStyle(lineWidth: 10, lineCap: .round))
                        .rotationEffect(.degrees(-90))
                    VStack(spacing: 0) {
                        Text(score.map { "\(Int($0))" } ?? "\u{2013}").font(.system(size: 24, weight: .bold, design: .serif)).foregroundStyle(.white)
                        Text("score").font(.system(size: 9, design: .serif)).foregroundStyle(.white.opacity(0.5))
                    }
                }
                .frame(width: 88, height: 88)
                .animation(.smooth(duration: 0.8), value: score)
                VStack(alignment: .leading, spacing: 5) {
                    part("Pulse", sum.pulse, "how good your time was, on average")
                    part("Depth", score == nil ? nil : sum.depth, "uninterrupted work, 2 h is the goal")
                    part("Continuity", score == nil ? nil : sum.continuity, "fewer app switches")
                }
            }
            if score != nil {
                Text("\(sum.deepMinutes) min deep work  \u{00B7}  longest block \(sum.longestBlockMinutes) min  \u{00B7}  \(sum.switchesPerHour.map { String(format: "%.0f", $0) } ?? "\u{2013}") switches/h")
                    .font(.caption).foregroundStyle(.white.opacity(0.65))
            }
            if sum.meetingMinutes > 0 {
                Label(sum.attendedMinutes > 0
                      ? "\(sum.attendedMinutes) min attended in meetings (counts as work, never as deep work)"
                      : "\(sum.meetingMinutes) min booked, no evidence you joined (counted as normal time)",
                      systemImage: "video.fill")
                    .font(.caption).foregroundStyle(.blue.opacity(0.9))
            }
            if let avg = trend.average, let t = trend.today {
                let diff = Int(t - avg)
                Text(diff >= 0 ? "\(diff) points above your usual \(Int(avg))" : "\(-diff) points below your usual \(Int(avg))")
                    .font(.caption).foregroundStyle(diff >= 0 ? Color.green : Color.orange)
            } else if score == nil {
                Text("Turn on focus sensing; the score appears after about 5 minutes.").font(.caption).foregroundStyle(.white.opacity(0.5))
            }
            if let b = best {
                Text("Your best focus window: \(hourLabel(b.startHour))\u{2013}\(hourLabel(b.startHour + 2)) (score \(Int(b.pulse)))")
                    .font(.caption.weight(.semibold)).foregroundStyle(Mystic.gold)
            }
            if hourly.count >= 3 {
                Chart(hourly, id: \.hour) { h in
                    BarMark(x: .value("Hour", h.hour), y: .value("Pulse", h.pulse)).foregroundStyle(Mystic.gold.opacity(0.4 + 0.6 * h.pulse / 100)).cornerRadius(2)
                }
                .chartXScale(domain: 6...23).chartYScale(domain: 0...100)
                .chartXAxis { AxisMarks(values: [6, 9, 12, 15, 18, 21]) { v in AxisValueLabel { if let i = v.as(Int.self) { Text(hourLabel(i)).font(.system(size: 9)) } }.foregroundStyle(.white.opacity(0.5)) } }
                .chartYAxis(.hidden)
                .frame(height: 56)
            }
            ForEach(Array(top.enumerated()), id: \.offset) { _, app in
                HStack(spacing: 8) {
                    Text(app.name).font(.caption).foregroundStyle(.white.opacity(0.8)).frame(width: 96, alignment: .leading).lineLimit(1)
                    GeometryReader { g in
                        Capsule().fill(LinearGradient(colors: [Mystic.goldDeep, Mystic.gold], startPoint: .leading, endPoint: .trailing))
                            .frame(width: max(4, g.size.width * app.seconds / maxSec))
                    }.frame(height: 6)
                    Text(minutes(app.seconds)).font(.caption2).foregroundStyle(.white.opacity(0.55)).frame(width: 44, alignment: .trailing)
                }
            }
        }
    }

    private func part(_ name: String, _ v: Double?, _ hint: String) -> some View {
        HStack(spacing: 6) {
            Text(name).font(.caption.weight(.semibold)).foregroundStyle(.white.opacity(0.85)).frame(width: 66, alignment: .leading)
            GeometryReader { g in
                ZStack(alignment: .leading) {
                    Capsule().fill(.white.opacity(0.1))
                    Capsule().fill(Mystic.gold).frame(width: max(0, g.size.width * (v ?? 0) / 100))
                }
            }
            .frame(height: 5)
            Text(v.map { "\(Int($0))" } ?? "\u{2013}").font(.caption2).foregroundStyle(.white.opacity(0.6)).frame(width: 24, alignment: .trailing)
        }
        .help(hint)
    }

    private func hourLabel(_ h: Int) -> String {
        let hh = h % 24
        return "\(hh % 12 == 0 ? 12 : hh % 12)\(hh >= 12 ? "pm" : "am")"
    }

    private func stat(_ name: String, _ value: String) -> some View {
        HStack(spacing: 6) {
            Text(name).font(.caption).foregroundStyle(.white.opacity(0.6))
            Text(value).font(.system(.callout, design: .serif).weight(.semibold)).foregroundStyle(.white)
        }
    }

    private func minutes(_ s: Double) -> String {
        let m = Int(s / 60)
        return m >= 60 ? "\(m / 60)h \(m % 60)m" : "\(m) min"
    }

    // MARK: XP this week
    private func week(_ xp: [DayXP]) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            label("XP THIS WEEK")
            if xp.isEmpty {
                Text("Earn some XP and your week appears here.").font(.caption).foregroundStyle(.white.opacity(0.5)).padding(.vertical, 30)
            } else {
                Chart(xp) { d in
                    BarMark(x: .value("Day", d.date, unit: .day), y: .value("XP", d.amount))
                        .foregroundStyle(by: .value("World", d.world.title))
                        .cornerRadius(3)
                }
                .chartForegroundStyleScale(domain: worlds.all.map(\.name), range: worlds.all.map { World(id: $0.id).color })
                .chartXAxis { AxisMarks(values: .stride(by: .day)) { _ in AxisValueLabel(format: .dateTime.weekday(.narrow)).foregroundStyle(.white.opacity(0.6)) } }
                .chartYAxis { AxisMarks { _ in AxisGridLine().foregroundStyle(.white.opacity(0.08)); AxisValueLabel().foregroundStyle(.white.opacity(0.5)) } }
                .chartLegend(.hidden)
                .frame(height: 130)
            }
            let total = xp.reduce(0) { $0 + $1.amount }
            Text("\(total) XP in 7 days").font(.caption).foregroundStyle(.white.opacity(0.55))
        }
    }

    // MARK: 14-day wins
    private func strip(_ wins: [Int]) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            label("LAST 14 DAYS")
            HStack(spacing: 4) {
                ForEach(Array(wins.enumerated()), id: \.offset) { i, w in
                    RoundedRectangle(cornerRadius: 4)
                        .fill(w == 0 ? Color.white.opacity(0.08) : Mystic.gold.opacity(min(1, 0.3 + Double(w) * 0.18)))
                        .frame(height: 26)
                        .overlay(Text(w > 0 ? "\(w)" : "").font(.system(size: 9, weight: .bold)).foregroundStyle(.black.opacity(0.7)))
                        .accessibilityLabel("\(w) wins, \(14 - i - 1) days ago")
                }
            }
            HStack {
                Text("\(wins.reduce(0, +)) wins").font(.caption).foregroundStyle(.white.opacity(0.7))
                Spacer()
                Text("\(wins.filter { $0 > 0 }.count) active days of 14").font(.caption).foregroundStyle(.white.opacity(0.5))
            }
            Text("A quiet day is just an empty square. It never takes anything away.")
                .font(.system(.caption2, design: .serif)).italic().foregroundStyle(.white.opacity(0.4))
        }
    }
}
