# Low-orbit changes against the manoeuvres the missions record, 20 November to 28 December 2026

The International DORIS Service (IDS) publishes a file for each satellite that carries a DORIS receiver. It gives the time, duration and
velocity change of each burn the mission has recorded. This check asks how many of those burns Orbit's change detection lists, and what it lists where
none was recorded. The scoring rule was written down before the run, the run was made once, and no threshold was changed.

## Result

| | Count |
|---|---|
| Satellites | 11 (CryoSat-2, HY-2C, HY-2D, Jason-3, SARAL, Sentinel-3A, 3B and 3C, Sentinel-6A and 6B, SWOT) |
| Satellite-days | 407 |
| Element sets | 32 to 39 for each satellite, about one a day |
| Manoeuvres recorded, all testable | 20 |
| Listed by Orbit | 0 |
| Changes listed with no recorded manoeuvre near | 0 |
| Manoeuvres visible in the element sets | 17 (85%) |
| Marks in the element sets with no recorded manoeuvre near | 4 (1.0 in 100 satellite-days) |

**The listing floor is the limit.** Orbit lists a change in low orbit from 50 mm/s, and one mainly across the track only from 1 m/s. No recorded manoeuvre
left more than 14 mm/s, so the rule could not list any of them. Routine upkeep of well-kept low orbits is below what Orbit lists.

**The element sets show more than Orbit lists.** Without a floor, 17 of the 20 manoeuvres stand 8 deviations or more above the satellite's own
noise within 12 hours. For the seven of them by satellites other than Jason-3, the size worked out from the element sets is within 0.6 mm/s of the recorded one.

| Net size | Testable | Listed | Visible |
|---|---|---|---|
| under 5 mm/s | 14 | 0 | 11 |
| 5 to 10 mm/s | 2 | 0 | 2 |
| 10 to 20 mm/s | 4 | 0 | 4 |
| 20 to 50 mm/s | 0 | 0 | 0 |
| 50 mm/s to 1 m/s | 0 | 0 | 0 |
| 1 m/s or more | 0 | 0 | 0 |

## Each manoeuvre
Times are the start of the first burn, in UTC, with the day and month. Sizes are in mm/s. "Total" adds the burns. "Net" is what they leave together.

| Time | Satellite | Burns | Total | Net | Listed | Marks in the element sets | Chance |
|---|---|---|---|---|---|---|---|
| 24 Nov 20:30 | Jason-3 | 2 | 3,360.3 | 1.6 | no | 4.5 in-track | 65% |
| 26 Nov 20:01 | Jason-3 | 2 | 3,360.3 | 1.2 | no | 5.0 in-track | 65% |
| 01 Dec 20:15 | Jason-3 | 2 | 3,360.5 | 1.6 | no | none | 65% |
| 03 Dec 07:19 | Sentinel-3A | 1 | 10.1 | 10.1 | no | 10.0 in-track | 12% |
| 03 Dec 08:22 | Sentinel-6A | 1 | 3.5 | 3.5 | no | none | 6% |
| 03 Dec 14:50 | CryoSat-2 | 1 | 10.8 | 10.8 | no | 10.3 in-track | 12% |
| 03 Dec 19:47 | Jason-3 | 2 | 3,360.1 | 1.5 | no | 3.3 in-track, 6.1 in-track | 65% |
| 06 Dec 19:33 | Jason-3 | 2 | 3,360.4 | 1.6 | no | 3.6 in-track | 65% |
| 08 Dec 11:05 | Sentinel-3C | 1 | 10.5 | 10.5 | no | 10.7 in-track | 5% |
| 08 Dec 20:01 | Jason-3 | 2 | 3,360.4 | 1.7 | no | 3.6 in-track | 65% |
| 10 Dec 07:57 | Sentinel-6B | 1 | 3.8 | 3.8 | no | none | 6% |
| 10 Dec 17:27 | SWOT | 1 | 6.9 | 6.9 | no | 7.3 in-track | 6% |
| 10 Dec 20:29 | Jason-3 | 2 | 3,320.6 | 1.7 | no | 1.5 in-track, 3.0 in-track | 65% |
| 13 Dec 20:15 | Jason-3 | 2 | 3,240.3 | 1.6 | no | 3.5 in-track | 65% |
| 15 Dec 19:47 | Jason-3 | 2 | 3,160.5 | 1.6 | no | 2.2 in-track | 65% |
| 16 Dec 07:49 | Sentinel-3B | 1 | 6.7 | 6.7 | no | 6.8 in-track | 7% |
| 16 Dec 08:29 | Sentinel-3A | 1 | 4.2 | 4.2 | no | 4.4 in-track | 12% |
| 17 Dec 19:21 | CryoSat-2 | 1 | 13.9 | 13.9 | no | 14.0 in-track | 12% |
| 17 Dec 20:17 | Jason-3 | 2 | 2,000.3 | 1.0 | no | 4.6 in-track | 65% |
| 20 Dec 23:18 | Jason-3 | 1 | 3.7 | 3.7 | no | 150.6 cross-track | 65% |

