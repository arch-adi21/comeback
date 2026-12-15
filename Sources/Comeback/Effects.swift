import SwiftUI

/// Tiny glints that drift upward. Drawn in one Canvas at 20 fps; off when Reduce Motion is on.
struct SparkleField: View {
    let color: Color
    var count = 24
    var body: some View {
        if Mystic.reduceMotion { Color.clear.allowsHitTesting(false) }
        else {
            TimelineView(.periodic(from: .now, by: 1.0 / 20.0)) { ctx in
                Canvas { c, size in
                    let t = ctx.date.timeIntervalSinceReferenceDate
                    for i in 0..<count {
                        let k = Double(i)
                        let p = (t * (0.07 + k.truncatingRemainder(dividingBy: 4) * 0.03) + k * 0.173).truncatingRemainder(dividingBy: 1)
                        let x = size.width * (0.08 + 0.84 * (k * 0.381).truncatingRemainder(dividingBy: 1)) + sin(t * 0.9 + k) * 9
                        let y = size.height * (1.0 - p)
                        let r = 1.2 + k.truncatingRemainder(dividingBy: 3) * 0.9
                        var g = c
                        g.opacity = sin(.pi * p) * 0.9
                        g.fill(Path(ellipseIn: CGRect(x: x - r * 2.4, y: y - r * 2.4, width: r * 4.8, height: r * 4.8)), with: .color(color.opacity(0.25)))
                        g.fill(Path(ellipseIn: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)), with: .color(i % 3 == 0 ? Mystic.gold : color))
                    }
                }
            }
            .allowsHitTesting(false)
        }
    }
}

/// The level-up burst: gold diamonds and runes fly outward and fall. Lives for under two seconds, then draws nothing.
struct ConfettiBurst: View {
    let start: Date
    let color: Color
    private static let runes = Array("\u{16A0}\u{16A2}\u{16A6}\u{16B1}\u{16B7}\u{16C7}\u{16CA}")

    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0 / 30.0)) { ctx in
            Canvas { c, size in
                let age = ctx.date.timeIntervalSince(start)
                guard age >= 0, age < 1.8 else { return }
                for i in 0..<48 {
                    let k = Double(i)
                    let angle = k * 2.399963
                    let speed = 140 + k.truncatingRemainder(dividingBy: 7) * 38
                    let x = size.width / 2 + cos(angle) * speed * age
                    let y = size.height * 0.45 + sin(angle) * speed * age + 240 * age * age
                    var g = c
                    g.opacity = max(0, 1 - age / 1.8)
                    if i % 5 == 0 {
                        g.draw(Text(String(Self.runes[i % Self.runes.count])).font(.custom("Apple Symbols", size: 20)).foregroundColor(Mystic.gold),
                               at: CGPoint(x: x, y: y))
                    } else {
                        let r = 2.5 + k.truncatingRemainder(dividingBy: 3)
                        g.fill(Path(roundedRect: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2), cornerRadius: 1),
                               with: .color(i % 2 == 0 ? Mystic.gold : color))
                    }
                }
            }
        }
        .allowsHitTesting(false)
    }
}
