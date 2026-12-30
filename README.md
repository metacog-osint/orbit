# Orbit

Orbit reports what changed in Earth orbit: objects new to orbit, reentries, changes to the public satellite catalog, orbit
changes in a list of watched satellites, and moves along the geostationary belt. It gives what was measured or reported,
flags behaviour by published rules, and does not say why a satellite moved.

**Live site: https://orbit.theintelligence.company**, updated every six hours.

![Orbit's share card, with a globe of the working satellites on 28 December 2026 coloured by owner](site_src/og-card.png)

## How well the rules work

Orbit tests its rules against recorded cases and publishes the results, including the poor ones. Two examples:

- **A rule that fires too often stays off.** Callout rule C1 marks a satellite that comes close to another owner's satellite near
  the geostationary belt. It raised about 162 new callouts a week, against a limit of 10 that was set before the test
  ([results](docs/validation/geo-callouts.md)).
- **Routine upkeep in low orbit is below what Orbit lists.** The missions of 11 satellites recorded 20 manoeuvres from 20 November to
  28 December 2026, and Orbit listed 0 of them. None left a net change of more than 14 mm/s, and Orbit lists changes
  from 50 mm/s ([results](docs/validation/leo-maneuvers.md)).

The other tests are in [`docs/validation`](docs/validation), and the rules are in [`doctrine/method.md`](doctrine/method.md).

## What it covers

- What each orbital launch put in orbit, reentries and reentry predictions, and changes to the public satellite catalog between
  Orbit's own readings.
- Orbit changes in a watch list of satellites, and the geostationary belt.
- The history of anti-satellite tests in space. Other counterspace events are not covered yet.
- A page for each catalogued object, and a satellite map.

The suite's Launch program (https://launch.theintelligence.company) covers the launches themselves, with their times, pads, vehicles,
schedules and closures.

## Commands

```bash
python tools/orbit.py collect              # fetch every live lane into data/snapshot.json
python tools/orbit.py collect --force      # read GCAT even if its files have not changed
python tools/orbit.py build                # build site/ from data/snapshot.json
python tools/orbit.py check                # validate the registers and lint the feed
python -m unittest discover -s tests       # offline tests against real fixtures
python tools/serve.py                      # site/ on http://127.0.0.1:8761 with the headers in _headers
```

The unit tests run on every pull request, and again before every deploy.

## Sources

Sources: GCAT (data from J. McDowell, planet4589.org/space/gcat, CC BY 4.0); the Secure World Foundation (ASAT test
and rendezvous and proximity operations history, CC BY-NC 4.0); satellite element sets and reentry predictions from
Space-Track.org, United States Space Command (USSPACECOM), 18th Space Defense Squadron (orbit-change analysis is
Orbit's own, `doctrine/spacetrack-disclaimer.md`); element sets through CelesTrak (celestrak.org); scene listings from
the U.S. Geological Survey (Landsat) and Copernicus Sentinel data; navigation satellite health from the International
GNSS Service (IGS); space weather values read from Noisefloor, the suite's spectrum program. The full list, with each
source's grade and terms, including the sources cited by hand for satellite names and roles, is `doctrine/sources.json`
and the site's Sources page. Maps: MapLibre GL JS (BSD-3), CesiumJS (Apache-2.0), three.js (MIT), Natural Earth,
OpenFreeMap, OpenMapTiles, OpenStreetMap contributors. Method: `doctrine/method.md`.

## Licence

Copyright © 2026 Thomas Brummer, The Intelligence Company. Orbit's code is licensed under the GNU Affero General Public License
v3.0 (`LICENSE`). Third-party and shared files keep their own licences, and data keeps its sources'
terms; both are listed in `NOTICE`.

## AI assistance

The Intelligence Company builds and maintains this repository with AI coding agents (Anthropic's Claude Code).
Automated tests run on each pull request.
