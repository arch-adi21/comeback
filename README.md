# Comeback

A to-do app for Mac that lives in your menu bar and never punishes you for a missed day.
You add tasks in one line, your **worlds** (the parts of your life you care about) grow a 3D monument as you do real work,
and a friendly hero levels up with you. Nothing ever shrinks.

Free and open source (code: MIT, all art: CC0). No account, no network, no tracking.

**At a glance**
- One-line quick add with `#world`, `@when`, `/action` and `!` alarms.
- Worlds window with a 3D hero and monuments, 337 looks, levels and ranks.
- Meetings in the menu-bar panel: list, 5-minute heads-up, and attended time that counts toward your focus score and XP.
- Loud and relentless alarms for what you must not miss, with a choice of noises.
- Smart counting: sleep, study and about 90 common tasks each get their own rule ([how it works](SMART_TASKS.md)).
- Optional focus tracking that stays on your Mac ([how it scores](ACTIVITY_SCORING.md)).

## Download
**Latest: [Comeback 0.6.1](https://github.com/arch-adi21/comeback/releases/latest)**

| Version | Files | Notes |
|---|---|---|
| [0.6.1](https://github.com/arch-adi21/comeback/releases/tag/v0.6.1) | `Comeback-0.6.1.dmg`, `Comeback-0.6.1.zip`, `SHA256SUMS-0.6.1.txt` | Current. macOS 15 or newer. |
| [0.6.0](https://github.com/arch-adi21/comeback/releases/tag/v0.6.0) | `Comeback-0.6.0.dmg`, `Comeback-0.6.0.zip`, `SHA256SUMS-0.6.0.txt` | Previous. |
| [0.5.0](https://github.com/arch-adi21/comeback/releases/tag/v0.5.0) | `Comeback-0.5.0.dmg`, `Comeback-0.5.0.zip`, `SHA256SUMS-0.5.0.txt` | Previous. |
| [0.4.0](https://github.com/arch-adi21/comeback/releases/tag/v0.4.0) | `Comeback-0.4.0.dmg`, `Comeback-0.4.0.zip`, `SHA256SUMS-0.4.0.txt` | Previous. macOS 15 or newer. |
| [0.3.0](https://github.com/arch-adi21/comeback/releases/tag/v0.3.0) | `Comeback-0.3.0.dmg`, `Comeback-0.3.0.zip`, `SHA256SUMS-0.3.0.txt` | Previous. macOS 15 or newer. |
| [0.2.0](https://github.com/arch-adi21/comeback/releases/tag/v0.2.0) | `Comeback-0.2.0.dmg`, `Comeback-0.2.0.zip`, `SHA256SUMS-0.2.0.txt` | Previous. |

All releases: https://github.com/arch-adi21/comeback/releases . Verify a download with `shasum -a 256 -c SHA256SUMS-0.6.1.txt`. See `CHANGELOG.md` for what changed.

## Install
1. Open `Comeback.dmg` (or unzip `Comeback.zip`) and drag **Comeback** into **Applications**.
2. The first time, **right-click Comeback, choose Open**, then Open again. (This build is signed by its author, not by Apple, so macOS asks once. You can also run `xattr -dr com.apple.quarantine /Applications/Comeback.app`.)
3. Look for the **bolt** in your menu bar. Requires macOS 15 or newer.
4. On first launch a **Set up Comeback** card offers each permission (Notifications, Calendar, Wi-Fi name, Accessibility, open at login) with the reason beside it. Everything is optional; allow all in one click, or skip and change your mind later in Settings.

## Getting started (first-time guide)
**1. Install.** Open `Comeback.dmg`, drag Comeback onto Applications. The first time: right-click the app, choose **Open**, then **Open** again (macOS asks once for apps not from the App Store). Needs macOS 15 or newer.

**2. Take the tour.** The Worlds window opens by itself with a six-step guided tour: how to add a task, what worlds are, how your hero levels up, what focus tracking does, and where everything lives. There is a real box to try your first task in. Skip any time; Settings (gear) has "Take the guided tour again".

**3. Choose your permissions.** A "Set up Comeback" card follows. Each permission has its reason beside it, a status that turns green, and an Allow button, or one button for all. Every one is optional:

| Permission | What it is for | If you skip it |
|---|---|---|
| Notifications | Gentle reminders for due tasks | No reminders pop up |
| Calendar | Meeting times only, so it stays quiet in calls | It cannot see meetings |
| Location | Reads the Wi-Fi name to tell office from home | No office or home awareness |
| Accessibility | Reads the window title to tell work from distraction | Judged by app name only |
| Open at login | Starts quietly in the menu bar | You open it yourself |

Microphone and camera are never requested. After allowing Accessibility, macOS may need Comeback restarted once: quit it from the menu bar bolt and open it again.

**4. Add your first task.** Click the **bolt** in the menu bar (top right), type `write report #work @tomorrow 5pm`, press Return. Starting it earns XP, finishing earns more.

**5. Make it yours.** Press **Worlds** to see your hero and worlds. Press the **+** card to add a world; open the gear to name and choose your hero.

**Something not working?**
- *"Comeback can't be opened":* right-click the app, Open, Open.
- *No bolt in the menu bar:* open Comeback from Applications; on a notch Mac a crowded menu bar can hide it, so quit a few menu bar apps.
- *Focus card says tracking is off or titles are missing:* System Settings, Privacy & Security, Accessibility, switch Comeback on, then restart it.
- *Start fresh:* quit Comeback and delete `~/Library/Application Support/Comeback`. Your data lives only there. Settings has Backup and Restore.
- *Uninstall:* turn off Open at login in the tour card or Settings, then drag Comeback to the Trash.

## Connect your calendars (Google, Outlook, work accounts)

Comeback reads meetings from the **Calendar app that comes with your Mac**, through the permission above. So any calendar that shows up in Apple Calendar shows up in Comeback. It does not need to be open: macOS keeps the calendars in sync in the background. Comeback does not log in to Google or Microsoft itself and never sees your password.

**Add an account (about two minutes):**
1. Open **System Settings**, then **Internet Accounts**, then **Add Account**.
2. Pick your provider and sign in:
   - **Google** (Gmail or Google Workspace): choose Google and sign in in the window that opens.
   - **Outlook.com, Microsoft 365 or a work Exchange account**: choose **Microsoft Exchange** and enter your work email. If your company uses single sign-on, a Microsoft sign-in page opens.
   - **iCloud**: choose iCloud and turn Calendars on.
   - **Anything else** that speaks CalDAV (Fastmail, Nextcloud and similar): choose **Other**, then **CalDAV account**.
3. On the next screen, switch **Calendars** on (you can leave Mail, Contacts and the rest off), then press Done.
4. Open the **Calendar** app once and check that your meetings appear. Tick the calendars you want in its sidebar.
5. Open the Comeback menu bar panel. Within a minute the **Meetings** card lists today's meetings. If it says "needs calendar", press **Allow calendar access** there.

**If your workplace blocks adding the account** (some companies do, through admin policy): ask your IT team to allow it, or use a read-only link instead. In Outlook on the web, publish your calendar and copy the **ICS link**; in Google Calendar, copy the **secret address in iCal format** from the calendar's settings. Then in the Calendar app choose **File, New Calendar Subscription**, paste the link and set **Auto-refresh** to every 5 or 15 minutes. Treat that link like a password: anyone with it can read your calendar. Some companies turn publishing off.

**Good to know:**
- Comeback reads only start time, end time and whether an event has a Teams, Zoom, Meet or Webex link (it looks in the event's link, location and notes). Titles are read only if you turn on **Show meeting titles**, and are never saved.
- All-day events are ignored.
- A meeting you have declined still appears for now, because Comeback does not check your reply status yet.
- Subscribed (link) calendars update only as often as their refresh setting, so a brand-new meeting can show up late.
- If a meeting is missing in Comeback, first check that it appears in the Calendar app. If it is not there, the problem is the account sync, not Comeback.

## Smarter counting: sleep, study and about 90 other common tasks

Comeback does not just wait for you to tap done. Common tasks get their own rule: **sleep** is counted from the night stretch you did not use the Mac (laptop open, closed or off), **study, reading, writing and coding** from minutes in the right apps, **walks, gym and chores** from time away plus one tap to confirm, **water and push-ups** from +1 taps, and things only you can know (call mum, pay rent) stay your word. Type `/sleep` when you go to bed for a more exact start. Right-click any task, **How to count this**, to pick a rule. Everything is computed on your Mac from idle time and app names, and can be switched off in the panel's Settings tab. How each rule works, the research behind it and its limits are in [SMART_TASKS.md](SMART_TASKS.md).

## Loud alarms for what you must not miss

Normal reminders are gentle on purpose. For the few things that must not slip (waking up, a payment, a flight), add an alarm:
- Type `!` (loud) or `!!` (relentless) after the task: `wake up @7am /every day !!`. It needs a time.
- Or click the **bell** next to the quick bar before you press Return. Each click cycles Normal, Loud, Relentless. Right-click a task, or click the bell on a reminder, to change it later.

An alarm loops the noise you chose and takes over the screen until you stop it. **Loud** waits during calendar meetings. **Relentless** rings through them, starts quiet and climbs to full volume, keeps returning to the front, and asks you to type a word to stop it (3 snoozes at most). Every alarm stops by itself after 10 minutes and leaves a "Missed alarm" notification.

Pick the noise and tune snooze, climb time and volume in **Settings, ALARMS** (each noise has a play button; "Test" buttons run a 15 second alarm). While it rings, Comeback raises the Mac's volume and puts it back afterwards. You can turn that off.

Limits: the Mac must be awake and Comeback running; a sleeping Mac cannot ring, so for an early wake-up keep it plugged in and awake. Focus modes silence notifications, not this alarm.

## First minute
- Click the bolt. Type a task and press Return. Try: `write report #work @tomorrow 5pm`
- `#` picks a world, `@` sets when or where (`@mon`, `@in 2h`, `@office`), `/` runs an action (`/water`, `/every day`, `/done`, `/world Fitness`). Press Tab to complete.
- Press **Worlds** to open the big window: your hero in the middle, your worlds around him. Click a world to see its tiers and tasks, or the pencil to edit it.
- Press the **+** card to add a world. Give it a name and a look. That is all.

## Worlds, simply
- **Create:** the + card, or type `/world Fitness` in the bar.
- **Edit:** open a world, press the pencil. Change its name, look, # names and keywords.
- **Remove:** in the edit form. Its open tasks move to a world you choose, its XP stays in your total, and you can restore it in Settings. Nothing is ever lost.
- Up to 8 worlds. Tasks with no `#world` go to Life (or your first world).

## What it watches (only if you turn Focus sensing on)
Comeback can judge how your time is going: which app is in front, whether you are in a meeting, and which Wi-Fi network you are on (to tell office from home).
It asks for **Accessibility** (to read window titles), **Calendar** (meeting start and end times, and whether an event has a call link) and **Location** (only to read the Wi-Fi name).
Window titles are used to decide, then thrown away. Only app names, levels and seconds are saved. Nothing leaves your Mac. There is no account and no network use.
Microphone and camera activity is an optional extra, off by default, and it only reads on or off, never audio or video.
How the scoring works, in plain words: see `ACTIVITY_SCORING.md`.

## Your data
Everything is a handful of small files in `~/Library/Application Support/Comeback`. In **Settings** (the gear in the Worlds window) you can back up to any folder, restore, and open that folder. Restoring keeps a safety copy first.

## Build it yourself
Needs Xcode 26 or newer (for the 3D and the toolchain).
```
./build.sh     # builds build/Comeback.app
./package.sh   # builds and zips it into dist/Comeback.zip
```
The 3D models are made in Blender by scripts in `Art/` (`Art/build_asset.sh <name>`). The finished models are included.

## Honest limits
- Window titles need Accessibility access; without it, browser time cannot be sorted and shows as "not sorted yet".
- Browser tabs are judged by the window title, not the web address.
- Meetings you declined in your calendar are not filtered out yet.
- Call detection from window titles is a best effort; titles differ between app versions. You can teach Comeback what is wrong.
- Reminders only fire while the Mac is awake and Comeback is running. It is not an alarm clock.
- This build is not notarized, so macOS asks once when you open it.

## Build from source
You need macOS 15+, Xcode 26+ and (only to regenerate art) Blender, ImageMagick and `cwebp`.
```
./build.sh        # builds build/Comeback.app (signs with a local identity if you have one, ad hoc otherwise)
./package.sh      # also makes dist/Comeback.dmg and dist/Comeback.zip
swift test        # unit tests and speed guards
```
The art is generated by scripts in `Art/` (see `Art/STYLE_BIBLE.md`); the finished pictures and models are committed, so you do not need Blender to build.
Speed and memory rules: `ARCHITECTURE.md`. Scoring: `ACTIVITY_SCORING.md`.

## Contributing
Issues and pull requests are welcome. Keep it light, quiet and kind. New looks go through `Art/lib/merge_catalog.py` (the quality gate).

## License
Code: MIT (`LICENSE`). Art: CC0 (`ART_LICENSE.md`).
