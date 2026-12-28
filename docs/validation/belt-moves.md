# Moves across the whole belt: the test (28 Dec 2026)

Orbit lists every payload near the geostationary belt that moved along it or off it in the last 30 days (`orbit/beltmoves.py`,
`orbit-2.108`). The rule was tested on Orbit's stored element sets of 1 July to 28 December 2026. The rules, the periods and the pass
marks were written down before each run.

## What was compared
- **Rule A**, the GEO page's belt board: Orbit's change detector, with changes that keep a satellite's longitude left out.
- **Rule B**: a step of 8 km or more in average height between two sets in a row, supported by the next set, which lasts.
- **Rule B2**, tried after the first run: rule B, and a satellite that was drifting before the step and is not drifting now also counts as a
  change that lasts.

The 8 km figure came from the payloads of 24 November to 24 December 2026, so those days could not test it. It equals a drift of about
0.1 degree a day, the board's line between holding a longitude and drifting.

## Result
Four windows of 30 days, judged at 00:00 UTC on 25 August, 24 September, 24 October and 23 November 2026.

| Limit | Pass mark | Rule A | Rule B | Rule B2 |
|---|---|---|---|---|
| Eight known cases, judged 24 Dec 03:16 UTC | all 8 | 8 | 7 | 8 |
| Rocket bodies and debris listed | 0.3% or less of 1,658 object-windows | 90 (5.43%) | 4 (0.24%) | 4 (0.24%) |
| Payloads from before 1996, not active, listed | 0.3% or less of 1,945 object-windows | 18 (0.93%) | 0 | 0 |
| Moves found another way, listed | 90% or more of 32 | 32 | 30 (94%) | 30 (94%) |
| Still listed when judged 14 days later | 90% or more | 114 of 119 (96%) | 71 of 72 (99%) | 72 of 73 (99%) |

Rule B2 passes all five and is the rule used. The known cases are Fengyun 2G, Fengyun 4A, TJS-24, IRNSS-1G, GSAT-8, Intelsat 36, Arcturus
and Luch (Olymp) 2. They were seen before the test, so they are a minimum and prove little. Rule B missed Luch (Olymp) 2, which suggested
rule B2.

"Moves found another way" are payloads that held one longitude for two days or more and then another at least 2 degrees away, or whose
whole orbit rose from inside the protected zone to above it by 50 km or more. The two that rule B2 missed: 44910 had one set at height
before it stopped, and 44903 stopped 5 hours before a window closed.

## What the test can't see
- The debris limit was passed by one listing: a fifth would have failed it. The four were debris of Gaofen-13, Intelsat 33E and Luch (Olymp).
- No operator's record of its own manoeuvres was used. The other way of finding moves reads the same element sets.
- Changes under about 0.3 m/s along the track, and changes of tilt or shape alone, are outside the rule.
