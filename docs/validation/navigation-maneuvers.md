# Orbit's change detector against CODE's manoeuvre list, to 28 December 2026

The Center for Orbit Determination in Europe (CODE), at the University of Bern, lists the times at which navigation satellites manoeuvred.
Orbit's change detector (`orbit/maneuver.py`) looks for orbit changes in public element sets. This test ran the detector on
navigation satellites and compared the changes it lists with CODE's times.

The rule was written before the run. The test was run once, on 28 December 2026, and no threshold was changed because of the result. The tool
is `tools/nav_burn_score.py`, and the result file is `/nav-maneuver-score.json`.

## The rule
- **Detector.** `maneuver.detect()` as it runs on the site, on every set held.
- **Element sets.** Public sets Orbit already held: the active satellites' file, one reading a day from 20 November, and the
  GEO region's sets from 1 July. Where both hold a satellite the sets are joined, and a repeated epoch counts once.
- **Groups.** Medium orbit is a mean motion above 1.1 revolutions a day. Inclined synchronous orbit is 0.9 to 1.1 with an inclination of 10
  degrees or more. BeiDou and QZSS satellites under 10 degrees are left out, because CODE's list has none of them.
- **Testable.** The satellite has at least 11 sets, one within the 5 days before the manoeuvre and two within the 5 days after it.
- **Found.** A listed change, from its first set to its last, comes within 12 hours of the manoeuvre's time. The count at 72 hours is a second
  figure and does not replace the first.
- **Unmatched.** A listed change with no manoeuvre within 12 hours.
- **Rate.** None is given for a group with under 10 testable manoeuvres.

## The result

| | Medium orbit | Inclined synchronous orbit |
|---|---|---|
| Satellites | 121 (GPS 32, Galileo 32, BeiDou 30, GLONASS 27) | 9 (BeiDou 6, QZSS 3) |
| Element sets, and the first one | 3,593, from 8 November | 1,451, from 1 July |
| Satellite-days | 4,261 | 1,538 |
| Median time between sets | 25.8 hours | 20.7 hours |
| Manoeuvres CODE lists in the period | 1 | 7 |
| Testable | 1 | 3 |
| Found within 12 hours | 1 | 1 |
| Found within 72 hours | 1 | 2 |
| Unmatched changes | 15 on 10 satellites | 23 on 7 satellites |
| Unmatched changes of 0.25 m/s or more | 4 | 11 |

## Each manoeuvre

| Satellite | CODE's time (as given) | Testable | Found within 12 hours | Share of the period near any listed change |
|---|---|---|---|---|
| GPS G06 (39741) | 3 Dec 18:15 | Yes | Yes, 0.241 m/s | 5% |
| BeiDou C07 (44337) | 20 Jul 17:27 | Yes | Yes, 0.456 m/s | 18% |
| BeiDou C06 (44204) | 1 Nov 01:15 | Yes | No | 17% |
| BeiDou C07 (44337) | 8 Dec 09:38 | Yes | No, but within 72 hours | 18% |
| QZSS J04 (49336) | 30 Jul 10:43 | No set in the 5 days after it | | |
| QZSS J02 (42738) | 17 Oct 21:07 | No set in the 5 days after it | | |
| BeiDou C08 (44709) | 29 Oct 12:00 | No set in the 5 days after it | | |
| QZSS J03 (42965) | 21 Dec 21:17 | No set in the 5 days after it | | |

The last column is the chance that a random time would count as found.

## Why two were missed
- **C06, 1 November.** The set of 3 November shows the change: the semi-major axis fell from 42170.5 to 42156.7 km. The next set, 13
  November, is back on the old orbit, and the set of 20 November is on the new one. The detector lists a synchronous change only when the
  next set confirms it, so it left out the 3 November set and listed the change as 13 to 20 November.
  Keeping that set would not have met the 12-hour tolerance either. The set of 1 November 14:35 UTC, 13 hours 21 minutes after the
  manoeuvre, still has the old orbit, so the change would have been listed from there.
- **C07, 8 December.** The set of 21:51 UTC, 12 hours 13 minutes after the manoeuvre, still has the old orbit. The listed change starts at that
  set, 13 minutes outside the tolerance.

Both were listed later than they happened, so they are also 2 of the 23 unmatched changes.

## What this test can't see
- **A rate.** One testable manoeuvre in medium orbit and three in inclined synchronous orbit are too few.
- **Whether an unmatched change is false.** CODE does not say its list is complete. C40's semi-major axis fell 37.5 km between 8 and 23
  November, for example, and CODE lists nothing for it. Some other unmatched changes look like a single set off the orbit: E01 and E18
  each moved out and back between 12 and 18 December.
- **Galileo and geostationary manoeuvres.** CODE's list for 2026 names none.
- **Manoeuvres followed by a gap.** Four of the eight had no public set in the five days after them.
- **How the detector does on sets read more often.** The medium-orbit sets are one reading a day.

## Credit
Manoeuvre times: Center for Orbit Determination in Europe (CODE), Astronomical Institute, University of Bern, yearly satellite problem file.
Satellite numbers: International GNSS Service (IGS) and its contributing organizations. Element sets: Space-Track.org, United States Space
Command (USSPACECOM), 18th Space Defense Squadron, redistributed under USSPACECOM's blanket approval for basic SSA data, in part read through CelesTrak.
The analysis is Orbit's and is not reviewed or endorsed by USSPACECOM. Not for operational use.
