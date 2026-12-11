# The storm mark, tested on the geomagnetic storms of 2024

Orbit lists an orbit change when an object's published element sets move by more than that object's sets usually
move (`doctrine/method.md`, "Orbit changes"). In low orbit a geomagnetic storm can do that without any burn: the
storm heats and swells the upper atmosphere, drag rises, and the orbit drops faster than it did the week before.
The storm mark puts that fact beside the change: **"during a G4 storm"** on a listed change in low orbit whose
span meets a storm. It says when, not why. A manoeuvre can fall inside a storm too.

This page is the test of that rule on real storms, run on 11 December 2026 before the mark was shown anywhere.
Repeat it with `python tools/storm_test.py` (it needs the stored case file; see "Data").

## The rule tested

1. NOAA's G scale from the planetary K index (Kp): G1 at Kp 5, G2 at 6, G3 at 7, G4 at 8 (a 9- included), G5 at 9.
   Kp comes in thirds; a 5- (4.67) is read as Kp 5, the way NOAA's own table reads a 9- into G4.
2. A storm window is a run of 3-hour intervals at G1 or above. Runs less than 9 hours apart are one window, at the
   highest level reached.
3. A window's drag span runs from its first interval to 24 hours after its last.
4. A listed change in low orbit whose span meets the drag span of a window that reached **G3 or above** is marked
   with that window's level, peak Kp and times. Changes in other orbits are never marked.

## Data

- **Kp:** NOAA Space Weather Prediction Center's archived Daily Geomagnetic Data files for 2024 Q2 to Q4 (estimated
  planetary K, US Government work), in `tests/fixtures/`. 1 April to 15 November 2024 holds 1,824 intervals and
  36 storm windows: 19 that peaked at G1, 6 at G2, 6 at G3, 4 at G4 and 1 at G5 (10 to 12 May).
- **Orbits:** 7,704 element sets from Space-Track.org (United States Space Command, 18th Space Defense Squadron)
  for nine objects, one GP_HISTORY read on 11 December 2026, plus the International Space Station's sets from the
  stored 2024 case. Raw element sets are not republished, so the case file is not in the repository.
  Orbit-change analysis: The Intelligence Company, not reviewed or endorsed by USSPACECOM.
- **Objects:** six that cannot manoeuvre, so nothing the detector lists for them is a manoeuvre: the Hubble Space
  Telescope (20580), Swift (28485), WISE/NEOWISE (36119), AIM (31304) and TIMED (26998), none of which has a
  propulsion system, and Envisat (27386), dead since April 2012. Four that are flown: the International Space
  Station (25544), the Chinese space station's Tianhe module (48274), GRACE-FO 1 (43476) and Swarm A (39452).
  Altitudes at the start ran from 375 km (Tianhe) to 763 km (Envisat). "No propulsion system" is from each
  mission's own published description and was not re-checked for this test.

The last 15 days before an object reentered are left out (AIM in August, WISE at the start of November): the final decay is a
steady steepening, and the detector lists it as one long change whatever the weather. Three such listings were set
aside.

## What the test found

**1. The detector does list storm drag as an orbit change.** The six objects that cannot manoeuvre drew eight
listed changes in seven and a half months. Five of them fall in the drag span of a G3 or stronger storm, all in
October 2024:

| Object | Change (UTC) | Semi-major axis | Storm window |
|---|---|---|---|
| Hubble | 7 Oct 18:06 to 8 Oct 03:33 | -0.11 km | G3, 6 to 8 Oct |
| Hubble | 10 Oct 17:00 to 11 Oct 04:02 | -0.18 km | G4, 10 to 11 Oct |
| Hubble | 11 Oct 04:02 to 10:20 | +0.06 km | G4, 10 to 11 Oct |
| TIMED | 7 Oct 18:41 to 8 Oct 10:47 | -0.10 km | G3, 6 to 8 Oct |
| WISE | 5 Oct 16:51 to 11 Oct 13:00 | -9.62 km | G4, 10 to 11 Oct (and the G3 before it) |

Hubble's third line is a rise of 60 m on an object with no thrusters: the element set after the storm settling
back, not a burn. The other three listings carry no mark: a cross-track change on Swift on 23 to 26 May (no storm;
a fitting artefact of another kind), and two drops on WISE on 2 to 4 October and 12 to 13 October, a month before
it reentered. The second of those falls a day after the G4 storm ended, inside a G1 window; a 48-hour tail would
have marked it.

