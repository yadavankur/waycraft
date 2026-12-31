# Waycraft trip format

A trip is **one JSON file**. The Waycraft app (Android or web) opens it and shows a day-by-day plan with leave times, bookings, stays, flights, a diet card, emergency numbers and a packing list. Nothing else is needed: no account, no server, no AI inside the app.

This document is written so that **any AI chat can read it and produce a valid trip file**. A machine-readable schema is in [`trip.schema.json`](trip.schema.json), and a complete example is [`sample-trip.json`](../trips/sample-trip.json).

---

## Rules that matter most

1. Output **one JSON object**. No comments, no trailing commas.
2. Dates are `YYYY-MM-DD`. Times are 24-hour `HH:MM` in **local time where that stop happens**. Timestamps are `YYYY-MM-DDTHH:MM`.
3. Every stop needs a **unique `id`** across the whole file (including stops inside choices), plus `time`, `title`, `type` and `slot`.
4. **Never invent** booking references, door codes, PINs, phone numbers or seat numbers. Leave the field out. If something still has to be booked, set its `status` to `"tbd"`.
5. Use real, current opening hours and travel times where you can check them. Say in a stop's `note` when something is unconfirmed.
6. `travel` on a stop means *how you get to this stop from the previous one*. The app turns it into a "Leave at …" row.
7. Fields ending in `Ja` (`titleJa`, `lineJa`, `frmJa` …) and `places.*.ja` hold the **name in the local script**, for whatever country it is (Japanese, Thai, Vietnamese, Spanish…). The suffix is historical; it is not Japan-only.
8. Optional means optional: leave a field out rather than filling it with empty strings.

---

## Top level

| Field | Type | Required | What it is |
|---|---|---|---|
| `format` | number | yes | Version of this format. Currently `1` |
| `id` | string | yes | Short unique id, e.g. `"lisbon-2027"` |
| `stateKey` | string | yes | Where the app keeps ticks and choices on the phone. Use `"waycraft-" + id` |
| `trip` | object | yes | Name, dates, travellers (below) |
| `ui` | object | yes | Language, time zone and local labels (below) |
| `days` | array | yes | One entry per day, in order (below) |
| `flights` | array | no | Flights, with legs |
| `stays` | array | no | Hotels and apartments |
| `bookings` | array | no | Tickets, tours, transport passes, restaurant bookings |
| `places` | object | no | "Show this to a local" cards: names in local script + nearest stations |
| `packing` | array | no | Packing list in groups |
| `food` | object | no | Diet cards, one per language |
| `sos` | object | no | Emergency numbers per country |
| `contacts` | array | no | Friends' phone numbers for the SOS screen |

### `trip`
```json
{ "name": "Lisbon", "start": "2027-04-02", "end": "2027-04-06",
  "homeTimezone": "Australia/Sydney", "destinationTimezone": "Europe/Lisbon",
  "travellers": ["Alex", "Sam"] }
```
Time zones are IANA names (`Asia/Tokyo`, `Europe/Paris`).

### `ui`
| Field | What it is |
|---|---|
| `appTitle` | Title at the top of the app |
| `hero` | Big word on the first day, usually the city |
| `lang` | Local language code: `ja`, `zh`, `es`, `vi`, `th`, `fr`… Use `en` if there's no language barrier |
| `langName` | `"Japanese"` |
| `timezone` | Default IANA time zone for the trip |
| `geo` | `[latitude, longitude]` of the main city, one decimal place, e.g. `[38.7, -9.1]`. Turns on the rain forecast (below) |
| `cuisine` | Local cuisine word, used in food labels: `"Japanese"` |
| `stamp` | `"number"` (shows "Day 2") or `"kanji"` (shows 二日目, Japan only) |
| `stampWord` | Word for "Day" in the local language, used with `"number"`: `"Día"` |
| `guestLine` | Name line to show at check-in desks, in local script |
| `phoneHint` | Country phone prefix hint: `"+81 …"` |
| `eatNote` | One line about local eating times or habits |
| `askTheWay` | `false` hides the "ask the way" cards |
| `local` | Translated labels and phrases (below) |

