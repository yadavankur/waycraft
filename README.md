<p align="center"><img src="brand/banner.svg" alt="Build with A·I. Automate what I decide." width="100%"></p>

# Waycraft

<img src="web/icon-240.jpg" alt="" width="72" align="right">

An offline trip app for Android and the web. **You plan the trip with any AI chat; Waycraft shows it**, day by day: when to leave, how to get there, what's booked, door codes, a diet card to show staff, and emergency numbers.

No account, no server, and no AI inside the app. Each trip is one JSON file that stays on your own phone and never goes into this repo.

[![Build with A·I](brand/badge.svg)](docs/PROMPT.md)

## Plan a trip with A·I

1. Copy the prompt from the project's GitHub Pages site (the root of the site), or from [`docs/PROMPT.md`](docs/PROMPT.md) followed by [`docs/TRIP_FORMAT.md`](docs/TRIP_FORMAT.md).
2. Paste it into any AI chat: ChatGPT, Gemini, Claude, or a local model. Answer its questions, agree the plan day by day. It writes the file only when you say so.
3. Save the JSON it gives you, and open it in Waycraft.
4. If anything is wrong, the app lists each problem with its location (`days[2].stops[1]: "time" should be HH:MM`). Paste the list back to the AI.

The format is documented for AIs as much as for people. Change the doc, and every AI that reads it is up to date, with no app update.

| File | What it is |
|---|---|
| [`docs/TRIP_FORMAT.md`](docs/TRIP_FORMAT.md) | Every field, with examples |
| [`docs/trip.schema.json`](docs/trip.schema.json) | JSON Schema (2020-12) |
| [`docs/update.schema.json`](docs/update.schema.json) | Schema for update files: one day, the bookings, the packing list |
| [`docs/PROMPT.md`](docs/PROMPT.md) | The prompt: interview, plan, then the file |
| [`trips/sample-trip.json`](trips/sample-trip.json) | A complete made-up trip: Don Quixote and Sancho Panza in modern Barcelona |

## What the app does

- **Day plan** in morning / afternoon / evening sections, with a "Leave at …" row before each stop (travel time plus spare time), step-by-step routes, and the next stop highlighted.
- **Filters** for Travel, Food and Booked. They squash the other stops to thin lines and never remove them, so the now line and the next stop always stay in view.
- **Closing times** on each card, for that date. They turn red when you'd arrive with less than an hour left.
- **If you miss it**: a stop can carry a second chance on another day, and one tap moves it there.
- **Running late**: tap Done or +20 on the stop you're at and the day works itself out again. Stops slide, booked ones don't, and when something won't fit you choose what gives.
- **I'm here**: one tap when you arrive. It closes the stop before, so a forgotten Done doesn't matter.
- **Decide on the spot**: a choice can wait until you reach the place where the paths split. The card shows what each way brings and when you'd be home.
- **Swap**: trade two stops that are still ahead. Swaps that miss a booking or arrive after closing aren't offered.
- **Tickets**: say reserved or unreserved and type in the train and seats. The card shows when to get off, and the day is timed from that train.
- **Leg by leg**: a trip with changes is ticked off one train at a time, with a countdown to where you get off. The countdown starts when the train pulls out (GPS if you have it on, or one tap), not when you board.
- **Bonus time**: when you're early, stay longer, move the rest of the day up, or do something small nearby. Opening hours, bookings and sunsets hold their place.
- **How far is it**: straight-line distance to the next stop from the phone's GPS, offline. Off until you switch it on, and your position never leaves the phone.
- **Your own notes** on anything: a gate, a seat, a reminder. Tap a card to write one, long-press to read it.
- **Pack + Shop**: what to pack, what to buy there, what to have ready before landing. Add your own items; ticked ones shrink to one line.
- **Rain**: the day's chance of rain, and a ☔ button that swaps outdoor stops for a wet-weather plan. Booked stops stay.
- **Search** across the plan, bookings, food, packing, notes and local names, offline.
- **Choices** for part of a day, skipping stops on the go (the time is handed back as free time), and Story mode for just the highlights.
- **Bookings** with book-ahead items flagged, timed slots with a clock badge, flights, and stays with door codes and check-in steps.
- **Show-a-local cards**: place names and stations in the local script, "ask the way" and check-in phrases, plus a diet card for restaurant staff.
- **SOS**: emergency numbers by country and date, help lines and your own contacts, tap to call.
- Three text sizes, a high-contrast mode, and a three-column desktop layout.
- **Updates and partial export**: export the whole trip, one day, the bookings or the packing list. Open an update file and only that part changes; your ticks and choices stay.
- **Launch screen** when no trip is loaded, or once a trip is over: Build with A·I, Load JSON, Paste JSON, and Previous trip.

### What the Android app adds
- 🔔 **Reminders**: "leave in 10 min", wake-up alerts, and 15 min before timed slots. They follow your choices and skips, use each day's time zone, and survive restarts.
- 🏠 **Home-screen widget**: the next stop, when to leave, what's after it, and tomorrow's wake-up time once the day is done.
- ⏰ Puts tonight's wake-up into the phone's Clock app.
- 🔆 Full brightness while a show card or SOS is open. 🔊 Reads phrases aloud in the local language.
- 📂 Opens trip files shared from messages, e-mail or Files.

## Repo layout

```
web/       the app (one HTML page) and the project page; build_web.py → web/dist/
docs/      the trip format, schema and prompt (published with the page)
brand/     the A·I mark, badge and banner (make_brand.py)
android/   Kotlin shell around the web app: reminders, widget, alarms, text-to-speech
tools/     pack_trip.py (reading aids + checks), privacy_check.py (+ pre-commit hook)
trips/     your trips live here locally (git-ignored); only the sample is committed
```

## Building

- **Web:** `python3 web/build_web.py` writes `web/dist/`: the project page at the root and the app under `app/`. Pushing to `main` publishes it with GitHub Pages (Settings → Pages → Source: GitHub Actions).
- **Android:** pushing to `main` builds the APK in GitHub Actions and publishes it as the [latest release](../../releases/latest), with `waycraft.apk` attached. `waycraft-beta.apk` is a second app that installs next to it, with a new look on trial (`web/beta/`); it sends no reminders of its own. Builds are signed with a shared dev key (`android/app/dev.keystore`) so each one installs over the last. It's public on purpose: fine for sideloading, not for publishing. To use your own key, add the secrets `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`.
- **Reading aids** (romaji and hiragana for Japanese, pinyin for Chinese): `pip install -r tools/requirements.txt`, then `python3 tools/pack_trip.py trips/my-trip.json`. Optional; a trip works without them.
- **One private file** with a trip baked in: `python3 web/build_web.py --embed trips/x.packed.json --out x-private.html`. Never commit it.

## Privacy rules

- The app contacts one address, `api.open-meteo.com`, for the rain forecast, and only if the trip file has a location. It sends that location rounded to about 10 km. The Android app blocks everything else.
- `.gitignore` keeps everything in `trips/` (except the sample) and private builds out of git.
- `tools/privacy_check.py` reads your private trips and fails if any booking reference, code, phone number, name or address from them appears in a file git would commit. Install the hook once: `cp tools/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit`.

---

<p align="center"><b><span>A</span>utomate what <i>I</i> decide.</b></p>
