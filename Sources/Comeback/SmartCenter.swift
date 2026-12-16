import SwiftUI
import ComebackCore

/// Applies what the SmartBrain decides (counting sleep, study and so on) to your tasks, and holds the questions it wants answered.
final class SmartCenter: ObservableObject {
    static let shared = SmartCenter()
    @Published private(set) var pending: [SmartPending] = []
    var store: TaskStore?
    var brain: SmartBrain?

    func apply(_ out: SmartOutput) {
        guard let store = store, !out.isEmpty else { return }
        for (id, spec) in out.specUpdates { store.updateSmartProgress(id, spec) }
        for id in out.complete { store.complete(id) }
        for p in out.pending {
            pending.removeAll { $0.taskID == p.taskID && ($0.kind == p.kind || $0.kind == .undoAuto) }
            pending.append(p)
        }
    }

    func confirm(_ p: SmartPending) {
        guard let store = store, let brain = brain else { return }
        if let r = brain.confirmed(p, tasks: store.tasks) {
            store.setSmart(p.taskID, r.spec)
            if r.complete { store.complete(p.taskID) }
        }
        dismiss(p)
    }
    func adjust(_ p: SmartPending, minutes delta: Int) {
        guard let i = pending.firstIndex(of: p) else { return }
        pending[i].minutes = max(10, pending[i].minutes + delta)
    }
    func undo(_ p: SmartPending) { store?.undoAutoCount(p.taskID); dismiss(p) }
    func dismiss(_ p: SmartPending) { pending.removeAll { $0.id == p.id } }
    /// A task finished by hand no longer needs a question.
    func taskGone(_ id: UUID) { pending.removeAll { $0.taskID == id && $0.kind != .undoAuto } }
}

/// The questions and notes Comeback has for you, at the top of the panel.
struct SmartCard: View {
    @ObservedObject var center = SmartCenter.shared
    @EnvironmentObject var store: TaskStore

    /// Questions about tasks you have since finished by hand are dropped; notes about auto-counted tasks stay.
    private var visible: [SmartPending] {
        center.pending.filter { p in p.kind == .undoAuto || store.tasks.first { $0.id == p.taskID }.map { !$0.isDone } ?? false }
    }

    var body: some View {
        if !visible.isEmpty {
            VStack(alignment: .leading, spacing: 8) {
                ForEach(visible.prefix(3)) { p in row(p) }
            }
        }
    }

    private func row(_ p: SmartPending) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(alignment: .firstTextBaseline) {
                Image(systemName: p.kind == .undoAuto ? "checkmark.circle.fill" : "questionmark.circle.fill")
                    .foregroundStyle(p.kind == .undoAuto ? Color.green : Color.accentColor)
                Text(p.title).font(.callout.weight(.semibold)).lineLimit(2)
                Spacer()
            }
            Text(p.detail).font(.caption).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
            HStack(spacing: 8) {
                if p.kind == .undoAuto {
                    Button("Not right, undo") { center.undo(p) }
                    Button("OK") { center.dismiss(p) }
                } else {
                    Button(p.kind == .sleepAsk ? "Yes, \(PopoverView.span(p.minutes))" : "Yes") { center.confirm(p) }.keyboardShortcut(.defaultAction)
                    if p.kind == .sleepAsk {
                        Button("\u{2212}30m") { center.adjust(p, minutes: -30) }
                        Button("+30m") { center.adjust(p, minutes: 30) }
                    }
                    Button("No") { center.dismiss(p) }
                }
            }
            .controlSize(.small)
        }
        .padding(10)
        .background(Color.accentColor.opacity(0.14), in: RoundedRectangle(cornerRadius: 12))
    }
}
