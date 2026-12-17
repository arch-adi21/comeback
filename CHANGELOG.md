# Changelog

## 0.6.1
- Fixed: Sleep and Nap tasks no longer show a "Started" label or the "work on it for 2 minutes" line, which made no sense for sleep.

## 0.6.0
- Smart counting: about 90 common task types (600+ phrases) each get their own rule. Sleep is counted from a night-time stretch with no use of the Mac, whether the laptop was open, closed or off; study, reading, writing and coding from minutes in the right apps; walks, gym and chores from time away plus one tap; water and push-ups from +1 taps.
- `/sleep` marks bedtime for a more exact start. A clear night is counted automatically with an undo; a shorter one asks first.
- Panel redesign: tabs for Meetings, Reminders, Focus and Settings; wider, larger text, fixed-height areas.
- SMART_TASKS.md explains each rule, the research behind it and its limits.

## 0.5.0
- Loud (`!`) and relentless (`!!`) alarms for the things you must not miss, such as waking up. Add the marker to a task or reminder, use the bell button next to the quick bar, or right-click a task.
- Alarms loop a noise and take over the screen until you stop them. Relentless ones climb in volume, ring through meetings, return to the front, and ask you to type a word to stop.
- Eleven noises to choose from (smoke detector, klaxon, siren, bedside beeper, buzzer, alarm bells, foghorn and four Mac sounds), with a play button for each, plus settings for snooze, auto-stop, volume climb and ring volume.
- The Mac's volume is raised while an alarm rings and put back afterwards (can be turned off). The Mac is kept awake while it rings; a sleeping Mac cannot ring.
- README: how to connect Google, Outlook and work calendars.

## 0.4.0
- Attended meetings now count: time with evidence you were there counts as Work in the focus score (never as deep work), and pays XP (1 per 2 minutes, up to 45 a day, into the matching world or your Work world).
- Meetings you booked but never joined are not counted as attended.
- Meetings card shows time attended per meeting, total today, meetings attended, and the longest free stretch left in the working day.
- Insights shows minutes attended in meetings. Double-booked time counts once.
- Scoring rules and sources are in ACTIVITY_SCORING.md.

## 0.3.0
- Meetings card in the menu-bar panel: today's meetings with times, call-link icon and "now / in 12 min".
- Optional "Meeting in 5 min" notification, once per meeting. Needs only the Calendar permission; can be switched off.
- Meeting titles stay unread unless you turn on "Show meeting titles" (never saved to disk).
- Wider menu-bar panel (440 px) and a task list that no longer collapses.

## 0.2.0
- 337 original CC0 looks (231 worlds, 106 hero avatars), 50+ levels with five visual stages and ranks.
- Worlds window: orbiting worlds, journey, insights, hero and world pickers, add/edit/archive worlds.
- Guided first-run tour and a permission setup card (everything optional).
- Fast storage: journal plus snapshot, cached queries, bounded image caches, 3D hero only while hovered.
- Smarter focus scoring, optional meeting detection, backup and restore.
- App icon, Dock presence while the window is open, disk image for sharing.

Builds are signed with a local certificate, not an Apple Developer ID: right-click the app, choose Open, then Open again, once.
