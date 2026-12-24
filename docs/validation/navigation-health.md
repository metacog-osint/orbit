# Navigation satellite health against the operators' own tables, 22 December 2026

`orbit/navhealth.py` reads the health flag each navigation satellite broadcasts, from the International GNSS Service's merged file of
the day. This compares its record for 22 December 2026 (UTC) with what each operator publishes. The operators' pages show the
present, so they were read on 23 and 24 December, not on the day itself.

| System | In the file | Flagged all day | Flagged part of the day | Operator's table | Agreement |
|---|---|---|---|---|---|
| GPS | 32 | none | none | US Coast Guard Navigation Center almanac, read 24 Dec: 32 satellites, all health 000. Its constellation table lists no outage starting after 3 Dec | Full |
| Galileo | 30 | E09, E14, E18 | none | European GNSS Service Centre, read 24 Dec: 5 satellites not usable, on E01, E09, E14, E18 and E22; the other 27 usable | Full: see below |
| QZSS | 6 | not judged | not judged | Cabinet Office, read 24 Dec: every positioning signal of QZS02, 03, 04, 1R and 06 in operation, none of QZS07 | Consistent: see below |
| GLONASS | 27 | R26, R27, R30 | R02, R06, R08, R17 | Roscosmos information centre, read 23 Dec: 30 in the constellation, 23 in operation, 1 in maintenance, 6 under check | Totals fit: see below |
| BeiDou | 37 | none | none | China's test and assessment centre did not answer on 24 Dec | Not checked |
| NavIC | 5 | none | none | No status table found on ISRO's site | Not checked |

## The differences
- **Galileo.** E01 and E22 are not usable by the operator's table and are absent from the file, so Orbit lists them as "listed by IGS, no
  message". The operator removed both from active service. The three that broadcast a flag are the other three.
- **QZSS.** Orbit gives raw values. The five satellites in operation sent 1 (J02, J07, and J03 for 19 of its 24 messages) or 16 (J04,
  J08). J09, which is QZS07, sent 55 all day, and the operator marks all its signals as out. J03 sent 63 in 5 messages; the operator's page
  shows only the present, so that spell is not confirmed.
- **GLONASS.** IGS lists 30 satellites with a number, as the operator does. The operator's 6 "under check" are as many as the 3 flagged all
  day (R26, R27, R30) and the 3 with no message in the file (R25, R28, R29). The operator's page gave no answer on 24 December, so this
  compares totals and does not name satellites. R02, R06, R08 and R17 switched during the day: a daily table can't show that, and one
  satellite "in maintenance" may be one of them.
- **BeiDou.** On the 14 days from 9 to 22 December, C01, C02 and C03 (geostationary) were each flagged for three hourly messages on one
  day, and C10 for one and then six. No operator's record of these was read.

## Times
On 10 December the satellites on GLONASS numbers R13 and R30 changed places. IGS dates it 01:20 UTC and cites the operator's notices 071 and
074. Orbit's records for 9 and 10 December name the right satellite on each side.

## What this does not test
Whether a satellite was fit for use: a flag is what its operator chose to say. Nor whether anyone could receive it: the file merges stations
worldwide, so a jammed region does not show.
