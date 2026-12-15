import SwiftUI
import AppKit
import ImageIO
import ComebackCore

/// Small pictures for the picker. Decoded at the size they are shown, in a cache with a fixed memory budget,
/// so a catalog of any size never costs more than a few megabytes.
enum Thumbs {
    private static let cache: NSCache<NSString, NSImage> = {
        let c = NSCache<NSString, NSImage>(); c.totalCostLimit = 24 * 1024 * 1024; c.countLimit = 600; return c
    }()

    static func image(_ lookID: String, stage: Int, maxPixel: Int = 160) -> NSImage? {
        let key = "\(lookID)|\(stage)|\(maxPixel)" as NSString
        if let c = cache.object(forKey: key) { return c }
        guard let url = fileURL(lookID, stage) else { return nil }
        let opts: [CFString: Any] = [kCGImageSourceCreateThumbnailFromImageAlways: true, kCGImageSourceCreateThumbnailWithTransform: true,
                                     kCGImageSourceThumbnailMaxPixelSize: maxPixel]
        guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
              let cg = CGImageSourceCreateThumbnailAtIndex(src, 0, opts as CFDictionary) else { return nil }
        let img = NSImage(cgImage: cg, size: NSSize(width: cg.width, height: cg.height))
        cache.setObject(img, forKey: key, cost: cg.width * cg.height * 4)
        return img
    }

    static func fileURL(_ id: String, _ stage: Int) -> URL? {
        let st = min(max(stage, 1), 5)
        if id.hasPrefix("legacy/") {
            let n = String(id.dropFirst("legacy/".count))
            return Bundle.main.url(forResource: "\(n == "hero" ? "hero" : "monument_\(n)")_t\(st)", withExtension: "png", subdirectory: "Previews")
        }
        return Bundle.main.url(forResource: "\(id)_s\(st)", withExtension: "webp", subdirectory: "Looks")
    }

    static func purge() { cache.removeAllObjects() }
}

struct LookThumb: View {
    let lookID: String
    var stage = 3
    var size: CGFloat = 64
    var body: some View {
        if let img = Thumbs.image(lookID, stage: stage, maxPixel: Int(size * 2)) {
            Image(nsImage: img).resizable().scaledToFit().frame(width: size, height: size)
        } else {
            Image(systemName: "diamond.fill").foregroundStyle(.white.opacity(0.25)).frame(width: size, height: size)
        }
    }
}

final class PickerState: ObservableObject {
    @Published var text = ""
    @Published var family: String?
    @Published var shown: [LookEntry] = []
    private let kind: String
    init(kind: String) { self.kind = kind; refresh() }
    func refresh() { shown = LookCatalog.shared.search(kind: kind, family: family, text: text) }
}

/// Pick one of hundreds of looks: search, filter by family, or press Surprise me.
struct LookPickerView: View {
    let kind: String                       // "world" or "avatar"
    @Binding var selection: String
    var usedByOthers: Set<String> = []
    @StateObject private var state: PickerState

    init(kind: String, selection: Binding<String>, usedByOthers: Set<String> = []) {
        self.kind = kind; _selection = selection; self.usedByOthers = usedByOthers
        _state = StateObject(wrappedValue: PickerState(kind: kind))
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 8) {
                TextField("Search looks", text: $state.text).textFieldStyle(.roundedBorder)
                    .onChange(of: state.text) { _, _ in state.refresh() }
                Picker("", selection: $state.family) {
                    Text("All").tag(String?.none)
                    ForEach(families, id: \.self) { Text($0.capitalized).tag(String?.some($0)) }
                }
                .labelsHidden().frame(width: 120)
                .onChange(of: state.family) { _, _ in state.refresh() }
                Button("Surprise me") { surprise() }.controlSize(.small)
            }
            ScrollView {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 70), spacing: 6)], spacing: 6) {
                    ForEach(state.shown) { e in cell(e) }
                }
                .padding(2)
            }
            .frame(height: 236)
            .background(.black.opacity(0.25), in: RoundedRectangle(cornerRadius: 10))
            if let e = LookCatalog.shared.entry(selection) {
                Text("\(e.name)  \u{00B7}  \(e.family.capitalized)").font(.system(.caption, design: .serif)).foregroundStyle(.white.opacity(0.7))
            }
            Text("\(state.shown.count) looks").font(.system(size: 10)).foregroundStyle(.white.opacity(0.4))
        }
    }

    private var families: [String] {
        LookCatalog.shared.all.filter { $0.kind == kind }.map(\.family).reduce(into: [String]()) { if !$0.contains($1) { $0.append($1) } }
    }

    private func cell(_ e: LookEntry) -> some View {
        let on = e.id == selection
        return Button { selection = e.id } label: {
            LookThumb(lookID: e.id, stage: 3, size: 62)
                .padding(3)
                .background(RoundedRectangle(cornerRadius: 8).fill(.black.opacity(on ? 0.6 : 0.25)))
                .overlay(RoundedRectangle(cornerRadius: 8).strokeBorder(on ? Mystic.gold : Mystic.gold.opacity(0.1), lineWidth: on ? 1.6 : 1))
                .overlay(alignment: .topTrailing) {
                    if usedByOthers.contains(e.id) { Circle().fill(.orange).frame(width: 7, height: 7).padding(4).help("Another world uses this look") }
                }
        }
        .buttonStyle(.plain)
        .help(e.name)
    }

    private func surprise() {
        var g = SystemRandomNumberGenerator()
        let pool = LookCatalog.shared.search(kind: kind, family: state.family, text: state.text).filter { !usedByOthers.contains($0.id) && $0.id != selection }
        if let pick = pool.randomElement(using: &g) { selection = pick.id }
    }
}
