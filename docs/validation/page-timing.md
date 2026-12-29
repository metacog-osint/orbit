# Page timing (24 Dec 2026)

One load of each page from the live site in a clean headless Chrome (1280 x 900, light theme, empty cache), on one
desktop PC that was busy at the time, so the figures are upper bounds. **Load** is to the `load` event; **blocked** is
the main thread's time in gaps over 50 ms during the first 12 s. Headless Chrome draws the globes and maps in software,
which adds to the blocked time on the home, GEO and footprints pages.

| Page | Load (ms) | Blocked (ms) | Transferred (KB) |
|---|---|---|---|
| `/` | 848 | 2963 | 3170 |
| `/launches` | 515 | 273 | 156 |
| `/reentries` | 580 | 917 | 165 |
| `/geo` | 1357 | 2515 | 1680 |
| `/brief` | 607 | 220 | 49 |
| `/catalog` | 571 | 477 | 171 |
| `/changes` | 540 | 275 | 155 |
| `/constellations` | 825 | 254 | 52 |
| `/imaging` | 502 | 209 | 46 |
| `/footprints` | 764 | 2133 | 898 |
| `/object?norad=25544` | 452 | 1116 | 1068 |
| `/planes` | 626 | 640 | 161 |
| `/rpo-asat` | 537 | 465 | 148 |
| `/sources` | 864 | 186 | 145 |

The same run found no request answering 400 or above, no missing image, and no control without a name apart from the
Cesium credit logo on the home page. Contrast of page text met 4.5:1 (3:1 for large text) in the light and dark themes,
the Cesium credit over the globe apart.
