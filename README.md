# Orbit

The Intelligence Company's space layer: what changed in Earth orbit. What orbital launches put in orbit, reentries, and changes to
the public satellite catalog between Orbit's own readings, orbit changes in a watch list of satellites, and the
history of anti-satellite tests in space, with a satellite map and the GEO belt. Launches themselves (time, pad, vehicle), scheduled launches, launch closures
and the launch ledger are the suite's Launch program's (launch.theintelligence.company). Orbit gives what was measured or reported,
flags behaviour by published rules, and does not say why a satellite moved. Live at https://orbit.theintelligence.company.

Sources: GCAT (data from J. McDowell, planet4589.org/space/gcat, CC BY 4.0); the Secure World Foundation (ASAT test
and rendezvous and proximity operations history, CC BY-NC 4.0); satellite element sets and reentry predictions from
Space-Track.org, United States Space Command (USSPACECOM), 18th Space Defense Squadron (orbit-change analysis is
Orbit's own, `doctrine/spacetrack-disclaimer.md`); element sets through CelesTrak (celestrak.org); scene listings from
the U.S. Geological Survey (Landsat) and Copernicus Sentinel data; navigation satellite health from the International
GNSS Service (IGS); space weather values read from Noisefloor, the suite's spectrum program. The full list, with each
source's grade and terms, including the sources cited by hand for satellite names and roles, is `doctrine/sources.json`
and the site's Sources page. Maps: MapLibre GL JS (BSD-3), CesiumJS (Apache-2.0), three.js (MIT), Natural Earth,
OpenFreeMap, OpenMapTiles, OpenStreetMap contributors. Method: `doctrine/method.md`.

Not live yet: counterspace events beyond SWF's ASAT test history.

## Commands

```bash
python tools/orbit.py collect              # fetch every live lane into data/snapshot.json
python tools/orbit.py collect --force      # read GCAT even if its files have not changed
python tools/orbit.py build                # build site/ from data/snapshot.json
python tools/orbit.py check                # validate the registers and lint the feed
python -m unittest discover -s tests       # offline tests against real fixtures
python tools/serve.py                      # site/ on http://127.0.0.1:8761 with the headers in _headers
```

## Licence

Copyright © 2026 Thomas Brummer, The Intelligence Company. Orbit's code is licensed under the GNU Affero General Public License
v3.0 (`LICENSE`). Third-party and shared files keep their own licences, and data keeps its sources'
terms; both are listed in `NOTICE`.

## AI assistance

The Intelligence Company builds and maintains this repository with AI coding agents (Anthropic's Claude Code).
Automated tests run on each pull request.
