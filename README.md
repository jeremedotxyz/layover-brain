<div align="center">

# layover brain

**hotels within 5 miles of your airport, and what's worth doing around them.**
because a layover doesn't have to mean staring at a hotel ceiling.

[![Swift](docs/assets/badges/pill-swift.svg)](https://swift.org)
[![iOS](docs/assets/badges/pill-ios.svg)](https://developer.apple.com/ios/)
[![SwiftUI](docs/assets/badges/pill-swiftui.svg)](https://developer.apple.com/xcode/swiftui/)
[![License](docs/assets/badges/pill-license.svg)](LICENSE)

**12 airports · hotels within 5 miles · zero api keys**

**[Airports](#airports)** · **[Features](#features)** · **[Architecture](#architecture)** · **[Getting Started](#getting-started)** · **[Limits](#limits)**

</div>

---

## what it is

layover brain is the app for the night between flights. pick an airport, see the hotels within 5 miles of it, pick one, and see the top places to go around that hotel — things to see, food & drink, parks & viewpoints.

no accounts, no keys, no booking flow. just: where do i sleep, and what's around there.

## airports

| Code | City |
|------|------|
| ATL | Atlanta |
| ORD | Chicago O'Hare |
| DEN | Denver |
| SEA | Seattle |
| SFO | San Francisco |
| JFK | New York |
| LAX | Los Angeles |
| MIA | Miami |
| BOS | Boston |
| DFW | Dallas |
| ONT | Ontario |
| PDX | Portland |

same 12 airports as terminal eats, same coordinates. if an airport isn't on this list, it doesn't exist yet.

## features

- **airport picker** — search by city, code, or name, defaults to ATL
- **hotels within 5 miles** — straight-line radius from the airport center, nearest first, capped at 20
- **hotel detail** — address, distance from the airport, call and website links, map with the hotel and the airport pinned
- **nearby highlights** — top places around the hotel, grouped by category: things to see, food & drink, parks & viewpoints, up to 5 per group
- **hotel map** — every hotel from the list as pins around the airport

## architecture

```
LayoverBrain/
├── Domain/
│   ├── Models/            Airport, Hotel, Place
│   ├── Services/          HotelSearchService, PlacesService
│   └── SearchSupport.swift   Miles, SearchState, search region
├── Features/
│   ├── AirportPicker/     AirportPickerView
│   ├── Hotels/            HotelListView, HotelDetailView
│   └── Map/               HotelMapView
└── Resources/
    └── Assets.xcassets    AppIcon + Accent
```

**key choices:**
- `MapKit` only — `MKLocalSearch` for hotels and places, no third-party deps, no api keys
- `@Observable` services — no `@Published` boilerplate
- `NavigationStack` — airport → hotels → hotel detail
- straight-line radius — the 5-mile hotel radius and the 3-mile places radius are tunable constants in `HotelSearchService.searchRadius` and `PlacesService.searchRadius`
- no persistence in v1 — every search is live, nothing is saved

## getting started

**requirements:** xcode 15+, ios 17+ target, macos sonoma or later.

```bash
git clone https://github.com/jeremedotxyz/layover-brain.git
cd layover-brain
open LayoverBrain.xcodeproj
```

run on a simulator or device. pick an airport, hotels load automatically. no api key required — mapkit search just works.

## limits

honest ones, not fine print.

- **no prices, no star ratings, no review scores.** mapkit doesn't provide them, so the app doesn't show them. a field that doesn't exist is omitted, never faked.
- **no booking.** the website link opens the hotel's own site. booking in-app needs a hotel api.
- **distances are straight-line**, not drive time. 5 miles as the crow flies can be 15 minutes of driving, or 40.
- **results depend on apple maps data.** a hotel apple maps doesn't know about won't show up, and coverage varies by airport.
- **places are relevance-ordered by mapkit**, not curated. the "top" in top places is apple's ranking, not an editorial pick.

## v2 fork

what v1 deliberately doesn't do, and what it would take:

| Want | Needs |
|------|-------|
| prices + booking | a hotel api — expedia, booking.com, or similar, with keys and an affiliate/commercial arrangement |
| star ratings + reviews | the same hotel api, or google places with a key |
| drive time instead of straight-line | mapkit directions per hotel, or a routing api |
| curated places | the terminal eats treatment — editorial picks per airport, hand-seeded |

until then, v1 is mapkit and a radius.

---

## license

mit. see [LICENSE](LICENSE).