**2. Flown objects show the same thing.** Of 44 listed changes on the four flown objects, four fall in a G3 or
stronger drag span. Two are drops of the kind drag gives: Tianhe, -0.48 km on 10 to 11 May (the G5 storm), and
Swarm A, -0.09 km on 7 to 8 October (G3). The other two are a cross-track change on Tianhe on 12 to 13 August (G4)
and a 5.8 km raise of Tianhe on 18 to 22 September, the day after a G4 storm: a reboost that happens to sit in the
span. The mark is a coincidence in time and nothing more, and that case shows why the page says so.

**3. The May 2024 G5 storm was the strongest and drew the fewest listings.** Every one of the ten objects lost
1.9 to 3.3 times as much height across its drag span as the seven days before would give, yet only Tianhe, the
lowest, was listed. The loss was spread over several element sets, each under the detector's floor of 0.05 m/s.
In October Hubble, Swift, TIMED, Swarm A and GRACE-FO 1 were already falling two to three times faster than in May
(solar activity was higher; WISE, a month from reentry, seven times faster), and a storm's extra reached the floor
in one pair of sets. So the absence of a listed change in a storm is not
evidence of a quiet orbit, and the earlier note that the storm "drew no in-track mark" on the Space Station holds:
its orbit dropped 2.4 times faster than the week before, unlisted.

**4. The G level alone is a weak guide to the size of the drop.** Height lost in the drag span against the rate of
the seven days before, over every object and window that could be measured:

| Window peaked at | Object-windows | Median | Range | At 1.5 times or more |
|---|---|---|---|---|
| G1 | 107 | 1.05 | -0.69 to 2.31 | 14 |
| G2 | 45 | 1.21 | 0.26 to 2.26 | 6 |
| G3 | 43 | 1.22 | -0.37 to 3.68 | 8 |
| G4 | 34 | 1.30 | -1.21 to 2.12 | 11 |
| G5 | 10 | 2.45 | 1.87 to 3.28 | 10 |

Long storms moved every object (G5 in May, 13 intervals: 1.9 to 3.3 times; G4 on 11 to 13 August, 12 intervals:
1.5 to 2.1 times). Short ones did not (G4 on 17 September, 5 intervals: -1.2 to 1.3 times, median 0.6). A negative figure is
an object whose published height rose across the span: over a day or two at 600 to 760 km the change is a few
metres, the size of the fitting noise.

**5. Why G3 and 24 hours.** Marked changes out of listed changes, and the share of all hours inside a drag span:

| Lowest level marked, tail | Share of time | Cannot manoeuvre | Flown |
|---|---|---|---|
| G1, 24 h | 21.8% | 6 of 8 | 12 of 44 |
| G2, 24 h | 12.2% | 5 of 8 | 6 of 44 |
| **G3, 24 h** | **9.1%** | **5 of 8** | **4 of 44** |
| G3, 0 h | 4.3% | 5 of 8 | 3 of 44 |
| G3, 48 h | 13.9% | 6 of 8 | 5 of 44 |

No change on an object that cannot manoeuvre fell in a window that peaked at G1 or G2, other than the one a day
after a G4 storm. Marking from G1 would cover a fifth of all hours and put the mark on eight more changes of the
flown objects, none of them a drop. With no tail at all the rule keeps the same five. The 24 hours are kept
because an element set is fitted over a day or more of tracking, so a set dated after the storm still carries it;
this test neither supports nor rules out a longer tail, beyond the one WISE listing above.

## Limits

- Ten objects, one solar-maximum year, and one catalogue's element sets. A mean element set is fitted over a day
  or more of tracking, so the times are those of the sets, not of the atmosphere.
- Estimated Kp is NOAA's first value; the mark is redrawn when the observed value arrives.
- The mark does not say a change was drag, and its absence does not say a change was a manoeuvre. Where the Kp
  history does not cover a change's whole span, the page says the span was not checked, never "no storm".
- Not tested: orbits above 800 km, and objects with a high area for their mass (debris, small satellites), which
  drag moves most.