`ui.local` keys (all strings, all optional, in the local language): `welcomeHome`, `lookFor`, `bookings`, `flights`, `food`, `packing`, `bookAhead`, `booked`, `optional`, `payOnDay`, `wantToGo` ("I want to go here."), `driver` ("Please take us to this address.", on the big address screen for taxi drivers), `seatLine` (`"{car}"` and `"{seats}"` are filled in), `timeLine` (`"{dep}"`, `"{arr}"`), `whereSeat` ("Where is this seat?"), `showWay` ("Could you show me the way?"), `whereLift` ("Where is the lift?"), `nearestStation` ("Nearest station: "), `listSep` (list separator, e.g. `"、"` or `", "`), `phone` ("Phone: "), `haveRes` ("I have a reservation."), `bookingNo` ("Booking number: "), `party` ("Party: "), `thanks` ("Thank you.").

---

## Days

### Days with bags
Arriving, changing hotel and leaving are planned around the luggage, not the sights:
- Get from door to door with the **fewest stairs and changes**, even if another station is closer on the map. With more bags than hands, use a taxi (two if they won't fit) and put the address in the stay, so it can be shown to the driver.
- Say where the lift is in the step's `text`, and only if you know there is one.
- Give the bags their own stops: where they're left, until when, what it costs, and a `must` stop to collect them.
- Add at least 15 minutes to every change, and count the wake-up time from **leaving the door**, not from the train.

```json
{ "date": "2027-04-03", "title": "Sintra palaces", "emoji": "🏰",
  "tz": "Europe/Lisbon",
  "alerts": [ { "type": "alarm", "time": "07:00", "label": "Get up" } ],
  "stops": [ … ],
  "choice": { … },
  "night": { "kind": "stay", "stayId": "hotel" } }
```

| Field | What it is |
|---|---|
| `date` | `YYYY-MM-DD`, required |
| `title` | Short theme of the day, required |
| `titleJa` | Title in local script (optional) |
| `base` | Where you're staying that day, in a word or two (optional). Groups the dates on trips longer than 8 days. Left out, the stay's `area` is used |
| `emoji` | One emoji shown in the date strip |
| `tz` | Time zone for this day if different from `ui.timezone` (travel days) |
| `alerts` | `type: "alarm"` = wake-up (becomes "Tomorrow, get up at…"). Any other `type` (e.g. `"leave"`) = a reminder 10 min before `time` |
| `stops` | The plan, see below |
| `choice` | An either/or for part of the day, see below |
| `geo` | `[latitude, longitude]` if the day is spent somewhere other than `ui.geo`. `false` for no forecast that day |
| `wet` | A wet-weather plan for the day, see below |
| `night` | Where the night is spent: `{ "kind": "stay", "stayId": "…" }`, or `{ "kind": "flight", "label": "Overnight flight to Sydney" }` |

### Stops

```json
{ "id": "d2-3", "slot": "noon", "time": "13:30", "title": "Pena Palace",
  "type": "sight", "emoji": "🏰",
  "travel": { "mode": "bus", "minutes": 20, "bufferMinutes": 10 },
  "placeId": "pena", "bookingId": "pena-tickets", "timed": "13:30–14:00",
  "about": "A hilltop palace painted red and yellow, built as a royal summer home.",
  "lookFor": ["The Triton arch", "The view to the coast from the walls"],
  "links": [ { "label": "Parques de Sintra", "sub": "parquesdesintra.pt", "emoji": "🌐", "url": "https://www.parquesdesintra.pt/en/" } ] }
```

| Field | Required | What it is |
|---|---|---|
| `id` | yes | Unique across the file, e.g. `"d2-3"` |
| `time` | yes | Arrival / start time, `HH:MM` |
| `title` | yes | Name of the place or activity (no verbs needed: "Pena Palace", not "Visit Pena Palace") |
| `type` | yes | One of `sight`, `walk`, `food`, `shop`, `hotel`, `checkout`, `rest`, `train`, `bus`, `taxi`, `flight`, `layover` |
| `slot` | yes | `morning`, `noon` (afternoon) or `evening`. Decides the section it's drawn in |
| `emoji` | | One emoji for the stop |
| `titleJa` | | Name in local script, so you can show it or match signs |
| `travel` | | Getting **here** from the previous stop: `mode` (`walk`, `train`, `bus`, `taxi`), `minutes` (door to door), `bufferMinutes` (spare time). Leave time = `time − minutes − bufferMinutes` |
| `route` | | Step-by-step legs for `travel`, see below |
| `about` | | 1–2 sentences: why go, what it is |
| `lookFor` | | 2–4 short things to look for there |
| `note` | | Practical note (closures, what to bring, "unconfirmed") |
| `warn` | | A red warning on the travel row ("Station is packed after closing, allow 30 min") |
| `status` | | `booked`, `tbd` (must book ahead, shown with a red border), `optional`, `pay-on-day`, `free` (no ticket needed). Usually comes from the linked booking instead |
| `bookingId` | | Links the stop to an item in `bookings` (shows its status, ref and links) |
| `stayId` | | Links to an item in `stays` (check-in, checkout, door codes) |
| `toStay` | | On the last trip of the day back to where you sleep (train home, groceries on the way): the stay's id. Adds a button to the stay's card, with the address and door codes, and points the map there. Don't use `stayId` for this |
| `flightLeg` | | Links the stop to a flight leg by its flight number, e.g. `"TP123"` (shows the flight's status and ref) |
| `placeId` | | Links to `places`, adds a "show this to a local" card |
| `place` | | Building or area the stop is in, in the local script, when there's no `placeId` for it |
| `geo` | | `[latitude, longitude]`, four decimals. Used for "how far is it", swaps and spotting that you've arrived. Not needed when the stop's place has one |
| `titleLang` | | Language of `titleJa` when it isn't `ui.lang`, e.g. `"zh"` on a stopover |
| `timed` | | A fixed entry slot, `"HH:MM–HH:MM"`. Shows a clock badge and a reminder 15 min before |
| `eat` | | Places to eat nearby, see below |
| `story` | | `true`/`false`: include in Story mode (default: sights and walks only) |
| `inPark` | | `true` when inside a theme park or venue: no leave row, eat list says "to eat" |
| `tz` | | Time zone if different from the day's |
| `hours` | | Opening hours **on that date**, see below |
| `by` | | Latest arrival that still makes sense, `"16:50"` for a sunset. When the day runs late, stops before it get shorter to keep it |
| `until` | | `"HH:MM"`: don't leave before this, e.g. a sunset. It holds when the day moves up because you're early |
| `extras` | | Small things to do here with spare time: `[{ "title", "titleJa", "emoji", "mins", "note", "q" }]`. `mins` is the whole detour, `q` the map search. Offered when the traveller is early |
| `radius` | | How close counts as being there, in metres (default 100). Larger for parks and castles. Used with `geo` for "how far is it" |
| `fixed` | | `true` if the time can't move but there's no booking, e.g. a parade. Booked stops, `timed` stops and flights are fixed already |
| `must` | | `true` for something you can't leave out, like collecting luggage. It's never suggested for skipping |
| `again` | | Other days this stop could still happen, see below |

**Leave rows:** the app adds "Leave at …" before a stop that has `travel`, except the day's first stop and stops right after a `train`/`bus`/`taxi` stop (the ride itself is the travel).

#### `route` legs
```json
{ "mode": "train", "line": "Sintra Line", "lineJa": "Linha de Sintra",
  "toward": "Sintra", "towardJa": "Sintra",
  "frm": "Rossio", "frmJa": "Rossio", "to": "Sintra", "toJa": "Sintra",
  "stops": 12, "mins": 40, "note": "Trains every 20 min" }
```
A walking leg can be just `{ "mode": "walk", "text": "Walk 5 min to the bus stop.", "mins": 5 }`. `showJa` / `showEn` add a "show this at the ticket counter" card.

**Steps become a checklist.** On the day, the traveller ticks off each step (On board, Got off, Done), and the time they'd get there is worked out again from the last tap. So give every step `mins`, include the walks and changes as steps of their own, and end the route at the next stop's door. Start each walk's `text` with a short first sentence ("Change to the airport line."): it's the step's name in the list.

**Tickets.** On a train that sells reserved seats, a line step can also carry:

| Field | What it is |
|---|---|
| `seat` | `"reserved"` or `"unreserved"`, once you know which |
| `train`, `platform`, `car`, `seats` | As printed on the ticket, e.g. `"Express 12"`, `"3"`, `"7"`, `"4-A, 4-B"` |
| `depart`, `arrive` | `"HH:MM"` from the ticket. The stop's own `time` follows `depart`, and the day after it is timed from that train |
| `reserved`, `unreserved` | What to do in each case: `{ "note": "…", "showJa": "…", "showEn": "…" }`. The two `show` texts are what you'd say at the counter, in the local language and in English |

The traveller can type these in on the phone, so leave `train`, `depart` and the rest out until there's a real ticket, and write both `reserved` and `unreserved` when either could happen. Say in `note` where the ticket ends and how to pay for the next train. Give every line step `mins`: the card uses them to say about when you reach each change.

#### `hours`
```json
{ "open": "10:00", "close": "20:00", "last": "19:30", "usual": true, "note": "Shorter hours on holidays" }
```
The hours **for the date the stop is on**, not the everyday ones: check holidays and weekly closing days. The card shows "Closes 8 pm" and turns red when the traveller would arrive less than an hour before closing, or is running too late. `last` is the last entry, if it differs. Set `usual: true` when you only found the normal hours and couldn't confirm that date; the card then says "Usually closes". Leave `hours` out for places that never close, and when you don't know. Never guess.

#### `again`
```json
[ { "date": "2027-04-05", "time": "10:00", "why": "Closed on Sunday.",
    "travel": { "mode": "train", "minutes": 15, "bufferMinutes": 5 },
    "shift": { "d4-3": "11:30" } } ]
```
A real second chance on another day of the trip. The card says "If you miss it: Mon 5 Apr, 10 am", and skipping the stop offers to move it there. `travel` (and `route`) is how to get there from the stop before it on **that** day. `shift` gives new times to stops on that day that have to start later. `hours` and `note` can differ from the original. Only add this when the place is open then and the day has room.

#### `eat`
```json
{ "name": "Café Saudade", "kind": "veg", "note": "Scones and soup, open 9–19", "q": "Cafe Saudade Sintra" }
```
`kind`: `veg` (vegetarian), `jp` (local cuisine, labelled with `ui.cuisine`), `both` (has both), `indian`. `q` is the Google Maps search text; `pid` is an optional Google place id.

### Choices
A choice offers two or more alternatives for part of a day. The chosen option's stops join the day's stops.
```json
{ "prompt": "Afternoon: beach or castle?", "selected": null,
  "options": [
    { "key": "beach", "label": "Cascais beach", "emoji": "🏖️",
      "summary": "Train along the coast, swim, seafood.", "travel": "40 min by train",
      "stops": [ { "id": "d3b-1", … } ] },
    { "key": "castle", "label": "São Jorge castle", "emoji": "🏯", "summary": "…", "stops": [ … ] } ] }
```

An option can also have `labelJa`, its name in the local script.

**Deciding on the spot.** Add `"at": "<stop id>"` when the choice is best made there and then (tired legs, weather, queues). `at` is the last stop both versions share, and it sits in the day's `stops`. The card then appears right after it, opens half an hour before you have to leave, shows what each option brings and when you'd be home, and can be changed until you reach the next stop. Set `selected` to the option that goes ahead if nobody chooses, and give each option a short `gain` and `lose`. Each option holds the whole rest of the day, trip home included, and the first stop of each needs a `travel` that works from `at`.

### Swapping stops
The traveller can swap two stops that are still ahead. The app works the times out again and won't offer a swap that breaks a booking or arrives after closing, so fill in `hours`, `by` and `timed`. For the new hops it uses, in this order:
1. `legs` on a stop: `{ "<id of the stop before>": { "travel": { … }, "route": [ … ] } }`. Write one for a swap you can see coming.
2. A guess from the distance, when both stops have a `geo` ([latitude, longitude], on the stop or on its place). It's marked as a guess.

So give every place, and every stop without a place, a `geo`.

### Wet-weather plan
```json
"wet": { "label": "Museums and arcades", "summary": "Mostly under cover",
  "drop": ["d2-3", "d2-4"],
  "stops": [ { "id": "d2w-1", "time": "13:30", … } ],
  "alerts": [ { "type": "alarm", "time": "07:00", "label": "Get up" } ] }
```
Days with a `wet` plan get a ☔ button next to the filters. One tap takes out the stops listed in `drop` and puts in `stops`; another tap goes back. Never list a booked stop in `drop`. The first stop in `stops` needs a `travel` that works from the last stop that stays. `title` renames the day and `alerts` replaces its alerts while the wet plan is on (leave it out if they still fit). Only write one for days that would really suffer in the rain. For days with a `choice`, `drop` can list stops from any option.

### Rain forecast
With `geo` set, the app asks [Open-Meteo](https://open-meteo.com/) for the chance of rain when it's online, and keeps the last answer for offline. It sends that rounded location and nothing else from the trip. Forecasts reach 16 days ahead. Leave `geo` out for no forecast and no network use at all. Likely rain, snow, storms or strong wind show as a banner on the day and an icon in the date strip. The app never switches to the wet plan by itself.

---

## Flights
```json
{ "id": "home", "direction": "return", "airline": "TAP", "status": "booked", "ref": "ABC123",
  "seats": ["14A", "14B"],
  "legs": [ { "flight": "TP123", "from": { "code": "LIS", "city": "Lisbon", "terminal": "1" },
              "to": { "code": "LHR", "city": "London", "terminal": "2" },
              "depart": "2027-04-06T10:05", "arrive": "2027-04-06T12:40", "duration": "2h 35m" } ],
  "links": [] }
```
`direction`: `outbound` or `return`. `depart`/`arrive` are local times at each airport. `seats` lines up with `trip.travellers`; use `null` for unknown.

## Stays
```json
{ "id": "hotel", "name": "Casa do Rio", "area": "Alfama", "checkIn": "2027-04-02", "checkOut": "2027-04-06",
  "checkInTime": "15:00", "checkOutTime": "11:00", "status": "booked", "ref": "…",
  "address": "Rua …, Lisboa", "addressEn": "…", "phone": "…", "room": "3B",
  "codes": [ ["Front door", "0000", "🚪"], ["Key box", "0000", "🔑"] ],
  "steps": ["Ring 3B, wait for the buzz", "Lift to floor 3"],
  "house": ["Quiet after 22:00", "Leave keys on the table"],
  "links": [], "placeId": "hotel" }
```
`codes` are `[label, value, emoji]`. Only include codes the traveller gave you. `notes` is free text shown on the card.

## Bookings
```json
{ "id": "pena-tickets", "title": "Pena Palace tickets", "type": "ticket", "status": "tbd",
  "date": "2027-04-03", "provider": "Official site", "ref": "…",
  "slots": [ ["Entry", "13:30–14:00"] ], "notes": "Timed entry, sells out on weekends.", "links": [ … ] }
```
`bookingJa` (bookings and stays) fills the card to show at the desk, in the local script: `{ "date": "3 de abril, 13:30", "dateEn": "3 Apr, 13:30", "party": "2 pessoas", "extra": [ ["Mensagem de aniversário", "Birthday message"] ] }`. `extra` is more lines for the desk, each as `[local, English]`.

The stop's card shows its own `note` and the booking's `notes` one after the other, so say each thing once: how to use the booking here, what to do on the day in the stop's `note`.

`type`: `ticket`, `transport`, `dining`, `luggage`, `other`. `status`: `booked`, `tbd` (book ahead), `optional`, `pay-on-day`.

## Places ("show this to a local")
```json
"places": { "pena": { "ja": "Palácio Nacional da Pena", "en": "Pena Palace",
  "address": "Estrada da Pena, Sintra", "geo": [38.7876, -9.3904], "place": "…", "placeEn": "…", "floorAsk": false,
  "stations": [ ["Sintra", "Sintra station, then bus 434"] ] } }
```
`ja` = name in local script (big text), `en` = English. Give every place an `address` in the local script when there is one, building name included: "Show the taxi driver" fills the screen with it (a stay uses its own `address`). `stations` are `[local name, English]`. `place`/`placeEn` = building or mall the place is inside; `floorAsk: true` adds "Where is the lift?".

## Packing
```json
[ { "group": "Documents", "emoji": "📄", "items": [ { "id": "p1", "label": "Passports", "qty": 2, "packed": false } ] },
  { "group": "Gifts to bring home", "emoji": "🎁", "when": "shop",
    "items": [ { "id": "s1", "label": "Tinned sardines", "note": "For the neighbours. Any grocery shop in Baixa" } ] } ]
```
`when` decides the list a group belongs to: `"go"` (default, "Pack before you go"), `"shop"` ("Buy while you're there": anything to buy at the destination, gifts included) or `"land"` ("Pack before you land": things to do or have ready for the trip home). "Pack before you go" is on top until the outbound flight lands, then it goes last. Ticked items shrink to one line. The traveller can add items and move them between lists. `note` is a small line under an item: who it's for, where to buy it, whether to declare it at customs.

## Notes
Optional. The traveller's own words, added in the app and included when they export a trip. Don't write these yourself: put your notes in a stop's `note`.
```json
"notes": { "leg:LS401": "Gate 12", "stop:d1-3": "Ask for a window table" }
```
Keys: `stop:<id>`, `go:<id>` (getting to that stop), `leg:<flight>`, `ent:<booking key>`, `pack:<item id>`, `eat:<place name>`.

## Food (diet cards)
Keyed by language code, one card per language you'll need. Leave `food` out if nobody has a dietary need.
```json
"food": { "pt": {
  "lang": "pt", "flag": "🇵🇹", "tab": "Portugal", "tabEn": "Portugal",
  "where": "For restaurants and cafés",
  "okTitle": "Posso comer", "noTitle": "Não posso comer", "okEn": "Can eat. Eggs are fine!",
  "egg": { "local": "Ovos estão bem!", "en": "Eggs are fine!" },
  "hero": [ ["no", "Sem carne."], ["no", "Sem peixe."] ], "heroEn": "No meat. No fish. Eggs OK.",
  "staff": { "local": "…", "roman": "", "en": "I don't eat meat, fish or meat/fish stock. Eggs are fine." },
  "ask": { "local": "…", "roman": "", "en": "Is the stock vegetable?" },
  "thanks": { "local": "Obrigado!", "en": "Thank you!" },
  "ok": [ ["🥚", "Ovo", "Egg"] ],
  "no": [ ["🥩", "Carne", "Meat"], ["🐟", "Peixe", "Fish"] ],
  "dishes": [ { "e": "🍲", "en": "Vegetable soup", "local": "Sopa de legumes", "roman": "",
               "askL": "…", "askE": "Made without meat stock?", "not": [ ["Chouriço", "chorizo"] ] } ],
  "skip": [ ["🐟", "Bacalhau", "Salt cod"] ],
  "phrases": [ { "label": "Ordering", "items": [ ["❓", "…", "", "Is there meat in this?"] ] } ] } }
```
`roman` is the romanised reading for non-Latin scripts (leave `""` for Latin scripts). Phrase items are `[emoji, local, roman, English]`.

## SOS
```json
"sos": { "countries": [ { "key": "pt", "flag": "🇵🇹", "name": "Portugal", "lang": "pt",
    "from": "2027-04-02", "to": "2027-04-06", "primary": true,
    "groups": [ ["Emergency", [ ["🆘", "All emergencies", "112", "112", "Police, ambulance, fire"] ] ] ],
    "show": [ ["🚑", "Ambulância", "Ambulance"], ["🏥", "Hospital", "Hospital"] ] } ],
  "footer": "Your stay: Casa do Rio, Rua … Lisboa." }
```
Group rows are `[emoji, name, number to display, number to dial, note, address]`. The number to dial goes to the phone as it is: digits, `+` and nothing else, or `""` for a row without a call button. `address` (optional) is in the local script and gets a full-screen button. `from`/`to` pick which country tab opens by date (`toTime` ends it at a time on the last day). Use only verified official numbers.

## Contacts
```json
"contacts": [ { "n": "Sam (mobile)", "p": "+61 400 000 000" } ]
```

---

## Updates: changing part of a trip

To change one day, the bookings or the packing list without resending the whole trip, write an **update file**. Waycraft merges it into the trip already on the phone and keeps the traveller's ticks and choices.

```json
{ "waycraft": "patch", "format": 1, "tripId": "lisbon-2027", "title": "4 Apr: rainy-day museums",
  "days": [ { "date": "2027-04-04", "title": "Rainy day: museums", "stops": [ … ] } ],
  "bookings": [ { "id": "tile-museum", "title": "Tile Museum", "status": "tbd", … } ],
  "remove": { "bookings": ["pena-tickets"] } }
```

| Field | What it does |
|---|---|
| `waycraft` | Always `"patch"`. This is what marks it as an update |
| `format`, `tripId` | As in a trip. `tripId` is optional; if given, it must match the loaded trip's `id` |
| `title` | Short description shown when the update is opened, e.g. `"4 Jan: bags at the station"` |
| `days` | Each day **replaces** the day with the same `date`, or is added if that date is new. Send the whole day |
| `bookings`, `stays`, `flights` | Replace the item with the same `id`, or add it |
| `packing` | Replaces the group with the same `group` name, or adds it |
| `contacts` | Replaces the contact with the same `n`, or adds it |
| `places`, `food` | Keys are added or replaced |
| `ui` | Fields are merged (`ui.local` too) |
| `sos`, `trip` | `sos` is replaced; `trip` fields are merged |
| `remove` | Lists to delete: `days` (dates), `stops` (ids), `bookings` / `stays` / `flights` (ids), `packing` (group names), `places` (keys) |

Stop ids must still be unique across the merged trip, and every `bookingId`, `stayId`, `toStay` and `placeId` must point at something that exists after the merge. Before anything changes, the app shows what the update will replace, add or remove, and asks to apply it. It checks the merged result and changes nothing if there is a problem.

Waycraft's **Export** can produce the same kind of file for a single day, the bookings or the packing list, so you can hand just that part to an AI to change.

## Reading aids (optional)

For non-Latin scripts the app can show readings above names (romaji/hiragana for Japanese, pinyin for Chinese). These are added by `tools/pack_trip.py`, which writes a `.packed.json`. A trip without them works fine, just without the readings. `readingOverrides` fixes a reading it gets wrong: `{ "ja": { "強羅": "gora" }, "hira": { … } }`.

## When the app says a file is wrong

The import screen lists each problem with its location, e.g. `days[2].stops[1]: missing "time"`. Paste those lines back to the AI and ask it to fix only those and output the whole JSON again.

---

## Addendum: other formats and older versions

Sometimes the file you're given isn't a Waycraft trip: an export from another travel app, a spreadsheet, a booking confirmation, or a Waycraft file in a different `format` version. Don't force it.

1. **Say plainly that it's a different format**, and what it looks like (for example "this is a TripIt-style export with flights and hotels, but no daily plan").
2. **Map what maps.** Typical matches: flights → `flights` and their `legs`; hotels or rentals → `stays`; tickets, tours and reservations → `bookings`; itinerary items with times → `days[].stops`; checklists → `packing`.
3. **List what doesn't map**, both ways: things in the source that Waycraft has no place for (put a short version in a stop's `note` if it matters), and things Waycraft needs that the source lacks (usually `slot`, `type`, `travel` times, local-script names). Ask before inventing any of them, and never invent references, codes or phone numbers.
4. **Format versions:** this document describes `format: 1`. A file without `format` is treated as format 1. If a file has a higher number than the app supports, the app says so and loads nothing; convert it down by dropping fields this document doesn't describe.
5. Output a complete, valid trip (or an update file), then the list of what was dropped or guessed.
