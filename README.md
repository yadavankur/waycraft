# Waycraft

A phone-first, offline trip companion. **The app is generic; every trip is a JSON file that stays on your own devices and never goes into this repo.** One app, any destination.

The repo ships one made-up example, so you can see every feature without any real data: Don Quixote and Sancho Panza spend three days in modern Barcelona (`trips/sample-trip.json`).

```
web/       the app (one HTML page); build_web.py → web/dist/ (safe to publish)
android/   Kotlin shell: shows the web app and adds what browsers can't do
tools/     pack_trip.py (adds reading aids + validates), privacy_check.py (+ pre-commit hook)
trips/     your trips live here locally (git-ignored); only the sample is committed
```

## Features
- Day-by-day plan with morning / afternoon / evening sections, "leave at" rows with travel time and spare time, and the next step highlighted.
- Choices for a day (e.g. river or galleries), skipping stops on the go, and free time filled in automatically.
- Bookings (book-ahead items flagged), flights, stays with door codes and check-in steps, packing list.
- Diet card and phrase cards to show staff; "ask the way" cards with station names in the local script.
- Reading aids above names in scripts you can't read (romaji/hiragana, pinyin), precomputed so they work offline.
- Story mode: just the highlights, one per swipe, starting from now.
- SOS screen: local emergency numbers, help lines and your own contacts, tap to call.
- Three text sizes, a high-contrast mode, and a desktop layout with the day in three columns.

## How a trip gets onto a phone
| Where | How |
|---|---|
| Android app | Open or share the `.packed.json` file from your messages, e-mail or Files → *Waycraft*. Or *Packing → Load a different trip*. |
| Any browser | Open the hosted app (GitHub Pages) → *Choose trip file*. Kept in that browser only. |
| One private file | `python3 web/build_web.py --embed trips/x.packed.json --out x-private.html`. Contains everything, so never commit it. |

## What the Android shell adds
- 🔔 **Reminders**: "leave in 10 min" for each travel leg, wake-up alerts, and 15 min before booked time slots. They follow the day choices and skipped stops, use the right time zone per day or stop, and survive restarts.
- ⏰ **Phone alarm**: "Set a phone alarm for 7:45" under tonight's bar puts it in the Clock app.
- 🔆 **Show cards stay bright**: full brightness and no screen lock while a card or SOS is open.
- 🔊 **Read aloud**: place names and phrases in the local language, using the phone's own voices.
- 📂 Opens trip files from other apps; the back button closes cards.

## Making a new trip
1. Copy `trips/sample-trip.json` to `trips/my-trip.json` and fill it in. Language and place bits go in `"ui"` (title, local language, time zone, translated labels), the diet card in `"food"`, emergency numbers in `"sos"`.
2. `pip install -r tools/requirements.txt`, then `python3 tools/pack_trip.py trips/my-trip.json` to make `trips/my-trip.packed.json`.
3. Send the packed file to each phone.

## Privacy rules (enforced)
- `.gitignore` keeps everything in `trips/` (except the sample), private HTML builds and signing keys out of git.
- `tools/privacy_check.py` reads your private trips and fails if any booking reference, code, phone number, name or address from them appears in a file git would commit. Install the hook once:
  `cp tools/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit`
- The signing key lives in GitHub **secrets**, never in the repo.

## Building the APK
Push to `main`. GitHub Actions builds the APK; download it from the run's *Artifacts*.
For updates to install over the previous version (and keep the loaded trip), add a fixed signing key as secrets: `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`.
Locally: run `python3 web/build_web.py`, then open `android/` in Android Studio.
