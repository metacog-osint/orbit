# Constellation counts against GCAT's own pages, 23 December 2026

`orbit/constellations.py` counts byte 8 of GCAT's `Type` string for satellites in orbit. GCAT publishes its own totals per
constellation at `planet4589.org/space/con/<code>/stats.html`. This compares the two for one day.

- **Orbit's side:** GCAT `satcat`, `satcat100k`, `auxcat` and `tmpcat`, copies stamped 23 December 2026 22:39 UTC.
- **GCAT's side:** its constellation pages, stamped 23 December 2026 02:57 to 03:06 UTC, about 20 hours earlier.

| Constellation | In orbit: Orbit | GCAT | Working: Orbit | GCAT | Operational: Orbit | GCAT | Letters that differ |
|---|---|---|---|---|---|---|---|
| Starlink | 11,165 | 11,165 | 11,146 | 11,146 | 9,800 | 9,800 | none |
| OneWeb | 686 | 686 | 683 | 683 | 637 | 637 | none |
| Kuiper | 452 | 452 | 452 | 452 | 385 | 385 | none |
| Rassvet | 52 | 52 | 48 | 48 | 27 | 27 | none |
| Globalstar | 93 | 93 | 36 | 36 | 25 | 25 | none |
| Qianfan | 275 | 276 | 253 | 254 | 224 | 224 | L: 0 against 1 |
| Iridium | 104 | 107 | 81 | 81 | 67 | 67 | M: 23 against 26 |
| Guowang (Xingwang) | 293 | 301 | 292 | 299 | 244 | 251 | O: 244 against 251; D: 18 against 20; M: 1 against 2; no letter: 2 against 0 |

## The differences
- **Qianfan, 1.** GCAT's page includes a test satellite, EUHT Jishu Shiyan Weixing (100709), of another owner. Orbit counts by name.
- **Iridium, 3.** GCAT's page counts Iridium 33, destroyed in the collision of 10 February 2009 (GCAT status C), and two Chinese
  mass models named Iridium MFS, among the failed satellites still up. Orbit counts neither: the first is no longer one object, and
  the others were never Iridium satellites.
- **Guowang, 8.** GCAT's page includes eight test satellites with other names and owners: 49112 and 49114 (D), 49113 (M), 52716 to
  52718 (no letter), 62185 and 69972 (O). Two satellites in Orbit's count, 57288 and 57289, also have no letter in the catalog.
  GCAT's page shows all five without a letter in the operational column: 244 + 5, and the two marked O, make 251.

## What this does not test
Whether GCAT's letters are right. The page and the catalog have the same author and the same letters, so agreement shows
only that Orbit reads and groups them as GCAT does. The totals launched differ further, because satellites lost in a launch failure are in a
GCAT table (`ftocat`) that Orbit does not read: 40 of GCAT's 498 Kuiper satellites, for example.
