# How Comeback counts different kinds of tasks

Most to-do apps treat every task the same: you tap done. But "I slept", "I studied for 30 minutes" and "I called mum" leave different traces, so Comeback gives each common task its own counting rule. It reads only how long the keyboard and mouse have been idle and, if you turned Focus on, app names. Window titles are used for a moment to decide and thrown away. Nothing leaves your Mac. You can turn all of it off in the panel's Settings tab.

## The six rules
| Rule | Used for | Evidence | Who decides |
|---|---|---|---|
| **Sleep** | sleep, bedtime | the longest night stretch with no use of the Mac | Comeback counts it (6h+ and clearly at night); asks you if it is shorter |
| **Nap** | nap, siesta | a 25 to 150 minute afternoon stretch away | you confirm |
| **Focused time** | study, read, write, code, email, design, plan... | minutes in the right apps (or in a work-level app while the task is started), with no long gap in input | Comeback counts it when the target is reached |
| **Away, then confirm** | walk, gym, cook, laundry, meditate, hobbies... | you were away from the Mac 10+ minutes at a plausible hour | you confirm with one tap |
| **Count taps** | water, push-ups, stand up | you tap +1 | you |
| **My word** | call mum, pay rent, take pills | nothing to measure | you |

About 90 common task types (and 600+ phrases that select them) are built in, grouped like the US time-use survey categories: personal care, eating, household, caring, work, education, shopping and money, social and leisure, sports and exercise, religious and civic, travel. A task whose title matches gets its rule automatically, and the quick bar shows it while you type ("Study counts from 30 min in the right apps"). A title that matches nothing is a plain task; Comeback does not guess. Right-click any task, "How to count this", to choose a rule yourself; a rule you choose is never replaced.

## Sleep: how it knows, with the laptop on or off
Comeback records only when you last touched the Mac and the quiet stretches of 10+ minutes. A stretch looks the same whether the lid was closed, the Mac was asleep, it was shut down, or it stayed on and untouched, so all four cases work.
- It counts as sleep when 3+ hours of the stretch fall in 22:00 to 08:00 (high confidence at 5+ hours and 4+ hours at night). A day at the office with the lid shut is not sleep.
- A short wake-up under 25 minutes joins the two halves into one night.
- Say `/sleep` when you go to bed. People often read on their phone after closing the laptop, so your bedtime beats the last keypress. If it is later than your last use, sleep counts from then.
- A clear night is counted automatically and the card shows what it saw with an **undo**. A shorter or less clear night asks first ("Did you sleep? Yes, 7h 23m, -30m, +30m, No").
- Honest limit: it measures time away from the Mac, not sleep itself. Phone use in bed after you closed the laptop counts as sleep unless you use `/sleep`. A video left playing all night still looks like use of the Mac only if you touch it.

## Study and similar tasks
Time counts while you are in a matching app (Books, Preview, Anki, Notion, Obsidian, Xcode, Mail...) or a window whose title looks right (lecture, course, chapter, pull request...). Reading and lectures involve little typing, so they tolerate longer pauses (reading 7 minutes, lectures 15), but an absent user does not count. Sessions of 10+ minutes are remembered, and the "Counted" note says when you studied in more than one sitting.
Needs Focus to be on (it needs app names).

## What the research says (and does not)
- **Inactivity as a sleep proxy.** Screen-off patterns from a phone estimated sleep duration with about 7% average error against a smartwatch in one small study (14 people, up to 6 months; [Ciman and Wac, 2019](https://mhealth.jmir.org/2019/5/e11930)). Nothing I found validates it against clinical sleep tests, and I found no study for laptops. Treat the number as an estimate, which is why Comeback shows what it saw and lets you correct it.
- **Study length.** The 25 minute Pomodoro length is a convention; the research on it is thin and vendor-heavy. What has strong support is spacing practice over several sessions and retrieval practice over rereading (a 2020 meta-analysis found g = 0.74 for spaced retrieval, [Springer](https://link.springer.com/10.1007/s10648-020-09572-8)). So Comeback counts minutes in any session of 10+ minutes instead of forcing 25, and shows when you studied in several sittings. The 30 minute default target is my choice.
- **Plans work.** Tasks tied to a time and place ("implementation intentions") improve goal attainment with an effect around d = 0.65 across 94 tests ([Gollwitzer and Sheeran, 2006](https://cancercontrol.cancer.gov/brp/research/constructs/implementation-intentions)), which is why away-tasks only ask at plausible hours.
- **Task list.** The category structure follows the [US Bureau of Labor Statistics time-use lexicon](https://www.bls.gov/tus/lexicons/lexiconwex2025.pdf).
- **macOS signals.** Sleep and wake notifications are documented by Apple; the screen-lock notification is widely used but undocumented, so Comeback does not depend on it. I did not verify lid-closed detection and do not use it.
- **Not found.** I found no independent evidence on how accurate self-report versus automatic habit tracking is, so the "you confirm" rule is a design choice, not a research result.

## Not built yet
- "Limit" tasks (for example "no social media today", judged from distracting time).
- Reading calendar events for appointments as proof (for example doctor, haircut).
- Health data (Apple Health, watch) is not available to this app, so exercise and sleep never use it.
