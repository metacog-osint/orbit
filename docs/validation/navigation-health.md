# Navigation satellite health against the operators' own tables, December 2026

`orbit/navhealth.py` reads the health flag each navigation satellite broadcasts, from the International GNSS Service's merged file of
the day. This compares its record for 22 December 2026 (UTC) with what each operator publishes. The operators' pages show the
present, so none was read on that day itself: GPS, Galileo and QZSS were read on 24 December, GLONASS on 23 and 28 December, and
BeiDou on 28 December.

| System | In the file | Flagged all day | Flagged part of the day | Operator's table | Agreement |
|---|---|---|---|---|---|
| GPS | 32 | none | none | US Coast Guard Navigation Center almanac, read 24 Dec: 32 satellites, all health 000. Its constellation table lists no outage starting after 3 Dec | Full |
| Galileo | 30 | E09, E14, E18 | none | European GNSS Service Centre, read 24 Dec: 5 satellites not usable, on E01, E09, E14, E18 and E22, and the other 27 usable | Full: see below |
| QZSS | 6 | not judged | not judged | Cabinet Office, read 24 Dec: every positioning signal of QZS02, 03, 04, 1R and 06 in operation, none of QZS07 | Consistent: see below |
| GLONASS | 27 | R26, R27, R30 | R02, R06, R08, R17 | Roscosmos information centre, table dated 28 Dec: 30 satellites, 24 in operation, numbers 25 to 30 under check | Same satellites: see below |
| BeiDou | 37 | none | none | China's test and assessment centre, read 28 Dec: 37 numbered satellites, all normal and healthy | Same satellites; no unhealthy spell in the chart for 22 December |
| NavIC | 5 | none | none | No status table found on ISRO's site (looked again 28 Dec) | Not checked |

## The differences
- **Galileo.** E01 and E22 are not usable by the operator's table and are absent from the file, so Orbit lists them as "listed by IGS, no
  message". The operator removed both from active service. The three that broadcast a flag are the other three.
- **QZSS.** Orbit gives raw values. The five satellites in operation sent 1 (J02, J07, and J03 for 19 of its 24 messages) or 16 (J04,
  J08). J09, which is QZS07, sent 55 all day, and the operator marks all its signals as out. J03 sent 63 in 5 messages. The operator's page
  shows only the present, so that spell is not confirmed.
- **GLONASS.** The operator's six satellites under check are numbers 25 to 30. On 22 December Orbit had R26, R27 and R30 flagged all day
  and no message from R25, R28 or R29. Those are the same six satellites. The other 24 are in operation by the operator's table, including R02, R06, R08 and
  R17, which switched during 22 December. A table of the present can't say what they were that day. On 23 December the operator counted 23
  in operation, one in maintenance and six under check.
- **BeiDou.** The operator's numbered satellites (01 to 04, 06 to 14, 19 to 42) are the 37 in Orbit's file, with the same catalog number
  for each. The status table shows only the present, but the centre's daily charts keep these spells (next section).
- **Catalog numbers.** For 28 of its 30 GLONASS satellites the operator's table gives the catalog number Orbit has. For number 19 it gives
  53031, which Orbit's catalog has as STARLINK-4137. Orbit's 54031 is COSMOS 2559. For number 23 it gives 100469, a Chinese satellite in
  low orbit. Orbit's 100460 is COSMOS 2619.

## BeiDou's daily charts
The centre also draws a chart of the health bit (`SatH1`) for each 24 hours to 17:00 UTC, from the stations of its own monitoring network
(iGMAS), and keeps earlier days. The charts for the windows that cover 15 to 18 and 22 December were read on 28 December. Those for
22 December show no unhealthy spell, as Orbit has none. Each of Orbit's flags of 15 to 18 December is in them:

| Satellite | Orbit: flagged messages | Centre's chart: unhealthy (UTC) |
|---|---|---|
| C01 | 15 Dec, 3, from 01:00 to 03:00 | 15 Dec, 01:00 to 03:00 |
| C10 | 1 at 23:00 on 15 Dec, 6 on 16 Dec | 15 Dec 23:00 to 16 Dec 02:00, and 16 Dec 20:00 to 23:00 |
| C03 | 17 Dec, 3, from 08:00 to 10:00 | 17 Dec, 08:00 to 11:00 |
| C02 | 18 Dec, 3, from 08:00 to 10:00 | 18 Dec, 08:00 to 10:00 |

The charts draw hourly steps, so an end can differ by an hour, and they give no reason for a spell. On 16 December Orbit also had one
flagged message each from C56 and C58, too few to judge. The chart marks both "testing", not unhealthy. The charts read the same
broadcast bit through other receivers, so they check Orbit's reading, not whether a satellite was fit for use.

## The same day, in part: 27 and 28 December
On 28 December the IGS data centre had no file for 23 to 26 December, and only part of a day for 27 December (messages to 07:15 UTC) and
28 December (messages to 10:00 UTC). Orbit does not publish a day from a part file. They were read once for this check, with the same parser.

| System | 27 December, part | 28 December, part | Against the operator's table of 28 December |
|---|---|---|---|
| GLONASS | 23 satellites, none flagged | 20 satellites, none flagged | Each is one the operator has in operation. None of 25 to 30 sent a message |
| BeiDou | 35 satellites, none flagged | 29 satellites, none flagged | Each is one the operator has as healthy |

A satellite absent from a part file has not been shown to be off.

## Times
On 10 December the satellites on GLONASS numbers R13 and R30 changed places. IGS dates it 01:20 UTC and cites the operator's notices 071 and
074. Orbit's records for 9 and 10 December name the right satellite on each side.

## How the tables were read
The GLONASS table is the data file its status page loads. The BeiDou table is drawn by its page's script and was read in a web browser.
Both are the operators' public pages: [GLONASS](https://glonass-iac.ru/en/sostavOG/), [BeiDou](https://www.csno-tarc.cn/status/constellation).
The BeiDou charts are the images on its [health page](https://www.csno-tarc.cn/status/health).

## What this does not test
Whether a satellite was fit for use: a flag is what its operator chose to say. Nor whether anyone could receive it: the file merges stations
worldwide, so a jammed region does not show.
