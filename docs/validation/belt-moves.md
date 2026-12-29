# Moves across the whole belt: the tests (28 Dec 2026)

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

Rule B2 passed all five and was the rule of `orbit-2.108`. The known cases are Fengyun 2G, Fengyun 4A, TJS-24, IRNSS-1G, GSAT-8, Intelsat 36, Arcturus
and Luch (Olymp) 2. They were seen before the test, so they are a minimum and prove little. Rule B missed Luch (Olymp) 2, which suggested
rule B2.

"Moves found another way" are payloads that held one longitude for two days or more and then another at least 2 degrees away, or whose
whole orbit rose from inside the protected zone to above it by 50 km or more. The two that rule B2 missed: 44910 had one set at height
before it stopped, and 44903 stopped 5 hours before a window closed.

## Several odd element sets in a row (`orbit-2.109`)
Two or three sets in a row can lie off the orbit, so each rule was tested again for what it does then. The marks were written before each run,
on the same stored sets.

**A sixth limit.** Each payload was judged at 00:00 UTC on every day from 1 August to 14 December 2026. Each new listing was judged again 14 days
later, and 90% or more had to be still listed. Rule B2 failed by one listing. Two more rules were then tried, one after the other:
- **Rule B3**: rule B2, and a step needs the support of the next two sets.
- **Rule B4**: rule B3, and a satellite is left out when it is holding again within 1 degree of where it held before. The drift in between must
  have begun 30 days or less before the first step. Without this, two odd sets followed by good ones read as a satellite that drifted and
  stopped. COSMOS 2526 was listed that way in December 2026.

| Limit | Pass mark | Rule B2 | Rule B3 | Rule B4 |
|---|---|---|---|---|
| Eight known cases | all 8 | 8 | 8 | 8 |
| Rocket bodies and debris listed | 0.3% or less of 1,658 | 4 (0.24%) | 3 (0.18%) | 3 (0.18%) |
| Payloads from before 1996, not active, listed | 0.3% or less of 1,945 | 0 | 0 | 0 |
| Moves found another way, listed | 90% or more of 32 | 30 (94%) | 30 (94%) | 30 (94%) |
| Still listed 14 days later, four windows | 90% or more | 72 of 73 (99%) | 69 of 70 (99%) | 66 of 67 (99%) |
| New listings on any day, still listed 14 days later | 90% or more | 85 of 95 (89.5%) | 85 of 93 (91.4%) | 75 of 83 (90.4%) |

Rule B4 passes all six and is the rule used. It passes the sixth limit by one listing, on days already used to try two other rules, so that
pass is weak evidence. No control in this table measures the part about coming back, because rocket bodies and debris never stop drifting.
The next section does.

**The finer rule** (`orbit/maneuver.py`) lists changes on the GEO page's belt board and for the watched satellites. It listed 7,650 changes on
1,801 objects before plane changes are grouped. In 1,703 of them a later set was back on the old orbit within 5 days, and 1,684 of those could be
judged by the next 3 sets. The orbit had gone back in 1,004 (60%), and the change held in 680 (40%). Leaving these changes out would have
needed 80% to have gone back, so the rule stays as it is and the pages say that such a change can be withdrawn.

**Luch (Olymp) 2 shows how hard such a run is to judge** (corrected on 29 December 2026). Its sets of December 2026 switch between two orbits about
0.07 degrees of longitude and 0.036 degrees of tilt apart. From 20 to 26 December ten sets gave the new one and one set, on 23 December, gave the
old one. Both sets of 28 December are on the old one again. The longitude changes within hours, with no drift in the sets to match, which is hard
to explain by manoeuvres. The sets may mix two objects or two solutions for one object, and they do not show which. An earlier version of this
page used the case as a change that held.

## Rule B4 tested again (29 December 2026)
The rule was not changed for this test, and the marks were written before it ran.

| Part | Pass mark | Result |
|---|---|---|
| New listings on days not used before (7 to 31 July and 15 December 2026), still listed 14 days later | 90% or more, from at least 10 | 9 of 10 (90%) |
| Planted trips out and back in 2 to 25 days, left out after the return | 95% or more | 290 of 300 (96.7%) |
| Planted runs of two to five odd sets, left out afterwards | 95% or more | 293 of 300 (97.7%) |
| Planted moves of 2 degrees or more that then stop, listed | 95% or more | 300 of 300 |
| Satellites that rule B4 left out for coming back, still within 1 degree 14 days later | 90% or more | 10 of 11 (91%) |

**The unused days add little.** Ten listings leave the true share anywhere from 56% to nearly 100%. With the earlier days it is 84 of 93 (90.3%),
and one more loss would have put that below 90%.

**The planted changes measure the part about coming back.** Each was added to the real element sets of a payload near the belt, with a drift of
0.15 to 3 degrees a day, so the noise is real. Without that part of the rule, none of the 300 trips and 28 of the 300 odd runs would have come
out right. It removed none of the 300 moves.

**All 17 planted cases that came out wrong** were on six satellites that are no longer active and swing slowly around the natural resting point near
75°E. They move by 4 to 6 degrees in the period without any manoeuvre. On active satellites 541 of 541 came out right. So a dead satellite there
could be listed after four or more odd sets in a row.

## What the tests can't see
- Under rule B4 the debris limit is passed by two listings: a fifth would fail it. The three are debris of Intelsat 33E and Luch (Olymp).
- No operator's record of its own manoeuvres was used. The other way of finding moves reads the same element sets.
- Changes under about 0.3 m/s along the track, and changes of tilt or shape alone, are outside the rule.
