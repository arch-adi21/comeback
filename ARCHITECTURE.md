# How Comeback stays light and fast

The app holds 337 generated looks (231 worlds, 106 avatars), 50+ levels and years of history. The rule is simple:
**cost must depend on what is on screen, never on how much exists.**

## The six rules

1. **Pictures, not models.** Only one thing is ever live 3D: the Wanderer hero, and only while your pointer is on him (plus 2.5 s).
   Every other look is a 384 px WebP (about 34 KB per look, five stages). The scene is not even created when idle.
2. **Load what is visible, free what is not.** Picker thumbnails come from ImageIO (decoded at thumbnail size, not full size).
   All image caches are `NSCache` with cost limits (24 to 32 MB). Closing the Worlds window empties them and unloads the 3D model.
3. **History is a journal plus a snapshot.** Each XP award appends one ~100-byte line to `game.log`. `game.json` is a snapshot of
   the last 90 days plus running totals for everything older. The journal folds into the snapshot at launch and after 2000 lines.
   Nothing earned is ever dropped: old events become totals. A half-written last line (power cut) is ignored.
4. **Answers are kept, not recomputed.** Per-world XP, total XP, last activity, per-day win counts and today's focus XP are updated
   as events arrive. The streak, the 14-day and 7-day charts and the open-task list are cached until something changes.
5. **Indexed catalogs.** Look and world lookups are dictionaries (O(1)). Search runs once over pre-lowercased text.
   Catalogs are swapped in as one immutable snapshot, so readers never wait.
6. **Quiet in the background.** Timers carry tolerance so macOS can batch wake-ups. Activity sampling drops from every 5 s to every 30 s
   after 5 idle minutes (unless in a call). The orbit runs at 15 fps and only while the window is visible.
   Finished tasks older than 60 days move to `tasks-archive.json`.

## Measured (debug build, 70k-event / 5.4 MB history, 8k tasks, 1000 looks)

| What | Before | After |
|---|---|---|
| Open the XP file | 528 ms | **17 ms** (first open converts once: 213 ms) |
| XP file size | 5.4 MB | **0.68 MB** |
| Award XP (including saving) | 421 ms | **0.09 ms** |
| XP of a world / total / level progress | 10 to 14 ms | **under 0.001 ms** |
| Streak | 139 ms | **0.018 ms** |
| 14-day wins / 7-day XP charts | 386 / 337 ms | **0.03 / 0.04 ms** |
| Add or start a task (including saving) | 470 / 234 ms | **3.4 / 3.6 ms** (old finished tasks archived) |
| Open tasks / wins today | 5.6 / 126 ms | **0.001 / 0.002 ms** |
| Look by id | 1.2 ms | **0.001 ms** |
| Search 1000 looks | 5.9 ms | **0.7 ms** |

Real app (release build, fresh data, this Mac): Worlds window closed 0.1 to 0.6% CPU, about 195 to 235 MB resident (mostly
SwiftUI and RealityKit system frameworks); window open and pointer away 0.1 to 0.4% CPU. First 30 seconds after launch are busier
while the window is built.

## Meetings, alarms and smart counting (0.3 to 0.6)
All three are pure logic in `ComebackCore` (testable without a screen) with thin glue in the app target.
- **Meetings:** `SensorHub` reads today's events once a minute (start, end, call-link yes/no; titles only if opted in). `MeetingLogic.headsUp` picks meetings to announce; `MeetingFusion` decides "attended"; `MeetingLog` keeps seconds per meeting for 30 days; attended time scores as Work in the pulse and pays capped XP.
- **Alarms:** `AlarmLevel` (`!`, `!!`) lives on tasks and reminders. `ReminderEngine` fires them with per-level blocking rules; `AlarmCenter` (app) loops a synthesized buffer (`AlarmSounds`, generated in code), ramps volume, holds a full-screen window, raises and restores the system volume, and keeps the Mac awake while it rings. `AlarmSession` holds the volume ramp, limits and stop-word.
- **Smart counting:** `SmartCatalog` maps ~90 task types (630 phrases) to six `SmartKind` rules. `PresenceLog` stores only the last-input time and quiet stretches (10+ minutes); `SleepAssessor` classifies a stretch as sleep, nap or away; `SmartBrain.tick` turns each 5-second sample into spec updates, completions and questions; `SmartCenter` applies them. See SMART_TASKS.md.
- **Panel:** fixed-height tab area and a content-fitted task list (`FittedScroll`) so lists cannot collapse. `Comeback --snapshot-panel out.png [tab] [tasks]` renders the panel with sample data for layout checks (run it from the built `.app`).

## Guards
`Tests/ComebackCoreTests/PerfBench.swift` fails if opening history, awarding XP, reading totals, the streak, charts, task queries,
look lookup or search grow back past generous limits. `StorageTests.swift` proves migration, crash safety, compaction and that
caps, streaks and backups still behave.

## Adding more looks
Add a family file in `Art/src/families/`, render it, run `python3 -I Art/lib/merge_catalog.py` (quality gate), then `./build.sh`.
Cost to the app is about 34 KB of disk per look and nothing in memory until it is shown.
