# Luch (Olymp) 2: stops and relocations, 2023-2026

Calibration for the GEO relocation tracker (ideas#248), from one read of the object's full element history
(ideas#256). Built 24 Nov 2026 with `tools/geo_relocations.py` on the `luch2` case of `tools/orbit.py
maneuver-case`; tests: `tests/test_geo_relocations.py` on real excerpts.

**Object:** NORAD 55841, 2023-031A, Luch-5Kh No. 3, also LUCH (OLYMP) 2, LUCH-5X (OLYMP-K 2) (Russia). Listed role
on Orbit's GEO page: inspection.
**Data:** Space-Track GP_HISTORY, read once on 24 Nov 2026 (one request; stored, never fetched again): 2,570 element
sets, 2,225 distinct epochs, 13 Mar 2023 to 22 Nov 2026.

> Element sets: Space-Track.org, United States Space Command (USSPACECOM), 18th Space Defense Squadron, redistributed
> under USSPACECOM's blanket approval for basic SSA data. Stop and relocation analysis: The Intelligence Company, not
> reviewed or endorsed by USSPACECOM. Not for operational use. Arithmetic on public element sets: not a forecast,
> and no statement of why the object moved.

## Rules
- **Stop:** |drift| under 0.1° a day (the belt board's line) for 2 days or more. Runs within 0.2° of each other with a
  break of under 7 days merge. Longitude: the median of the stop's sets. Arrival: its first set. Departure: its last
  set (the move began between that set and the next one).
- **Turnaround:** the drift changes direction between two sets that are both under 0.5° a day, outside a stop.
  This is how the 78°E checkout appears: the satellite never held under 0.1° a day for two days there.
- **Brake projection:** from the peak drift on, each set's drift is compared with a set at least 0.5 days earlier.
  When the drift has fallen by 0.05° a day or more, constant braking at that measured rate gives a stop longitude.
  *Steady* is the first projection within 1° of the one before it, with no set between them that showed no fall (corrected 25 Nov 2026; the first version did not reset on a pause, which gave 61.69°E instead of 61.48°E on the 2025 move). A live tracker could publish that one, because
  it does not need the answer.

## Stops, checked against Marco Langbroek's table
His table: [SatTrackCam Leiden, 14 Mar 2025](https://sattrackcam.blogspot.com/2025/03/the-russian-eavesdropping-satellite.html),
from his own optical observations. That makes it an independent check on the element sets. The neighbours are his.
Orbit's own GEO sets start on 1 Jul 2026, so Orbit can measure neighbours only at 62°E.

| Orbit (element sets) | Arrival to departure | Sets | Langbroek | Neighbour (Langbroek) |
|---|---|---|---|---|
| 78.60°E (turnaround) | 22 Mar to 24 Mar 2023 | 5 | 78.00°E, 21-24 Mar 2023 | checkout |
| 58.00°E | 9 Apr to 2 May 2023 | 50 | 58.00°E, 7 Apr to 2 May 2023 | checkout |
| 8.93°E | 22 May to 25 Sep 2023 | 197 | 9.00°E, 22 May to 25 Sep 2023 | Eutelsat 9A (KA-SAT), 9B |
| 3.20°E | 4 Oct to 3 Dec 2023 | 131 | 3.20°E, 4 Oct to 4 Dec 2023 | Eutelsat 3B |
| 2.65°E | 6 Dec 2023 to 26 Mar 2024 | 251 | 2.60°E, 5 Dec 2023 to 26 Mar 2024 | Eutelsat Konnect VHTS |
| 4.73°E | 30 Mar to 22 Jun 2024 | 195 | 4.75°E, 1 Apr to 22 Jun 2024 | Astra 4A |
| 0.59°W | 1 Jul to 16 Sep 2024 | 156 | 0.54°W, 1 Jul to 16 Sep 2024 | Thor 7 |
| 0.90°W | 19 Sep 2024 to 6 Feb 2025 | 305 | 0.92°W, 18 Sep 2024 to 7 Feb 2025 | Intelsat 1002 |
| 61.99°E | 7 Mar 2025 to 15 Oct 2026 | 724 | 62.02°E, from 7 Mar 2025 | Intelsat 39 |

All nine stops agree. The held stops agree within 0.07° of longitude, and arrivals and departures within 2 days.
Orbit's dates for the 58°E and 4.73°E arrivals fall 1-2 days after Langbroek's, because the 0.1° a day line is
crossed after the satellite is in practice at the stop. The 61.99°E stop ran 587 days, by far the longest. It
ended somewhere inside a 37-day gap with no public sets (15 Oct to 21 Nov 2026), which is how the 2026 move
started unseen.

## Relocations
| From to | Moved | Departure to arrival | Peak drift (height vs GEO) | Speeding up / coasting / braking | Steady stop projection | Within 1° |
|---|---|---|---|---|---|---|
| 78.60°E to 58.00°E | 20.6° W | 24 Mar to 9 Apr 2023, 16.4 d | 2.78°/d (+218 km) | 5.4 / 0.3 / 10.7 d | 7.9 d ahead, off 0.55° | 8.0 d |
| 58.00°E to 8.93°E | 49.1° W | 2 to 22 May 2023, 20.3 d | 4.42°/d (+348 km) | 6.5 / 3.6 / 10.2 d | 8.6 d ahead, off 4.62° | 6.1 d |
| 8.93°E to 3.20°E | 5.7° W | 25 Sep to 4 Oct 2023, 9.1 d | 1.04°/d (+82 km) | 2.3 / 2.5 / 4.3 d | 3.4 d ahead, off 0.53° | 3.6 d |
| 3.20°E to 2.65°E | 0.6° W | 3 to 6 Dec 2023, 3.5 d | 0.39°/d (+31 km) | 1.9 / 0.0 / 1.6 d | none (one projection) | 1.1 d |
| 2.65°E to 4.73°E | 2.1° E | 26 to 30 Mar 2024, 4.6 d | 0.90°/d (-70 km) | 2.3 / 0.0 / 2.2 d | none (one projection) | 1.3 d |
| 4.73°E to 0.59°W | 5.3° W | 22 Jun to 1 Jul 2024, 8.9 d | 0.94°/d (+73 km) | 2.4 / 2.5 / 4.0 d | 2.5 d ahead, off 0.65° | 3.5 d |
| 0.59°W to 0.90°W | 0.3° W | 16 to 19 Sep 2024, 2.6 d | 0.24°/d (+18 km) | 0.7 / 0.7 / 1.2 d | none (one projection) | 0.6 d |
| 0.90°W to 61.99°E | 62.9° E | 6 Feb to 7 Mar 2025, 28.8 d | 3.38°/d (-261 km) | 6.8 / 10.3 / 11.8 d | 7.6 d ahead, off 0.51° | 9.4 d |

Departure and arrival are the last set of one stop and the first set of the next. Speeding up runs from departure to
the first set within 2% of the peak drift, coasting from there to the last such set, and braking from that set to
arrival. **Corrected 25 Nov 2026:** the first version of this note ran speeding up to the peak set itself and
braking from it, which folded the 2025 move's 10-day coast into "speeding up" (16.8 days) and gave braking as 10.7,
13.8 and 12.0 days on the long moves; the 2% rule gives 10.7, 10.2 and 11.8. During moves the largest gap between sets was
3.5 days (0.7-1.7 days on the rest).

## What this means for the tracker (ideas#248)
1. **Braking on the long moves took 10-12 days, not 1.5-2.** On the three moves of 20° or more, the drift fell from
   its peak to the stop over 10.7, 10.2 and 11.8 days; speeding up took 5.4, 6.5 and 6.8 days. The one-off pass-by windows written on 23 Nov 2026 (in
   ideas#248) allowed 1.5-2 days of braking, so their later dates are likely too early. The tracker's braking
   allowance should come from this table, not from a fixed figure.
2. **Peak drift on the long moves was 2.8-4.4° a day.** The 2025 move reached about 3.36° a day by 13 Feb and
   coasted near it for 10.3 days before braking. The 2026 move was at 2.47° a day in its last public set and still speeding up.
3. **A brake projection gives roughly a week's notice on the long moves, and 1-4 days on the short ones.** The first
   fall in drift is not enough on its own: on the 2025 move it projected 121°E, 59° too far, because the braking
   started gently. Waiting for two projections that agree within 1° gave 61.5°E, 7.6 days before arrival. Redone on each later set, the projection then fell to 60.0-60.2°E from 28 Feb to 3 Mar, about 2° short, because the braking came in two stages (a pause at 0.56° a day on 3-5 Mar). On the
   2023 move to 9°E, two agreeing projections were still 4.6° off at 8.6 days out, and came within 1° from 6.1 days.
   The page should show a projection only once it is steady, and say how far off steady projections have been on
   this object.
4. **Height tracks drift as orbital mechanics says,** about 0.013° a day of westward drift per km above GEO
   (2.47°/d at +193 km in Nov 2026; 4.42°/d at +348 km in May 2023). A set's height is a check on its drift.
5. **Turnarounds count as stops.** Without the turnaround rule, the 78°E checkout is lost, so the stop table would
   miss one of Langbroek's nine stops.
6. **The start of the 2026 move:** at 1.62° a day on 21 Nov, 1.71° west of 62°E, uniform speeding up from rest puts
   the start about 2 days earlier (about 19 Nov). Past moves took 0.7-6.8 days to reach full speed, so this
   estimate rests on the assumption of uniform speeding up and should be shown with that caveat.

## The 2026 move, as of 8 Dec 2026
Orbit's own public GEO release (`geo-2026`, element files July-December 2026) and the stored history above. No new
Space-Track request.

**Sets.** After 15 Oct 15:56Z (61.99°E, held) the public sets are: 21 Nov 15:41Z, 60.29°E, 1.62°/day west, +127 km;
22 Nov 15:37Z, 58.19°E, 2.47°/day, +193 km; 30 Nov 13:18Z, 23.46°E, 4.73°/day, +372 km; 1 Dec 16:39Z, 18.81°E,
3.68°/day, +289 km. Nothing newer by the 15:15Z GEO run of 8 Dec. Each set's height agrees with its drift (about
0.013°/day per km, item 4 above), so the fall on 1 Dec reads as a real slowdown, not a fitting artefact.

**Cadence.** March 2023 to July 2025: 26-82 sets a month (most months over 55), a median of 0.4-0.6 days apart; during moves no gap over
3.5 days. From August 2025: 23-31 sets a month, a median of about a day apart, with a 17.5-day gap in September 2025
(at a stop). The 37-day gap from 15 Oct to 21 Nov 2026 is the longest in the history, and since then there are 4 sets
in 17 days. The same gap, 15 Oct to 21 Nov, shows for four other objects in Orbit's release (SHIYAN 12 01 and 02,
SJ-25, TJS-16), whose newest sets are also from 1 Dec, so it is a pattern in what is published for several objects,
not something only this object shows.

**Publication delay.** Space-Track's creation time less the epoch: median 6.5 h in 2023, 2.4 h in 2026 (90th
percentile 9 h). Orbit first held the 21 and 22 Nov sets about 5 h after their epochs, the 30 Nov set 17 h after, and
the 1 Dec set 49 h after (the GEO run published nothing from 1 Dec 05:52Z to 3 Dec).

**What the tracker showed.** Coast case only (never 3 moving sets with rising rates); "braking seen" on the 1 Dec
set (one fall, 0.92°/day per day against the set 1.1 days earlier, a stop at constant braking near 11.4°E about
5 Dec); never a steady projection; stale from 4 Dec 16:39Z, after which the card showed no position.

**Brake projection at sparse cadence.** The three long moves replayed with their sets thinned to one every N days
(eight offsets each). One a day: a steady projection on every offset, 4.0-8.1 days before arrival, off 0.8-4.3°. One
every 2 days: every offset, 0.9-4.8 days before arrival, off under 0.8°. One every 4 days: on 9 of 24 offsets, 1.4-2.7
days before arrival. One every 6 days: on 1 of 24. At the 2026 cadence a steady projection gives a few days' notice
at best, and often none.

**First falls.** The first set showing a fall gave stops 21.9° short (2023), 1.3° long (2023) and 59.4° long
(2025), with braking rates of 0.07-0.65°/day per day. The 1 Dec 2026 fall, 0.92, is near the fastest seen between
any two sets on the long moves (0.52-1.08).

**Distance left against speed.** On the long moves, from sets at 63-93% of the peak drift (the 1 Dec 2026 set was at 78%), the distance still to go
was 0.85 to 1.62 times the square of the drift (degrees, degrees a day), and the stop came 7.7 to 10.8 days later.
Used on each move with the other two as the reference, that range held the real stop at 22 of 44 braking sets
(10 of 10, 9 of 21, 3 of 13). Three moves are too few for a range drawn from them to be relied on.

## The stop, as of 10 Dec 2026
**Set.** 9 Dec 2026 16:10Z: 9.97°E, 0.007°/day west, +0.5 km, in Orbit's GEO run of 10 Dec. It is the first set
since 1 Dec 16:39Z (8.0 days), so the stop began somewhere in those 8 days and the arrival date cannot be narrowed.
The nearest station-kept object in Orbit's day file of 10 Dec is Eutelsat 10B at 9.99°E (0.02° away); Eutelsat 9B
and KA-SAT sit at 9.04°E. Its 2023 stop was at 8.93°E. One set under 0.1°/day is not yet a stop by the rules above
(2 days); from `orbit-2.78` the tracker and the feed carry it as a stop not yet confirmed.

**Scored against it.**
- One-fall arithmetic on the 1 Dec set (constant braking at 0.92°/day per day): 11.4°E, 1.4° short. Its date
  (about 5 Dec) cannot be checked, as no set falls between 1 and 9 Dec.
- Distance left against speed: the real distance from the 1 Dec set was 8.8°, 0.65 times the square of its drift,
  under the 0.85-1.62 range of the long moves. The range (7.3°E to 3.1°W) missed the stop by 2.7°; it is not shown on
  the page.
- The tracker never had a steady projection, so it gave no notice of the stop, and never claimed one. It was stale
  from 4 Dec.
- The move: 52.0° west from 61.99°E, at most about 21 days from the estimated start (about 19 Nov) to the first set
  at the stop (9 Dec 16:10Z).

## The stop, confirmed (23 Dec 2026)
**Sets.** Nine sets from 17 Dec 21:13Z to 22 Dec 05:10Z, all under 0.02°/day (0.002 to 0.013°/day west), in
`geo-elements-2026-12.json.gz`. With the 9 and 10 Dec sets (0.007 and 0.011°/day), the object has held under
0.1°/day for 13 days, past the 2-day rule, so the stop is confirmed. The live `movers.json` (23 Dec 14:20Z) no
longer lists it as a mover.

**Gap.** No public set between 10 Dec 16:07Z and 17 Dec 21:13Z (7.2 days). The longitude was not re-measured in
that gap.
