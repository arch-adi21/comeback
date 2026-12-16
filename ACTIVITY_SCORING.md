# How Comeback judges your time (plain words)

Everything here runs on your Mac. Window titles are used to decide, then thrown away. Only app names, levels and seconds are saved.

## 1. Five levels (the same idea RescueTime uses)
| Level | Score | Examples |
|---|---|---|
| Deep work | 100 | Xcode, Terminal, VS Code, Figma, GitHub pull requests |
| Work | 75 | docs, Notion, Jira, Google Docs, cloud consoles, anything matching your task |
| Neutral | 50 | Slack, Teams chat, email, a browser page nobody recognises |
| Personal | 25 | WhatsApp, shopping, news, music |
| Distracting | 0 | Netflix, YouTube (not tutorials), Instagram, Reddit, X, games |

"Neutral" mostly means *not sorted yet*. Before it stays neutral, Comeback tries:
1. **Your rules** (the Teach button). The newest matching rule wins.
2. **Your task.** If the window title shares a word with the task you started ("smpp", "login", "ledger"), it counts as work for that task.
3. **Your worlds.** Words from your recent task titles in each world, plus built-ins like "atlas" or "orbit".
4. **Built-in knowledge**, with specific title patterns beating app names ("Pull Request · GitHub" in Safari is deep work even though Safari alone is neutral).
Distracting time is never rescued by a keyword. YouTube tutorials, lectures and walkthroughs count as neutral learning, not distraction.

Every judgement shows its reason in the Focus card. If it is wrong, press **Teach**.

## 2. Meetings (works with no mic or camera)
- An **online calendar event** (has a Teams/Zoom/Meet link) counts once the meeting app has been in front during that event, and stays a meeting until the event ends, because you may be muted and working. If you never join, it counts as normal time after 8 minutes.
- An **in-person event** counts as a meeting, unless you keep working actively through it for 3 minutes.
- An **unplanned call** is recognised from the call window's title (for example "Meeting with…" in Teams, "Zoom Meeting", "Meet - …") and lingers 3 minutes after the window leaves the front. This is a heuristic; titles differ between app versions.
- **Attended meetings count.** Time with evidence you were there (you joined the call, an unplanned call, or an in-person event you did not work through) counts as **Work** level in the Pulse, so a day of calls is not scored as an empty day. A booked online meeting you never joined is not attended and counts as normal time.
- Meetings never add **deep work** (they end a block, because attention lingers on the interrupted task afterwards: Leroy 2009, Leroy and Glomb 2018). No fixed "recovery time" is applied, since no study I found measures one.
- Double-booked time counts once (the app counts wall-clock seconds; Microsoft Viva Insights does the same).
- Nudges and reminders stay quiet during a meeting.
- The Meetings card shows time attended per meeting, the total today, and the **longest free stretch** left in 9:00-18:00. Fragmentation matters as much as total meeting hours, so that is the number worth protecting (this idea is from Reclaim's research, a vendor, so treat it as directional).
- **Optional extra (off by default):** use the microphone/camera on-off state. It never reads audio or video and needs no permission. It only keeps a started call alive and makes its end exact. A mic or camera alone never starts a call (dictation tools and virtual cameras would fool it).

## 3. The Focus score (0 to 100)
`score = 50% Pulse + 30% Depth + 20% Continuity`
- **Pulse:** the time-weighted average of the level scores. Idle time and meetings are left out.
- **Depth:** minutes inside uninterrupted work blocks of 20 minutes or more, against a 2 hour goal. A quick glance away (under 60 seconds) does not break a block. The 20 minutes comes from a common rule of thumb for fragmented work, and 2 hours is a goal, not a proven target.
- **Continuity:** app switches per hour. 60 an hour scores 0, none scores 100.
The score appears after about 5 minutes of data. The Insights panel shows all three parts, never just the total.

## 4. XP (so grinding does not pay)
- Only **productive time with evidence** earns focus XP: on your active task, or clearly inside a world's keywords. Neutral and distracting time earns nothing.
- 1 XP per focused minute, capped at 120 XP per world per day (boss tripling included).
- A finished 20+ minute deep block gives +10 XP, up to 3 a day.
- **Attended meetings:** 1 XP per 2 attended minutes, at most 45 XP a day (my choice: passive time pays half the focus rate and stops paying after about 90 minutes). It goes to the world named in the meeting title if you turned titles on and a world's name or keyword matches; otherwise to your Work world. Meeting XP never counts as a "win" for streaks.
- Starting a task is worth more than finishing it (10 vs 15 is the pattern for beginning), and a comeback after 2+ days away gives +50.

## 5. Your best hours
The app keeps an hourly profile for 14 days and shows your best two-hour window once there are 20 minutes of data in it.

## Known limits
- Without Accessibility access there are no window titles, so browser judgements fall back to "not sorted yet".
- Browser tabs are judged by the window title only, not the address.
- App switches are counted between apps, not between browser tabs.