"Chance" is the share of the period that lies within 12 hours of a mark on that satellite. A mark means little where the share is high.

## The rule
- **Detector.** `maneuver.detect()` as it runs on the site, on one reading a day of CelesTrak's public group of active satellites, which Orbit already held.
- **Recorded manoeuvre.** One line of an IDS file is one manoeuvre, with one or more burns. The files use atomic time (TAI), which is 37 seconds ahead of UTC.
- **Net size.** Along-track parts add with their sign. Cross-track parts add as vectors turned by the angle the satellite travels between the burns.
- **Testable.** At least 11 sets held, one within 3 days before the manoeuvre and two within 3 days after it.
- **Listed.** A listed change whose span comes within 12 hours of the manoeuvre.
- **Visible.** A pair of consecutive sets that near, with its in-track or cross-track term at least 8 deviations above the satellite's own noise, whatever its size.

## Looked at after the run
- **Jason-3 flew ten pairs of large cross-track burns**, 1.0 to 1.7 m/s each. The two burns of a pair were one and a half orbits apart and in the same
  direction, so the second undid the first. What was left in the element sets is an in-track change of a few mm/s. Jason-3 carries so many marks that
  65% of its period lies near one, so its ten visible manoeuvres are weak evidence. The mark that matches its burn of 20 December is
  a cross-track one of 151 mm/s, while the burn was 3.7 mm/s along the track, so that match is by chance.
- **Three manoeuvres were not visible by the rule.** For Sentinel-6A (3 December) and Sentinel-6B (10 December) the change is first seen in
  a set between two and three and a half days after the burn, because the sets before it still describe the old orbit. The marks they gave then are two of the four unmatched
  ones. For Jason-3 on 1 December the orbit is 7 m lower two days later. The other two unmatched marks are on Jason-3 after 20 December.
- **Times.** NOAA announced eight of Jason-3's burns of 2026 to the second. The middle of each burn in the IDS file, changed to UTC, is within one
  second of the announced time.

## What this does not test
- **Changes above the listing floor.** No manoeuvre in the period left one, so how well Orbit finds them in low orbit is still known only from the space
  station's reboosts ([maneuver-calibration.md](maneuver-calibration.md)). Sentinel-3A and 3B each fly about three burns of 1 m/s or more a year.
- **Low or neglected orbits.** These satellites fly between about 700 and 1,340 km, where drag is weak, and they are tracked well. Below about 600 km the noise is higher.
- **Other element sets.** One set a day was used. The watched satellites have more, so their noise and delay differ.
- **Completeness.** IDS does not say its files are complete, and a line can arrive days late. A mark with no record is called unmatched for that reason.

## Files
[`leo-maneuvers.json`](leo-maneuvers.json) holds the result. `tools/leo_burn_score.py` makes it and `orbit/idsburns.py` reads the files. IDS's files are
not copied here, because no licence covers them. They are at https://ids-doris.org/documents/BC/satellites/.

Manoeuvre records: International DORIS Service (IDS). Willis et al. 2015, The International DORIS Service (IDS), recent developments in preparation
for ITRF2013, DOI [10.1007/1345_2015_164](https://doi.org/10.1007/1345_2015_164).
