# Orbit method (`orbit-2.119`, 30 Dec 2026)

## Purpose
The space layer of the suite: what changed in Earth orbit. Planned scope (the private planning notes, program row
and roadmap step 14): catalog changes, launches, manoeuvres and counterspace events. `orbit-2.0` was the first
live slice: launches, scheduled launches, reentries and catalog changes. Launch hazard warnings (`orbit-2.2`), ASAT
test history (`orbit-2.3`), orbit changes in watched objects (`orbit-2.4`) and news headlines for scheduled
launches (`orbit-2.5`) followed; `orbit-2.6` splits orbit changes that disagree, and `orbit-2.7` adds SWF's
rendezvous and proximity operations history. `orbit-2.8` lists low-orbit plane and shape changes only from 1 m/s,
waits for Noisefloor's share of the Space-Track account, and adds baselines from GCAT's history. `orbit-2.9` adds
the launch ledger; `orbit-2.10` adds each payload's orbit from GCAT, Launch's place check on Orbit's hazard areas,
and the ledger's history and GCAT gap on the page; `orbit-2.11` starts Orbit's own daily archive and adds the globe.

Every item is an **observation**: Orbit gives what was measured or reported, flags behaviour by published rules,
and does not say why a satellite moved. Most are tier **routine**; from `orbit-2.49`
two kinds can be tier **anomaly**, each against a baseline from GCAT's own history (see "Anomalies against GCAT's
history" below). Orbit makes no warnings.

## By topic
The sections below stand in the order they were written. This list groups them; a later section can change an earlier one's rule.

- **Rules and scope:** [Purpose](#purpose), [Lanes](#lanes), [Rules](#rules), [Not built](#not-built), [The last N days, and what counts as reentered](#the-last-n-days-and-what-counts-as-reentered-orbit-293-24-dec-2026), [The method stamp is the newest section](#the-method-stamp-is-the-newest-section-orbit-268-9-dec-2026), [The globe's inline styles and credit](#the-globes-inline-styles-and-credit-orbit-2103-28-dec-2026).
- **Launches and new payloads:** [Launch hazard warnings](#launch-hazard-warnings-orbit-22), [Headlines for scheduled launches](#headlines-for-scheduled-launches-orbit-25), [Launch ledger](#launch-ledger-orbit-29-16-nov-2026), [Payload orbits](#payload-orbits-orbit-210-16-nov-2026), [Launch's place check](#launchs-place-check-orbit-210-16-nov-2026), [Paths of new payloads](#paths-of-new-payloads-orbit-212-16-nov-2026), [Launch lanes retired](#launch-lanes-retired-orbit-232-25-nov-2026-ideas69), [Launch items become object items](#launch-items-become-object-items-orbit-274-10-dec-2026), [Neighbours of a new object](#neighbours-of-a-new-object-orbit-279-10-dec-2026), [Links between Orbit and Launch](#links-between-orbit-and-launch-orbit-257-29-nov-2026).
- **Reentries:** [Predicted reentries](#predicted-reentries-orbit-213-17-nov-2026), [Reentry misses in days and hours, and the window first](#reentry-misses-in-days-and-hours-and-the-window-first-orbit-2113-29-dec-2026), [How far off TIP's predictions were](#how-far-off-tips-predictions-were-orbit-266-9-dec-2026), [UK monthly counts](#uk-monthly-counts-orbit-2102-28-dec-2026), [Reentry predictions in the feed](#reentry-predictions-in-the-feed-orbit-285-17-dec-2026).
- **Orbit changes in watched objects:** [Orbit changes in watched objects](#orbit-changes-in-watched-objects-orbit-24), [GEO changes wait for a confirming set](#geo-changes-wait-for-a-confirming-set-orbit-247-27-nov-2026), [GEO north-south episodes at their net size](#geo-north-south-episodes-at-their-net-size-orbit-260-4-dec-2026), [Two changes that nearly cancel](#two-changes-that-nearly-cancel-orbit-2115-29-dec-2026), [Listed changes on objects that cannot manoeuvre](#listed-changes-on-objects-that-cannot-manoeuvre-orbit-2106-28-dec-2026), [What a listed change shows in each orbit](#what-a-listed-change-shows-in-each-orbit-orbit-2118-30-dec-2026), [Intelsat's post-manoeuvre sets, kept for scoring](#intelsats-post-manoeuvre-sets-kept-for-scoring-orbit-276-10-dec-2026), [A stop not yet confirmed](#a-stop-not-yet-confirmed-orbit-278-10-dec-2026), [Old changes and old sets](#old-changes-and-old-sets-orbit-286-23-dec-2026), [Listed changes that were withdrawn or re-dated](#listed-changes-that-were-withdrawn-or-re-dated-orbit-288-23-dec-2026), [Low-orbit manoeuvres against the missions' own records](#low-orbit-manoeuvres-against-the-missions-own-records-orbit-2105-28-dec-2026).
- **The GEO belt:** [The GEO region](#the-geo-region-16-nov-2026-step-2-of-geo-move-planmd), [GEO drift counts the turn of perigee and node](#geo-drift-counts-the-turn-of-perigee-and-node-orbit-298-28-dec-2026), [Element-set history near GEO](#element-set-history-near-geo-orbit-2100-28-dec-2026), [Moves across the whole belt](#moves-across-the-whole-belt-orbit-2108-28-dec-2026), [One list of moves on both pages](#one-list-of-moves-on-both-pages-orbit-2109-28-dec-2026), [The belt by region](#the-belt-by-region-orbit-2111-29-dec-2026),
  [One region on the GEO page](#one-region-on-the-geo-page-orbit-2112-29-dec-2026), [GEO callouts](#geo-callouts-17-nov-2026-step-3-of-geo-move-planmd), [Callout scores: firing and silence apart](#callout-scores-firing-and-silence-apart-orbit-2114-29-dec-2026), [The GEO page](#the-geo-page-18-nov-2026-step-4-of-geo-move-planmd), [What a GEO change did, notable changes and other names](#what-a-geo-change-did-notable-changes-and-other-names-orbit-226-23-nov-2026-ideas249-250-251), [GEO relocation tracker](#geo-relocation-tracker-orbit-227-25-nov-2026-ideas248-calibrated-by-ideas256), [GEO movers: chart, summary and phone tables](#geo-movers-chart-summary-and-phone-tables-orbit-228-24-nov-2026-ideas321), [GEO movers: terms in place, open stop history, last 24 hours](#geo-movers-terms-in-place-open-stop-history-last-24-hours-orbit-229-24-nov-2026-ideas322), [GEO movers: what a stale card keeps, set cadence, C7 beside a mover](#geo-movers-what-a-stale-card-keeps-set-cadence-c7-beside-a-mover-orbit-263-8-dec-2026-ideas248), [GEO relocation feed items](#geo-relocation-feed-items-orbit-230-24-nov-2026-ideas323), [GEO slot search and who held a slot](#geo-slot-search-and-who-held-a-slot-orbit-231-25-nov-2026-ideas366), [GEO uploads never lose what the releases hold](#geo-uploads-never-lose-what-the-releases-hold-orbit-236-26-nov-2026), [GEO two-set rule](#geo-two-set-rule-orbit-238-26-nov-2026-ideas252), [Gaps in public element sets](#gaps-in-public-element-sets-orbit-240-27-nov-2026), [The GEO role list: claim and status](#the-geo-role-list-claim-and-status-orbit-245-27-nov-2026), [The GEO role list: sources that were opened](#the-geo-role-list-sources-that-were-opened-orbit-248-27-nov-2026), [The GEO page's notes and the Footprints cases fold](#the-geo-pages-notes-and-the-footprints-cases-fold-orbit-269-9-dec-2026), [The GEO page's tables open in a window](#the-geo-pages-tables-open-in-a-window-orbit-273-10-dec-2026), [The Belt board and the no-recent-set list fold by part](#the-belt-board-and-the-no-recent-set-list-fold-by-part-orbit-275-10-dec-2026).
- **Satellites, names and constellations:** [Object pages](#object-pages-orbit-220-18-nov-2026), [The satellite map's data](#the-satellite-maps-data-orbit-223-20-nov-2026-ideas71-map-design-approved), [Rocket bodies and debris on the map](#rocket-bodies-and-debris-on-the-map-orbit-251-27-nov-2026), [The satellite map](#the-satellite-map-orbit-224-20-nov-2026-ideas71), [The satellite map's added options](#the-satellite-maps-added-options-orbit-237-26-nov-2026-ideas138), [Current and former names](#current-and-former-names-orbit-233-26-nov-2026-ideas376), [The current declared name beside the catalogue name](#the-current-declared-name-beside-the-catalogue-name-orbit-234-26-nov-2026-ideas379), [Name swaps from the alias file, Prowler, and "PAYLOAD x" placeholders](#name-swaps-from-the-alias-file-prowler-and-payload-x-placeholders-orbit-235-26-nov-2026), [Names registered with the United Nations](#names-registered-with-the-united-nations-orbit-250-27-nov-2026), [Sun-synchronous orbits](#sun-synchronous-orbits-orbit-279-10-dec-2026), [Sun-synchronous upkeep status](#sun-synchronous-upkeep-status-orbit-281-11-dec-2026), [Constellation counts](#constellation-counts-orbit-292-24-dec-2026), [Constellations in the brief files](#constellations-in-the-brief-files-orbit-297-24-dec-2026), [Navigation satellite health](#navigation-satellite-health-orbit-296-24-dec-2026), [Navigation satellite manoeuvres](#navigation-satellite-manoeuvres-orbit-2101-28-dec-2026), [Orbit's detector against CODE's list](#orbits-detector-against-codes-list-orbit-2104-28-dec-2026), [Navigation health when files are late](#navigation-health-when-files-are-late-orbit-2107-28-dec-2026), [Imaging: last acquired and Landsat next due](#imaging-last-acquired-and-landsat-next-due-orbit-252-27-nov-2026), [Whose catalog number it is, and empty replies](#whose-catalog-number-it-is-and-empty-replies-orbit-294-24-dec-2026), [Manoeuvres NOAA announces](#manoeuvres-noaa-announces-orbit-2105-28-dec-2026), [Dates without a year in NOAA's notices](#dates-without-a-year-in-noaas-notices-orbit-2110-29-dec-2026).
- **Counts against normal:** [Baselines from GCAT's history](#baselines-from-gcats-history-orbit-28), [Anomalies against GCAT's history](#anomalies-against-gcats-history-orbit-249-27-nov-2026), [The launch behind a high count](#the-launch-behind-a-high-count-orbit-2117-30-dec-2026).
- **ASAT tests and close approaches:** [Anti-satellite test history](#anti-satellite-test-history-orbit-23), [Rendezvous and proximity operations](#rendezvous-and-proximity-operations-orbit-27).
- **Space weather:** [The space environment beside the records](#the-space-environment-beside-the-records-orbit-282-11-dec-2026), [Whose reading it is: satellites, Ap and the older Kp](#whose-reading-it-is-satellites-ap-and-the-older-kp-orbit-283-16-dec-2026), [The storm mark and the launch's Kp in the feed](#the-storm-mark-and-the-launchs-kp-in-the-feed-orbit-284-16-dec-2026).
- **The feed, the lead and the briefs:** [Daily lead](#daily-lead-orbit-218-18-nov-2026), [Feed contract revision 2.1](#feed-contract-revision-21-orbit-225-23-nov-2026), [One id per feed item; no digest of the watch-list reply; unread GEO day files named](#one-id-per-feed-item-no-digest-of-the-watch-list-reply-unread-geo-day-files-named-orbit-264-9-dec-2026), [Feeds a reader can subscribe to](#feeds-a-reader-can-subscribe-to-orbit-277-10-dec-2026), [Links, tags and countries on every item](#links-tags-and-countries-on-every-item-orbit-287-23-dec-2026), [Which items come first in the feed](#which-items-come-first-in-the-feed-orbit-289-23-dec-2026), [What changed in 1, 7 and 30 days](#what-changed-in-1-7-and-30-days-orbit-290-24-dec-2026).
- **Data files, archives and sources' health:** [Orbit's own daily archive](#orbits-own-daily-archive-orbit-211-16-nov-2026), [Per-source health in the feed](#per-source-health-in-the-feed-orbit-219-18-nov-2026), [Retention](#retention-18-nov-2026-no-program-loses-data-views-may-filter-storage-keeps-all), [Which run asks Space-Track, and what is late](#which-run-asks-space-track-and-what-is-late-orbit-291-24-dec-2026), [Data index and field contracts](#data-index-and-field-contracts-orbit-295-24-dec-2026), [Dated copies of the active satellites](#dated-copies-of-the-active-satellites-orbit-299-28-dec-2026), [Empty lists and zeros say whether the source was read](#empty-lists-and-zeros-say-whether-the-source-was-read-orbit-2119-30-dec-2026).
- **Pages:** [The globe on the home page](#the-globe-on-the-home-page-orbit-2116-29-dec-2026), [The globe](#the-globe-orbit-211-16-nov-2026), [Pages](#pages-orbit-222-20-nov-2026-ideas71-and-ideas83), [Reading order and plain words on the pages](#reading-order-and-plain-words-on-the-pages-orbit-265-9-dec-2026), [The home page opens on the map; long notes fold](#the-home-page-opens-on-the-map-long-notes-fold-orbit-267-9-dec-2026), [Links to Launch and Noisefloor](#links-to-launch-and-noisefloor-orbit-270-9-dec-2026), ["Elsewhere today" on the home page](#elsewhere-today-on-the-home-page-orbit-271-9-dec-2026), [Six tabs](#six-tabs-orbit-272-9-dec-2026), [Worked examples on the Sources page](#worked-examples-on-the-sources-page-orbit-280-11-dec-2026).

## Lanes

| Lane | Source | What Orbit takes |
|---|---|---|
| `catalog` | GCAT (J. McDowell, planet4589.org/space/gcat), CC BY 4.0: `satcat`, `satcat100k`, `auxcat`, `tmpcat`, `launch`, `sites`, `orgs` | Orbital launches in the last 30 days (feed: what GCAT has cataloged from those of the last 7, `orbit-2.74`), reentries dated in the last 30 days (feed: 7), catalog changes between two readings, owner-code counts |
| `upcoming` (retired `orbit-2.32`) | Launch Library 2 (The Space Devs), detailed mode | Launches scheduled in the next 14 days, with the provider's country |
| `ledger` (`orbit-2.9`) (retired `orbit-2.32`) | Orbit's launch ledger from Launch Library 2, on Orbit's public release | Every launch since 1 Jan 2024, checked hourly; the launches GCAT hasn't listed yet |
| `pairs` (`orbit-2.10`) (retired `orbit-2.32`) | The suite's Launch program (launch.theintelligence.company), its published snapshot | Launch's place check on Orbit's own hazard areas and scheduled launches: time and place, grouped, or time only, with azimuth, distance and implied inclination |
| `navwarn` (`orbit-2.2`) (retired `orbit-2.32`) | NGA Maritime Safety Information, in-force daily memoranda (HYDROPAC, HYDROLANT, HYDROARC, NAVAREA IV, NAVAREA XII). Japan Coast Guard NAVAREA XI not read since 14 Nov 2026 (robots.txt) | Navigational warnings in force that name rocket launching, space debris or reentry: areas, windows, cancel times |
| `counterspace` (`orbit-2.3`) | Secure World Foundation, "History of ASAT Testing in Space" sheet (Global Counterspace Capabilities 2026, CC BY-NC 4.0), CSV export | Every anti-satellite test in space SWF lists since 1959, with debris created, re-entered and still on orbit; tests new since Orbit's last reading |
| `decay` (`orbit-2.13`) | Space-Track.org TIP messages (USSPACECOM, 18th Space Defense Squadron), class `tip` | The newest reentry prediction for each object messaged in the last 5 days: predicted time, window, the object's place at that time, next report |
| `rpo` (`orbit-2.7`, matching `orbit-2.16`) | Secure World Foundation, "History of Robotic Rendezvous and Proximity Operations in Space" sheet (same report, CC BY-NC 4.0), CSV export of three data tabs and the About tab | Every rendezvous and proximity operation SWF lists (Commercial/Civil, Military/Intelligence, Planned), in SWF's words, with Orbit's reading of each date and GCAT matches |
| `swx` (`orbit-2.82`) | Noisefloor, the suite's spectrum program: its published space weather file, contract `nf-swx/1` (the values are NOAA Space Weather Prediction Center's) | Kp, Ap and F10.7 into a stored history, the reading as it stands, GOES particle flux; storm windows and the storm mark on low-orbit changes (on the pages; in the feed's items from `orbit-2.84`) |
| `navhealth` (`orbit-2.96`) | International GNSS Service (IGS): the merged broadcast file of all systems, one a day, from its data centre at ESA's GSSC; and IGS's satellite metadata file | Each navigation satellite's messages and health flags for the day, with its catalog number, and what changed from the day before |
| `navburns` (`orbit-2.101`) | Center for Orbit Determination in Europe (CODE), University of Bern: its yearly satellite problem file | The satellite and time of each manoeuvre CODE lists, with the satellite IGS had on that number then. No copy of the file |
| `planned` (`orbit-2.105`) | NOAA, Office of Satellite and Product Operations: its satellite alert messages | What each notice of an orbit manoeuvre says: satellite, days, data window, burn time and size where stated |

GCAT republishes about once a day, at no fixed time (file headers seen 13 Nov 2026 00:21 UTC and 15 Nov 10:18
UTC), so a run reads it within six hours of an update. A run asks each file's Last-Modified date first and downloads
nothing (about 37 MB) unless one has changed.

## Rules
1. **Owners come from GCAT's State column**, which keeps Soviet (SU) objects apart from Russian Federation (RU)
   objects; CelesTrak's owner code CIS merges them. GCAT state codes are mapped to ISO 3166-1 alpha-2 in
   `gcat.STATE_ISO` (F France, J Japan, UK Britain, D Germany, SU Russia for map placement, and so on);
   intergovernmental owners (I-ESA, I-INT and the rest) get no country.
2. **New objects land in `satcat100k`** (catalog numbers 100000 and up) and, before they are numbered, in
   `tmpcat`. Reading only `satcat` misses every recent payload.
3. **A catalog change is the difference between two of Orbit's own readings.** Each reading reduces GCAT to
   `JCAT -> [catalog, number, launch, type, name, launch date, parent, decay date, status, owner, state, orbit]`
   in `data/state/catalog_index.json.gz` and compares it with the reading before. The first reading only sets
   the baseline. A reading with under 90% of the previous reading's objects fails the lane.
4. **A new entry from a launch more than 30 days old** is reported by launch, type and parent (indicator
   OR-IND-2). It can be a release from a host, a breakup, or an object only now identified. Orbit reports which
   objects, not why.
5. **A temporary (`tmpcat`) entry that disappears** is counted as closed, not removed: GCAT moves it to a
   numbered catalog under a new id.
6. **Reentry dates are GCAT's** and are often approximate (`?` in GCAT, `~` on the page).
7. **Who launched and who owns (`orbit-2.1`).** A launch's launching country is its GCAT agency's state code
   from `orgs.tsv` (`ZHSH/CALT` names two agencies); its site's country is the site's state code; each payload's
   owner is its own GCAT state. A scheduled launch's provider country is Launch Library 2's, and its site country
   is the pad's. The two sources can differ: GCAT files Rocket Lab's launches under its New Zealand company
   (RLABN, NZ), Launch Library 2 under the US. Each is shown as its source gives it. Launch items in the feed
   now list the launching country with the site and payload owners; from `orbit-2.74` they are object items and
   name the payload owners only.
8. **A scheduled launch is the provider's or press's schedule**, as Launch Library 2 lists it. It moves, and
   some military launches are listed late or not at all.

## Launch hazard warnings (`orbit-2.2`)
1. **Kept:** a warning whose text names rocket launching (including a suspension), space debris, a space vehicle
   or spacecraft, or reentry. Missile firings and every other hazard are left out.
2. **As written:** areas (lettered sub-areas kept apart), windows and cancel time are the issuer's. Windows are
   expanded to UTC pairs: explicit `DDHHMMZ TO DDHHMMZ` lists, `ALTERNATE` lists (the first is the primary), and
   `HHMMZ TO HHMMZ DAILY d THRU d` repeats (an end before the start runs past midnight). Areas that each carry
   their own windows are joined: windows opening together are one, ending when the last area closes.
   **Times as written** (16 Nov 2026, a parser fix, method unchanged): 2400Z is midnight at the end of that day. A
   window followed by a month takes it as its end's month; one without takes the month of the window listed after
   it (or, after the last named month, before it), a month back (or on) only where the day number jumps by more than
   15 (`310104Z TO 310351Z, 010039Z TO 010326Z SEP`: the first is 31 Aug), so alternates listed out of order a few
   days apart stay in their month. A window or cancel time that does not exist (a typo such as `171190Z`, or the 31st
   of a 30-day month), or a window that ends before it starts, is left out, and the rest of the warning is read.
   Until this fix such a warning raised and was not read, a list like the one above put 28-31 Aug in September, and
   a window ending before it started was read as a month long.
3. **NAVAREA XI is not read directly** (since 14 Nov 2026): the Japan Coast Guard's robots.txt disallows `/TUHO/`,
   where its list and messages sit, for every crawler but the National Diet Library's. NAVAREA XI appears only where
   NGA rebroadcasts it (HYDROPAC, NAVAREA XII). Kept for a source that permits reading: **issue times are JST.** The Japan Coast Guard stamps each warning `発表日時` in Japan time; its own
   in-force list (0499/26, stamped 21:00 on 7 Nov) says "IN FORCE 071200Z", which fixes the offset at nine hours.
4. **One area, many broadcasts.** HYDROPAC rebroadcasts NAVAREA XI and XII warnings. Warnings with the same windows
   and the same vertices (within 0.05 degrees; up to one in five may differ) are one row, NAVAREA XI listed first,
   then NAVAREA IV/XII, then the HYDRO series. Vertices that differ between copies are counted and shown, not
   corrected: on 13 Nov NAVAREA XI 0507/26 gives 19-21N 178-12E where NAVAREA XII 787/26 and HYDROPAC 3256/26 give
   178-21E.
5. **No attribution.** Orbit never says which launch a warning is for. The page shows, as a time coincidence only,
   scheduled launches whose NET falls inside a window of four hours or less, or up to an hour before one opens;
   longer windows (some debris areas stand for most of a day for two weeks) would match nearly everything. A
   coincidence crosses oceans: it is time, not place.
6. **Not for navigation.** The memoranda supplement, and do not replace, the IMO/SOLAS broadcasts; the page says so.
7. **Sources fail apart.** One memo or one NAVAREA XI message that cannot be read is named and skipped; the lane
   fails only when both sources fail, and then keeps its last good copy.
8. **NGA's MSI API** (`msi.nga.mil/api/publications/broadcast-warn`) has answered 503 "under maintenance" since at
   least 6 Nov 2026, and before that served a set frozen at May 2024. Orbit reads the API first and keeps it only
   when its newest warning is under seven days old (NGA issues warnings daily, so an older list is a frozen copy,
   never a quiet sea); otherwise it reads the memoranda, served from the maintenance page (`apology_objects/`).
   The page names the form read and why the API was passed over. Cordon reads NGA the same way.

Not in Orbit's feed: warnings appear on the page and in `snapshot.json` only. COP shows NGA's launch, debris and
reentry warnings from Cordon's copies (14 Nov 2026).

## Anti-satellite test history (`orbit-2.3`)
1. **As SWF compiled it.** Country (SWF lists Soviet tests under Russia), date, target, interceptor and type,
   launch site, whether the target was hit, and SWF's debris counts (U.S. military catalog, generally 10 cm and
   larger). The sheet's own "Last Updated" date is shown; Orbit adds nothing and judges nothing.
2. **Rows dated as a span** ("Aug - Dec 2019", "June-July 1965") are not placed on a day: they are listed apart
   and named on the page, and the parsed tests plus those rows equal SWF's own totals (6,904 pieces created, 2,773
   still on orbit, sheet of 17 Feb 2026).
3. **New tests** are those whose country, date and interceptor were not in Orbit's previous reading. The first
   reading lists none and says so. History, not events: nothing goes into the feed.
4. **Licence:** CC BY-NC 4.0, credited with links to the report and the sheet. Orbit is non-commercial; this
   source may not be reused commercially.

## Rendezvous and proximity operations (`orbit-2.7`)
Source: SWF's RPO sheet, linked from the 2026 report's page under "Additional Information"; the report is CC BY-NC
4.0 (checked 15 Nov 2026). Graded B2, as the ASAT sheet (15 Nov 2026: SWF trusted; Orbit had proposed
B3). Many rows are SWF's reading of public tracking (a purpose, an "Intelligence" category, a span of months), and
the card says so.
1. **SWF's text kept.** Every field as SWF wrote it, its spellings included ("Comos 2521"); the three tabs are
   shown apart, with SWF's column names (client and servicer, target and chaser).
2. **Dates read, not guessed.** SWF's free-text date becomes a start, an end, a precision (day, month or year)
   and whether it is ongoing ("Oct 2014 - Present"). Forms read: "Apr 14, 2005", "Jan 2016", "2026", "Jun 15-29
   2020", "Sept 3-Oct 28 2020", "Mar - Apr 2017", "Aug 2010 - July 2011", "1990-1998", "Oct 2014 - Present",
   "Dec 23, 2008 & Jan 1, 2009" (first to last); a bracketed note such as "(launch)" stays in SWF's text. Any other
   form is listed apart with SWF's text (15 Nov 2026: "Mar - Apr, Sep, Dec 2024" and "Fall 2025").
3. **GCAT matches by name and date only.** A satellite name links to a GCAT payload only when exactly one payload
   of that name (spaces and punctuation ignored; Cosmos read as Kosmos, Shi Jian as SJ, Shiyan as SY, Tongxin Jishu
   Shiyan as TJS) was launched by the operation's last year and had not reentered before its first. Several or
   none: no link. 15 Nov 2026: 78 of 143 names linked; "Luch (Olymp)" is not, since GCAT has more than one Luch.
   **From orbit-2.13 (17 Nov 2026):** of several, the one launched in the 366 days up to the activity's start (its
   start read at SWF's precision) is taken when it is the only one, marked `by` "launch date" and labelled on the
   card. On the 16 Nov rows it changes one link: "Luch (Olymp)", Oct 2014 - Present, to GCAT's Luch of 27 Sep 2014
   (40258), not the Luch of 16 Dec 1994. "Luch", Feb 2019, stays unlinked. Names GCAT spells differently stay
   unlinked (SWF's "SDX01"/"SDX02" are GCAT's SPADEX-A/B; "Luch (Olymp) 2" has no GCAT name match); GSSAP names a
   program, not one satellite.
   **From orbit-2.16 (17 Nov 2026, catalog build step 5):** names are matched on TIC's satellite catalog instead of
   GCAT alone: every name any source gives a payload (Space-Track, GCAT, CelesTrak, Wikidata, the alias file), read
   from the name index `catalog-names.json.gz` on Orbit's public release `catalog` (one request a run; written by
   `catalog.yml`). The same rules apply: one fitting object or none, launch-date tiebreak, and an object two
   sources disagree on fits twice, so it is not linked. A reviewed entry in the alias file
   (`orbit/data/catalog/aliases.yml`: SWF's text, optionally SWF's date text, the object or program, the evidence)
   links first, marked `by` "alias"; a program entry links the program and its members (GSSAP, 8). If the index
   cannot be read, the lane matches on GCAT's names and the alias file, with a note (`names_note`). On the 15 Nov
   rows and the 17 Nov catalog: 99 of 143 names linked (78 before), 6 by the alias file; no link moved to another
   object; two links dropped because sources disagree: "Cosmos 2536" (Space-Track gives it to 44422, GCAT to 44424)
   and "Prowler" (Wikidata's item carries USA 67's number 20963; GCAT lists Prowler apart as A04907). Either can be
   linked only by a reviewed alias entry.
4. **History, not events.** Nothing goes into the feed or onto the map. A changed layout, or a tab with fewer rows
   than a good reading has, fails the lane, which keeps its last good copy.

## Headlines for scheduled launches (`orbit-2.5`)
Source: the Spaceflight News API (Spaceflight News API and The Space Devs), which ties articles to Launch Library 2
launches. No licence or terms stated (read 15 Nov 2026); asked of The Space Devs in writing.
1. **Links only** (15 Nov 2026): headline, outlet, publication time and the link to the outlet's own page.
   Summaries are the publishers' text and images are theirs; neither is kept.
2. **One request a run**, filtered to the Launch Library 2 ids of the launches scheduled in the next 14 days; no
   request when none are. Each launch shows its three newest headlines; a link listed twice is kept once; links
   other than http(s) are dropped.
3. **Not checked.** A headline is the outlet's reporting, shown beside the launch the API ties it to; Orbit does
   not judge it. Graded B3 (Orbit's call). Not in the feed.

## Orbit changes in watched objects (`orbit-2.4`)
Source: Space-Track.org (USSPACECOM, 18th Space Defense Squadron) GP and GP_HISTORY element sets for a private
watch list. Space-Track's documentation gives USSPACECOM's blanket approval to redistribute basic SSA data
"conditioned on appropriate citation". The citation and disclaimer are in `spacetrack-disclaimer.md`, approved by
on 14 Nov 2026, and appear on the card, in `snapshot.json` (`maneuvers.attribution`) and in the footer. The watched
objects' element sets are not republished (the GEO region's and the rocket-body and debris sets are:
`spacetrack-disclaimer.md` section 5). In the feed from 15 Nov 2026 (approved): one item per listed change (kind
`maneuver`, off the map), carrying the citation; COP's gate holds the kind from joins as military context.
1. **Space-Track's limits kept:** at most four requests a run, 2.5 s apart; GP at most once an hour, never at
   :57-:03 or :27-:33; each object's history (60 days) read once and stored, never asked for again. **The account
   is shared** with Noisefloor, whose daily workflow makes one GP query in its step "GEO region (Space-Track)"
   (15 Nov 2026). The hourly limit is the account's, so from `orbit-2.8` Orbit reads that workflow's recent
   runs from GitHub's API just before asking: while a run is going, or within an hour of that step, it keeps its
   last reading and says why on the lane; if GitHub cannot be read it waits too. Noisefloor checks Orbit's
   snapshot the other way (16 Nov 2026). From the GEO region lane (below), the update run also waits for
   Orbit's own workflow `geo.yml`, and that workflow waits for the update run and Noisefloor's. **From
   `orbit-2.21` (18 Nov 2026) neither waits for Noisefloor:** its GEO page moved here and its GP step went with it
   (Noisefloor PR #50), so the update run waits for `geo.yml` only and `geo.yml` for the update run only. Before
   that, any Noisefloor daily run still in progress made Orbit skip, though it no longer queried.
2. **One set per epoch**, the later-created where Space-Track re-issued one.
3. **Change against the object's own noise.** For each pair of consecutive sets: the change in semi-major axis,
   inclination, node and eccentricity, less the object's median drift over that interval (drag decay, nodal
   precession), as along-track (v da / 2a), cross-track (v times the plane angle) and eccentricity (v de / 2)
   velocities. A pair is marked when one term is at least 8 robust deviations (1.4826 x MAD) above the object's
   own median and the total is at least 0.05 m/s; at least 10 pairs are needed first; marks under a day apart are
   one change only when they agree, with the same dominant term and the same sign of semi-major-axis change
   (`orbit-2.6`, 15 Nov 2026). A change is listed only at 0.25 m/s or more in geostationary orbit (0.05 m/s
   elsewhere); smaller ones are counted, not listed. **In low orbit** a change whose largest term is cross-track or
   eccentricity is listed only at 1 m/s or more (`orbit-2.8`, 15 Nov 2026, from the ISS case below); the rest
   are counted, not listed. Every listed change also gives the velocity its net semi-major-axis change alone
   implies (v |da| / 2a, steady drift removed) beside the total, which adds the noisier terms. Geostationary
   objects also show longitude and drift before and after.
4. **What a mark is:** the published orbit moved more than this object's sets usually move. Usually a manoeuvre;
   a re-fit after a tracking gap, a mislabelled set or storm-driven drag in low orbit can give the same. Orbit says
   which object, when and how much, never why; no warnings.
5. **Silence is not quiet.** An object with no new set for 3 days is counted as untracked, and the longest gap
   between sets is kept. A change measured across a gap of 48 hours or more between consecutive sets is labelled
   with that gap on the page (`gap`): it happened somewhere inside it, not at either end (14 Nov 2026, after
   the first live reading timed USA 270's change across three weeks).
6. **The known case** (Shijian-21 towing BeiDou-2 G2, `tools/orbit.py maneuver-case`, run 14 Nov 2026 on 423
   Space-Track sets, 1 Dec 2021 to 1 Mar 2022): G2 raised 1,720 km and SJ-21 1,694 km from 21-25 Jan, SJ-21 back
   down 1,732 km on 26-27 Jan; J. McDowell gave the stack 290 x 3,100 km above GEO (about 1,695 km mean). At
   0.05 m/s the dead G2 also drew four marks of 0.06-0.19 m/s, which cannot be manoeuvres; hence the 0.25 m/s
   geostationary floor, which left G2 one change and SJ-21 six. Joining every change under a day apart made
   SJ-21's approach, docking and tow one change (17-25 Jan); from `orbit-2.6`, joining only changes that agree
   gives SJ-21 fifteen: 17-19 Jan 5.7 m/s lowering, 20-21 Jan 4.3 m/s raising, 21-25 Jan 69.6 m/s (the tow, G2
   69.4 m/s), 26 Jan 70.7 m/s back down. It also splits small corrections, e.g. two 0.4 m/s cross-track marks on
   27 Dec with opposite tiny semi-major-axis changes. Velocities are differences between published orbits,
   not burn records.
7. **The low-orbit known case** (the ISS, `tools/orbit.py maneuver-case iss`, run 15 Nov 2026 on 965 Space-Track
   sets, 15 Jan to 1 Jun 2024, one GP_HISTORY read): scored against the five reboosts NASA's ISS Daily Summary
   Reports announced (27 Jan, 23 Feb, 14 Mar, 25-26 Apr, 24 May; US public domain), a change counting as a hit
   when it comes within 12 hours of NASA's stated time or span. **All five hit**, each as an in-track change
   raising the orbit 1.0-3.1 km. The semi-major-axis change alone gives 1.76 m/s on 23 Feb (NASA 1.725), 1.68 on
   14 Mar (NASA 1.59) and 2.56 for 24 May's two burns (NASA 2.26); the listed totals run higher (2.23-2.25 m/s)
   because they add the noisy cross-track term. **Nine marks are not in NASA's list**, all cross-track or
   eccentricity at 0.28-0.84 m/s with semi-major-axis changes under 0.2 km, near the threshold (z 8-15); in low
   orbit the cross-track noise is 0.32 m/s against 0.006 m/s in-track. Reboosts also drew cross-track marks beside
   them (fit settling after the burn). **The G5 storm of 10-12 May 2024** drew no in-track (drag) mark and one
   0.32 m/s cross-track mark. NASA's reports found may not list every manoeuvre, so an extra mark is "not in this
   list", not proven false. Medium and high orbits are not yet checked against a known case.
   **With the low-orbit rule (`orbit-2.8`)**: still 5 of 5 hits, 0 marks not in NASA's list; 11 cross-track or
   eccentricity marks counted, not listed, over the whole span (the 9 extras plus 2 beside reboosts). The
   semi-major-axis velocity alone: 1.79 m/s on 23 Feb (NASA 1.725), 1.71 on 14 Mar (NASA 1.59). The rule as first
   first worded ("mainly along-track or eccentricity, or cross-track above about 1 m/s") would have kept the
   0.53 m/s eccentricity mark of 28 Apr 2024; the 1 m/s floor applies to eccentricity too, which is what gave the
   approved "drops all 9" result.
8. **Precession at each pair's own rate (`orbit-2.43`, 27 Nov 2026).** The node's J2 precession is removed first at
   the rate each pair's own orbit gives (-1.5 n J2 (Re/p)^2 cos i, the mean of its two sets' rates), and the
   object's median rate then takes only what is left (lunar and solar pull, higher zonal terms). One median rate
   left a decaying low orbit's faster precession in long pairs: synthetic, no burn, 450 km and 51.6 deg decaying
   36 m a day, a 4.5-day gap late in a 120-day history listed 2.5 m/s cross-track. With the change it lists nothing;
   on the three known cases every listed change stays at the same span, totals move by 0.29 m/s at most, and the
   ISS stays 5 of 5 with none outside NASA's list. Scaling noise by pair length was measured and not adopted (it
   added a change outside NASA's list). What the known cases measure, detection and probable false listings
   included: `docs/validation/maneuver-calibration.md`. Station-kept GEO satellites held near zero inclination:
   one north-south burn is often listed as several plane changes, because the sets after it jump back and forth in
   plane before they settle; on six of seven measured satellites the listed total is 2.3-4.4 times the north-south
   need, and counted by episode it is 1.0-1.6 times. The page states this limit.
9. **How soon a change is listed (measured 19-27 Nov 2026).** The lane reads Space-Track when an update run starts
   and the account's hour allows: the hub's dispatch at :55 past 00, 06, 12 and 18 UTC, and every push to main (the
   run's own cron is a late fallback). A change is listed in the run that first reads its set and goes live with
   that run's deploy, about 3 minutes later. Of 84 new element sets of watched objects published in that span, the
   first read came a median 1.6 hours after Space-Track created the set (its `CREATION_DATE`), 90% within 3.8
   hours, longest 5.7 hours. Expect up to about 6 hours when nothing is pushed, and longer when a GEO run's query
   takes the account's hour just before a dispatch: 9 of 112 update runs were held that way, two of them dispatch
   runs (25 Nov 00:55 and 26 Nov 12:55 UTC; the second left 10 hours between reads). Luch (Olymp) 2's set of 21 Nov
   15:41 UTC was created at 19:16 UTC. The run at 19:47 was held by the hour after the 18:56 read, and the run at
   21:06 by the GEO run of 20:56. The change was listed at 00:57 UTC on 22 Nov. Its next set (22 Nov 15:37 UTC,
   created 19:16) was listed at 20:05 UTC the same day.

## GEO changes wait for a confirming set (`orbit-2.47`, 27 Nov 2026)
One element set that lies off the orbit gives two marks: a change to that set and a change back from it, with
opposite signs. On Luch (Olymp) 2's record (13 Mar 2023 to 22 Nov 2026) 42 of 176 listed changes came in 21 such
pairs: two consecutive single-pair changes with the same main term, the first ending where the second begins,
whose inclination (cross-track) or semi-major-axis (in-track) changes have opposite signs and cancel to within half
of the larger.
1. **The rule (`orbit/maneuver.py`, step 8; GEO only, `CONFIRM_REGIMES`):** a change is listed only once the set
   after its first marked pair exists and confirms it: the pair from the set before the change to that next set is
   marked again by the same rule (8 robust deviations of the object's own noise and 0.25 m/s). When it is not, the
   set that ends the first marked pair alone made the change. That set is left out, counted as `one_set`, and the
   rule runs again on the rest, so the return mark it gave goes too. A change whose first marked pair ends at the
   newest set is counted as `awaiting_next_set` and listed when the next set confirms it. Each listed GEO change
   carries `confirmed_by`, the confirming set's epoch. The card's "Counted, not listed" line gives both counts.
2. **Why GEO only:** the pattern was measured at GEO. In low orbit the 1 m/s rule for cross-track and eccentricity
   marks (`orbit-2.8`) already holds back fit noise, and the ISS case lists all five announced reboosts and nothing
   outside NASA's list without this step.
3. **What it costs:** a real change is listed one element set later, and the wait is the gap to that set. On the
   records measured (item 4) the median wait is about 9 to 13 hours: 8.6 h across every judged GEO object, 11.7 h
   on the SJ-21 case and 12.8 h on Luch 2. Where public sets are sparse it is longer: a median of 23.8 h on the GEO
   role list, and as long as the next public set takes. The orbit-change page and the GEO page say so. Luch 2's departure from 62°E (first
   seen in the set of 21 Nov 2026 15:41 UTC, listed at 00:57 UTC on 22 Nov) would have waited for the set of 22 Nov
   15:37 UTC, listed at 20:05 UTC the same day, about 19 hours later. A real burn undone by a second burn before the
   next set reads exactly like one set off the orbit and is not listed; the element sets cannot tell the two apart.
4. **Measured on the record** (delay: the wait the rule adds, from the set before the confirming set to the
   confirming set; the listing lag in item 9 of "Orbit changes in watched objects" comes on top):

   | Record | Listed before | Listed after | Sets left out | Out-and-back pairs before / after | Delay median / 90% / longest |
   |---|---|---|---|---|---|
   | Luch (Olymp) 2 case, 1,349 days | 176 | 119 | 49 | 21 / 1 | 12.8 / 28.4 / 82.9 h |
   | SJ-21 and BeiDou-2 G2 case, Dec 2021 to Feb 2022 | 17 | 15 | 1 | 1 / 0 | 11.7 / 29.4 / 30.7 h |
   | The GEO role list (10 objects, 8 judged), Orbit's sets 1 Jul to 27 Nov 2026 | 35 | 27 (2 awaiting) | 6 | 2 / 1 | 23.8 / 88.6 / 119.7 h |
   | Every judged GEO object in release `geo-2026` (1,748), same span | 8,399 | 6,528 (24 awaiting) | 2,295 | 648 / 104 | 8.6 / 24.1 / 742.7 h |

   SJ-21's tow is still listed (BeiDou-2 G2 raised 1,716 km, SJ-21 raised 1,721 km and returned 1,765 km down); the
   pair it loses is 27-28 Dec 2021 (0.40 m/s each way across a set 12 minutes after the one before). On Luch 2,
   every departure and arrival in M. Langbroek's stop table (`docs/validation/luch2-relocations.md`) that had an
   in-track change of 0.5 m/s or more listed within 2 days still has one (13 of 13; 4 of the 17 dates had none
   before either). The ISS case is unchanged (5 of 5, 10 listed). Across every judged GEO object, 199 of 6,528
   listed changes wait more than 48 hours, each because the object's next set came that much later.
5. **Not measured:** how many of the changes no longer listed were real. No public burn list exists for these
   objects; the rule removes marks that the next set does not support, which is not proof that nothing happened.
   The belt board's orbit changes and the GEO callouts' listed-role changes use the same detector, so they follow
   this rule too; the GEO two-set rule (`orbit-2.38`) is unchanged.

## GEO north-south episodes at their net size (`orbit-2.60`, 4 Dec 2026)
After a north-south station-keeping burn on a GEO satellite held near zero inclination, the published element sets
often jump back and forth in plane for several days, by 0.02-0.03 deg between sets 3-6 hours apart, before they
settle. Each jump was listed, so one burn could be listed as several plane changes whose total ran two to four times
what the burn needed (`docs/validation/maneuver-calibration.md`, "Station-kept GEO satellites held near zero
inclination"). `orbit-2.47` removes few of these: the off sets come several in a row, so each confirms the one before.
1. **The rule (`orbit/maneuver.py`, step 9; GEO only, `EPISODE_REGIMES`):** after `orbit-2.47`, listed changes
   that are mainly cross-track and less than `EPISODE_DAYS` (2 days) apart, from the end of one to the start of the
   next, are one episode. The episode is listed once, from its first change's start to its last change's end. Its
   size is the net plane change: the median orbit normal (sin i sin node, -sin i cos node, cos i) of the
   `EPISODE_SETS` (3) sets before the first change against the 3 sets after the last, less the object's own steady
   drift of that vector (lunar and solar pull, the median rate across its set pairs) over the time between the two
   medians. The orbit normal is used because near zero inclination a 0.02 deg jump also swings the node through
   tens of degrees, and because the angle it turns through is the whole plane change at any inclination (an
   inclined geosynchronous orbit keeps its full inclination change). **Neither window crosses another listed
   change** (any main term) **or a pair of sets 48 hours or more apart**: a window that did would take that
   change's plane change into the episode. A lone change is an episode of one, so it too is re-sized, and it waits
   for 3 sets after it. `di_deg` is the change in median inclination; `da_km` and `dv_sma_ms` are the sums over
   the episode's changes, as before. Each episode carries `episode`: how many changes it holds and what they listed.
2. **Counted, not listed:** an episode whose net plane change is under the 0.25 m/s GEO floor
   (`episode_below_report`): the plane went back where it was. An episode with fewer than 3 sets after it waits
   (`awaiting_settle`) and is listed when they come. The card's "Counted, not listed" line gives these counts and
   the number of plane changes folded into an episode (`episode_merged`).
3. **Left as listed:** in-track and eccentricity changes (relocations, east-west station keeping, SJ-21's tow), a
   cross-track change measured across a tracking gap (the `gap` label, 48 hours or more: sparse sets give no
   settled orbit either side, and gap changes end where the next begins, so chaining them would make one episode
   of weeks), and an episode whose window before or after can't hold 3 sets without crossing another listed
   change or a gap (the start of the record, a relocation just before, BeiDou-2 G2's plane change just after its
   graveyard raise). An episode short of 3 sets only because the record ends there waits.
4. **Measured** (Orbit's public `geo-elements-2026-07..11` sets, 1 Jul to 27 Nov 2026, whole series, `orbit-2.53`
   against `orbit-2.60`; listed cross-track changes and their total; re-measured 4 Dec 2026 with the bounded
   windows: the seven station-kept satellites changed by at most 2 listings, Luch 2, SJ-21 and the all-GEO row as
   shown):

   | Record | Cross-track listed before | After | Total before (m/s) | After (m/s) | Folded / under floor / waiting |
   |---|---|---|---|---|---|
   | Eutelsat 70B | 11 | 11 | 23.6 | 22.8 | 0 / 0 / 0 |
   | Astra 2G | 21 | 14 | 43.6 | 29.7 | 7 / 0 / 0 |
   | SES-11 | 31 | 11 | 74.8 | 25.6 | 20 / 0 / 0 |
   | Turksat 4B | 35 | 19 | 69.4 | 35.2 | 13 / 3 / 0 |
   | IS-15 | 27 | 19 | 34.4 | 18.2 | 6 / 1 / 0 |
   | IS-22 | 34 | 17 | 59.5 | 26.3 | 16 / 0 / 1 |
   | Galaxy 35 | 32 | 21 | 45.3 | 23.2 | 9 / 1 / 0 |
   | Luch (Olymp) 2 case, 1,349 days | 71 | 55 | 78.8 | 65.1 | 8 / 6 / 0 |
   | SJ-21 (49330), Dec 2021 to Feb 2022 | 3 | 3 | 3.4 | 3.4 | 0 / 0 / 0 |
   | Every GEO object in release `geo-2026` (1,755) | 6,138 | 4,069 | 16,019 | 12,016 | - / 208 / 21 |

   The seven station-kept satellites' totals now come to 1.1-1.6 times their north-south need (the calibration
   table). In-track and eccentricity listings are unchanged on every object, so Luch 2's relocations (40 in-track
   listings) and SJ-21's tow and return (69.6 and 70.7 m/s in-track) are listed as before; BeiDou-2 G2's graveyard
   raise and the plane change after it are unchanged. On Luch 2 no episode nets more than 1.05 times what
   it listed. The ISS case is not GEO and is unchanged (5 of 5, 10 listed). Across every GEO object the largest
   cross-track totals that remain are changes across tracking gaps, left as listed.
   Across every GEO object (2,957 episodes) two more things were checked on 4 Dec 2026:
   - **40 episodes net more than 1.5 times what they listed.** 39 are lone changes and all listed under 0.5 m/s
     (0.25-0.49), near the floor; 38 net under 1 m/s. The medians of 3 sets either side take in the scatter of the
     sets themselves (in 12 of the 40 the sets within one window differ by more than the change listed) and part of
     a burn spread over pairs too small to mark. It is not the drift removal: 28 of the 40 net more than 1.5 times
     their listing with no drift removed, and only 5 start within 10 days of the record's start. Together they add
     13.8 m/s to the 4,663 m/s that all episodes net, so they are left as measured.
   - **The longest episode runs 17.9 days** (38867 from 4 Jul, 9 changes); 30 run more than 10 days. Their windows
     are settled (the sets within a window differ by at most 0.91 m/s), and they net 0.03-0.99 times what they
     listed (346 m/s listed, 90 m/s net). North-south burns on a satellite held near zero inclination all push its
     plane the same way, against the lunar and solar drift, so with that drift removed the net over a chain is the
     sum of its burns: their median 0.21 m/s per day is above the drift a burn has to undo (0.11-0.14 m/s per day
     at 0.75-0.95 deg a year) and below the 0.29 m/s per day of shorter episodes. A cap on length would end an
     episode inside the days the sets still jump, and list the jumps again, so there is none.
5. **Not measured:** which of the folded or dropped plane changes were real burns. No operator publishes these
   burns. A real burn undone by a second burn within the episode nets to nothing and is counted, not listed; the
   element sets cannot tell that from sets that jumped and settled. The belt board's orbit changes and the GEO
   callouts' listed-role changes use the same detector, so they follow this rule too.

## Baselines from GCAT's history (`orbit-2.8`)
15 Nov 2026 (decision 8, "GCAT history now, rest later"). Computed in the catalog lane at each new GCAT reading
(`gcat.baseline`), shown in the card `#baseline`; not in the feed.
1. **Windows:** the last 30 days (UTC dates, today included) against each of the 24 windows of 30 days before
   them (about two years). For each row: the recent count, the prior windows' median, lowest and highest, how many
   prior windows were as high or higher, and all 25 counts. "Above" or "below" means outside every prior window,
   not a threshold of Orbit's choosing. A count, never a warning.
2. **Series:** orbital, deep-space and near-orbital launch attempts (GCAT LaunchCode O, D or N, failures included)
   in total, by launching country (each country among the launch's GCAT agencies, once) and by GCAT agency (the 25
   busiest over the span plus any active in the last 30 days); payloads by launch date and owner state (top 30);
   reentries by GCAT decay date and owner state, in total and by owner (top 20).
3. **The newest window fills in late** for payloads and reentries: GCAT adds payloads and dates reentries as it
   learns of them, so a "below" there can be lag. Launches are dated promptly. First measured on the 13 Nov GCAT
   copy: 21 launches in the last 30 days against a prior median of 26 (20 to 41); 83 reentries against 143 (114 to
   274), below every prior window, which is likely lag. Checked 15-16 Nov 2026: the lag isn't seen yet. Between the
   13 and 15 Nov copies GCAT added no reentry dated 17 Oct-12 Nov (80 then, 76 now); the 82 recent ones are spread
   at 2-3 a day across the window rather than thinning toward today; and the four windows before it (139, 123, 119,
   137) are not low. A lag of weeks or more is not ruled out.
   **Measured, `orbit-2.61` (6 Dec 2026).** The daily archive's 19 published reentry counts (18 Nov-6 Dec 2026)
   against one GCAT copy of 6 Dec, which gives today's live count exactly: the newest window was short by a median of
   11 (about 10-15% of 96-117) when first read, the window ending 18 Nov by 21 (87 then, 108 eighteen days later),
   and no window reached 95% of its 6 Dec count within the 18 days measured. Today's copy has 0-3 reentries a day
   for 1-6 Dec against a two-year mean of 5.6. Ending the window earlier doesn't help: on the 6 Dec copy the windows
   ending 14 and 21 days back still sat under every prior window, and those may still be filling. So from
   `orbit-2.61` payloads and reentries are judged on the high side only, in the card and the lead as in the feed
   (`gcat.BASE_LAGGED`): a count under every prior window reads `filling` ("under all 24 so far; GCAT is still
   listing this window"), never `below`, and the lead prints no line for it. Launches keep both sides. The lead
   names the window's last day ("The 30 days to <date>"); the card names both ends. The rule's own flag rate
   (`_flag_rates`) is unchanged; the low side of a lagged series is no longer used anywhere.
4. **Not from GCAT:** catalog additions by date of cataloging (GCAT keeps no such date) and Orbit's own counts
   (listed orbit changes per object, warnings per area). Those come from Orbit's own daily archive (below, from
   `orbit-2.11`), with baselines after 90 days of it.

## Anomalies against GCAT's history (`orbit-2.49`, 27 Nov 2026)
Tier anomaly means unusual against Orbit's own baseline, under the feed contract's revision 2.1 rule. It is a count
or a record, never a warning, a prediction or a judgment of why. Two kinds:
1. **A 30-day count outside every prior window.** A row of the GCAT baselines (above) whose last 30 days are above
   or below all 24 windows of 30 days before them becomes one feed item, `orbit:baseline:<series>:<key>`, off-map,
   linking `/catalog#baseline`. Its `signal` is the recent count against the prior median, with `baseline_n` 24 and
   `exceedance` 1 in 25 (the smallest 24 windows can show).
   - **Which side.** Launch attempts (all, by launching country, by GCAT agency) on either side. Payloads and
     reentries only above: GCAT adds payloads and dates reentries as it learns of them, so a low recent window
     there can be lag (item 3 above). A low launch count says GCAT lists launches one to three days late.
   - **Small counts.** Above needs at least 3 in the recent window; below needs at least 3 in every prior window.
   - **The rule's own flag rate.** `gcat.baseline` counts 24 more windows (four years in all). Each of the 24 prior
     windows is tested against its own 24 before it, per side; the share that would have been flagged is the
     row's `flag_rate` and the item's `baseline_ref.flag_rate`. A series the rule flagged on more than 5% of those
     windows (more than 1 of 24) is not called an anomaly: the kit's cap for a series. A series that grows steadily
     (most launchers' cadence) is above its past often, so this keeps it out.
   - **Freshness.** Items are only made while the baseline's recent window ended within 72 hours of the build. GCAT
     unchanged for longer leaves an old count, so the items drop out until GCAT's next copy.
   - First measured on GCAT's 27 Nov 2026 copy: 90 rows; the rule fired on 3% of past windows above and 0.4% below,
     and 11 rows above and 2 below are over the 5% cap. Three rows qualified: the US and SpaceX launch counts below
     every prior window (8 against 9 to 18, and 7 against 9 to 18; Launch Library 2 also lists 7 SpaceX launches
     for 29 Oct-27 Nov), and Roskosmos (GCAT agency FKA) above (3 against 0 to 2). Reentries (95 against 109 to
     277) were below every window but are not flagged on that side.
2. **A breakup or collision.** A GCAT object with status E (exploded) or C (collided) is rare in GCAT's record:
   one dated in the 24 windows before 27 Nov 2026. Its feed item (`orbit:breakup:<jcat>`) is tier anomaly for 72
   hours from the reading that first listed it, the kit's hold for an event, then routine. GCAT dates breakups late,
   so the hold runs from Orbit's listing (`first_listed` in the snapshot, carried from run to run; `last_change_at`
   is that listing), not from GCAT's breakup date, which stays the item's `event_start`. The item states how many
   breakups GCAT dates in the 24 windows before. A first reading with no earlier one dates each by GCAT's breakup
   date, so the whole record is not called new.

COP reads the tier as it does every program's: an anomaly is unusual against that program's own baseline.

## Orbit's own daily archive (`orbit-2.11`, 16 Nov 2026)
Decision 8's second half (15 Nov 2026). Each run adds itself to one entry per UTC day (`orbit/archive.py`,
schema `orbit-archive/1`), every day kept (no cap since 18 Nov 2026):
1. **Listed orbit changes**, each keyed by NORAD number and start date, with name, regime, size and dominant term,
   on days the lane read Space-Track itself (`ok`, or `unchanged` while it waits out the hour). Only what the page
   lists goes in, with the watched count it already shows; the private watch list does not.
2. **Warning areas in force**, by Orbit's area key, with hazard, regions and every broadcast seen that day, and the
   newest NGA memorandum date and form, so a day read from stale memoranda (the API has answered 503 since at least
   6 Nov) is marked as such rather than read as a quiet day.
3. **Catalog changes by GCAT reading**, keyed by GCAT's own satcat stamp so two runs on one copy count once: added
   (fresh and late), removed, temporary entries closed, changed, owner changes, newly numbered, late launches. GCAT
   keeps no date of cataloging, so a reading's changes are dated by the day Orbit read them.
4. **Coverage:** runs that day and each lane's statuses. A day with no run, or with a lane that failed or was off,
   has no count for that series, never a zero. Baselines start 90 days after the first day and will skip those days.
5. **Where it lives:** `data/state/daily_archive.json` in the Actions cache, published at `/data/archive.json` with
   the site. A run with no local copy reads the published one back (one request to Orbit's own site) and merges it
   day by day, so a lost cache entry does not start the archive over. The page notes the archive under the GCAT
   baselines (days kept, days with no run, the date baselines start).

## Launch ledger (`orbit-2.9`, 16 Nov 2026)
Hourly, one Launch Library 2 request takes the 14 launches from the newest saved launch's NET on, in NET order. The
first is that launch, which verifies it; the rest are new. A by-id lookup (at most one an hour) covers the newest
saved launch when the pull doesn't hold it and, otherwise, the earliest launch in the last 14 days with no final
status (Success, Failure, Partial Failure). Every field change is logged (newest 200 kept). A launch LL2 drops is
kept and marked. A launch Launch Library 2 reports is reported, not measured, like a scheduled launch: kind
observation, status_class reported. The ledger is the suite's shared launch record from 1 Jan 2024; GCAT stays
the record for objects, reentries and the baselines, and `since_gcat` lists what LL2 has and GCAT doesn't yet.

## Payload orbits (`orbit-2.10`, 16 Nov 2026)
Each launch's payloads carry GCAT's own perigee and apogee (km), inclination (degrees) and the date of those
elements (`inc`, `perigee`, `apogee`, `orbit_date`). GCAT writes 0 / 0 / 0.00 before an object has elements and
`-` where none apply: both are null, never an orbit at zero. An escape trajectory's apogee (`Inf`, 95 objects on
13 Nov 2026) is null with its perigee and inclination kept. Negative perigees and apogees (suborbital and
hyperbolic paths) are GCAT's figures, kept as given. Launch reads `inc` from Orbit's snapshot for its joins and
trajectory checks.

## Launch's place check (`orbit-2.10`, 16 Nov 2026)
Orbit's warnings table pairs a scheduled launch and a hazard area on time alone (NET in a window of four hours or
less, or up to an hour before). Launch reads Orbit's areas and scheduled launches each hour and checks place too:
the area's centre inside an azimuth band (+-5 degrees) and a downrange distance seen in that pad's closure history
(x0.5 - 50 NM to x1.25 + 100 NM), or within 1,500 NM where the pad has no history. Orbit reads Launch's rows (lane
`pairs`, one request), keeps the best row for each launch and area, and shows Launch's level, distance, azimuth and
implied inclination under each pairing; a time-and-place pairing still in its window is drawn as a dotted great
circle from the pad to the nearest polygon's centre. Launch's rows can be a run behind Orbit's; a pairing Launch has
not checked says so. Every level is a coincidence, never a finding that an area is for a launch. Source
`tic-launch`, graded B2 (Orbit's call).

## The globe (`orbit-2.11`, 16 Nov 2026)
Decisions 4 (Cesium ion) and 7 (ground tracks only on the 3D view; COP keeps pads). A "Globe (3D)" switch on
the map card loads CesiumJS 1.146.0 (Apache-2.0) and satellite.js 7.1.0 (MIT), both self-hosted in `vendor/`, and
draws the flat map's layers on a globe with the same cards. It adds the satellites whose orbit changes Orbit lists:
each one's place when the page opened and its path over one orbit (a day at GEO), propagated with SGP4 from the
newest Space-Track element set Orbit holds for that object (`elements` on each listed change), with drag, B* and the
mean-motion derivatives set to zero. It is a drawing for orientation, not a tracking product: the set can be days
old and the path drifts from the truth with time. Only listed objects' sets are published; the watch list is not.
Imagery: Cesium ion's world imagery (Bing Maps aerial) with the site's public, read-only token restricted to
Orbit's hosts (repository variable `CESIUM_ION_TOKEN`, written to `data/cesium.json` at build); without it, or if
ion refuses it, Natural Earth II from Cesium's own assets. CesiumWidget only: the Viewer's widgets need eval,
which the CSP forbids.

## Paths of new payloads (`orbit-2.12`, 16 Nov 2026)
Approved 16 Nov 2026. Lane `paths` makes one request a run for CelesTrak's last-30-days GP group (JSON, about
200 objects) and keeps the sets of objects of GCAT's recent launches, by launch tag: every object GCAT lists as a
payload of that launch, and, while GCAT hasn't listed them, any other object of the launch whose name doesn't
mark it as a rocket body, debris or a platform (CelesTrak's "OBJECT A" names stay). Snapshot block
`payload_sets` (`by_launch`, each with NORAD number, name, COSPAR id, `gcat_payload` and `elements`). The globe
draws a launch's payload paths only while that launch is picked, the same way as listed changes' paths (SGP4,
drag left out, for orientation, not for tracking). CelesTrak's policy: one download per 2-hour update; its 403
for a repeat inside an update keeps the previous sets and is not retried. Space-Track stays the source for watched
objects and orbit changes; these sets are never used to find orbit changes. Not in the feed.

## The GEO region (16 Nov 2026; step 2 of `geo-move-plan.md`)
Moved from Noisefloor, where it ran from 27 Oct 2026 (`tools/geo_region.py` there). The GEO belt is Orbit's subject
under the boundary accepted on 16 Nov 2026 (Orbit: what is in orbit, who owns it, what it is doing; Noisefloor:
signals, not objects). Module `orbit/geo_region.py`, command `python tools/orbit.py geo`, workflow `geo.yml`.
1. **Source:** one Space-Track gp query a run for every object near GEO (mean motion 0.9-1.1 rev/day, eccentricity
   under 0.3, not decayed), through Orbit's client and limits (item 1 of the orbit changes above): at most an hour
   after any other gp query on the shared account, checked from GitHub's record of Orbit's update runs (and of
   Noisefloor's daily runs until `orbit-2.21`, 18 Nov 2026); a run inside the hour skips and says so. Plus one CelesTrak request for its GEO group, the
   list of active payloads that the "quiet" event uses (yesterday's list when CelesTrak is not read).
   **When a GEO pull can be late (`orbit-2.62`, 3 Dec 2026):** the slots are 03:15 and 15:15 UTC (the hub's
   dispatch; the cron at :17 is the fallback). A slot skips when an update run queried within the hour, which a push
   to `main` shortly before a slot causes, or when the run fails. Retry slots at 09:17 and 21:17 UTC
   (`geo --upload --retry`) then pull only if the newest GEO pull is 11 hours old or more, so a missed slot is made
   up about six hours later. The fallback cron at 03:17 and 15:17 UTC runs with `--retry` as well, so a fallback that
   GitHub starts hours late, after the dispatch has pulled, asks Space-Track nothing and leaves the account free for the
   update run. Retry runs are cron only, and GitHub starts this account's schedules hours late, so a made-up
   pull can come later still. A retry slot that also finds the account held skips, and the next slot pulls.
2. **Rules unchanged from Noisefloor:** the zone (IADC protected region, GEO +-200 km, inclination 15 deg or less),
   graveyard, below, crossing and inclined regions; 25 km and 0.25 deg edges against flicker; events new,
   returned, arrived, left up, left down, left, quiet and gone between each day's inventory and the day before.
   Checked 16 Nov 2026 on Noisefloor's own day files for 15 and 16 Nov 2026: the same 1,836 objects, regions,
   counts and events (one "quiet", TIANTONG-1 1), from the same gp replies.
3. **Files, public, release `geo-YYYY` of this repository:** `<day>.geo-region.json` (schema `orbit-geo-region/1`:
   regions, counts, events, the objects with their latest elements, the active list used) and
   `geo-elements-YYYY-MM.json.gz` (schema `orbit-geo-elements/1`, every element set held by epoch month from
   1 Jul 2026, the columns Noisefloor's parquet files had). Basic SSA data, redistributed with Space-Track's
   citation as Noisefloor did (15 Nov 2026). Orbit's private watch list is not in them: they hold every
   object near GEO, and the watch-list query stays separate.
4. **History:** imported once from Noisefloor's public releases (`tools/geo_import.py`, workflow `geo-import.yml`;
   no Space-Track request): 508,742 element sets July-November 2026 and 111 day files, measured 16 Nov 2026.
5. **Not yet:** the page (step 4), feed items. Nothing from this lane is on the site or in the feed.

## GEO callouts (17 Nov 2026; step 3 of `geo-move-plan.md`)
`tools/geo_callouts.py`, moved from Noisefloor (`35328c0`) with its pre-registered rules C1-C8, thresholds, cases
and scoring unchanged (`docs/validation/geo-callouts.md`, `geo-callouts-cases.json`, `site_src/geo_roles.json`
copied unchanged). Run at build time only, with numpy and sgp4 pinned in `tools/requirements-callouts.txt`; the
collector and live lanes stay standard library. Published on the GEO page from step 4 (below).
1. **Same results:** on the same input (Noisefloor's parquet of 27 Oct) Noisefloor's script and the port write
   byte-identical files (11,009 callouts). On Orbit's own element history the port matches Noisefloor's held run of
   31 Oct (8 Jul-30 Oct): 11,022 of 11,023 callouts identical, none missing either side; one C2 distance differs
   (SESAT 2 / LDPE-1, 30 Oct, 152.9 vs 152.5 km; both objects' sets are the same in both histories, so probably a
   set published after the held run's pull, unverified). `score` gives Noisefloor's `score-v1.json` exactly (40
   expectations, every case run, every rule's decision).
2. **One input change:** the catalogue (name, owner, type) is the newest entry per object across every day file.
   Noisefloor read the newest file only, so LDPE-2 (54219), gone from the public catalogue on 10 Nov 2026, lost its
   type in any later rerun and with it 14 callouts.
3. **GEO orbit changes: Orbit's rule, not C5 (17 Nov 2026).** Compared on the same element history
   (8 Jul-16 Nov 2026) for the 10 listed-role objects and the GEO objects Orbit watches: C5 marked 53 days, Orbit's
   rule ("Orbit changes in watched objects", item 3: 8 robust deviations of the object's own noise, 0.25 m/s floor at GEO) 29
   changes; 27 agree. C5's 26 others: Luch (Olymp) 2 drifting along the belt (15, 0.06-0.55 m/s, within 2-9 of its
   own noisy baseline), SJ-21 station-keeping (4, 0.20-0.25 m/s), 0.02 deg inclination changes over 7-9 day gaps
   that natural drift explains (3; C5 takes no rate off), USA 324/325 with 2-3 sets (2), and two burns just under
   0.25 m/s. Orbit's 6 others: MEV-1 12-19 Aug (0.77 m/s, the A6 undocking C5 missed) and five MEV-2 cross-track
   changes of 0.32-0.75 m/s. On C5's own published cases Orbit's rule hits 6 of 6 (C5 5 of 6). Known gap: an
   object with under 10 set pairs is not judged (USA 324 moved +0.66 deg/day over a 24-day gap and was not
   marked; from `orbit-2.38` the two-set rule covers such objects). C5 stays in the script as the scored v1 record; the page (step 4) uses Orbit's rule for listed-role
   orbit changes.

## The GEO page (18 Nov 2026; step 4 of `geo-move-plan.md`)
`geo.html`, moved from Noisefloor's /geo page (globe, belt strip, look angles, sun and shadow, relative motion,
closest objects, beams, footprint files, callouts). Page only: nothing new in the feed (callout feed items wait on
approved).
1. **Data** (`tools/geo_page.py`, at build time in the update run): the newest `<day>.geo-region.json` on the
   `geo-YYYY` releases for the objects and the "Active" colour (CelesTrak's active GEO group from the same
   `geo.yml` run, where Noisefloor read its own CelesTrak snapshot), the monthly element files for the tracks
   (SGP4 per element set until the next, as Noisefloor's `geo_globe.py`), 30 days of the day files' events, and
   `site_src/geo_roles.json`. No request to Space-Track or CelesTrak.
2. **RPO pairs (17 Nov 2026, "Add RPO pairs"):** every row of SWF's RPO sheet (lane `rpo`, the snapshot's
   names matched to catalogue numbers) whose chaser and target are both near GEO in today's list, one line per
   chaser-target pair between today's positions. Rows with one end near GEO are counted, not drawn. SWF's date and
   mission text are shown as SWF gives them; today's positions say nothing about how close the two were then.
3. **Callouts:** `geo_callouts.py publish`, the last 14 days of C1-C8 by the frozen v1 rules, except C5 (17
   Nov 2026): listed-role orbit changes are Orbit's rule (`orbit/maneuver.detect` on every set held, 8 robust
   deviations, 0.25 m/s floor at GEO, 10 pairs minimum), listed under C5's id with the change in m/s, its main
   term and, for a pair 48 h or more apart, the gap. Objects with under 10 pairs are listed as not judged.
   First local run (18 Nov 2026, release of 18 Nov 11:55Z): 1,395 callouts 4-17 Nov (C1 378, C2 1,001, C3 2, C4 2,
   C5 6, C6 1, C8 5); C5's six are MEV-1 (inclination 0.03 to 0.54 deg between 5 and 15 Nov; 10.4 and 26.3 m/s
   across gaps) and MEV-2 (0.34-0.75 m/s); USA 324 and 325 not judged. Noisefloor's live file of the same span had
   709 (no C3, C4 or C5); not investigated, since that page retires at step 5 and the port matched the held run.
4. **Self-hosted libraries:** three.js 0.185.0 (`vendor/three/`, `three.module.min.js`, `three.core.min.js`,
   `OrbitControls.js`, MIT; npm tarball sha256 5f52a93f...433d) and Orbit's satellite.js 7.1.0 through
   `geo/satellite.js`. geo.html's import map is the one inline script; its sha256 is in `_headers`' script-src
   (`tests/test_geo_page.py` holds it). The CSP has no `'unsafe-inline'` for styles, so the globe's markup carries
   `data-css` and one MutationObserver applies it through the CSSOM.
5. **Belt board (18 Nov 2026; step 5, "Port to Orbit first"):** `tools/geo_belt.py`, called by `geo_page.py
   build` into `globe.json`'s `belt`, drawn in the page's "Belt board" section. It carries what Noisefloor's CelesTrak
   board (`tools/geo.py`) showed and step 4 did not move, so nothing is lost when Noisefloor's copy retires. Scope:
   CelesTrak's active GEO group (the day file's `active`), as Noisefloor's board, with Orbit's Space-Track sets.
   Class by drift (0.1 deg a day) and inclination (1 deg); close pairs of different owner codes within 100 km at the
   build time by SGP4 from each newest set (one owner code counted, not listed, unless a listed role); orbit changes
   by Orbit's rule (as C5 above) on every active object, ending in the last 7 days, labelled with Noisefloor's kinds
   from the drift and inclination of the sets either side (station-keeping folded; an inclination change of 0.02 deg
   or more on an inclined orbit is its own kind). Objects with under 10 pairs of sets are listed apart with their
   last two sets, not judged. About 10 s of the build (563 objects). Standard library tests (`test_geo_belt.py`,
   positions injected).
   **Checked against Noisefloor's live board, 18 Nov 2026 19:43Z (Noisefloor) and 19:48Z (Orbit):** same 563
   objects and the same classes (362 station-kept, 176 inclined, 25 drifting); close pairs of different owners 17
   of 18 shared, at the same distances; the other one each side differs only by owner code, not position: the
   day file (Space-Track) lists GALAXY 32 and GALAXY 36 as US where CelesTrak's catalogue says ITSO, so Orbit lists
   GALAXY 32 with INTELSAT 40E (28 km) and counts VIASAT 3-F1 with GALAXY 36 (51 km) as one owner; Noisefloor the
   reverse. Same-owner pairs 79 vs 78. Changes other than station-keeping: the same 7 objects (SIRIUS FM-6, TJS-24, HYLAS 2,
   IPSTAR 1, USA 149, QZS-2, BEIDOU 3 IGSO-3); Orbit adds EUTE 16A (0.90 m/s, mostly cross-track). Noisefloor's
   other three: IRNSS-1E (its change ends 11 Nov 17:06Z, 3 hours before the 7-day window), and USA 324 and USA
   325, which have 3 and 2 public sets since 19 Oct, too few for Orbit's rule; they are in the "not judged" list
   with their last two sets (USA 324's drift 0.68 to 0.02 deg a day east between 22 Oct and 15 Nov). Routine
   station-keeping: Orbit 284 against Noisefloor's 135; Orbit's rule marks smaller changes between consecutive sets
   than fixed thresholds on daily snapshots.
6. **The GEO globe's colours (`orbit-2.46`, 27 Nov 2026).** Points on the globe are compared with every other point,
   so each colour mode has to pass the dataviz validator with all pairs (`--pairs all`). The globe is a dark canvas
   in both page themes (`#0b0e12`), so its colours are checked once, in dark mode on that ground. The old palette of
   seven hues and a grey failed: worst colour-blind pair magenta and aqua, Delta E 1.6 (deuteranopia); worst
   normal-vision pair violet and blue, 9.8 (floor 15); the grey `#8e97a3` outside the lightness band. Of the
   reference palette's eight dark hues, no four pass all pairs on `#0b0e12`, and only eight sets of three pass with
   the grey `#616a75` (blue, orange and aqua among them). Each mode now uses at most the three owner hues and the
   grey, at the site's dark token values (`--g-us`, `--g-cn`, `--g-ru`, `--g-other`): worst pair 9.4 colour-blind
   (aqua and orange, deuteranopia) and 16.5 normal vision (grey and aqua), every colour at 3:1 or more on the ground.
   The grey is neutral by design, so the chroma floor is not applied to it.
   - **Owner:** US blue, PRC orange, CIS (Space-Track's code for Russia and the former USSR) aqua, all other owners
     grey, as on the site's other maps. The earlier mode coloured the seven owners with the most objects, so a
     colour followed a rank, not an owner. Any owner can still be found by typing its code in the search box, and
     the selected object's details name it.
   - **Where:** protected zone blue, graveyard orange, crossing the zone aqua; inclined and below the zone share the
     grey (one key entry, "Inclined or below the zone"). The Where filter still shows either alone, and the
     selected object's details name its region.
   - **Type:** payload blue, rocket body orange, debris aqua, other or unknown grey. **Active:** active blue, not
     listed as active orange.
   - **Key and labels:** the key sits under the canvas on the same dark ground, not over it, so no point, label or
     ring passes beneath it. A selected object's name takes the first spot (right, below, above or left of its
     point) that keeps 2 px clear of every other name, every selected point and the view's edge; a name with no
     clear spot is left off the globe, and the panel lists every selected object. With about 1,800 points in the
     belt a name cannot keep clear of every point; its dark halo keeps it readable over them.
   - **Not changed here:** the panel's line charts (up to five nearest objects, keyed by a numbered list) keep five
     line colours, and the overlay rings (RPO pairs, arrivals and departures, callouts) are a second shape on
     the points, not a colour mode, and are checked on their own (next item).
   - **Rings (`orbit-2.53`, 27 Nov 2026).** The rings drawn over points (RPO pairs, arrivals and departures, and the
     callouts) are compared with each other, so they pass the same check, all pairs on `#0b0e12`: RPO red `#e5484d`,
     arrival teal `#009fb3`, callout violet `#9475f5`; worst pair 11.1 colour-blind (violet and teal, deuteranopia)
     and 20.0 normal vision. The old eight callout colours (C1-C8) all sat above the lightness band, and the worst
     colour-blind pair, grey C8 and pink C4, was Delta E 3.7. Every callout now has one ring colour; which rule
     fired is named in the hover card, the panel's list and the key ("Callout: C3, C4"), never by colour alone.

## Predicted reentries (`orbit-2.13`, 17 Nov 2026)
All three items approved, 16 Nov 2026, about 9:15 PM CST. Lane `decay` (`orbit/tip.py`):
log in, one query of Space-Track's class `tip` (messages of the last 5 days, newest first), log out; three
requests a run on the shared account. TIP is not GP, so the account's once-an-hour GP rule and the wait for
Noisefloor's and the GEO run's queries do not apply. Reentry and decay data are basic SSA data under USSPACECOM's
blanket approval, conditioned on citation (`spacetrack-disclaimer.md`); the card and `decay.attribution` carry it.
1. **What is kept:** the newest message for each object (by message time, then message id), its predicted time
   (`DECAY_EPOCH`), `WINDOW` in minutes, direction, latitude and longitude (TIP's 0-360 east turned to east and
   west), inclination, revolution, hours to the next report and USSPACECOM's high-interest flag. GCAT's name, type,
   launch and owner where GCAT's index lists the NORAD number.
2. **Window:** read as plus or minus `WINDOW` minutes around the predicted time. In the first reply (17 Nov 2026)
   it ran at 16-19% of the time left to the predicted reentry, close to the usual rule of a fifth; Space-Track's
   own wording for the field was not found, so this reading is Orbit's. A prediction whose whole window has closed
   is kept for a day, marked closed, then dropped; GCAT dates the reentry itself later (the reentries card).
3. **Place:** where the object would be at the predicted time, not where debris falls. With a window of hours the
   object circles the Earth several times inside it. Not on the flat map or in COP (decision 7: reentries stay
   off the map). From `orbit-2.15`, on the globe only and only when picked: the ground track over the window
   (item 6).
4. USSPACECOM's predictions, quoted as issued: Orbit adds no probability, warning or judgment. In the feed from
   `orbit-2.85` ("Reentry predictions in the feed").
5. Checked on the reply of 17 Nov 2026 03:3x UTC: 191 messages over 14 days, 7 objects with an open window
   (fixture `tests/fixtures/spacetrack_tip_20261117.json`). Early messages give the next report in 72 h, hence
   5 days and not 3.
6. **Reentry tracks on the globe (`orbit-2.15`, "Reentry tracks", 16 Nov 2026 about 10:30 PM CST).** The
   update run's one GP query (the watch list's, orbit changes item 1) also asks for the objects with an open TIP
   window, soonest first, at most 30: no extra request, and the hourly rule unchanged. Lane `decay` now runs
   before `maneuver` so the same run's predictions are used. Their newest sets go to snapshot block
   `reentry_sets` (mean elements plus BSTAR and the mean-motion rate), never into the watch list's store, history
   or report; a set says nothing of the watch list. The globe draws, for the one picked object, the ground track
   from the predicted time minus the window to plus the window (at most 24 h each side), one point a minute, SGP4
   with drag kept, and TIP's point at the predicted time. The object comes down somewhere along the line, not at
   the dot. Checked 17 Nov 2026 on Starlink 5046 (53892, TIP 08:59 UTC +-60 min) with CelesTrak's set of 16 Nov
   22:56 UTC: the line passes within about 100 km of TIP's point (one point a minute limits it) and reaches it about
   3 minutes before TIP's time; with drag left out, 130 km. A drawing for orientation, not a prediction of Orbit's.
7. **TIP against the reentry (`orbit-2.17`, 18 Nov 2026 about 9:40 AM CST).** Space-Track's
   reply covers 5 days and GCAT dated these reentries about 3 days later, so the TIP lane now hands every message of
   the reply on (`decay.all_messages`: NORAD number, message time, predicted time, window, message id) and Orbit's
   daily archive keeps each one once, on the day a run first saw it (`tip`, deduplicated over 10 days; carried or
   failed lanes add nothing). Each run then builds snapshot block `tip_check` (`tip.check`) for objects that came
   down in the last 30 days:
   - **TIP's time after the reentry:** the newest message issued after the time it gives, with a 1-minute window.
     In the 17 Nov reply every object that had come down had one, issued 2-8 hours after the time it gives. A message
     issued late with a wider window (10-60 minutes seen, e.g. 45755 at plus or minus 39) stays a prediction: GCAT
     marks those times uncertain and rounds them (01:00 for TIP's 00:48).
   - **Last prediction:** the newest message issued before that time. `offset_min` is TIP's time after the reentry
     minus the predicted time (positive: later than predicted), `inside` whether it falls within the window,
     `lead_h` the hours from the message to the reentry.
   - **GCAT:** GCAT's reentry time against TIP's time after the reentry (or, without one, the last prediction), with
     GCAT's own uncertain mark. GCAT often takes its time from that same TIP message, so a match is not an
     independent check; differences of a day or more are named on the card, each source as given, without saying
     which is right.
   Checked on the 17 Nov TIP fixture against GCAT's copy of 18 Nov 01:44 GMT: 20 objects with TIP's time after the
   reentry; 17 came down inside the last prediction's window (outside: 45223 +79 min against +-60, 61642 -131 min
   against +-60, 58706 2.3 days early against +-15 h, its last prediction issued 12 h before); GCAT gives the same
   minute for 18 of the 19 it has dated. **Starlink 30221 (57418):** TIP's time after the reentry is 10 Nov 2026
   17:37 UTC, GCAT's 17 Nov 2026 17:37 UTC, exactly 7 days apart. Shown as each gives it. Observations of the two
   records, not a rating of either.

## Daily lead (`orbit-2.18`, 18 Nov 2026)
18 Nov 2026 about 10:30 AM CST: capture the ideas and the plan, then begin with the daily lead
first; readers are "mostly people with some amount of elevated knowledge but there will be people new to this topic
as well". Plan: the private planning notes. Built by `orbit/lead.py` from the
snapshot and the daily archive, no request, at the end of each run (`_archive_run`, after the TIP check).
1. **Lines, in this order, each only when it has something:** objects TIP predicts to reenter in the next 24 hours
   (USSPACECOM's high-interest flags first); objects TIP's messages after the reentry, issued in the last 24 hours,
   put down, with the offset from the last prediction (item 7 of "Predicted reentries"); orbit changes first listed
   in the last 24 hours (by the archive's `maneuver.listed`; without an archive, every listed change is
   new; the rule since `orbit-2.86` is in "Old changes and old sets"); GCAT breakups dated in the last 7 days (GCAT dates them late, so the line says 7 days); GCAT's new copy when
   its satcat stamp is under 24 hours old (new entries, late ones, changed, owner changes, the largest late group);
   orbital launches of the last 24 hours (until launches move to Launch); and the last 30 days against the two
   years before, only where a count falls outside every earlier 30-day window (`gcat._position`'s above or below).
   Names: at most 3 per line, then "and N more".
2. **No silence read as news:** GCAT's satcat stamp over 36 hours old gets its own line naming the copy's time and
   age; a TIP, orbit-change or GCAT lane not read on the run (failed or carried) is named in a last line. When no
   line but those has anything, the page says "Nothing new in the last 24 hours from the sources read on this run".
3. **Form:** each line is text with times, dates and country codes kept apart (`parts`), so the page writes times in
   the viewer's zone and countries by name; a link to its card; and its source. Observations only, in the words the
   cards use. The page puts a "New to this?" list of the terms the lines use (TIP, window, GCAT, orbit change, LEO and
   GEO, breakup, debris and rocket stage) under the lead.
4. **Kept:** snapshot block `lead`; the day's last lead in the daily archive (`days.<date>.lead`,
   `archive.keep_lead`), published with it at `/data/archive.json`, so each day's lead can be cited.
5. Checked on the live snapshot and archive of 18 Nov 2026 16:17 UTC: one object due in the next 24 hours (Starlink
   4334), two down by TIP's messages after the reentry (Starlink 4405, 21 min earlier than predicted; Starlink 1423,
   54 min earlier, both inside the window), GCAT's copy of 01:44 UTC (10 new entries, all late; 40 changed; 9 owner
   changes; largest group 5 pieces of debris from 2026-051), and 87 reentries in 30 days, fewer than in any 30-day
   stretch of the two years before (103-272). The two listed orbit changes, first listed 16 Nov, are not new.

## Per-source health in the feed (`orbit-2.19`, 18 Nov 2026)
A lane that fails keeps its last good copy in the feed, so a reader can't tell a kept item from a fresh one by the
item alone. The feed carries the doctrine kit's per-source `health` block (the form Headwind, Blackout and Elements
use), one entry per source id the items name, from the snapshot's lane records (`feed.source_health`):
`gcat-mcdowell` from `catalog`, `space-track` from `maneuver` (`ll2-thespacedevs` from `upcoming` until
`orbit-2.32`).
1. **Read on this run** (`state: up`, `last_ok` equal to `checked_at`): the lane was fetched, or GCAT said its files
   had not changed, and it was not carried from an earlier run (the archive's `_fresh` rule). Otherwise, in the kit's
   `health_state` words (feed contract revision 2.1): a failed lane is `failing` with its error; one fetched only on
   an earlier run (not run, or carried by `collect --only`) is `stale`; one never fetched or unconfigured (`off`) is
   `never`. The lane's own status stays in `detail`, and a kept copy adds "last good copy kept". A lane absent from
   the snapshot gets no entry.
2. **Why:** COP's ledger reads it, so a kept item neither ends nor counts as seen again (source-level sightings,
   built 15 Nov 2026, landed 18 Nov). A new source id on the items needs its line in `SOURCE_LANES`.

## Object pages (`orbit-2.20`, 18 Nov 2026)
18 Nov 2026 (design the private planning notes, globe option A). Split
agreed the same day with the catalog session: the TIC satellite catalog (build step 6) supplies the data and the rules
note, Orbit draws the page.
1. **Address:** `object.html?n=<NORAD number>`, or `?j=<GCAT JCAT id>` for an object without one (GCAT's `S` ids are
   read as NORAD numbers). Keys only; names never move a page.
2. **Data:** the update run downloads `catalog-shards.tar.gz` from release `catalog` once (`tools/orbit.py
   object-data`, `orbit/objpage.py`) and unpacks it into `site/data/catalog/` (shards, `search.json`, `rules.json`,
   and Orbit's manifest `index.json`). Only the expected file names are written; anything else refuses the whole
   archive and the last copy stays. A missing archive does not stop the deploy; the page says the catalog is not on
   the site.
3. **Search** (`search.js`, on the main page and every object page): loads the index on first use; exact NORAD
   number or JCAT id, then COSPAR ID (a whole launch, "1998-067", lists its pieces in letter order, numbered ones
   first), then names from every source (exact, starting with, a word starting with, containing; payloads and
   objects in orbit first).
4. **The page:** header (each source's status, owner, state and launch date, side by side, with the source named);
   each source's orbit as it states it, never merged (GCAT with its elements' date, CelesTrak with its file's
   time) and the regime it reads as; the globe; what Orbit holds; names and sources; citations. Dates the sources
   give as days are written with their year and never moved to another time zone. A note when the catalog on the
   site is older than the rules note's `stale_after_hours` (36).
5. **Globe (option A):** drawn only from an element set Orbit already holds: a TIP object's set (its ground track over
   an open window, drag kept, with TIP's point), a listed orbit change's newest set, or a new launch's CelesTrak set;
   the newest by epoch, named with its source and epoch. Loaded only on request. Otherwise a to-scale drawing of the
   orbit's size, shape and tilt from the best-ranked source's perigee, apogee and inclination, saying the plane's
   orientation and the object's position are not known from these. No new request. The watch list's other sets
   are never drawn.
6. **What Orbit holds:** TIP messages kept in the daily archive and this run's reply, TIP's check against the
   reentry, GCAT's reentry, listed orbit changes (with the disclaimer's short form and the day first listed), SWF
   RPO rows (the other object linked), GCAT changes from the latest reading, breakups, the launch if within 30 days.
   The section always ends with what Orbit keeps and since when, so an empty section never reads as "nothing
   happened".
7. **Names and sources:** drawn from `rules.json`: names in the catalog's rank order with source, field, basis, read
   date and reference; each source's record side by side; "Sources differ" with the rules note's explanation; name
   swaps touching the object. A decay date is shown only from a source that says the object has left orbit (GCAT gives
   a date for docked and grouped objects too).
8. **Links:** every table row on the main page with a number, and each object named in the daily lead (lead parts
   `{"s": name, "o": key}`), links to its page.
9. Checked 18 Nov 2026 on a local build (live snapshot of 19:26 UTC, the catalog session's local shards): ISS, Prowler
   (A04907), Starlink 30221, USA 270 (globe drawn from its listed change's set), an unknown number, phone width and
   dark mode in headless Edge: no sideways scroll; console errors only a local `favicon.ico` 404 and Cesium's three
   inline-style CSP refusals, which the main page's globe shows too.

## Pages (`orbit-2.22`, 20 Nov 2026; ideas#71 and ideas#83)
19 Nov 2026: every tab is its own page within the program. Orbit's one long page is split into pages that share
one header, one row of page links (the current page marked) and one script, `app.js`, which draws only the cards on
the page it runs on:
- `/` Map: the globe (`orbit-2.116`), the daily lead, tiles, object search and the satellite map with filters (`orbit-2.24`).
- `/launches` ("New in orbit" from `orbit-2.33`): the map, globe and table of what GCAT's launches of the last 7
  days put in orbit, by launch, and a card pointing to Launch for scheduled launches, closures and the ledger
  (`orbit-2.32`).
- `/reentries`: reentries of the last 7 days, predicted reentries (TIP) and TIP against the reentry. "Track on the
  globe" opens the launch page's globe with `launches.html?track=re-<NORAD>`.
- `/catalog`: catalog changes and owner codes, breakups and collisions, the 30-day baseline and archive note.
- `/changes`: orbit changes in watched satellites (with the Space-Track citation), SWF's RPO and ASAT histories.
- `/geo`: the GEO belt, as before. `/sources`: sources and freshness, and links to Orbit's data files (feed,
  snapshot, archive, sources), which moved there from the header.
- `/object`: as before, with the same page row.
A table in `app.js` (`PAGE_OF`) names the page that holds each card and each row-id prefix. A link to a card or row
not on the current page goes to its page; an old `/#section` link on the home page (feeds, COP, bookmarks made before
the split) is sent on to the page that now holds it. The feed's `visual.url` links name the page (`/catalog#breakups`).
A test checks that every card is on exactly one page and every feed and lead link lands on its card.

## The satellite map's data (`orbit-2.23`, 20 Nov 2026; ideas#71, map design approved)
Lane `sats` (`orbit/satmap.py`): CelesTrak's GP group `active` (working satellites; the 18th Space Defense
Squadron's GP data), FORMAT=csv, compressed, **once a UTC day**: a run on a day whose reading is already held asks
nothing. CelesTrak's usage policy (read 20 Nov 2026, updated 16 Nov 2026) states no redistribution or credit terms,
asks for compressed CSV and one download per update, and says to stop at any non-200 reply and leave it for a
person. Any reply but 200 (redirects are not followed) fails the lane, keeps the last file and is recorded in
`data/state/sats_stop.json`; the lane then asks nothing and its status says so. To clear it after looking at the
refusal, commit that record's `at` time as the only content of `orbit/sats_stop_clear.txt`: the push starts a run, the
record moves to `sats_stop_history.jsonl`, and an old clear can never lift a later stop. A timeout gets no reply, so
it is not a stop and the next run asks again. A reading with under 90% of the last reading's objects fails the lane
too. Source row `celestrak-gp-active` (A2, independence group `usspacecom`).

Each object is joined to Orbit's GCAT index by NORAD number for the owner (`group`: us, cn, ru with SU, other; `cc`
the ISO code or GCAT's state code), GCAT's type and launch date; an object GCAT has not numbered stays `other` with
no type. Orbit class from mean motion n (rev/day) and eccentricity e: `heo` from e 0.25; `leo` above n 11.25 (under
128 min a revolution); `geo` at n 0.9-1.1 (about a sidereal day, inclined orbits included); `meo` between; `other`
below n 0.9. Constellation by the start of CelesTrak's name only: Starlink, OneWeb, Kuiper, Iridium, GPS (NAVSTAR),
BeiDou, Galileo (GSAT0nnn). From `orbit-2.37`, also GLONASS (CelesTrak names them COSMOS nnnn with the series in
brackets, "COSMOS 2433 [GLONASS-M]"; a COSMOS name without the bracket is not counted), Guowang (HULIANWANG
DIGUI-nn; China SatNet's test satellites, HULIANWANG JISHU SHIYAN, are not counted) and Qianfan (QIANFAN-n, or
"QIANFAN 16 OBJECT A" before CelesTrak gives the number). On CelesTrak's reading of 26 Nov 2026: 27 GLONASS, 249
Guowang, 275 Qianfan. Published as `/data/sats.json` (`orbit-sats/1`: `fields` and `rows`, rounded to what SGP4 on a map needs);
the snapshot keeps counts only. The map that draws it is the next step of ideas#71; until then the file is unused.

## Rocket bodies and debris on the map (`orbit-2.51`, 27 Nov 2026)
CelesTrak publishes no whole-catalog, rocket-body or debris GP group, so these come from Space-Track: **one GP query a
UTC day** in `catalog.yml`'s run, its own step "Rocket bodies and debris (Space-Track GP, once a day)"
(`orbit/debrismap.py`, `python tools/orbit.py debris-gp`). The query asks class `gp` for `OBJECT_TYPE` ROCKET BODY or
DEBRIS, no decay date, an element set from the last 30 days, and only the columns the map draws (`predicates`); three
requests (log in, the query, log out). It is the account's third GP query, so the hourly rule now holds across three:
the update run's watch-list query and `geo.yml`'s GEO region query each also wait for this step, and this step waits
for both (`spacetrack.FOR_MANEUVER`, `FOR_GEO`, `FOR_DEBRIS`; the check runs after the clear-minute wait, just before
the query). A run that finds the day already read, or another GP query under an hour old, asks nothing; `catalog.yml`
starts three times a day, so a skipped start is read at the next. A step before the query makes the same two checks
and skips the query step when it would ask nothing, so the other two queries wait only for a run that may have asked.
A reply with no usable row keeps the last file.

Rows take the map's own format (`orbit-sats/1`, the fields of `/data/sats.json`): type `R` or `D` in `type`;
Space-Track's COUNTRY_CODE read through the catalog's code table (`stcat.COUNTRY_TO_STATE`) to GCAT's state and ISO
code, so the owner groups and the owner search treat these rows as they treat payloads (CIS is the Russia/USSR group,
shown as SU); a code the table lacks is kept as written, group `other`. Space-Track's own LAUNCH_DATE. No
constellation. Published as `sats-rd.json.gz` on the public release `catalog`, with a dated copy a day on release
`sats-rd-archive-YYYY-MM`; the update run copies it to `/data/sats-rd.json`. Credit: the citation in
`doctrine/spacetrack-disclaimer.md` section 5, carried in the file and shown on the page when the rows are loaded.

On the map, an **Object type** filter: Payloads (on), Rocket bodies and Debris (**off by default**). The second file is
read only when Rocket bodies or Debris is on (link parameter `obj`, e.g. `?obj=p,r,d`); switching those on or off, or
Reset with them on, reloads the page with the new link. The card gives each object's type; an owner Space-Track does
not state reads "Not stated". Near-GEO rocket bodies and debris were already public in the GEO region files.

## Retention (18 Nov 2026: no program loses data; views may filter, storage keeps all)
Public releases, one per month and kind, unique asset names, never clobbered (`orbit/retention.py`, `tests/test_retention.py`);
only what is already public or open-licensed goes there. Space-Track basic SSA data goes there only with its
citation; nothing from the watch list's element sets or case reads.
- Launch ledger: the change log in `launch-ledger.json` is no longer cut at 200 entries.
- Daily archive: no 800-day cap. `update.yml` uploads a dated copy a day as `archive-YYYY-MM-DD.json.gz` to release
  `archive-YYYY-MM` (after the deploy; a failed upload keeps the files as a workflow artifact).
- GCAT catalog changes (CC BY 4.0): every reading's whole diff (added, removed, changed with field before and after,
  owner changes, late groups; no 50-item cut) as `catalog-changes-<read time>.jsonl.gz` on release `catalog-changes-YYYY-MM`.
  The published lists keep their cut of 50.
- TIC catalog: every day's catalog goes to the private archive (lane `catalog-release`). The public weekly copies
  `catalog-<Monday>.json.gz` on release `catalog-archive-2026-11` (16, 23 and 30 Nov 2026) stay; no new weekly copy
  is made from December 2026.
- Map rocket bodies and debris (`orbit-2.51`): `catalog.yml` keeps `sats-rd-<day>.json.gz` for each day read on
  release `sats-rd-archive-YYYY-MM` (Space-Track basic SSA data, published with the citation).
- Map active satellites (`orbit-2.99`): `update.yml` keeps `sats-<day>.json.gz` for each day read on release
  `sats-archive-YYYY-MM` (see "Dated copies of the active satellites").
- Ended NAVAREA warnings: Cordon is the record (it commits `data/navarea.json` hourly and logs changes in its history
  log); Orbit's `navwarn` lane keeps only the areas in force and the daily archive's area keys. No second store.
- Needs a private store, not built (Space-Track data and the watch list may not go in a public repo): the element-set
  store past 120 days, the stored case reads and report (`data/state`), and raw Space-Track replies. Raw replies of
  open sources (NGA warnings, TIP excluded) could go to a public release; SWF sheets are CC BY-NC and CelesTrak
  has no stated redistribution licence, so those wait for a decision.

## Not built
ITU filings (BR IFIC, after ITU's legal office answers).

## The satellite map (`orbit-2.24`, 20 Nov 2026; ideas#71)
`site_src/satmap.js` draws every row of `/data/sats.json` on the home page's Cesium globe as one point, coloured by
owner group (the four validated tokens). Places are SGP4 from the row's element set with drag left out, refreshed
every 2 s in slices across frames. It is a drawing for orientation, not a tracking product. Larger, ringed points are
objects Orbit holds a finding on: a listed orbit change, an SWF RPO row matched to the object, a GCAT breakup, a
payload in CelesTrak's last-30-days group, or a TIP message not yet passed. A mark says Orbit has a record on the
object, nothing more. Filters: owner, orbit class, constellation, hide Starlink, launched in 30 days (GCAT's date or
the last-30-days group), with a finding only. Display: globe or flat map, the selected object's orbit line and ground
track, labels on marked objects when zoomed in. Filters and display options are kept in the URL. A table lists the
first 200 shown objects, those with a finding first. A missing file (Pages answers it with index.html) shows a note,
and without WebGL the filters and the list still work.
**Not built from the approved design:** colour by orbit class. (Rocket bodies and debris, not in the active group,
came in `orbit-2.51`: see "Rocket bodies and debris on the map" below.) Colour by orbit class was dropped on 26 Nov 2026: points on a map are compared with every other colour, not
only a neighbour, so the palette has to pass the dataviz validator with all pairs (`--pairs all`), in light (white
panel) and dark (`#131822`). No four hues from the reference palette's eight do so in both modes, and three hues
with the neutral grey fail too (the grey falls under 15 normal-vision Delta E, and under 6 for deuteranopia, against
magenta, violet or aqua in dark mode). The orbit class stays a filter and a column in the list.
**The owner colours, all pairs (`orbit-2.44`, 27 Nov 2026).** The four owner tokens now pass `--pairs all` in both
modes. The dark grey is `#616a75`, darker than the old `#7d8794`, which fell to 13.1 normal-vision and 5.2
deuteranopia Delta E against the aqua `#199e70`. Dark, on `#131822`: worst pair 9.4 for colour-blind vision (aqua
and orange) and 16.5 for normal vision (grey and aqua), every token at 3:1 or more. Light, on `#ffffff`, unchanged:
worst 8.2 (grey and aqua, protanopia) and 16.1. The grey is neutral by design, so the validator's chroma floor is not
applied to it. In light mode the aqua (2.8:1) and grey (2.3:1) sit under 3:1 on white; every owner chip carries its
flag and code, and each map's list and selected-object details name the owner, which is the relief the validator
asks for.
Rocket bodies and debris have no CelesTrak source. CelesTrak's GP groups (its Current Data page and GP
documentation, read 27 Nov 2026) hold no whole-catalog, rocket-body or debris group: the only debris groups are three
single clouds (FENGYUN 1C, IRIDIUM 33, COSMOS 2251), and the special sets are the GEO protected zone and potential
decays. The whole catalog's element sets come from Space-Track's GP class, whose blanket approval covers
redistribution of basic SSA data with citation; reading it would be a new daily query on Orbit's Space-Track account,
within the request limits Orbit keeps there, so the map does not show these objects until that query is set up. Rocket bodies
and debris near GEO are already published, with the citation, in the GEO region files (`geo-YYYY` releases).

## The satellite map's added options (`orbit-2.37`, 26 Nov 2026; ideas#138)
- **Owner search:** any owner code in the file, typed as the country's name or the code (GCAT's state codes for
  owners that are not countries, such as I-ESA). The owner's colour group is switched on with it. URL `cc`.
- **Launch date:** a from and a to day, both optional, and a "This year" button. An object with no launch date in
  GCAT is left out while a range is set. URL `from`, `to`.
- **Constellation:** GLONASS, Guowang and Qianfan join the list (the data section above).
- **Orbit lines:** the selected object (default), every object shown, or off. "Every object shown" draws the first
  300 in the list's order (objects with a finding first, then by name), each over one revolution centred on the
  map's time, in its owner colour, on the globe only; the line under the count says how many are drawn. URL
  `lines=all` or `lines=0`.
- **Time:** the places, lines and track can be shifted up to 24 h either way (10-minute steps), or run 60 times
  faster; "Now" returns to real time. A run stops at +24 h. The time shown is the viewer's zone, named. The
  further from now, the further SGP4 without drag moves from the real place, most in low orbits. The time is not
  kept in the URL, because a shared link should open on the reader's own now.

## Feed contract revision 2.1 (`orbit-2.25`, 23 Nov 2026)
Every feed item states `subject_id`, `event_start` and `last_change`. Ids that carry a day (the reentry count, late
catalog entries, owner changes) keep it; their `subject_id` does not, so one subject reads as one subject from day to
day. An orbit change keeps its date in `subject_id`, because that date is what tells two changes of one object apart.

Event times: a launch at its time (day precision when GCAT marks the time uncertain); a scheduled launch from NET to
the end of its window, at Launch Library's precision; reentries from the first to the last date in the count; a
breakup on GCAT's date; catalog changes over the two readings between which GCAT made them; an orbit change over the
element sets that show it, which bound the change and do not time a burn.

`last_change` comes from the source's own dates, because Orbit keeps no log of its feed items: `new` for a launch, a
breakup, an orbit change or a catalog change, and `changed` for a Launch Library record (its last edit, which may be
its creation) and for the rolling reentry count (its newest date). Orbit has no anomaly tier, so no item carries
`signal`.

## What a GEO change did, notable changes and other names (`orbit-2.26`, 23 Nov 2026; ideas#249, #250, #251)
23 Nov 2026, after LUCH (OLYMP) 2 (55841) left 62 E: Orbit had listed "8.5 m/s between 15 Oct and 22 Nov" as
one routine row under GCAT's name, and he heard of the move elsewhere ("file all eight, then take on items 1-3").
Modules `orbit/notable.py` and `orbit/names.py`; step `_describe_changes` at the end of every collect, on new and
carried changes alike. No request: the element sets are the watch lane's, the names are the index the `rpo` lane
already reads, the roles are `site_src/geo_roles.json`.
1. **What happened** (a listed geostationary change only). From the set before and the set after: longitude and
   drift on each side (`maneuver.geo_position`), and the kind in the GEO board's words and at its line
   (`DRIFT_KEPT`, 0.1 deg a day; a test holds the two equal): station-keeping, started drifting, stopped drifting,
   drift rate changed (slowed, sped up or reversed). "Left" is used only when the two sets are 0.5 deg or more
   apart in longitude; under that the line says "began to drift from". The height above or below geostationary altitude is the one
   the drift rate implies, from the mean motion. The sentence is stored as lead parts in the change's `what`
   (times written in the viewer's zone on the page, UTC in the feed), and is on the row, in the lead and at the
   head of the feed summary. Measures gain `lon_before_deg`, `lon_after_deg`, `drift_before_deg_day`,
   `drift_after_deg_day`, `alt_after_km`.
2. **How long it had held the earlier longitude** is counted back through the sets Orbit holds for the object
   (every stored set, not the 120-day view) while each is under `DRIFT_KEPT` and within `HELD_LON` (0.5 deg) of
   that longitude. Orbit's sets start 60 days before it first read an object, so when the count reaches the first
   set the line says "in every element set Orbit holds since", never "since".
3. **Notable.** A listed change is notable when the object has a listed role on the GEO page (each role entry
   cites published reporting; a test holds that every entry has a source), the kind is not station-keeping, and
   the drift rate changed by `NOTABLE_RATE` (0.25 deg a day, about 0.7 m/s along track) or more. The floor keeps
   out a roaming inspector edging across the 0.1 line: on the live snapshot of 23 Nov 2026, without it, USA 270
   read as "started drifting" at 0.12 deg a day on a 0.9 m/s change; with it the snapshot's notable changes are
   55841 (62 E, 2.5 deg a day west) and USA 271 (4.4 to 8.9 deg a day west, 12.9 m/s).
   A notable change is the first line of the daily lead while it is new (first listed since the start of
   yesterday, UTC) or its newest set is under 24 hours old, and it is left out of the ordinary orbit-change line.
   The archive's listed row carries `notable` with the kind. `/data/notable.json` (`orbit-notable/1`) holds the
   notable changes of the 30-day window, each readable alone: names, role with its basis and sources, the
   sentence, the sets, the gap. The feed item's title begins "Notable orbit change:"; **its tier stays
   `routine`** and its id is unchanged. A higher tier, or a COP mark, is a separate decision.
4. **What it never says:** why, where the object is going, or which satellite it is near. No likelihood words.
   A pass-by table and a stop projection are ideas#248, with the wording approved first.
5. **Other names.** A lane keeps the name it shows (GCAT's, for orbit changes). `names` on a listed change is
   every other name the TIC catalog's index gives the object: the catalog's display name first, then the
   index's order; a name differing only by case, spacing or punctuation from one already shown is left out, as
   are names a source marks uncertain (ending "?"), bare catalog numbers, and a joined form "A (B)" whose A is
   already shown and whose B is a name of its own ("USA 270 (Hornet 3)" beside "USA 270"). Titles and lead lines show two
   ("Luch-5Kh No. 3, also LUCH (OLYMP) 2 and LUCH-5X (OLYMP-K 2)"); the summary and the row show all. Nothing
   is merged: which source gives which name is on the object's page. A run where the index was not read keeps
   the names set on an earlier run.
6. **Known case** (`tests/test_notable.py`, fixture `luch2_sets_2026.json`: the 91 sets of 55841 in Orbit's public
   GEO release, 1 Jul to 22 Nov 2026): one change, 15 Oct 15:56Z to 22 Nov 15:37Z across an 887.7-hour gap;
   62.00 E to 58.19 E, drift -0.008 to -2.467 deg a day, about 193 km above geostationary altitude; kind
   "started drifting"; notable (role: inspection).
7. **Limits.** The simple longitude holds for low inclinations; an inclined object swings either side of it
   daily. A set fitted during a burn smears the rate. A change measured across a gap happened somewhere inside
   it, and the row and the lead say so. Objects with under 10 set pairs are not judged by that rule; the two-set rule (`orbit-2.38`) marks their changes apart.

## GEO relocation tracker (`orbit-2.27`, 25 Nov 2026; ideas#248, calibrated by ideas#256)
23 Nov 2026, after LUCH (OLYMP) 2 left 62 E: Orbit could say that it moved, not where it is now, what it will
pass or where it stops. Module `tools/geo_tracker.py` (standard library, build time, no request); calibration
`tools/geo_relocations.py` and `docs/validation/luch2-relocations.md` (Luch 2's full history, 2023-2026, read once).
On the GEO page from 24 Nov 2026 (section "Listed satellites on the move", `#movers`), in `globe.json`'s
`belt.movers` and in `data/geo/movers.json`, which the object pages read (item 10).
1. **Scope.** Objects with a listed role (`site_src/geo_roles.json`) that the belt board classes as drifting
   (|drift| 0.1 deg a day or more), from the element sets the GEO run already publishes. Low-inclination longitudes
   (`maneuver.geo_position`); neighbours are station-kept objects (inclination under 1 deg), where the same formula
   holds.
2. **Newest set and now.** Longitude, drift and height above or below GEO at the newest set's epoch, with its age at
   the build time. "Now" is the newest set coasted at its own rate and is always marked extrapolated. A newest set
   older than 3 days (`maneuver.STALE_DAYS`) gives no position now, no pass-by dates and no stop projection: the
   entry says how old the set is and nothing more. On 24 Nov 2026 that held back USA 270, USA 271 and USA 325
   (newest sets 9-22 days old).
3. **Departure.** The last stop in Orbit's own sets (item 6) and its last held set. The start of the move is
   estimated twice, both assuming it sped up uniformly from rest, each naming its sets: from the first moving set's
   distance and rate (t = 2d / v), and, with two moving sets speeding up, from their change in rate (t = v / a).
   Both are clamped to the last held set. Luch 2, 24 Nov 2026: held 61.98 E to 15 Oct 15:56Z; estimates
   19 Nov 13:32Z and 18:04Z. Its feed item keeps its id (`orbit:maneuver:55841:2026-10-15`, the set pair Orbit's
   rule measured); the estimate is a separate field.
4. **Two cases.** "At the last measured rate" (coast): the newest rate held. "Still speeding up": the rate change
   between the last two sets held until 4.5 deg a day (just above Luch 2's fastest, 4.42 in May 2023), then
   coasting; only with 3 moving sets whose rates rise in turn, so two sets give the coast case only. Neither case
   includes braking. On Luch 2's three long moves braking took 10.2-11.8 days from full speed to the stop, so once
   an object brakes, dates further along come later than shown; the note says so once at the top of the section,
   and each table has a one-line reminder (from `orbit-2.28`).
5. **Pass-by table.** Station-kept active objects ahead in the drift direction, grouped into slots 0.3 deg wide, to
   45 days at the coast rate and under one turn of the belt, at most 40 slots; a date for each case. Slots the coast
   case has already passed by the build time are counted, not listed. Dropped once a stop is projected.
6. **Stops.** Held: |drift| under 0.1 deg a day for 2 days or more; runs within 0.2 deg with a break of under
   7 days merge. Turnaround: the drift reverses between two sets both under 0.5 deg a day, outside a stop. Each stop
   lists the three nearest station-kept objects at its departure (now, for a current stop), each placed by its last
   set before then. Checked on Luch 2's 2023-2026 history: all nine stops in Marco Langbroek's published table,
   held stops within 0.07 deg and 2 days; the 62 E stop's nearest is INTELSAT 39 at 0.01 deg.
7. **Brake detection.** From the fastest moving set on, each set's drift is compared with a set at least 0.5 days
   earlier; a fall of 0.05 deg a day or more projects a stop at constant braking (lon + v^2 / 2b in the drift
   direction). A projection is shown only when steady: within 1 deg of the one before it, with no set between
   them that showed no fall. Shown with the station-kept objects within 2 deg of it, the sets it rests on, and the
   object's own record: on Luch 2's long moves steady projections came 7.6-8.6 days before arrival, off by
   0.5-4.6 deg, and in 2025 later ones fell about 2 deg short (a two-stage brake).
8. **What it never says:** why, where the object is going, which satellite it means to approach, or how likely
   anything is. Every figure is arithmetic on public element sets and says how many sets it rests on; the page says
   so in one line (`geo_tracker.NOTE`). Feed tier, item kind and ids are unchanged (a separate decision).
9. **Wording (24 Nov 2026):** a table headed "At the last measured rate", the two
   cases named as in item 4, no likelihood words, the braking note and Luch 2's record of steady projections
   beside it; the estimated start shown on the GEO page and the object page, not in the feed id. A test holds the
   section free of likelihood words.
10. **Where it shows.** The GEO page: one card per mover, those with a current set first; the pass-by table in the
   shared ten-row window (`tic-fold.js`, loaded on the GEO page from this version); stops in a closed list. The
   object page: newest set, now, departure and estimated start, a steady stop projection, and a link to the GEO
   page. Built in the update run by `tools/geo_page.py` (`movers`); a failure there leaves the belt board as it was
   and says the section was not built.

## GEO movers: chart, summary and phone tables (`orbit-2.28`, 24 Nov 2026; ideas#321)

Page only: no new computation beyond the chart's set list, no feed change, and the approved wording for the tracker (item 9
above) stands.
1. **Summary.** A row per mover at the top of "Listed satellites on the move": name (linking to its card,
   `#movers-<norad>`), now (extrapolated) or "no position" for a stale entry, drift, the newest set's age, and its
   state: moving east or west, braking seen, braking with a steady stop projection, or no public set for over
   3 days. On a phone the rows stack.
2. **One caveat.** The not-a-forecast note, the two cases, the braking note and the 3-day rule appear once, under
   the summary; each card keeps a one-line note on its own case, the slots passed or left out, and "No braking
   included".
3. **Chart.** For each mover with a current set, longitude against time: `geo_tracker` adds `track`, the sets from
   7 days before the last held set (or the last 30 days when Orbit's sets show no stop) to the newest, at most 160,
   thinned evenly. Dots are the sets, joined only where the sets are under 2 days apart; a gap of 2 days or more is
   shaded "no public set" (labelled when the label fits inside it); the estimated start of the move is a dotted
   line (a band between the two estimates). From the newest set, the newest rate is carried forward dashed to now
   (a ring, "now") and 7 days on; with a steady stop projection, a dashed level line at the projected stop instead.
   Station-kept satellites passed at that rate are ticks on the dashed line, the nearest at most 4 named. Longitudes
   are unwrapped across 180 deg; east is up; axis dates are UTC days. A label that would touch a mark, a line or
   another label is left out (figure rule: nothing touches); the table lists every slot. Drawn as SVG at
   the box's own width (redrawn on resize), so text stays 12 px on a phone; no inline styles.
4. **Times and owners in the pass-by table.** Each time is shown in the viewer's zone with the zone named, date and
   time on two lines on a phone; a tap swaps it with UTC and back. Owner codes carry CelesTrak's full name on hover,
   and a closed list under each table names every code in it. On a phone the "Degrees ahead" column is hidden (the
   longitude gives it).

## GEO movers: terms in place, open stop history, last 24 hours (`orbit-2.29`, 24 Nov 2026; ideas#322)

1. **Terms.** The caveat block says what an element set is; each card's height above or below geostationary
   altitude says why it drifts (higher: a longer orbit than the Earth's turn, so west; lower, east; about
   0.013 deg a day for each km, from d(lon)/dt = -1.5 (da/a) x 360 deg a day).
2. **From now.** Each pass-by table has a "From now" column, worked out in the viewer's browser from the coast date
   (hours under 2 days, else days; "passed" once the date has gone by).
3. **Stops shown open.** The stop history is a table under its own heading, with the rule for a stop stated.
4. **Last 24 hours.** `geo_tracker` adds `last_day`: the sets in the 24 hours before the build, the drift of the
   newest set before them, and the brake state as of 24 hours ago. The card says how many new public sets came,
   whether the drift changed (by 0.01 deg a day or more), and whether the brake state changed. From the element
   sets themselves; no stored copy of yesterday's page.

## GEO relocation feed items (`orbit-2.30`, 24 Nov 2026; ideas#323)

One feed item per move of a listed-role GEO object, updated in place.

1. **Identity.** `orbit:relocation:<norad>:<estimated start day>`, the same as `subject_id`. The day is the start
   estimated from the first moving set's distance and rate (`geo_tracker.start_estimates`), fixed once that set
   exists; the estimate from the rate change needs a second set and would move the id. A move needs a held stop
   in Orbit's own sets before it: with none, no item. From `orbit-2.55` (27 Nov 2026, ideas#524) the departure
   is the stop as the move left it (`geo_tracker.left_stop`): the stop rules join a pause near the stop's
   longitude to the stop, so a day back under 0.1 deg a day just after the first set over it, seen a run later,
   moved the last held set and with it the id. Now sets under the line that follow the stop's first set over it,
   for under 2 days in all, are part of the move. A hold of 2 days or more after it is a stop again: the object is
   no longer drifting, its item goes, and a later move is a new item. A test pins one id for Luch (Olymp) 2's 2025
   move at every half day from its first moving set to its stop.
2. **Steps** (`steps`, each with the sets it rests on): `move_began` (the last held set and the first moving set;
   `last_change` `new` at the first moving set); `braking` (`braking seen`, or `steady` once the stop projection
   holds, which sets `last_change` `changed` at that set); `stopping` (from `orbit-2.78`: drift under 0.1 deg a day
   in the newest sets, held for under 2 days so far; `last_change` `changed` at the first of them, no end);
   `stopped` (drift under 0.1 deg a day for 2 days, the
   tracker's stop rule; `last_change` `ended` at the stop's first set, `event_end` that day). A stopped move stays
   in the feed for 7 days after its stop began (`geo_tracker.ARRIVED_DAYS`).
3. **Form.** `observation`, `routine`, `geometry` null (off COP's maps, like orbit changes), `event_start` the
   estimated day (`event_time_precision` day). The summary gives the departure longitude, the newest set's time,
   age and drift "at the last measured rate", and the tracker's note. It names no destination: no stop
   projection longitude and no neighbouring satellite. No likelihood words.
4. **Wiring.** The tracker runs after the feed is built, so `tools/geo_page.py` replaces the feed's relocation
   items with this run's (`orbit/feed.merge_relocations`) before the check step lints the feed. A failed tracker
   adds none. Whether a relocation earns a tier above routine is a separate contract question; listed-role objects
   only, nothing from the private watch list.

## GEO slot search and who held a slot (`orbit-2.31`, 25 Nov 2026; ideas#366)

1. **A slot query.** `orbit.py find`, the GEO page's search box and the object search read "12.5W", "12.5° W",
   "12.5 W", "12 West", "36E", "36 East" or signed degrees east ("-12.5", "+36") as a GEO slot
   (`orbit/namepos.parse_slot`; the page scripts carry the same two patterns, checked by a test). The whole query
   must be the slot, so "Intelsat 37e" or "Astra 2E" stay name searches; a bare number stays a NORAD number.
2. **There now.** Objects within 0.5° of the slot (`--window` on the CLI), short way round, so 179.5° E and
   179.5° W are 1° apart. The CLI reads each object's longitude at the GEO page's build time (`globe.json` column
   `lon`, from its newest set; no SGP4 in the CLI); the page uses the time shown. Each with its region and drift.
3. **Named for it.** Names that state a position within 1° of the slot (`TOLERANCE_DEG`; naming schemes as in
   `orbit/namepos.py`), with where the object is now. A name is not a position: most such names are former names.
   Names round the slot to the whole degree, so a whole-degree query says so.
4. **Held it.** `globe.json` `held`: payloads that held a longitude, from every element set Orbit holds (the GEO
   history starts 1 Jul 2026; at most about a year is read). One sample a day at 12:00 UTC from the set in force,
   skipped when that set is over 10 days old or drifts 0.1° a day or more; a stay is a run of such days no more
   than 3 days apart, each within 0.5° of its first day, 7 days or longer. A slot lists the stays whose mean
   longitude is within the window. Librating objects with slow drift can show short stays; payloads only.
5. **The object search** answers a slot query with a link to the GEO page rather than its own list: positions and
   stays are in the GEO page's data, with its time control, and the name rules stay in one place.

## Launch lanes retired (`orbit-2.32`, 25 Nov 2026; ideas#69)
Launch Library 2's schedule, the launch news, the launch ledger and the launch closure areas are the suite's Launch
program's (launch.theintelligence.company), which reads Launch Library 2 and the closure notices itself. Before the lanes retired, Orbit's and Launch's
readings of Launch Library 2 ran side by side for two days (19-21 Nov 2026) and matched: 23 comparison rows, none
with an unexplained difference.
1. **Retired lanes:** `upcoming`, `news`, `ledger`, `navwarn` and `pairs`, with their modules. A collect makes no
   request to Launch Library 2, the Spaceflight News API, NGA or Launch; the snapshot has none of their keys.
2. **Feed:** no `orbit:upcoming:*` items, and the health block no longer names `ll2-thespacedevs`. Launch's feed
   carries scheduled launches as `launch:upcoming:*` (LA-PIR-3); COP ends Orbit's old items when Orbit is read.
   OR-PIR-3 stays in the register, noted, so older items still resolve.
3. **Ledger:** Orbit's last `launch-ledger.json` stays on its release `ledger`, frozen, with a "moved to Launch"
   note in the release text; the private archive keeps its dated copies. `ledger.yml` was removed once the suite's
   dispatcher stopped starting it.
4. **Launches page:** the map and globe draw GCAT's launches of the last 7 days (each with its payloads and their
   orbits, and their paths on the globe); pads, hazard areas, ledger history and Launch's lines are gone. A card
   under the old ids `#upcoming`, `#hazards` and `#ledger` points to Launch, so older links still land.
5. **Daily archive:** `navwarn` days to 25 Nov 2026 stay as they are; no new ones are added.
6. **Sources:** `ll2-thespacedevs`, `snapi-thespacedevs`, `nga-msi` and `tic-launch` are `excluded`, each noted
   `retired: orbit-2.32`. Orbit still reads GCAT's launch list, and Launch still reads Orbit's GCAT `launches`.

## Current and former names (`orbit-2.33`, 26 Nov 2026; ideas#376)

1. **Where it comes from.** An alias-file name entry may say `status: current` or `status: former`, a former name
   with `until`, the day it stopped being the name. The status is TIC's reading of the entry's evidence; an entry
   without one says nothing either way.
2. **Search index.** `search.json` (`tic-catalog-search/1`) gains `name_status`, {key: [[name, status, until]]},
   holding only marked names; readers that ignore it are unaffected. The object shards carry `status` and `until`
   on the alias file's name records.
3. **Where it shows.** `orbit.py find` (name and slot queries), the object page's names table, and the GEO page:
   the "Names that state another position" table, the object card and the slot search list (`globe.json`
   `name_positions` columns `status` and `until`). Names match loosely (`namepos.compact`), so another source's
   spelling of the same name takes the mark. A name without a status shows as before.

## The current declared name beside the catalogue name (`orbit-2.34`, 26 Nov 2026; ideas#379)

1. **Rule.** The display name stays the ranked source's (Space-Track first); keys and joins are unchanged. When the
   alias file declares the object's current name (basis `declared`, status `current`) and it differs from the
   display name, it shows beside it as "now <name>". Example: 33459 reads "EUTE HOT BIRD 13C (HB 9) now Eutelsat 50
   West A".
2. **Data.** `search.json` (`tic-catalog-search/1`) gains `now_names`, {key: name}; `globe.json` carries the same
   for the GEO objects. Readers that ignore them are unaffected.
3. **Where it shows.** The object page heading, the site search results, and the GEO page's object card, search
   list and slot search list. A former name, an attributed name or no alias entry shows nothing new.

## Name swaps from the alias file, Prowler, and "PAYLOAD x" placeholders (`orbit-2.35`, 26 Nov 2026)

1. **Swap entries.** The alias file can record that sources give one payload name to different numbers: a `swap`
   entry names the disputed name and gives each source's claim (source, date read, NORAD number, the source's own
   spelling). It joins the name swaps the build finds by itself and shows on each object's page under "Name swaps".
   Nothing is reassigned; feeds and keys keep each source's numbers. First entries: Cosmos 2536, 2537 and 2538
   (44422-44424), which GCAT names one place over from Space-Track and CelesTrak.
2. **Prowler.** SWF's RPO row "Prowler" (1990-1998) links to GCAT's unnumbered object A04907 (1990-097E, launched
   1990-11-15 on STS-38, GEO), the piece Wikidata's Prowler item also gives. The NORAD number on that Wikidata item,
   20963, is USA 67 (1990-097B) in GCAT, Space-Track and CelesTrak, so it is not used.
3. **Placeholders.** Space-Track's "PAYLOAD A" to "PAYLOAD C" (for example SJ-15, 39210) are treated like
   "OBJECT A": shown, with the best-ranked real name beside them ("PAYLOAD C (Shi Jian 15)"), and not used to find
   name swaps.

## GEO uploads never lose what the releases hold (`orbit-2.36`, 26 Nov 2026)

Each GEO run (workflow `geo.yml`, `python tools/orbit.py geo --upload`) downloads the files it extends from the
public releases `geo-YYYY`, adds the day's element sets and replaces them. Until this version, a failed download
was treated as a missing file, so the month file was rebuilt from that one reply's sets and uploaded over the
release's copy (reproduced offline: 300 sets to 5). No loss had happened. The run now stops, exit 1 with nothing
uploaded, when:

1. **A file the release holds does not download whole:** an error, or a size other than the release lists. Absence
   is read from the release's own file list; a list that cannot be read stops the run too.
2. **A month's file is missing from its release when the month cannot be new.** A month file is started only in its
   own month (or later), never rebuilt for a month that has passed. From `orbit-2.41` (27 Nov 2026), a missing file
   of the current month stops the run too when the release holds a day file (`YYYY-MM-DD.geo-region.json`) of that
   month: the run that wrote that day file also wrote the month's element sets, so the file was there and has gone.
   Two ways there: `gh release upload --clobber` removes the old file before it uploads the new one, so an upload
   that fails in between leaves the release without the file; or a file removed by hand. Before this, the next run
   took the month as new and rebuilt it from its one reply (reproduced offline: November's 180 sets to 55, exit 0,
   nothing archived because nothing was replaced). The run's message points to the private archive's copies (lanes
   `geo-release` and `geo-reply`), from which a person restores the file before the next run. A month's first run,
   with no day file of the month on the release yet, still starts its file. From 3 Dec 2026 the day file counts
   only if it carries sets of that month: the run reads the newest day file of the month and takes the month as
   new when none of its objects' newest sets is dated in it. The first run of December 2026 (05:52Z, 1 Dec) wrote
   day file 2026-12-01 with every newest set from November, so it started no December file, and each later run
   took December as lost and stopped (1-3 Dec). A day file that carries no objects still counts as started.
3. **An upload would drop an element set.** Before uploading, the release's copy is downloaded again, and a month
   file that would lose any (NORAD number, epoch) the release holds is refused.
4. **The private archive copy fails.** Each gp reply goes to the private repository `metacog-osint/tic-archive`
   (`tools/tic_archive.py`, lane `geo-reply`) right after the query, so a stopped run's sets are kept. Every release
   file is copied there (lane `geo-release`) before it is replaced: dated snapshots, nothing replaced in the
   archive. The raw replies stay private, as the update run's do.

`tools/geo_import.py` (the one-off import from Noisefloor) passes no archive, so a re-run cannot replace a file
the release holds. Tests: `tests/test_geo_region.py`, classes `ReleaseGuard` and `ArchiveCopy`.

**Uploads swap in (`orbit-2.56`, 27 Nov 2026).** `gh release upload --clobber` removes the old copy before it
uploads the new one, so an upload that failed midway left the release without the file, and from `orbit-2.41` the
next run stopped until a person restored it. Each file now goes up under a temporary name, `<name>.part` (any
earlier `.part` of that name is removed first). Only when GitHub lists it whole, at the local file's size, is the
old copy removed and the `.part` renamed. The release is without the file only between those two short calls.
At each failure point the release keeps its file:
- the upload fails or arrives short: the old copy stays, and the next run uploads again;
- the old copy cannot be removed: it stays, and the `.part` beside it is never read;
- the rename fails: a whole `.part` is left with no old copy. The next listing (`release_assets`, before
  `check_new_months` reads it) finishes the rename and logs it, so the month is not taken as lost.

A `.part` that GitHub does not list as wholly uploaded is never renamed in. Tests: class `UploadSwap`.

**The catalog release swaps in too (`orbit-2.59`, 3 Dec 2026).** Release `catalog` had the same gap: an upload
that failed after `--clobber` removed the old copy left the release without that file. For the decay store
(`spacetrack-decay.json.gz`) that stops every later catalog run (the release exists but the store does not
download), so the next run does not rebuild it; a lost `catalog-sources.json` loses the CelesTrak and Wikidata
read dates and any hold; the catalog, names and shard files are missing from the site until the next due read.
`stcat.release_put` now swaps each file in the same way (`geo_region._swap_in`), the debris map file included.
`stcat.release_get` lists the release first (`geo_region.release_assets`), which finishes a whole `.part` left
by a failed rename, so the run reads on; a listing that fails stops the run, nothing read. The archive copy
before a due read (`release_copy`) skips `.part` files. Tests: `tests/test_stcat.py`, class `UploadSwap`.

## GEO two-set rule (`orbit-2.38`, 26 Nov 2026; ideas#252)
Orbit's rule ("Orbit changes in watched objects") judges an object against its own noise and needs 10 pairs of
sets. An object with fewer public sets could move along the belt unmarked: USA 324 stopped drifting inside a
24-day gap between its third and fourth sets. The belt board (`tools/geo_belt.py`, `globe.json`'s `belt.two_set`)
now runs a second rule on those objects only.
1. **Scope:** the objects the belt board lists as not judged (under 10 pairs), each pair of consecutive sets ending
   in the last 30 days. Listed apart from the board's orbit changes and never merged with them, so a reader cannot
   take a two-set mark for a change measured against the object's own noise. On the history from 1 Jul 2026,
   Orbit's rule listed every change the two-set rule found on objects it judges (280 of 280).
2. **What natural drift alone explains:** Earth's triaxiality accelerates an uncontrolled GEO object's drift by
   up to about 0.0017 deg a day² (`A_NAT`; Soop, *Handbook of Geostationary Orbits*, 1994). Over a gap of `t` days
   that changes the drift by up to `A_NAT x t`. With a constant acceleration the mean longitude follows the mean of
   the two drifts times the gap exactly; the rule allows `A_NAT x t² / 2` off that path for an acceleration that
   changes along the way.
3. **Tests** (drift from mean motion, as the board's classes; mean longitude = RAAN + argument of perigee + mean
   anomaly - GMST at each epoch):
   - drift: the drift changed by 0.088 deg a day (Orbit's 0.25 m/s GEO floor; 0.352 deg a day per m/s) plus
     `A_NAT x t`;
   - class: the object crossed 0.1 deg a day (held to drifting, or back) with a drift change of 0.02 deg a day
     plus `A_NAT x t`;
   - longitude: the second set's mean longitude is 0.5 deg plus `A_NAT x t² / 2` or more off the mean-of-drifts
     path from the first. This catches a move that started and stopped inside the gap, with both sets held.
   Any one test marks the pair. The mark carries the two epochs, the gap in hours, both drifts and longitudes,
   the natural path's longitude, the tests met and the allowances used, and a kind: started drifting, stopped
   drifting, drift rate changed, moved inside the gap, or drift changed with the object held either side.
4. **Limits:** two sets say that something changed between them, not when or how; the change can sit anywhere in
   the gap, and the mark carries the gap. A single set with a poor fit can mark a change and its return. A steady
   drift with no change (USA 325, 24.6 days) is not marked; the object stays in the drifting list. Never says why
   an object moved.
5. **Checks** (`docs/validation/geo-two-set.md`): 208,793 pairs of the 554 active objects, 1 Jul-26 Nov 2026,
   291 marked. On objects not judged at the time: USA 324's stop (found) and 10 marks in the first 8 days of the
   history, when every object had few sets. Luch (Olymp) 2's start across its 37-day gap is found by both rules
   from the same 21 Nov set. The page does not draw `belt.two_set` yet; the data is in `globe.json`.

## Gaps in public element sets (`orbit-2.40`, 27 Nov 2026)
Space-Track's public data holds element sets for some listed-role GEO satellites days or weeks apart. Luch (Olymp) 2
had none from 15 Oct to 21 Nov 2026 (37 days): the day files' "quiet" event of 22 Oct recorded the start, the GEO
page showed nothing, and when its sets came back it had left 62 E. Module `tools/geo_gaps.py` (standard library,
build time, no request), called by `tools/geo_page.py` into `globe.json`'s `set_gaps`; GEO page section "Listed
satellites with no recent public set" (`#set-gaps`); one line in the daily lead.
1. **Scope.** The objects with a listed role (`site_src/geo_roles.json`), in any region, whether or not CelesTrak
   lists them as active. The day files' "quiet" event covers active payloads in the zone only: USA 271 (in the
   graveyard) and SJ-21 and SJ-25 (crossing the zone) are outside it.
2. **Listed.** An object whose newest set in Orbit's files is 7 days old or more at the page's build time
   (`geo_region.QUIET_DAYS`, the age the "quiet" event uses), with the set's epoch, its age, the longitude and drift
   it gives (low-inclination formula, as the tracker), the day of the GEO run whose day file first carried it, and
   the object's earlier gaps of 7 days or more between consecutive sets in Orbit's files (how many, the longest).
   Every listed-role object's newest set is in a closed list below.
3. **A set again.** Each day file's newest epoch for the object is compared with the day file before it. A newer
   set counts when the newest set before it was 7 days old or more at the new file's read time (`fetched_utc`):
   when the list in item 2 would have held the object just before. That includes every gap of 7 days or more
   between two epochs, and also a set that reached Orbit's files late: MEV-1's set of 22 Nov 2026 23:29Z was first
   read on 24 Nov at 23:57Z, after its set of 16 Nov 18:43Z had passed 7 days old there; the two epochs are 6.2
   days apart, so the entry is marked `late`. The pair shown is the widest between consecutive sets from that
   newest set to the new file's. Listed for 30 days after the read. The day files imported from Noisefloor (to
   26 Oct 2026) hold no read time; there only sets 7 days or more apart count.
4. **Daily lead.** One line (kind `geo_sets`, after the notable lines, linked to `geo.html#set-gaps`) when, in the
   24 hours before the lead's time, a listed object's newest set passed 7 days old, or a set again (item 3) was
   first read; at most 3 names in each part, and the read time of Orbit's GEO files. The collect writes the lead
   before the update run downloads the GEO release, so the GEO page's build adds the line to the site's
   `snapshot.json` and to the day's lead in the daily archive (`data/state/daily_archive.json` and the site's
   copy) when that lead is this run's. Until then the lead carries a line saying the check was not made, which
   stays if the GEO step fails. GEO files read more than 36 hours before the lead give a line saying how old they
   are instead.
5. **Wording.** About the source, never the satellite: "no public set", never quiet, inactive or holding its slot,
   and never why no set was published. No public set is not the same as no movement. Across their gaps in Orbit's
   files, USA 325's longitude went from 154.76 E to 138.69 E (24.6 days), USA 324's from 108.54 E to 121.36 E
   (24.1 days), SJ-17's from 45.68 E to 34.96 E (7.2 days) and Luch 2's from 62.00 E to 60.29 E (37 days). A test
   holds the section, its note and the lead line free of "quiet", "inactive", "dormant" and likelihood words.
6. **Checks** (`tests/test_geo_gaps.py`; fixture `geo_set_gaps_2026.json`, the ten listed objects' sets
   1 Jul-26 Nov 2026 and their day-file entries from 1 Oct). Day file of 22 Oct: Luch 2 (newest set 15 Oct 15:56Z)
   and SJ-25 (15 Oct 18:06Z) pass 7 days that day and are the lead's names; the day file's own "quiet" event has
   Luch 2 only. Day file of 21 Nov (read 20:57Z): both come back after 37 days. Day file of 22 Nov: USA 324 and USA
   325 pass 7 days, as that file's "quiet" events also record. At 03:00Z on 27 Nov 2026, three are listed: USA 270
   (newest set 24.8 days old), USA 271 (24.6) and USA 325 (11.7).
## The GEO role list: claim and status (`orbit-2.45`, 27 Nov 2026)
`site_src/geo_roles.json` holds 20 objects (`docs/validation/geo-board.md`). Each entry carries, besides its role,
basis and sources, a `claim` (`declared`: the operator's or the state's own description; `attributed`: an
assessment by analysts, tracking firms or another government, named in the basis), a `status` (`active`,
`retired` or `uncertain`), a `status_date` (YYYY-MM or YYYY-MM-DD: the date of the newest source behind the status)
and a `status_note` saying who reports it. `uncertain` means no recent report was found, and the date is that of
the newest source. The GEO page shows the claim and the status in the role table and on the object card.
`check_roles` (`orbit/notable.py`) refuses an entry without a source as [label, https URL], a claim, a status,
a status date (not after today) or a note; `orbit.py check` runs it and `tests/test_geo_roles.py` holds it. The
status is the sources' word, never Orbit's reading of the element sets, except where the note says Orbit measured it.
## The GEO role list: sources that were opened (`orbit-2.48`, 27 Nov 2026)
Every entry in `site_src/geo_roles.json` rests on a source that was opened and says what the basis says. A source
the list cites but could not open (a paywall, an HTTP 403 to scripts) is written `[label, URL, "not opened"]`; the
page adds "(not opened)" to its label. An entry none of whose sources was opened is refused by `check_roles`
(`orbit/notable.py`, run by `orbit.py check` and held by `tests/test_geo_role_sources.py`) and, should one reach
the file, is left off the page and out of the notable rule. A role is never listed on a source nobody read.
SJ-17 (41838): its earlier basis cited a SpacePolicyOnline article (5 Feb 2022) that covers SJ-21 and never names
SJ-17. The basis now rests on SWF's fact sheet "Chinese Military and Intelligence Rendezvous and Proximity
Operations" (June 2026): China declared the satellite a test of advanced technologies; SWF reports it circumnavigated
ChinaSat-5A in Nov 2016, came within 1.5 km of ChinaSat-1C on 29 Jul 2018, and made RPO with ChinaSat-6B and
Shijian-20 in 2020. The Space Review (Matthew Mowthorpe and Markos Trichas, 1 Aug 2022) and Defense One (David D.
Chen and Peter W. Singer, 20 May 2024) report the same approaches.

## Names registered with the United Nations (`orbit-2.50`, 27 Nov 2026)
Source: the UN Register of Objects Launched into Outer Space, read through UNOOSA's Online Index
(`orbit/unregister.py`). The UN's terms permit personal, non-commercial use and bar redistributing or compiling the
Index, so Orbit publishes no register table and imports nothing in bulk.

1. **Requests.** On a person's request only: one request per COSPAR id, at most 10 ids a call, 3 s apart. Replies are
   kept a week in git-ignored `data/raw/unoosa/` and never published.
2. **Declared name.** Only the Index's registered-name field counts, without square brackets, on a record marked
   registered that carries a registration document. A name from the Index's other name field (information it did not
   receive as a registration) is never a declared name. The official mark on the international designator concerns the
   designator, not the name. The GSO location is kept only when marked official.
3. **Review.** A person adds each entry to `orbit/data/catalog/un-register.yml` with `reviewed_by` and `reviewed`.
   Only reviewed entries are written to `data/un-register.json`; a bad entry stops the build.
4. **Display.** Object pages join on the COSPAR id and show the name as declared by the state of registry to the UN
   Register, with the document symbol, a link to the document and the date read. It is the name at registration, never
   shown as the current name, and it changes no catalog name or number.

**Operator's traffic on Blackout.** An object page for a NORAD number that Blackout's published GEO operator map lists
(`https://blackout.theintelligence.company/data/satcom-geo-fleet.json`, format `blackout-satcom-geo-fleet/1`, read in
the visitor's browser) shows "Operator's traffic on Blackout" with a link to `#satcom/geo-<fleet id>` on Blackout's
Satellite tab for each fleet that lists it. Operators are matched by NORAD number from that file only, never by name;
a number it does not list shows nothing, and so does a failed read. Blackout's origin is in `connect-src`.

## Imaging: last acquired and Landsat next due (`orbit-2.52`, 27 Nov 2026)
The newest Landsat 8/9, Sentinel-2 and Sentinel-1 scene that a public catalogue lists over each place in
`orbit/data/imaging-places.json`, and the days Landsat is next due over it (`orbit/imaging.py`, lane `imaging`, page
`imaging.html`, file `/data/imaging.json`).

1. **Places.** A reviewed list of launch sites the suite's Launch program already shows in public, at GCAT's site
   points (`sites.tsv`, CC BY 4.0), each with its source. A site point is the site's nominal centre, not a pad. A
   place is added only if it is already public on a TIC site and names its source.
2. **Reads.** Once a UTC day, in series, 1 s apart: one search per place of USGS LandsatLook STAC (`landsat-c2l1`)
   and two of the Copernicus Data Space STAC (`sentinel-2-l1c`, `sentinel-1-grd`), anonymous, by the place's point,
   newest first, over the last 32 days. Scene metadata only; no imagery is downloaded. USGS's calendar file
   (`cycles_full.json`) is read once a week. Any failed search fails the lane, and the last file stays.
3. **Last acquired** is the newest scene a catalogue lists whose footprint covers the point, with its time, satellite,
   the scene's own cloud estimate (optical) or mode and pass direction (radar). A Landsat scene with the sun below the
   horizon is marked night. Nothing is said about scenes no public catalogue lists.
4. **Landsat next due.** The WRS-2 paths that covered the place in daylight in the last 32 days, per satellite, and the
   UTC days in the next 16 on which USGS's nominal calendar puts that satellite on one of those paths. The calendar
   file ran only to 31 Dec 2025 when read on 27 Nov 2026. It repeats every 16 days without exception over its
   published days (checked on every read; a file that does not repeat is refused), so its last 16 days are carried
   forward. Every daylight scene read is checked against the carried calendar; a place with any scene off it gets
   "unknown", not a date. Check made when the lane was written: 526 of 526 daylight scenes of 1 Oct-27 Nov 2026 in six
   test areas fell on the carried calendar.
5. **Sentinel planned** is never given. ESA publishes Sentinel-1 and -2 acquisition plans, but it is not settled which
   of ESA's terms (the Sentinel data legal notice or the Sentinel Online site terms) covers those files, so Orbit
   neither uses nor re-hosts them.
6. **Terms.** Landsat: USGS public domain, credit "U.S. Geological Survey". Sentinel scene metadata: each Data Space
   STAC collection links the Legal Notice on the use of Copernicus Sentinel Data as its licence, credit "Copernicus
   Sentinel data [year]".
7. **Never claims** that a place was or was not imaged outside these catalogues, that a due day will be kept or will be
   clear, who asked for a scene or why, or anything fit for planning around imaging. Other imaging satellites,
   commercial and government, are not covered; their "could image" passes are not built.
8. **Feed** (`orbit-2.58`, 3 Dec 2026). One item per place, `orbit:imaging:<place id>`, observation, tier routine,
   off-map (the launch items already sit at the site points), requirement OR-PIR-4. It states the newest scene of
   each catalogue with its time and the scene's own cloud estimate or radar mode, Landsat's next due days from the
   build day on (or "unknown" with the reason), and item 7's limits. `event_start` is the newest scene's time,
   `data_as_of` the lane's read. A lane file read more than 72 hours before the build gives no items, so stale due
   days never reach the feed; the feed's health block carries the lane's state for both catalogues.
9. **Watchfloor's zones are not places** (checked 3 Dec 2026). Their map points (the suite's `zones.json`, from
   Watchfloor's catalog) are display points: capitals or cities (Kyiv, Kaliningrad, Havana, Goma, Srinagar), country
   centres (Sudan, Myanmar, Iran, Venezuela) and open sea (South China Sea, 12N
   114E). A scene over one says nothing about any site, so none is added. A place still needs item 1.

## Links between Orbit and Launch (`orbit-2.57`, 29 Nov 2026)
A launch's own record (its time, site, vehicle, closures, schedule and history) is Launch's; what it put in orbit
is Orbit's. Both name a launch by GCAT's tag (the COSPAR launch id, such as `2026-266`).
1. **To Launch:** on the launches page, each row's GCAT tag and the map card's "Find it in Launch's history" open
   that launch's record in Launch's history (`#history?st=launched&q=<tag>&sel=gcat:<tag>`).
2. **From Launch:** `/?q=<text>` opens the home page with that object search run (at most 80 characters, decoded
   once). Launch links `/?q=<tag>`, which lists every piece of the launch, and, for the last 7 days, the launch's row
   on the launches page (`launches.html#launch-<tag>`).
3. **Nothing read:** the links add no request to either program.
4. **Page name:** the launches page is "New in orbit" in the page links, with its address unchanged, so older links
   and `launches.html?track=` from the reentries page still land.

## GEO movers: what a stale card keeps, set cadence, C7 beside a mover (`orbit-2.63`, 8 Dec 2026; ideas#248)

Luch (Olymp) 2's newest public set on 8 Dec 2026 was 1 Dec 16:39Z, over 3 days old. Its card said how old the set was
and nothing more, so it dropped facts the sets had measured: that it left 62 E after a 37-day gap, that its drift
fell from 4.73 to 3.68 deg a day between its last two sets, and its stops. Callout C7 ("Retired to the graveyard")
also fired for it on 1 Dec, at +372 km during the move. Page and tracker fields only; the 3-day rule, the cases, the
brake rule and the feed are unchanged.
1. **A stale card keeps what the sets measured.** Still no position now, no pass-by dates and no stop projection. It
   adds the set before the newest (`previous`: time, longitude, drift, height), the brake state those sets showed
   (`brake.in_sets`, with the set it rests on; never a projected longitude), the departure with its gap and start
   estimates, the cadence line (item 2) and the stops table. The summary row reads "No public set for over 3 days;
   braking seen in its last sets" when they showed braking.
2. **Set cadence.** Every mover's card says how often public sets came for it over the 90 days to its last set at its
   stop (to its newest set when Orbit holds no stop): how many, the median gap and the longest, beside the newest
   set's age (`cadence`). Luch 2: 78 sets from 17 Jul to 15 Oct 2026, a median of 25 hours apart, the longest gap
   3.8 days; its newest set was then 7 days old. It is a measurement of publication, not a statement of why sets are
   missing.
3. **C7 beside a mover.** C7's rule and scores are unchanged (the v1 record). Where the object is also on the movers
   list, its callout line adds that a relocation drift can take a satellite above the zone for days and that the
   sets alone do not tell that from a retirement.
4. **"Speeding up" not shown** now says why in both cases: fewer than 3 moving sets, or the rates of the last 3 do
   not rise in turn.
Tests: `tests/test_geo_tracker.py` (`Luch2December2026Stale`, fixture `geo_tracker_20261208.json` from Orbit's
public GEO release).

## One id per feed item; no digest of the watch-list reply; unread GEO day files named (`orbit-2.64`, 9 Dec 2026)
1. **Orbit-change ids.** An object's first listed change starting on a UTC day keeps `orbit:maneuver:<norad>:<day>`
   (the day of `from`); a later change of the same object starting that same day adds `:2`, `:3`, in order of
   `from` (`maneuver.event_ids`). Two changes under a day apart that disagree stay separate (the dominant term or
   the sign of the semi-major-axis change differs), and before 2.64 they shared one id. Every id published before
   2.64 is unchanged, since none was shared. `/data/notable.json` uses the same ids. An id still moves when a
   method change moves a change's first day; such a change says so in its section.
2. **Duplicate check.** `python tools/orbit.py check` fails when two feed items share an id: COP joins an item's
   history on it.
3. **The watch-list reply.** The snapshot's record of a watch-list query keeps only its redacted URL; its sha256 and
   byte count are left out, because they would let a Space-Track user confirm a guessed list. Other lanes' fetch
   records keep both.
4. **GEO day files.** A GEO region day file that cannot be read is named in the region events block (`unread`) and in
   the build log; the page's event list says how many day files are missing and which days. The element-set gaps
   block records the same (`unread`).
Tests: `tests/test_orbit.py` (`test_two_changes_of_one_object_on_one_day_get_their_own_ids`,
`test_published_snapshot_never_names_the_watch_list_in_urls`), `tests/test_geo_page.py` (`test_events_and_elements`).

## Reading order and plain words on the pages (`orbit-2.65`, 9 Dec 2026)
No lane, threshold or feed item changes; these are changes to what the pages show first and how they say it.
1. **Predicted reentries.** The table lists predictions with a window still open first, the soonest predicted time
   at the top. Predictions whose whole window has closed (kept for a day, as before) sit in a fold below, newest
   first. A link to a closed row opens the fold.
2. **Shared and provisional names.** GCAT often lists a launch's new payloads under one shared name, or a name with
   question marks, until each is identified. In the payloads-by-launch table a name several payloads share shows once
   with its count ("one name in GCAT so far"), and a name with a question mark is marked "GCAT's provisional name".
   The names are GCAT's as they stand; Orbit changes none. A shared name carries no object link, since it does not
   say which object is meant; each payload is still on its own object page.
3. **The lead's line on GEO element sets.** It opens "No public orbit update for a week (7 days without a new public
   element set)" and gives each satellite's owner from CelesTrak's owner code in the GEO files: `US` as United
   States, `PRC` as China, `CIS` as "CIS (Russia and the former Soviet states)", any other code as it stands. The
   rule for the line is unchanged ("Gaps in public element sets", `orbit-2.40`).
4. **The satellite map's controls.** The view and the constellation stay in sight; owner, object type, orbit, launch
   dates, findings, drawing and time controls sit under "Filters", which says how many of them differ from their
   defaults. Links that carry filters in the query still apply them.
5. **The page row on a phone.** Under 600 px the row of Orbit's pages is one line that scrolls sideways and brings
   the current page into view (`page-nav.js`).
6. **Next down.** The home page shows one TIP prediction: of those whose window is still open on the viewer's clock,
   the one with the soonest predicted time still ahead; when every predicted time has passed, the one whose window
   closes first. It gives the object, its owner and kind, the predicted time and window as USSPACECOM issued them,
   and the wait until the window opens or closes, counted on the viewer's clock (wording since `orbit-2.113`). The drawing is the ground track through the whole window, the
   same one the globe draws for a reentry row (`orbit-2.15`: SGP4 from the newest Space-Track element set, drag
   kept), on a flat outline of the land rounded to half a degree, with TIP's place at the predicted time as a dot.
   The object comes down somewhere along the line, not at the dot. The card carries the snapshot's TIP attribution
   and is left out when TIP has not been read. It is a view of the predicted-reentries card, not a new lane, and it
   is not for operational use.
Tests: `tests/test_geo_gaps.py` (`test_lead_line`), `tests/test_orbit.py` (`test_reading_order_markup`).

## How far off TIP's predictions were (`orbit-2.66`, 9 Dec 2026)
The reentries page carries a second table under "TIP against the reentry": every TIP message Orbit's archive keeps
for an object that has since come down, set against the time TIP itself gives after the reentry (`tip.errors`,
snapshot block `tip_error`). The check above it (`orbit-2.17`) shows each object's last prediction for 30 days; this
table counts every prediction, over the whole archive.
1. **The measure.** TIP's message after the reentry, as item 7 of "Predicted reentries" defines it (issued after the
   time it gives, with a 1-minute window). A prediction's miss is that time minus the predicted time: negative when
   the object came down earlier than predicted. An object with no such message is counted (`no_after`) and left
   out. GCAT's time is not the measure, because GCAT often takes it from the same message; where GCAT differs, the
   check above shows both.
2. **The rows.** Predictions are grouped by the hours from their issue to the reentry: under 2, 2 to 6, 6 to 12, 12
   to 24, 24 to 72, and over 72. Each row gives the predictions and the objects they belong to; the median miss; the
   miss nine predictions in ten stayed within (nearest rank, left out under 10 predictions); the median miss as a
   share of the time then left; how many reentries fell inside the prediction's window (plus or minus `WINDOW`
   minutes, Orbit's reading); and how many came earlier or later than predicted. A last row counts each object's
   last prediction only, the one the check shows.
3. **What it is not.** A count of USSPACECOM's messages as issued, not a rating of them and not a forecast of the
   next one. One object can have several predictions in a row, so the rows are not independent samples, and with a
   few dozen objects one unusual reentry moves a row a long way. Orbit's archive holds TIP messages from 13 Nov 2026.
4. Checked on the live archive of 9 Dec 2026 19:19 UTC: 208 predictions for 38 objects that came down between
   13 Nov and 9 Dec 2026, 36 more objects without a message after the reentry. Median miss 26 minutes for the 20
   predictions issued under 2 hours ahead (19 inside the window), 29 minutes at 2 to 6 hours (34 of 39 inside), 49
   minutes at 6 to 12 hours (24 of 31), 3.1 hours at 12 to 24 hours (20 of 37), 7.6 hours at 1 to 3 days (38 of
   54) and 10.7 hours beyond 3 days (21 of 27). The median miss ran at 11 to 25 percent of the time left, and in
   every row more reentries came earlier than predicted than later (143 of 208). The last-prediction row agrees
   with the check: 36 objects, 30 inside the window.
Tests: `tests/test_tip_check.py` (`Errors`, on Space-Track's reply of 17 Nov 2026 and by hand).

## The home page opens on the map; long notes fold (`orbit-2.67`, 9 Dec 2026)
No lane, threshold or feed item changes; these are changes to where things sit on the pages.
1. **Home page order.** The title, the object search and the four counts take one band at the top. Under it the
   satellite map is the main column. The lead ("The last 24 hours") and "Next down" sit in a rail beside the map on a
   wide screen and above it under 900 px, so a phone still reads the day's lines before it loads the globe.
2. **The lead's lines** each carry a short label saying what the line is about (orbit change, reentries, catalog,
   source late and so on), taken from the line's `kind`. The words of each line are unchanged.
3. **Notes under a card's heading.** A note longer than about thirty words is folded under "How to read this",
   directly under the heading it explains, on the new-in-orbit, reentries, catalog, orbit-changes and imaging pages.
   The words are unchanged. A note that carries a reading time or a source's state stays in sight, and so does the
   Space-Track source notice on the orbit-changes card. The map's own note is under "How this map is drawn", and the
   ground-track drawing's under "How to read this drawing"; the TIP attribution beside it stays in sight.
Tests: `tests/test_orbit.py` (`test_reading_order_markup`).

## The method stamp is the newest section (`orbit-2.68`, 9 Dec 2026)
The method version on the feed, on each feed item that takes the general stamp, in the snapshot and in the page
footer is the newest section of this file, and the head of this file names the same version. Items whose rule has its
own section keep that section's version (`orbit-2.49` anomalies, `orbit-2.55` relocations, `orbit-2.58` imaging).
Before this section the general stamp had stayed at `orbit-2.32`. No lane, threshold or item changes.
Tests: `tests/test_orbit.py` (`test_method_stamp`).

## The GEO page's notes and the Footprints cases fold (`orbit-2.69`, 9 Dec 2026)
No lane, threshold or feed item changes; these are changes to where things sit on the pages. The words are unchanged.
1. **GEO page, "How to read this page".** "Read this first" stays in sight. Under "Method", each topic (data,
   region, globe, globe tools, RPO pairs and arrivals, belt board, listed satellites on the move, listed satellites
   with no recent public set, callouts, names, owners) is its own fold, closed, named by the topic's label, with an id
   (`howto-data` and so on). The credit line stays in sight. `#howto` and `#method` land where they did.
2. **Any page.** A link to an id inside a closed fold, or to the fold itself, opens it and lands on it, on load and
   when the address changes (`page-nav.js`).
3. **Footprints, "Cases".** A case's notes fold under "How to read this", directly under the case's summary; the fold
   is left out for a case with no notes. The note on how far off the estimates are, and any table note over thirty
   words, fold under "How to read this" directly under their heading. Under 600 px the row of cases is one line that
   scrolls sideways and keeps the chosen case in view, and the tables are at least 48 rem wide,
   scrolling sideways in their box.
Tests: `tests/test_orbit.py` (`test_folds_by_topic`).

## Links to Launch and Noisefloor (`orbit-2.70`, 9 Dec 2026)
No lane, threshold or feed item changes. Each link goes to an address the other site serves today.
1. **Imaging.** Each launch site in the imaging tables links to Launch's closure corridors for the pads near it
   (`launch.theintelligence.company/#patterns?site=<id>`, Orbit's place id). The link shows only for the fifteen
   place ids Launch's Patterns tab answers for; a place added later gets it once Launch knows its id.
2. **Predicted reentries.** Under the table, a link to Launch's live tab (`#live`), whose closure areas include those
   whose text names a reentry. Launch has no view of reentry areas alone; the link goes to the whole tab.
3. **The satellite map.** When the constellation picker is set to GPS, GLONASS, Galileo or BeiDou, a link to
   Noisefloor's map of where aircraft lost GPS (`noisefloor.theintelligence.company/map`) shows beside it.
Tests: `tests/test_orbit.py` (`test_cross_links`).

## "Elsewhere today" on the home page (`orbit-2.71`, 9 Dec 2026)
No lane, threshold or feed item changes. The home page's rail carries the suite's "Elsewhere today" card under Next
down: the other programs' items in COP's picture from the last 48 hours in the countries the page names that day,
three at most, with a link to COP (`tic-related.js` v1.0.1 and `tic-related.css` v1.0, copied unchanged from the
hub's `site/shared/`; the rules of what it shows are in the script's header). The countries, in this order: the
owners marked in the day's lines ("The last 24 hours"), in the lines' order; the countries of the launch sites of
the orbital launches the launch line counts; the owner of the object in Next down. A Soviet object (`SU`) names no
country. With no country the card is left out; it reads COP's index only when it comes near the screen, and a failed
read leaves it out. COP was already allowed in `connect-src` for the house bar.
Tests: `tests/test_orbit.py` (`test_elsewhere_today`).

## Six tabs (`orbit-2.72`, 9 Dec 2026)
No lane, threshold or feed item changes; the pages and their cards are the same, and every page keeps its address.
1. **The tab row** has six tabs: Map, Reentries, Orbit changes, GEO belt, Catalog, Coverage. A tab that holds two
   pages shows them in a row under it: Orbit changes (orbit changes in watched satellites; RPO and ASAT history),
   Catalog (the catalog; new in orbit, `launches.html`), Coverage (Footprints; Imaging). Sources is a link in the top
   bar beside the time settings.
2. **RPO and ASAT history** (`rpo-asat.html`) holds Secure World Foundation's two reference tables, rendezvous and
   proximity operations (`#rpo`) and anti-satellite tests (`#asat`), which were on `changes.html`. A link to
   `changes.html#rpo` or `#asat`, or to any card that has moved to another page, is followed to the page that holds
   it (`app.js`, `PAGE_OF`); the map's RPO mark links to the new page.
3. Feed, lead and COP links are unchanged: none named the two reference cards.
Tests: `tests/test_orbit.py` (`test_six_tabs`, `test_each_tab_is_its_own_page_and_every_feed_link_lands_on_its_card`).

## The GEO page's tables open in a window (`orbit-2.73`, 10 Dec 2026)
No lane, threshold or feed item changes; the words are unchanged.
1. **Every table on the GEO page** (belt board, listed satellites on the move and their stops, no recent public set,
   RPO pairs, arrivals and departures, listed roles) opens in the house window (`tic-fold.js`): about ten rows tall,
   scrolling with the header in view, with "Show all N" beside it. A link to a row still reaches it inside the window.
2. **Listed satellites on the move.** The summary table and the note stay in sight; each satellite's account (its sets,
   dates, chart and stops) folds, closed, under its name. A link to `#movers-<NORAD>`, from the summary table or from
   another page, opens that satellite's fold; its chart is drawn when the fold opens.
3. The globe's Filters and Callouts stay closed until opened, as before.
Measured on a build with the live data of 10 Dec 2026: the page went from 19,918 to 10,966 px tall at 1440 px wide
and from 48,935 to 17,479 px at 390 px.
Tests: `tests/test_geo_page.py` (`test_tables_open_in_a_window`).

## Launch items become object items (`orbit-2.74`, 10 Dec 2026)
A launch, from its pad to orbit insertion, is the suite's Launch program's; what is in orbit is Orbit's. Launch's feed
carries each launch of the last 7 days at its pad (`launch:flown:*`, provisional until GCAT lists it, with
`measures.gcat_tag`), so Orbit stops marking launches at their sites.
1. **Feed.** `orbit:launch:<tag>` keeps its id and subject and now says what GCAT has cataloged from that launch:
   its payloads (names and owner states, the first 8), their orbits from GCAT's elements (perigee x apogee and
   inclination, one line per shared orbit to 10 km and 0.1 degree, the first 4) and how many have no elements yet,
   with a link to the launch's record on Launch (`#history?st=launched&q=<tag>&sel=gcat:<tag>`). No geometry
   (`precision_class` none); `countries` are the payloads' owners (`place_basis` named), no longer the launch site or
   the launching agency. An item appears once GCAT lists at least one payload from the launch: a launch with none
   yet, or a failure that put nothing in orbit, has no Orbit item. `event_start` stays the launch time,
   `data_as_of` is GCAT's reading. Measures: `payloads_cataloged`, `gcat_tag`, `owner_states`. COP keeps an
   off-map `orbit:launch:*` item beside Launch's item for the same launch.
2. **Home page.** The tile "Orbital launches, 7 days" becomes "New payloads, 7 days" (the payloads GCAT has cataloged
   from the week's launches, to the payloads table), with a line to Launch's list of launches.
3. **New in orbit.** The flat map of launch sites is gone. The payloads table comes first, with an Orbits column
   (GCAT's, as above) and, where CelesTrak has sets for the launch's payloads, "Paths on the globe"; its last
   column links the launch's record on Launch. The globe card (`#map-card`) stays, loaded on request: it draws a
   launch's payload paths from that button, a predicted reentry's track from the reentries table
   (`launches.html?track=re-<NORAD>`, and now `?track=launch-<tag>`) and the satellites with listed orbit
   changes. It draws no launch sites. Links to the old map's ids (`#map`, `#view-flat`) land on the globe card;
   every row anchor (`#launch-<tag>`) is unchanged.
4. **The lead.** The launch line ("New in orbit") names each orbital launch of the last 24 hours by flight and GCAT
   tag with what GCAT has cataloged from it so far and the payloads' owners; "Elsewhere today" takes its countries
   from those owners instead of the launch sites.
Tests: `tests/test_rev21.py` (launch items), `tests/test_lead.py` (`test_launch_last_24_hours`), `tests/test_orbit.py`
(`test_launch_items_are_object_items`).

## The Belt board and the no-recent-set list fold by part (`orbit-2.75`, 10 Dec 2026)
No lane, threshold or feed item changes; the words are unchanged.
1. **Belt board.** Its four parts (within 100 km of another owner's satellite, orbit changes in the last 7 days,
   drifting, names that state another position) each fold under their own heading, which carries the part's count.
   The first opens on a wide screen and starts closed on a phone, where its rows wrap; the other three start closed.
   The status line (active satellites, station-kept, inclined, drifting) stays in sight.
2. **Listed satellites with no recent public set.** The caveat's first sentence ("No public set is not the same as
   no movement.") stays in sight with the rest folded under it. The table of satellites whose newest public set is
   7 days old or more folds under a heading with its count, open on a wide screen and closed on a phone; the sets
   that came back fold, closed, under their heading with their count.
3. A link to a heading (`#belt-close`, `#belt-changes`, `#belt-drift`, `#belt-names`) or into a fold opens it
   (`page-nav.js`); a link to a row opens its fold and scrolls the window to it (`tic-fold.js`).
Measured on a build with the live data of 10 Dec 2026: the Belt board went from 3,449 to 1,027 px tall at 1440 px wide
and from 6,988 to 413 px at 390 px; the no-recent-set list from 1,736 to 877 px and from 2,741 to 570 px.
Tests: `tests/test_geo_page.py` (`test_belt_board_and_set_gaps_fold`).

## Intelsat's post-manoeuvre sets, kept for scoring (`orbit-2.76`, 10 Dec 2026)
A new lane, `pmsets`, collects ground truth for the GEO manoeuvre detector. Nothing on the pages changes yet.
1. **The source.** CelesTrak publishes the element sets Intelsat makes for its own fleet (Intelsat, Galaxy, Horizons
   and others) as supplemental GP data (`sup-gp.php?FILE=intelsat&FORMAT=json`). CelesTrak says Intelsat's
   post-manoeuvre sets are marked "[PM]"; in the JSON the mark ends the object's name. A [PM] set is the operator's
   own set for the orbit after a manoeuvre, often with an epoch days ahead, so it is a planned manoeuvre announced by
   the operator, from a source independent of the 18th Space Defense Squadron's sets. Read on 10 Dec 2026 at 03:31Z:
   121 sets for 44 satellites, 33 of them [PM] (one per satellite), 7 with an epoch still ahead.
2. **What is kept.** The file shows only each satellite's current sets, so each [PM] set is kept as it is seen:
   catalog number, name, epoch (to the second), mean motion, eccentricity, inclination, first and last sighting.
   A set that leaves the file stays kept. They live in Orbit's private state (`data/state/intelsat_pm.json`,
   restored from the private archive each run) and are not published; the snapshot carries counts only
   (`intelsat_pm`).
3. **Requests.** One request a run, inside the update run. CelesTrak's usage policy asks for one download per update;
   a 403 for a repeat download keeps what was kept, and any other failure fails the lane until the next run, never
   retried within one. The lane stands down while a CelesTrak stop stands (the satellite map's stop file).
4. **What comes next.** After about 30 days of sets, the GEO page's orbit changes for these satellites are scored
   against them: a [PM] epoch with a listed change near it is a hit, one without is a miss, and a listed change with
   no [PM] set near it is unconfirmed (not a false alarm: Intelsat may not publish every manoeuvre). The window and
   the scoring rule are set then, from the kept sets, before any score is published.
Source: `celestrak-intelsat` (A2: the operator's own sets for its own satellites; a planned manoeuvre may slip or be
revised, hence credibility 2). Tests: `tests/test_intelsat.py`.

## Feeds a reader can subscribe to (`orbit-2.77`, 10 Dec 2026)
Each build writes Atom 1.0 and JSON Feed 1.1 files under `/feeds/`, from the same items as `data/feed.geojson`,
with the doctrine kit's feed builder (kit 0.6.36, `tic.py feeds`).
1. **Files.** `feeds/feed.xml` and `feeds/feed.json`: every item. `feeds/changes.xml` and `.json`: relocations in the
   GEO belt, notable orbit changes and breakups. `feeds/kind/<kind>.xml` and `.json`: one pair per kind of item
   (launch, late-object, reentries, breakup, relocation, maneuver, owner-change, baseline, imaging,
   reentry-forecast, constellations, navhealth), written even when no item of that kind is in the feed, so a subscription keeps
   working. `feeds/index.json` lists them all. The relocation items join the feed after the build, so the step that
   adds them writes every subscription file again.
2. **Entries.** One entry per item and tier: a new item is a new entry, and so is a move of its tier; an edit to an
   item (a new count, a longer summary) updates its entry. The entry's time is the item's `last_change_at`. Titles,
   summaries and sources are the item's own.
3. **On the page.** The home page names the feeds in its head (`<link rel="alternate">`) and links them in its
   footer. Nothing is stored between builds and no new request is made.
Tests: `tests/test_feeds.py`.

## A stop not yet confirmed (`orbit-2.78`, 10 Dec 2026)
A move ended in the tracker only once the stop rule was met (drift under 0.1 deg a day for 2 days). Between the
first set under that line and a set 2 days later, the object was no longer drifting, so it had no mover card, and
not yet stopped, so it was no arrival either: its relocation item dropped out of the feed. Public sets for these
objects can be a week or more apart, so the gap could last that long. Luch (Olymp) 2's set of 9 Dec 2026 16:10Z
(9.97 E, 0.007 deg a day west, 0.5 km above GEO, 8 days after its last moving set) was the case.
1. **Tracker.** When the newest sets after a move are under the line and held for under 2 days so far,
   `geo_tracker.arrival` returns the arrival with `stop.confirmed` false: the median longitude of those sets, the
   first of them as `arrival`, and how many there are. A stop that meets the rule has `confirmed` true. Both leave
   the list 7 days after the stop's first set (`ARRIVED_DAYS`). A set back over the line makes it a mover again.
2. **Feed.** The move keeps its item and id. An unconfirmed stop adds the `stopping` step, sets `last_change`
   `changed` at its first set, gives no `event_end`, and says in the title and summary that the stop is not yet
   confirmed, with the newest set's time, age and drift. Once confirmed, the item reads as before (`stopped`,
   `ended`, `event_end`).
Tests: `tests/test_geo_tracker.py` (`Luch2ArrivalDecember2026`), `tests/test_relocation_items.py`.

## Neighbours of a new object (`orbit-2.79`, 10 Dec 2026)
For each payload the `paths` lane holds a set for (launches of the last 30 days), `orbit/neighbours.py` lists the
active satellites that share its plane and its height, from files Orbit already holds: the payload's newest
CelesTrak last-30-days set and the day's CelesTrak active set (`sats` lane). No request is made. Both are the 18th
Space Defense Squadron's GP data, credited as the two lanes credit them. Published at `/data/neighbours.json`
(`orbit-neighbours/1`), on the object page ("Plane and neighbours") and on the launch card under the globe.
1. **Carrying sets to one time.** Every active set is carried to the new object's epoch with SGP4's own secular
   rates (its "un-Kozai" initialisation, WGS-72; checked against sgp4 2.27 to six figures), drag left out.
2. **In the plane:** inclination within 0.1° and node within 2.0° at that epoch; for a sun-synchronous new object,
   node local time within 8 minutes instead (the same test held still against the Sun). **Neighbour:** in the
   plane and mean height within 25 km. Objects of the new object's own launch are left out.
3. **Tolerances from data** (active set of 10 Dec 2026, objects of one launch and one name family in one plane,
   their spread from the plane's median, 95th percentile): inclination 0.003° (Yaogan triplets, 37 planes),
   0.004° (Starlink, 564), 0.007° (Jilin-1); node 0.99° (Yaogan), 3.5° (Starlink, drifting apart after
   deployment), 2.0° (Jilin-1); node local time 6.7 min (Jilin-1); height 2.1 km (Yaogan), 2.5 km (Starlink),
   27.5 km (Jilin-1); Qianfan 88 km while still raising. The inclination tolerance is wider than any family's spread
   because a first set after launch is rougher than a settled one.
4. **The list:** by owner (GCAT's owner joined in the `sats` lane) and name family (`neighbours.family`: brackets and
   "OBJECT A" dropped, then the last numbered token, so "YAOGAN-43 03A" is YAOGAN-43; an unnamed object is grouped
   as "unnamed, launch 2026-168"), with the count in the plane by owner, the count at the new object's height, and
   the phase angle to each neighbour: the difference in argument of latitude at the new object's epoch, ahead (+)
   or behind (−). Forty neighbours listed by name; the counts cover all.
5. **Back-test** (10 Dec 2026, current sets, each launch left out, dedicated launches of 2023-2026 with at most three
   payloads, 292 payloads with a name family): the nearest family at the same height was the payload's own in 30
   (10%) and listed in 12 more (4%); another family in 66 (23%); nothing within tolerance in 184 (63%). Hits are
   replenishments of a standing plane (Sentinel-2C, Yaogan-43 03, SuperView Neo-2 03 and 04, Yunhai-3 02). Most new
   series fly in a plane of their own, so a plane match names an unnamed object only sometimes, and the page says
   so. The archive's first sets (27 Nov to 10 Dec 2026, one snapshot per half day) held no payload that was unnamed
   at first and named later, so no first-set case could be scored yet; the next such launch is scored by hand.
6. **Wording:** "shares a plane with", never a purpose or an intent. A crowded plane (the 10:30 descending-node plane
   holds several hundred satellites) says little, so the count in the plane is always beside the list.
Tests: `tests/test_neighbours.py`.

## Sun-synchronous orbits (`orbit-2.79`, 10 Dec 2026)
`orbit/sso.py`, from the same active set: for each sun-synchronous satellite (period under 128 min, eccentricity
under 0.05, node rate within 0.12° a day of the mean Sun's 0.9856°), published at `/data/sso.json`
(`orbit-sso/1`), on the object page and on `planes.html`. Numbers only, each with its basis; no status word.
1. **Node local time:** LTDN = (RAAN − mean Sun's right ascension) ÷ 15 hours, the mean Sun from its mean longitude
   (Astronomical Almanac low-precision formula); LTAN = LTDN + 12 h. Checked on Sentinel-2C (10:30 descending),
   NOAA-20 (13:30 ascending) and Landsat 9 (10:00 ± 15 min descending).
2. **Drift:** the node's secular rate at the set's height and inclination (J2 and J4, as SGP4) less the mean Sun's,
   in minutes of local time a year. One set's rate: operators often let the node time move through a planned arc,
   so drift alone says nothing of whether an orbit is kept.
3. **Height trend:** the least-squares slope of mean height over the daily sets the `sats` lane keeps
   (`data/state/sso_history.json`: epoch, mean motion and node of one set per new epoch, newest 30 per object), once an object has 7 spanning 6
   days or more; before that, from the set's own decay term (MEAN_MOTION_DOT is half the rate of change of mean
   motion; da/dt = −(2/3) a ṅ / n), labelled as noisy.
4. **Against its name family:** mean height less the median of the sun-synchronous satellites of the same name
   family, shown from three members.
5. **Design life:** only from a reviewed entry in `orbit/data/catalog/design-life.yml` with source, URL, date read
   and the source's own words; an entry missing one stops the build. First entries: Landsat 9 (USGS), Sentinel-2A,
   2B, 2C (ESA SentiWiki).
6. **The clock dial** (`planes.html`): every sun-synchronous satellite, one owner (`?cc=CN`) or one name family
   (`?f=GAOFEN-1`), placed at its descending node time (noon at the top) and its height; a plane is a run of node
   times each within 8 minutes of the next, counted on the dial and listed with heights, owners, families and drift.
7. **Status word:** none in `orbit-2.79`; from `orbit-2.81` the object page carries one about the orbit only
   ("Sun-synchronous upkeep status" below).
Tests: `tests/test_neighbours.py`.

## Worked examples on the Sources page (`orbit-2.80`, 11 Dec 2026)
The Sources page shows "How the numbers are worked out": three rules, each with a current object's numbers filled
in, so a reader can follow the arithmetic. `orbit/examples.py` picks the objects on every build and writes every step
to `data/examples.json` (`orbit-examples/1`); the page shows times in the viewer's zone.
1. **Node local time from an element set:** longitude of the ascending node at the set's epoch, RAAN less Greenwich
   mean sidereal time (`maneuver._gmst_deg`), and local mean solar time there, UTC hour plus longitude / 15.
   Landsat 9 when the satellite map's file holds it (a published 10:00 descending node to check against), else the
   newest near-polar, retrograde, near-circular low orbit. Spherical earth, mean sun.
2. **A manoeuvre's size from two sets:** the newest listed orbit change's semi-major axis change da, with a and v
   taken midway between the sets, gives v |da| / 2a, beside the size Orbit lists (worked on each pair's own a and
   v, so it can differ in the second decimal).
3. **A geostationary drift rate:** (n - 1.0027379) x 360 degrees a day from the mean motion, plus the turn of perigee and
   node (from `orbit-2.98`, "GEO drift counts the turn of perigee and node"), and the height above or
   below the geostationary radius from a = (mu / n^2)^(1/3). The listed change's object when it is geostationary
   and drifting 0.1 deg a day or more, else the object within 1,000 km of the geostationary radius drifting fastest
   with a set under 3 days old.
Each part says so when the run has no such object. Display only: no lane, item or rule changes.
Tests: `tests/test_examples.py`.

## Sun-synchronous upkeep status (`orbit-2.81`, 11 Dec 2026)
`orbit/sso.py` `status()`: a few words about a sun-synchronous satellite's orbit, from the daily sets the `sats` lane
keeps, once there are 7 spanning 6 days or more (the height trend's rule); before that, none. Shown on the object page
as "Orbit upkeep, as measured", beside the CelesTrak and 18th Space Defense Squadron credit, and published in
`/data/sso.json` (`status`).
1. **Node time:** the least-squares slope of the descending node's local time over the daily sets, in minutes a year.
   Under 10 min a year: "node time held within N min over N days", N min being the spread of the daily node times
   (at least 1). Otherwise: "node time drifting N min a year later" (or "earlier"), with the days measured.
2. **Height:** the height trend from the same sets (section above): under 5 m a day "height held", else "losing" or
   "gaining" N m a day.
3. **Wording:** about the orbit only. Never "operational", "dead", "abandoned" or any word about whether the satellite
   works: a planned drift through a node-time arc and a satellite left to drift read alike, and a held orbit says
   nothing of the payload.
Tests: `tests/test_neighbours.py`.

## The space environment beside the records (`orbit-2.82`, 11 Dec 2026)
Orbit owns objects in orbit. The space environment is Noisefloor's, the suite's spectrum program, which collects it
from NOAA and publishes it under contract `nf-swx/1` at `https://noisefloor.theintelligence.company/data/swx/`.
Orbit reads that file and asks NOAA, or any other space weather source, nothing. Register row `tic-noisefloor-swx`
(B2: Noisefloor's method is published and tested; the values are NOAA's, some estimated until the observed value
replaces them). Code: `orbit/swx.py`, lane `swx` in `tools/orbit.py`, `site_src/swx.js`.

1. **Lane `swx`.** One read of `current.json` a run. Its Kp (the planetary K index, 3-hour values), Ap (the daily A
   index) and F10.7 (the Sun's radio flux at 10.7 cm) join Orbit's stored history, `data/state/swx_history.json`;
   nothing is dropped, and an observed Kp is never replaced by an estimated one. Days of the last 35 the history
   lacks are asked of Noisefloor's `index.json` at most once a UTC day, and at most three day files are read a run.
   A file that is not the contract fails the lane and the last block stays. The snapshot's `swx` block (also
   published alone as `/data/swx.json`) carries the reading, 35 days of Kp with the storm windows in them, and the
   Ap and F10.7 of those days.
2. **No current reading.** A file older than its own validity (`valid_for_s`, three hours), or one whose NOAA source
   Noisefloor marks stale, is "no current reading". The page says so and shows what the file held with its time;
   it never shows a stale value as the present, a blank, or a zero, and never reads silence as "quiet". Past Kp
   values stay facts however old the file is. NOAA's forecast is always labelled as a forecast, drawn apart from
   the measurements, and never makes a storm window.
3. **The pages read the file too.** Orbit runs every six hours and the file is valid for three, so `swx.js` reads
   `current.json` from the reader's browser as well (Noisefloor sends `Access-Control-Allow-Origin: *`; the site's
   CSP names that one host) and shows the newer of the two. If that read fails the page shows Orbit's copy and says
   so.
4. **Reentries.** Kp, Ap and F10.7 for the last 7 days, and NOAA's Kp forecast, on the time axis of the TIP
   predictions whose windows are still open (the predicted time as a dot, the window as a line). Three small charts
   share the one time axis; each has its own scale. The reason they sit there, in one line: a geomagnetic storm
   heats and swells the upper atmosphere and a high F10.7 does the same more slowly, so drag on low orbits rises
   with both. The chart is not a forecast for any object. The same values are given as a table.
5. **Storm windows and the storm mark.** NOAA's G scale from Kp: G1 at Kp 5, G2 at 6, G3 at 7, G4 at 8 (a 9-
   included), G5 at 9; Kp comes in thirds and a 5- (4.67) reads as Kp 5. A storm window is a run of 3-hour
   intervals at G1 or above; runs less than 9 hours apart are one window, at the highest level reached. A listed
   orbit change in low orbit (regime LEO) whose span meets a window that reached **G3 or above**, or the 24 hours
   after it, carries `storm` (the window's level, peak Kp and times) and the page says "During a G4 storm". Changes
   in other regimes are never marked. `storm_checked` is false where the history does not hold every Kp interval of
   the change's span, and the page then says the span was not checked, never "no storm".
6. **What the mark means, and what the test found** (`docs/validation/storm-mark.md`; ten low-orbit objects, 7,704
   element sets, April to November 2024, 36 storm windows). The mark says when, not why: it is never the reason
   given for a change, and a manoeuvre can fall inside a storm too (one of the four marked changes on flown objects
   in the test is a station reboost the day after a G4 storm). The detector does list storm drag as an orbit
   change: five of the eight changes it listed for objects that cannot manoeuvre fall inside a G3 or stronger
   storm. The strongest storm drew the fewest listings: in the G5 storm of May 2024 every object lost height 1.9
   to 3.3 times faster than in the week before, yet only one was listed, because the loss was spread over several
   element sets, each under the 0.05 m/s listing floor. A storm's length mattered more than its G level (median
   drop against the week before: G1 1.05, G2 1.21, G3 1.22, G4 1.30, G5 2.45; a 15-hour G4 moved the objects less
   than a quiet week). So no listed change during a storm is not evidence of an undisturbed orbit, and the page
   says that. G3 and 24 hours were chosen on that test: from G1 the mark would cover a fifth of all hours.
7. **GEO belt.** GOES electron flux at 2 MeV and above and proton flux at 10 MeV and above, as NOAA's measurements
   at geostationary orbit, each against NOAA's own level (the electron alert at 1,000 pfu, carried in the file; S1
   at 10 pfu). Noisefloor's own line on satellite operations is quoted as written; Orbit writes none. Environment
   only: no effect is attributed to a named satellite, and nothing in the page's tables is explained by the
   numbers. One GOES satellite's reading stands for the belt; the page says the flux differs around it.
8. **Launches.** Each launch of the last 7 days that GCAT gives a time for shows the Kp, and NOAA's G level, of the
   3-hour interval that holds that time, from the stored history; a launch dated to the day only, or one whose
   interval the history lacks, says there is no reading.
9. **Where they show.** The mark and the launch reading are in the snapshot and on the pages, and from `orbit-2.84`
   in the feed's items (below). `/data/notable.json` carries neither.

Tests: `tests/test_swx.py`, `tests/test_swx_lane.py`, `tools/storm_test.py`.

## Whose reading it is: satellites, Ap and the older Kp (`orbit-2.83`, 16 Dec 2026)
Corrections to how Orbit reads Noisefloor's file (the section above), and one addition.

1. **The satellite, per particle.** NOAA's primary GOES satellite is set per instrument and can differ between protons
   and electrons. Each tile names its own, from `particles.electrons_satellite` and `particles.protons_satellite`.
   Until this version both tiles named the proton satellite, so the electron flux was credited to GOES-18 while it was
   GOES-19's measurement. The values were right.
2. **The hourly flux.** `particles.series` is one list of hours with the highest value of each particle. Orbit looked
   for a list per particle, found none, and said the file had no past hours; it now draws the seven days. An hour
   with no value breaks the line.
3. **Daily Ap is NOAA's estimate.** The file's daily rows carry no kind and its note calls them estimated. They now
   read "estimated"; only the one day NOAA lists as observed reads "observed". A day that was not over when the file
   was written reads "part of the day". Rows already in Orbit's stored history were relabelled, their values unchanged.
4. **Kp before Noisefloor's own files: GFZ's.** The orbit-change list looks back 30 days and Noisefloor's NOAA Kp
   starts on 4 December 2026. For the days of the last 35 that NOAA's Kp is not held, Orbit takes the Kp of GFZ
   Helmholtz Centre for Geosciences from Noisefloor's `history.json` (CC BY 4.0; Matzka et al., 2021), at most once a
   UTC day. The two series are stored apart. NOAA's value is always the one shown where it is held; a GFZ value is
   labelled as GFZ's, "definitive" or "nowcast", on the launch line and in the chart. A storm window that rests on any
   GFZ value says so (`gfz`). Over the 51 intervals that both held on 15 December 2026 the two differed by at most
   0.67, and none of the 51 fell on a different G level; an interval near a level could.

Tests: `tests/test_swx.py` (a cut of the live files of 16 Dec 2026), `tests/test_swx_lane.py`.

## The storm mark and the launch's Kp in the feed (`orbit-2.84`, 16 Dec 2026)
1. **Orbit changes** (`orbit:maneuver:*`, low orbit only). `measures.storm_checked` says whether Orbit's Kp history
   covers the change's whole span. When the change falls during a G3 or stronger storm or the 24 hours after one,
   `measures.storm` gives `g_level`, `kp_max`, `from`, `to`, `estimated` and `kp_source`, and the summary says so in
   one sentence: when, and not the cause. A span that was not checked says that, never "no storm". Changes in other
   regimes carry neither field.
2. **What was cataloged from a launch** (`orbit:launch:*`). `measures.kp_at_launch`, `g_level_at_launch` and
   `kp_source` give the Kp of the 3 hours that hold the launch's time, with one sentence. A launch dated to the day
   only, one with no Kp held, and one whose value is still NOAA's first estimate carry none of the three.
3. **`kp_source`** is `noaa-swpc` or `gfz-kp`. The credit is in the sentence and the feed's `attribution`. An item's
   `sources` stay the sources of the orbit record: a Kp value does not corroborate an orbit change or a launch.
4. **Nothing else moves.** Tier, title, id, dates and requirements are the same with and without the reading.

Tests: `tests/test_swx_lane.py` (`InTheFeed`).

## Reentry predictions in the feed (`orbit-2.85`, 17 Dec 2026)
One feed item per object that USSPACECOM's newest TIP message predicts to reenter and whose window has not closed, from
the same reading as the reentries card ("Predicted reentries"). No new request.
1. **The item.** `orbit:reentry-forecast:<norad>`, the id and subject the same for every message about the object, so a
   newer message updates the item in place. Off-map, tier routine, requirement OR-EEI-6. `event_start` and
   `event_end` are the predicted window; the predicted time is `measures.predicted_at`, with `window_min`,
   `message_at`, `object_type` (`payload` true, false, or null when GCAT does not list the object yet), `owner_state`,
   `launch_tag`, `next_report_h` and `high_interest`. `data_as_of` is the message's own time.
2. **A prediction, not an observed reentry.** The title opens "Predicted reentry", the summary says it was not
   observed, and `measures` carry `record_type` "prediction" and `observed` false. `kind` is `observation` because the
   item quotes a prediction another body issued; the contract's `forecast` is a program's own judgment with its own
   probability and confidence, and Orbit makes none here.
3. **How such predictions have done.** `measures.tip_record` and one sentence give the row of "How far off TIP's
   predictions were" for the time between the message and its predicted time: how many earlier predictions, how many had the reentry inside
   the window, and the median miss. Left out when the row holds fewer than 10. A count of the past, not a
   probability for this object.
4. **When an item leaves.** When its window closes; when TIP's message after the reentry arrives, or GCAT dates the
   reentry; or when the prediction was last read 24 hours ago or more. `valid_until` is the earlier of the window's end
   and 24 hours after the reading. The reentries GCAT has dated stay in `orbit:reentries:*`.
5. **Health.** The feed's `health` block has an entry `space-track-tip` for this lane, apart from `space-track`
   (element sets), and the items' source names it in `lane`: a failed TIP reading never ends or renews an item on
   the strength of the element sets' reading.
6. **Not every reentry has one.** Of 114 objects GCAT dated as reentered from 18 November to 17 December 2026, 65 had a
   TIP message in Orbit's archive: 57 of 72 payloads, 8 of 25 rocket stages, none of 17 components and pieces of
   debris. An object missing from these items is not a sign that it stays up.

Tests: `tests/test_reentry_forecast.py`.

## Old changes and old sets (`orbit-2.86`, 23 Dec 2026)
On 23 December 2026 the lead opened "The last 24 hours" with Luch (Olymp) 2 at 23.46 E, a change measured to 30 November,
although the archive had held its stop at 9.97 E since 9 December. The feed said USA 271 was "moving west at 8.86 deg/day"
from a set of 26 November. The causes, and the rules now:
1. **The window lists whole changes.** The 30-day window dropped the older sets' pairs of a change before grouping them.
   A change of several pairs therefore lost its first pairs one by one: the change of 15 October to 30 November
   (16.1 m/s) became one of 21 to 30 November on 21 December, then one of 22 to 30 November (8.0 m/s), each with a new id. A change
   is now listed whole while its last set is inside the window. Marks, thresholds and the grouping rule are unchanged. Replayed every
   second day over the stored Luch (Olymp) 2 record, January to May 2024 and January to May 2025: before, 6 of 38 changes
   changed their start day and 4 ids first appeared 20 days or more after the change ended; after, none of either.
2. **New in the lead means first listed in the last 24 hours.** The archive keeps the time of a day's first listing
   (`listed_at`); until now only the day was kept, so a change could stay in the lead for up to 47 hours. A change that overlaps one the
   archive already lists for the same object, in the same main direction, is not new. A notable change whose last set is under 24 hours
   old is also shown, as before.
3. **A late listing says so.** A change first listed more than 72 hours after its last set opens "first listed in the last
   24 hours, measured to" its date, and when the object has a newer listed change the line names that one too.
4. **Past tense.** The sentence about a change says what the sets either side of it show ("was drifting", "then held"),
   because a change stays listed for 30 days.
5. **A relocation on old sets.** When the newest set is over 3 days old, the item's title gives the rate as "last
   measured", with the set's date, and "no newer public set". `measures` gain `newest_set_at` and `stale`.

Tests: `tests/test_change_truth.py`.

## Links, tags and countries on every item (`orbit-2.87`, 23 Dec 2026)
1. **Link.** Every feed item has `link`. An item about one object links to that object's page (`/object?n=` its catalog
   number, or `?j=` GCAT's id when it has no number): orbit changes, relocations, predicted reentries, breakups, and a launch, a late
   entry or an owner change that names a single object. Any other item links to its card. `visual` is unchanged.
2. **Tags by kind.** Until now every item carried the same framework tags, reentries included. `feed.TAGS` gives each kind
   its own operational variables (PMESII-PT), civil considerations (ASCOPE) and aspects of the information environment.
   Only orbit changes and GEO relocations carry `military`. The National Critical Function (`provide_satellite_access`) is on
   items about satellites in service or hazards to them; a reentry and a scene listing say nothing about satellite service
   and carry none. `ncf_map.json` holds the same functions by kind.
3. **Countries.** A relocation names its owner's country from GCAT, where the satellite map's file has the object, else from the owner code
   when that code stands for one state. A place in French Guiana reads France (FR): the kit's country list has no entry for GF.
4. **When `countries` is empty.** The owner is intergovernmental or unknown (GCAT state `I-` codes), a joint owner, or
   `CIS`, which covers the Soviet Union and Russia, with no GCAT entry to tell them apart. The item's text still gives the owner code.

Tests: `tests/test_feed_links_tags.py`.

## Listed changes that were withdrawn or re-dated (`orbit-2.88`, 23 Dec 2026)
A listed orbit change can leave the list before its 30 days are up. The log says which did.
1. **The case.** On 22 December Orbit listed 1.94 m/s cross-track for Luch (Olymp) 2, and on 23 December the change was gone. Orbit's GEO
   files show why. Four sets from 20 December 21:12 UTC to 22 December 05:10 UTC, after some at 0.047 deg inclination and 9.97 E, gave
   0.011 deg and 10.05 E; the set of 23 December 08:34 UTC gave 0.049 deg and 9.98 E again. The orbit had not stayed changed, so those sets lay off it.
   The rule of `orbit-2.47` drops one set off the orbit, and the episode rule of `orbit-2.60` waits for three sets after a
   change; a run this long passed both. The return on 23 December fell within two days, joined the episode, and the
   episode went back to waiting. No threshold changes here.
2. **The log.** `archive.corrections` compares the archive's listed changes with the current list. Withdrawn: gone before the window would
   drop it. Re-dated: the same object's change is listed under another start date with an overlapping span and the same main
   direction. A change last listed on its last day or the day before aged out and is no correction. A change listed again leaves the log.
3. **Where.** `/data/corrections.json` (`orbit-corrections/1`), the snapshot's `corrections`, and the changes page. From
   this version the archive keeps the time a change was last listed on each day; before it, only the day is known.
4. **What it holds at the start.** Of 7 changes listed since 16 November 2026, 2 were withdrawn: the one above, and
   USA 270's 0.89 m/s of 12 October to 2 November, last listed on 28 November, four days early. The cause of the second is not on record;
   the confirming-set rule (`orbit-2.47`) had come in the day before. The re-dated ones are the window's cut that `orbit-2.86` ended.
5. **What it can't see.** A listing that was wrong and never withdrawn, and a change that was never listed.

Tests: `tests/test_change_truth.py` (`Corrections`).

## Which items come first in the feed (`orbit-2.89`, 23 Dec 2026)
On 23 December 31 of the feed's 44 items were scene listings or predicted reentries of Starlink satellites, mixed in with the rest. Every item now
carries `prominence`, and the feed is ordered by it. No item is left out.
1. **`lead`.** An item whose tier is not `routine`; a breakup or collision; an orbit change of a satellite with a listed role on the GEO page
   that is not station-keeping (`measures.notable`); a GEO relocation whose newest element set is at most 3 days old; a predicted reentry
   USSPACECOM flags as high interest.
2. **`background`.** The scene listings of the imaging lane, and a predicted reentry of a payload of Starlink, OneWeb, Kuiper, Guowang,
   Qianfan or Iridium. `measures.constellation` names it, from the object's GCAT name; GCAT calls Guowang's satellites `WHDW nn-nn` or
   `Xingwang Digui nn-nn`.
3. **`standard`.** Everything else: launches, the reentry summary, catalog changes, other orbit changes, relocations with an old newest set,
   and predictions for rocket stages and other satellites.
4. **Order and counts.** Lead, then standard, then background; inside a label, the order the items were built in. The header's
   `prominence` counts each. The relocations join after the build, so the order is set again then.
5. **What it is not.** It is an order for reading. It is no tier, no likelihood and no warning, and it changes no item's text.

Tests: `tests/test_feed_prominence.py`.

## What changed in 1, 7 and 30 days (`orbit-2.90`, 24 Dec 2026)
`orbit/brief.py` writes `/data/brief/1d.json`, `7d.json` and `30d.json` (`orbit-brief/1`), and `brief.html` shows them. No request is
made: they are built from the snapshot, the daily archive, the neighbours file and the GEO page's tracker.
1. **A row** is one thing: a launch and what it put in orbit, an orbit change, a move along the belt, a withdrawn listing, new neighbours,
   a reentry, a prediction, a breakup, a count. It has a sentence with UTC dates that stands on its own, the numbers in it, countries, a link, the
   source's credit and the time of the data. Its id is the feed's where the feed has the item.
2. **New or standing.** New: it happened in the period, or Orbit first saw it then (`late`). Standing: it began before the
   period and is still listed, as is a count over 30 days.
3. **First seen.** GCAT lists most launches and reentries a day or more late and keeps no date of listing. The daily archive
   now keeps the run that first saw each launch with a payload, reentry and breakup (`seen`). The first day it was kept dates nothing.
4. **Grouped.** Payloads of Starlink, OneWeb, Kuiper, Guowang, Qianfan and Iridium are one row per constellation, and rocket stages, components and debris
   one row, for reentries seen. For predictions only the constellations are grouped, and one flagged high interest keeps its own row.
5. **Regions.** Europe and Russia (with Turkey, the Caucasus and Central Asia), Middle East (with Egypt), Indo-Pacific (with Pakistan and Afghanistan), Africa, the
   Americas. A row is filed by the owner's country, the launch site's country, or the measured longitude of a geostationary satellite, and
   `by` says which. Longitude bands: Americas 170 W to 30 W, Africa 20 W to 55 E, Europe and Russia 30 W to 60 E, Middle East 25 E to
   65 E, Indo-Pacific 60 E to 170 W. They overlap, and say what is below the satellite, not what it covers or is for. An old
   element set gives no longitude region.
6. **New neighbours** (`orbit-2.79`'s lists): one row a launch, for the payload with the most active satellites of other owners in its plane and
   at its height.
7. **What is missing** is said in `gaps`: a source not read, GCAT's file over 36 hours old, launches with no payload cataloged yet, satellites with no
   recent element set. An empty list is never written as "nothing happened".
8. **Back-test.** Built for the 7 days to 11 December 13:00 UTC and 18 December 13:20 UTC: 16 and 14 rows. The first has 5 launches (OneWeb's 32, Yaogan 56's
   6, four Russian military satellites among them), 9 reentry rows and Luch (Olymp) 2's stop as new; the second has 6 launches,
   6 reentry rows and the same two orbit changes as standing. The catalog used is today's, so a launch from a week's last hours may not have been
   listed then. GEO moves, predictions and counts are not rebuilt for a past date.

Tests: `tests/test_brief.py`.

## Which run asks Space-Track, and what is late (`orbit-2.91`, 24 Dec 2026)
Three workflows share one account that may read GP once an hour: the update run (watch list), the GEO pull (03:15 and 15:15 UTC) and the
catalog run (map debris, once a day). From 23 November to 23 December 2026 the GEO pull ran 62 times at its two slots: 40 pulled, 6 found a
pull under an hour old, 3 failed on a release file, and 13 were blocked, 11 by an update run and 2 by the catalog run. A blocked slot was
made up by a later retry, up to six hours late. An update run counted as a query even when it had made none.
1. **The GEO slots are kept clear.** From 02:00 to 03:45 and 14:00 to 15:45 UTC the watch-list query and the debris query stand aside. The run
   itself goes on, with the last reading kept.
2. **A push or the fallback cron asks only when a reading was missed**: when the last watch-list reading is over 6.5 hours old. The dispatched
   runs, every six hours, ask as before.
3. **A run says whether it asks.** The update run decides before it collects, and a step named for it (`Space-Track GP: this run asks`) is
   skipped when it does not; the GEO run has the same after its pull. The checks between workflows read those steps, so a run that made no
   query holds nobody for an hour. An update run that has not decided yet counts as clear only inside a GEO slot, where it stands aside.
4. **Reentry messages (TIP)** are read at most once an hour.
5. **The log.** Each GEO run adds one row to `<year>.geo-pulls.json` on release `geo-<year>`: landed, skipped, not needed or failed, and why.
   The GEO page says when the newest pull is late or a run since it made none.
6. **Health.** The feed's `health` names every source Orbit reads, in place of the five its items name. `read_at` is the last real reading and
   `data_as_of` the source's own date where it has one (GCAT's file date, a sheet's update day, the space weather file's time), else the
   time of the reading. `late` means it answers but its newest reading is over 13 hours old (36 for sources read once a day, 72 for
   GCAT, eight days for Wikidata and OSCAR). `last_ok` still equals `checked_at` when a run read the source or had no need to.
   `space-track-geo` and the catalog run's sources are added after the GEO page is built.
7. **Requests.** `/data/spacetrack-requests.json` counts the account's requests by UTC day and job, logins and logouts included, and why
   a query was not made. Counts only, from the first run of this version.
8. **What it can't see.** Requests made outside these workflows, and a run that broke off before it wrote its count.

Tests: `tests/test_stbudget.py`.

## Constellation counts (`orbit-2.92`, 24 Dec 2026)
How many satellites of a communications constellation are in their operational orbit, on the way there, or on the way out, from the GCAT tables
the catalog lane already downloads. No new request.
1. **The letter.** GCAT's `Type` is a 12-byte string; Orbit kept its first byte and now keeps all of it (`sattype`). Byte 8 is GCAT's
   "Failure flag/Constellation status flag". GCAT's definitions (`web/intro/type.html`, read 23 December 2026) are in
   `constellations.LETTERS`: O operational orbit, A ascending, D plane drift, T slightly off, S special tests, U held for
   debugging, L removed far from the constellation, R lowering to reentry, F failed early, M failed in the operational orbit, G graveyard.
   Blank or `-` is no letter, counted as `unstated`.
2. **Which satellites.** Starlink, OneWeb, Kuiper, Guowang, Qianfan, Rassvet, Iridium and Globalstar, by GCAT's `Name`, payloads only
   (byte 1 P, byte 2 blank), without dummy satellites. Counted when GCAT's Status is in orbit (O, OX, AO).
3. **Groups.** operational O; raising A; drifting D; off_station T, S, U and L; retiring R; failed F and M; graveyard G. They and
   `unstated` add up to `in_orbit`. `working` is GCAT's own sum: in orbit less failed and graveyard.
4. **Days.** The archive keeps the counts on a day a run read a new GCAT copy, the day's last copy standing. GCAT republishes about
   daily, and 10 of the 38 days to 23 December had no new copy: such a day has no count, never a zero. If over half the satellites
   have no letter the column has changed, and nothing is counted.
5. **Changes.** The newest count less the newest kept count at least 1, 7 or 30 days older, and no more than 1, 2 or 3 days older
   than that; `since` names its day. With no such count the change is null. The first 7-day change is due about 31 December 2026.
   `dated` gives satellites launched and reentered in the last 7 and 30 days by GCAT's own dates, which can come late.
6. **What it is not.** One analyst's reading of orbits, not an operator's statement of service. GCAT's author says satellites outside the
   operational orbit may be providing service, and that Starlink's short moves (T) are seldom marked.
7. **Check.** On 23 December 2026 the counts match GCAT's own constellation pages for five of the eight, and the other three differ by
   12 satellites, each named: `docs/validation/constellation-counts.md`.
8. **Where.** `/data/constellations.json` (`orbit-constellations/1`), the snapshot's `constellations`, each archive day's `constellations`,
   the Constellations page, and one off-map feed item, `orbit:constellations:communications` (standard, OR-EEI-7).

Tests: `tests/test_constellations.py`.

## The last N days, and what counts as reentered (`orbit-2.93`, 24 Dec 2026)
1. **The last N days** of anything GCAT dates are N UTC dates, the run's own date the last of them and so far incomplete
   (`gcat.first_day`). It holds for the lists of launches, reentries and breakups, the baselines' windows, the feed's 7 days, the
   pages' 7 and 30 days, the constellations' launched and reentered counts, TIP against the reentry, and the brief files of 7 and
   30 days. Until `orbit-2.92` the lists and the 7-day filters went back N days from the date, so they held 31 and 8 dates while the
   baseline held 30: on GCAT's copy of 23 Dec 2026, 31 launches and 115 reentries in the lists against 28 and 109.
2. **By the hour instead:** the lead and the brief file of 1 day cover the 24 hours before the run. Orbit changes are listed for
   30 times 24 hours from the later set. "More than 30 days old", for a new entry's launch, still means what it says.
3. **When GCAT has no new copy** the lists and baselines stand as at the last reading; the card names the window's dates.
4. **Reentered** is a GCAT status of R or D (reentered, deorbited), L or LF (landed, destroyed on landing), AR or AR IN (attached
   to or inside a parent that reentered), AL or AL IN (the same, landed), and R?, D? and L?. S and AS are left out: they fell back
   on the launch trajectory. E and C are breakups. DK, GRP, TFR and ATT are still in space, and DSO, DSA and N left Earth's
   catalog. LF, AR IN, AL, AL IN and D? were not counted until `orbit-2.92`. Effect on GCAT's copy of 23 Dec 2026: 5 objects in
   the 25 windows (four Starship test flights and a CZ-5 stage), one each in 5 of the 24 earlier windows; none in the last 30 days, and no
   count changes sides of its range.
5. **No date from GCAT's server.** Orbit asks each file's Last-Modified date first. If any file has none, the lane fails, keeps
   its last good copy and says so in the source health; nothing is downloaded. Before, two runs without a date read as "unchanged".

Tests: `tests/test_windows.py`, `tests/test_orbit.py`.

## Whose catalog number it is, and empty replies (`orbit-2.94`, 24 Dec 2026)
1. **An object's own number** is the one in GCAT's `satcat` or `satcat100k`, without leading zeros (`gcat.own_number`). `auxcat` repeats
   the number of the object a piece belongs to. On GCAT's copy of 23 Dec 2026 that is 3,774 rows, 1,166 of them in orbit.
2. **The satellite map** joined GCAT by number without that rule. Of 16,977 satellites, 45 showed the type of an attached motor or
   another piece, and the 13 with numbers under 10000 had no owner, type or launch date, because GCAT writes 00900 and CelesTrak 900.
3. **Lists** of reentries, breakups, new entries and payloads give a number only when it is the object's own, so a piece that comes
   down is never matched to a satellite still in orbit. The piece keeps its GCAT id.
4. **In orbit with no catalog number** now counts the pieces that only repeat another object's number: 1,928 on that copy, not 762.
5. **An empty reply is a failed read.** Space-Track answers `[]` when no row matches; a reply with nothing in it now fails. So do 5 days of
   TIP with no message, and an empty last-30-days group from CelesTrak. Each lane keeps its last good copy and says so.

Tests: `tests/test_windows.py`, `tests/test_satmap.py`.

## Data index and field contracts (`orbit-2.95`, 24 Dec 2026)
`/data/index.json` (`orbit-index/1`, its schema at `/data/index.schema.json`) lists every file Orbit publishes on the site and on GitHub releases.
1. **Written by hand**, in `doctrine/datasets.json`: address, meaning, fields with units, licence, credit, how often the file is written, and
   what it cannot see.
2. **Measured at every site update** by `orbit/dataindex.py`: number of files, the newest with its size and time, first and last day, days
   missing. `newest.data_time` is the time the file itself gives for its data. The entry format is that of Noisefloor's data catalog.
3. **Nothing left out.** A file the build writes with no entry fails `tools/orbit.py check`. A file from a later step or on a release is named
   in `uncatalogued`, and the run warns.
4. **Fields other programs read** (`stable_fields` in the index, `held` in the register) keep their names and types.
   `tests/test_contracts.py` writes each file from the fixtures with the code that publishes it and checks every one. The update run
   checks the real files too, and warns.
5. **What it can't see.** When GitHub's release list cannot be read, release counts are null and `releases.state` says so. A field deeper than an
   entry describes can change with no failure unless it is held.
6. **One file per topic.** `/data/topics/` holds `launches`, `reentries`, `orbit-changes`, `catalog-counts` and `asat-rpo`: the
   snapshot's own blocks, word for word, with the statuses of their lanes, for a reader that needs one part of a 600 KB file.
7. **Sitemap.** `/sitemap.xml` names every page but the object page, which shows nothing without a catalog number.

Tests: `tests/test_dataindex.py`, `tests/test_contracts.py`, `tests/test_topics.py`.

## Navigation satellite health (`orbit-2.96`, 24 Dec 2026)
Which GPS, GLONASS, Galileo, BeiDou, QZSS and NavIC satellites were broadcasting each day, and which their operators flagged unhealthy.
A navigation satellite sends a health field in its own message. **The flag is the operator's statement. It gives no reason, and it does not
measure interference:** a satellite can read healthy while its signals are jammed on the ground.
1. **Sources.** IGS's merged file of a UTC day's broadcast messages (`BRDC00IGS`, RINEX 3.04, about 1.3 MB), read once, by FTP, from its data
   centre at ESA's GSSC; and IGS's satellite metadata, asked for at most once a UTC day and downloaded only when changed. The daily file was
   on the server at about 20:00 UTC the next day, so a day is asked for from 18:00 UTC the day after it ends. A day not held is asked for
   again for 14 days, two files a run at most (which two: `orbit-2.107`). A file with fewer than 90 satellites, or with no message in the day's last two
   hours, is not whole yet and is left for a later run.
2. **Messages.** Those whose reference time falls inside the day; the file also holds the edges of the days beside it. One reference time
   is one message, so Galileo's two message types of one time count once.
3. **Health bits.** Places from RINEX 3.04, meanings from the interface documents.
   - GPS (IS-GPS-200N, 20.3.3.3.1.4): six bits. The first says "some or all LNAV data are bad", the other five are a code whose 0 is "All
     Signals OK". Flagged: any value but 0.
   - GLONASS: one bit, 1 is unhealthy.
   - Galileo (OS SIS ICD 2.2, tables 81 and 84): per signal, 0 "Signal OK", 1 "Signal out of service", 2 "Signal in Extended Operations Mode",
     3 "Signal Component currently in Test". E5a is read from F/NAV messages, E1 and E5b from I/NAV. Flagged: 1 or 3 on any signal.
     Value 2 and the validity bit ("Working without guarantee") stay in the raw value and do not flag.
   - BeiDou: `SatH1`, 1 is unhealthy. BeiDou-3's newer messages have further health fields that this file does not carry.
   - NavIC: 1 is S, 2 is L5, 3 both. Flagged: any value but 0.
   - QZSS: raw values only. The field has a bit per signal, and satellites their operator lists as in service send 1 or 16. The document
     that defines the bits has not been read, so nothing is called healthy or unhealthy.
   - SBAS is left out: its field is a mask of several statements.
4. **Judging a day.** `share` is flagged messages over messages, not time. Under 4 messages a satellite is listed and not judged (BeiDou's C56
   and C58 sent one each on two of the 14 test days). A satellite missing from the file is listed as such: IGS's stations did not
   log it, which does not show it was off.
5. **Which satellite.** IGS's metadata gives the holder of each broadcast number (PRN) at the end of the day, with its catalog number.
   IGS dates changes after the event, so a day keeps the holder IGS listed when the day was read.
6. **Changes**, against the newest of the three days before on which the satellite had enough messages: `flagged` (some message flagged, none before), `returned` (none
   flagged, some before) and `reassigned` (the number went to another satellite). GLONASS satellites often switch many times in a day or
   on days running; they count as flagged throughout. `run` is the number of days in a row with a flag, `at_least` when it
   reaches a day that is not held.
7. **Feed.** One off-map item per change of the newest two days, `orbit:navhealth:<prn>:<change>:<day>`, OR-PIR-5, linked to the object's page:
   `flagged` is standard, the others background. More than six of a kind in one system on one day make one item. In the 14 test
   days there were 20 changes, none in GPS or Galileo.
8. **Check.** One day against the operators' own tables: `docs/validation/navigation-health.md`.
9. **Where.** `/data/navhealth.json` (`orbit-navhealth/1`), a file per day kept for good at `/data/navhealth/YYYY-MM-DD.json`
   (`orbit-navhealth-day/1`), the snapshot's `navhealth`, and the Constellations page.

Tests: `tests/test_navhealth.py`.

## Constellations in the brief files (`orbit-2.97`, 24 Dec 2026)
Each brief file (`/data/brief/{1d,7d,30d}.json`) has one row of kind `constellation` per communications
constellation, from the counts of "Constellation counts". No new request.
1. **Numbers.** `working`, `operational`, `raising`, `retiring` and the other groups, and `change`: this reading less
   the kept count 1, 7 or 30 days older, as on the constellations page.
2. **Status.** `new` when any of those counts changed over the period, else `standing`. A row with no count from far
   enough back is `standing` and gives no change; the file's `gaps` names it and the date from which the change is
   complete (the counts start 24 Dec 2026: 7 days from 31 Dec, 30 days from 23 Jan 2027).
Tests: `tests/test_brief.py`.

## GEO drift counts the turn of perigee and node (`orbit-2.98`, 28 Dec 2026)
Until `orbit-2.97` drift along the belt was the mean motion against Earth's rotation, (n - 1.0027379) x 360 degrees a day. Mean
longitude is node + argument of perigee + mean anomaly, and the mean motion covers the last of these only. Perigee and node turn
slowly as well, so the published drift read too far west, by a median 0.0077 deg a day under 1 degree of inclination.
1. **Rule.** `maneuver.geo_drift(n, e, i)` = (n - 1.0027379093) x 360 + `geo_turn(n, e, i)`, in degrees a day, east positive. `geo_turn` is
   Earth's oblateness, 1.5 n J2 (Re / p)^2 (2 - 2.5 sin^2 i - cos i) with p = a (1 - e^2), less the Sun's and Moon's part,
   L (1 - 1.5 sin^2 i + 0.75 sin i cos i tan(i / 2)), with L = 0.00638. It is +0.0070 at zero inclination, +0.0064 at 10 degrees
   and -0.0045 at 55 degrees.
2. **Test, written down before it was run.** Pairs of consecutive sets 0.8 to 4 days apart, eccentricity up to 0.02, drift differing by no
   more than 0.01 deg a day. The observed drift is the change of mean longitude over the interval. L was fitted on November 2026 alone.
   To pass, the median of observed less published drift had to be under 0.002 deg a day in December, and in each of August, September
   and October, for both groups up to 15 degrees, and no further from zero than before over 15 degrees. One flat constant (0.0066)
   was tried first. It failed because it made the orbits over 15 degrees worse.

   | December 2026, deg a day | Pairs | Before | After |
   |---|---|---|---|
   | Inclination under 1 degree | 2,991 | 0.0077 | 0.0007 |
   | 1 to 15 degrees | 13,553 | 0.0058 | -0.0005 |
   | Over 15 degrees | 581 | 0.0020 | -0.0018 |

   August to October gave the same picture: up to 0.0008 in size in the first two groups, 0.0017 to 0.0018 in the third.
3. **Where.** Everything that shows or tests a drift: orbit changes, the belt board, the two-set rule, listed satellites on the move, set gaps,
   slot search, held stays, the worked example and the globe (`driftOf` in `globe.js`; a test holds it equal to the Python). The
   0.1 deg a day line between holding and drifting is unchanged. Heights above or below geostationary altitude still come from
   the mean motion alone, and orbit changes carry them as `height_before_km` and `height_after_km`.
4. **Not changed.** The callouts keep the formula they were scored with, so the rate in a C4 callout reads up to 0.008 deg a day too far
   west. Figures quoted in earlier sections and in `docs/validation/` were worked out with the old formula. Files published before
   28 Dec 2026 are not rewritten.
5. **What it would have changed.** The day files that carry an active list (17 Nov to 28 Dec 2026, 41 of them) were run again under both
   formulas. All 1,170 listed changes keep their dates and sizes, and 5 have another kind, each because one side was within 0.007 of the line.
   The class differs on 14 object-days, for 6 satellites, and on none in the newest file. Between day files there are 26 starts and 21 stops,
   where the old formula gave 27 and 22. The satellites listed as on the move, the four relocation items and their ids are the same
   on every day. Luch (Olymp) 2's nine stops since 2023 keep their dates.
6. **What it can't see.** The medians hide each object's own scatter: in December the middle 80% of pairs under 1 degree fell between -0.001
   and +0.008 deg a day after the correction. Eccentricity over 0.02 was not tested. The Moon's part changes with the
   18.6-year turn of its orbit. Theory gives L from about 0.0059, near its value now, to 0.0070 around 2034, so L needs a new fit as the years pass.

Tests: `tests/test_geo_drift.py`.

## Dated copies of the active satellites (`orbit-2.99`, 28 Dec 2026)
`/data/sats.json` is replaced at each day's reading. From 28 Dec 2026 each reading is also kept, unchanged and gzipped, as
`sats-<day>.json.gz` on the public release `sats-archive-YYYY-MM`. No new request.
1. **Name.** The day is the UTC day of the file's own `read_at`. A run that kept an older file, because CelesTrak was not read or a
   short reading was refused, adds nothing. A name already on the release is never replaced.
2. **What it holds.** One element set per active satellite and day, about 17,000 rows, with GCAT's owner, type and launch date as
   they stood that day. The columns are those of `/data/sats.json`.
3. **What it can't see.** Other sets issued the same day, objects outside CelesTrak's active group, and days before 28 Dec 2026. The
   sets come only from the public group, not from the list of watched satellites.

Tests: `tests/test_retention.py`.

## Element-set history near GEO (`orbit-2.100`, 28 Dec 2026)
The object page of an object near geostationary orbit draws every element set Orbit holds for it. No new request and no new store.
1. **Source.** The monthly `geo-elements-YYYY-MM.json.gz` files of the `geo-YYYY` releases, which the update run already downloads for
   the GEO page: this year's and last year's. They hold what the public GEO region query returned (mean motion 0.9 to 1.1,
   eccentricity under 0.3), from 1 July 2026. No other element set goes in.
2. **Files.** `/data/history/geo/<year>/<nn>.json` (`orbit-geo-history/1`), 100 files a year, where `nn` is the last two digits of the
   catalog number. `/data/history/geo/index.json` lists the objects and their number of sets in each year, so a page downloads a
   history file only when its object has one. On 28 Dec 2026: 630,692 sets of 1,804 objects, 57 MB in all, 0.8 MB for the largest file.
3. **Each set** has its epoch to the second, mean motion, eccentricity, inclination, node, argument of perigee and mean anomaly, rounded
   as on the GEO page, with the mean longitude at the epoch and the drift (`maneuver.geo_position`, worked out before the
   rounding). A repeated epoch keeps the last set read.
4. **The page** (`site_src/objhist.js`) has three charts on one time axis: mean longitude, drift and inclination, for the last 30 days, the last 90
   days or everything held. The periods count back from the newest epoch in the files, so an object that has gone quiet shows a gap at the
   end. The line breaks where more than 7 days pass between sets. The same sets are in a table. The globe on that page can draw the
   newest set.
5. **What it can't see.** Two readings a day, so a set that was replaced between them is missing. A step in the line can be a manoeuvre
   or a poor fit of one set. Mean longitude is where the object is on average over a day: one with an inclined or eccentric orbit swings
   about it. Years before last year leave the site and stay on the releases.
6. **Failure.** A month file that cannot be read leaves the site without history files until the next run, with a warning. The rest of the
   site is deployed.

Tests: `tests/test_geohistory.py`.

## Navigation satellite manoeuvres (`orbit-2.101`, 28 Dec 2026)
Which GPS, BeiDou, QZSS and GLONASS satellites manoeuvred, and when, as the Center for Orbit Determination in Europe (CODE) lists it.
CODE, at the University of Bern, computes precise orbits of navigation satellites for the International GNSS Service (IGS). A manoeuvre
breaks such an orbit in two, so CODE keeps a file of the times.
1. **Source.** CODE's yearly satellite problem file, `BSWUSER54/CONFIG/SAT_yyyy.CRX` in its public download area. It is asked for once a UTC
   day inside the update run and sent only when changed. In January last year's file is asked for too, because rows come days late.
2. **What is kept.** The satellite and the time of each row with problem 0, "satellite maneuver", except those whose action is 5, "satellite
   change allowed". The file itself is read in memory and never stored or published: the university's legal notice allows quoting with
   credit and does not allow copies on other servers (`sources.json`, `code-aiub-crx`).
3. **Which satellite.** CODE gives a system and a broadcast number (PRN). IGS's metadata gives the satellite that held the number at the
   manoeuvre's own time. The join is made again at every reading, because IGS corrects its dates. C39 in February 2026 and C07 in July
   2026 are the same satellite, catalog number 44337: its number changed in between.
4. **Approximate times.** A time within 15 seconds of a quarter hour is marked `approximate`, because it looks rounded: 7 of the 49 rows of
   2026, where chance alone would give one or two. Two of the seven read exactly 12:00:00.
5. **Rows that change.** Nothing is dropped. A row that leaves the file is kept under `withdrawn` with the time of the first reading without
   it. A file with under half the manoeuvres of the last reading is refused.
6. **What it can't say.** CODE does not call the list complete. It gives no size, direction, duration or reason, and it does not say whether a
   time is the start or the middle of a manoeuvre, or which clock it uses (GPS time is 18 seconds ahead of UTC). The 2026 file, read
   on 28 December, lists 30 GPS manoeuvres, 12 BeiDou, 6 QZSS and 1 GLONASS. It names none by Galileo or by a geostationary satellite.
7. **Where.** `/data/nav-maneuvers.json` (`orbit-nav-maneuvers/1`), the snapshot's `navburns`, and the Constellations page. No feed items.

Tests: `tests/test_navburns.py`.

## UK monthly counts (`orbit-2.102`, 28 Dec 2026)

The UK National Space Operations Centre (NSpOC) publishes "How we protected the UK and space in <month>" on GOV.UK,
17 to 30 days after the month ends, under the Open Government Licence v3.0. Lane `nspoc` (`orbit/nspoc.py`) asks
GOV.UK's search API once a UTC day and reads the newest month's report only when it is new or updated. No new workflow.

- **Kept by month:** objects that re-entered, collision risks to UK-licensed satellites and tracked objects in the US
  Satellite Catalogue, each with the report that gave it, from that report's 12-month captions. The report's own month
  also keeps the satellites, rocket bodies and debris it names, the net objects added, and its break-up sentence.
- **Revisions:** a later report often changes an earlier month. The old figure, both reports and the time are kept
  under `revisions`. NSpOC's parts do not always sum to its total, and its captions have had typing errors; figures
  are given as published. October 2026's report said 59 objects re-entered where its caption and parts give 56;
  the caption's figure is kept, and the sentence's is stored beside it.
- **What the collision figure is:** alerts for UK-licensed satellites only. It is not a count of collisions and not a
  world total.
- **Fails loudly:** a missing section, a caption without 12 months in order, a month's caption that matches neither the
  sentence's total nor the sum of its parts, or wording the parser does not know fails the lane, which keeps its last reading. So does a search whose
  newest report is over 80 days old. A failed day is not asked again until the next one.
- **Beside it, Orbit's count:** `reentry_months` counts objects with a US catalog number whose GCAT status is R, D, L
  or LF (with `?` or not), by calendar month of GCAT's decay date and by type, for the last 14 months. Objects that
  came down attached to something else (AR, AL) are left out. The two differ because NSpOC counts what it monitored
  and does not give its rule, while GCAT counts every catalogued object, deliberate deorbits and landed capsules
  included.

## The globe's inline styles and credit (`orbit-2.103`, 28 Dec 2026)

The CSP stays without `'unsafe-inline'`. The two `style` attributes Cesium set on the globe pages are patched out
(`site_src/vendor/cesium/PATCHED.md`), the ion credit logo has a name, and Cesium's transitions stop for a reader
who asks for reduced motion. No figure or feed item changes.

## Orbit's detector against CODE's list (`orbit-2.104`, 28 Dec 2026)
CODE's list gives manoeuvre times from outside Orbit, so it can score the change detector (`maneuver.detect()`) on navigation satellites.
The rule was written before the run, the test was run once, and no threshold changed because of it. The full record, with the two misses explained,
is in `docs/validation/navigation-maneuvers.md`.
1. **Element sets.** Public sets already held: the active satellites' file, one reading a day from 20 November 2026, and the GEO
   region's sets from 1 July 2026. No request is made for the test.
2. **Two groups, reported apart.** Medium orbit is a mean motion above 1.1 revolutions a day. Inclined synchronous orbit is 0.9 to 1.1
   with an inclination of 10 degrees or more. Synchronous satellites below 10 degrees are left out, because CODE's list has none of them.
3. **Testable.** The satellite has 11 or more sets, one of them in the 5 days before the manoeuvre and two in the 5 days after it.
4. **Found.** A listed change comes within 12 hours of the manoeuvre's time. The count at 72 hours is given as a second figure.
5. **Unmatched.** A listed change with no manoeuvre within 12 hours. It is not called false, because CODE does not say its list is complete.
6. **Result to 28 December 2026.** In medium orbit 1 of 1 testable manoeuvres was found, with 15 unmatched changes on 10 of 121 satellites. In
   inclined synchronous orbit 1 of 3 was found within 12 hours and 2 of 3 within 72, with 23 unmatched changes on 7 of 9 satellites.
7. **What it can't say.** No rate is given until a group has 10 testable manoeuvres. The test does not cover Galileo's or geostationary
   satellites' manoeuvres, because the list names none, and a satellite whose sets are read more often could give another result.
8. **Where.** `/nav-maneuver-score.json` (`orbit-nav-score/1`) and the Constellations page. `tools/nav_burn_score.py` writes the file from files on disk.

Tests: `tests/test_nav_score.py`.

## Low-orbit manoeuvres against the missions' own records (`orbit-2.105`, 28 Dec 2026)
Orbit's change detection in low orbit, scored against the burns the missions themselves record with the International DORIS Service (IDS).
1. **Result.** From 20 November to 28 December 2026, IDS holds 20 recorded manoeuvres of the 11 satellites checked. Orbit listed none of them, and listed nothing where no
   manoeuvre was recorded, in 407 satellite-days. No manoeuvre left more than 14 mm/s, and Orbit lists from 50 mm/s. 17 of the 20 are visible in the
   element sets themselves, at 8 deviations above the satellite's own noise with no floor. The rule, each manoeuvre and the limits are in
   `docs/validation/leo-maneuvers.md`.
2. **Reading the files.** `orbit/idsburns.py` changes their atomic time (TAI) to UTC, 37 seconds earlier since 2017. Two cross-track burns half an orbit apart
   undo each other, so the net size adds them as vectors.
3. **What is published.** The score, and the satellite, time and size of each manoeuvre in it, with credit. The files are not stored, because no
   licence covers them (`sources.json`, `ids-doris-maneuvers`). No workflow reads them.
4. **What it can't see.** No manoeuvre in the period left a change above the listing floor, so recall above it is not measured. The satellites fly at about 700 to
   1,340 km, where drag is weak. No threshold was changed.

Tests: `tests/test_idsburns.py`.

## Manoeuvres NOAA announces (`orbit-2.105`, 28 Dec 2026)
NOAA's Office of Satellite and Product Operations posts notices about its satellites and some of its partners'. A few announce an orbit manoeuvre
in advance. Lane `planned` (`orbit/planned.py`) reads the list at each update run, at most every 3 hours, and opens only those notices.
1. **Which notices.** The title names a manoeuvre, a drag make-up (DMU), an inclination adjustment (IAM) or station keeping. Titles about a lunar
   calibration, a roll, a yaw flip or another turn are left out, because they do not change the orbit. Of 2,790 notices of 2026 read on 28 December,
   38 announce an orbit manoeuvre and 13 a turn.
2. **What is kept.** The satellite, the days, the window in which data are affected, the burn time, and the size as a velocity change or a change of
   the semi-major axis, each only where the notice states it. The pages themselves are not kept.
3. **Contradictions.** The notices are written by hand. When a stated burn lies outside the stated window, only the day is kept and the row is
   marked. That holds for 2 of the 38. A time more than 10 days before the notice or 60 days after it is dropped as a slip.
   For a date without a year, see `orbit-2.110`.
4. **Announced, never "flown".** A notice is a plan. One posted after the planned time is marked. A newer notice for the same satellite and day
   replaces the older one, which stays in the file.
5. **Check.** For the eight burns of Jason-3 in 2026 that the notices time to the second, IDS's record of the burn's middle is within one second.
6. **What it can't see.** Satellites NOAA does not report on, a change made later in the same notice, and a cancelled manoeuvre with no new notice.
7. **Where.** `/data/planned-maneuvers.json` (`orbit-planned-maneuvers/1`), the snapshot's `planned`, and the Constellations page. No feed items.

Tests: `tests/test_planned.py`.

## Listed changes on objects that cannot manoeuvre (`orbit-2.106`, 28 Dec 2026)
Rocket bodies and debris cannot manoeuvre, so the changes the detector lists on them show how often it lists something else. No rule,
threshold or listed item changes in this version. The figures and limits are in `docs/validation/maneuver-calibration.md`.
1. **Synchronous orbit.** 130 changes on 391 rocket bodies and debris from 1 July to 28 December 2026, 0.06 per object-month. Satellites in
   the active list had 1.49.
2. **Medium orbit.** 96 changes on 312 rocket bodies and debris in about a month, 0.21 per object-month. Satellites had 0.24. One listed
   change in medium orbit is therefore weak evidence of a manoeuvre, and a larger size does not make it stronger.
3. **Two changes tried and not adopted.** A second look before the confirming step leaves a set out (synchronous orbit) and a confirming step in
   medium orbit were each tested against limits written before the run. The first kept too many changes that did not last. The second
   removed 13 of the 96 changes on rocket bodies and debris, where half was the limit.
4. **What remains.** When the set after a synchronous change is itself wrong, the change is listed from a later date, as for BeiDou C06 in November 2026.

## Navigation health when files are late (`orbit-2.107`, 28 Dec 2026)
IGS's merged file of a day can arrive days late or not whole. From 23 December 2026 that left the newest day held at 22 December, and the two
newest missing days were asked for at every run while older missing days were not asked for.
1. **Which days.** Still two files a run at most. One is the newest day not held. The other is the day not held that was asked for longest ago,
   one never asked first. So every missing day of the 14 gets its turn.
2. **Behind.** When the newest day held is more than 3 days old, the Constellations card says how old it is.

Tests: `tests/test_navhealth.py`.

## Moves across the whole belt (`orbit-2.108`, 28 Dec 2026)
The feed, the brief files and the Orbit changes page told of moves by watched objects and by satellites with a listed role. Two weather
satellites climbing out of the belt in December 2026 were in none of them. `orbit/beltmoves.py` now reads every payload near the belt.
1. **Rule.** Height is the average height above the geostationary radius. A satellite is listed when two things hold.
   - *Step.* Between two sets in a row, the later one in the last 30 days, the height changes by 8 km or more, plus 0.14 km for each day
     between them. The set after it shows at least half of that change in the same direction. A step at the newest set waits. (From
     `orbit-2.109` the two sets after it must show it.)
   - *Lasts.* The median height of the 3 newest sets differs from the median of the 5 sets before the first step by 8 km or more. Or the
     satellite was holding its longitude (under 0.1 degree a day) and is now 1 degree or more away. Or its two sets before the first step
     were drifting and its 3 newest are not.
2. **One entry for each satellite**, with its steps under it. Steps up to 30 days apart are one move, so the entry's id and start stay the
   same as the 30 days move on. The id is `orbit:belt-move:<catalog number>:<day of the last set before the first step>`.
3. **Groups** say where the orbit was and is: leaving the belt, moving along it, arrived or stopped, changed height, and no recent reading
   (drifting in a newest set over 3 days old). "Leaving the belt" needs a raised orbit and either a whole orbit above the protected zone
   (200 km) or an operator's announcement of retirement. A satellite with a listed role is never put there for its height alone, because
   Luch (Olymp) 2 passed 370 km on its way to another longitude.
4. **Satellites the GEO page's tracker follows** are in the file without a step, marked `role_only`, and make no feed item of their own.
5. **Operators' statements** are in `site_src/geo_statements.json`, read by hand, each with its publisher, date and link. They stand beside
   the orbit data and are never given as the cause.
6. **Tilt.** A jump of 0.5 degrees or more in inclination between two sets in a row is noted under the satellite's row and not listed as a
   change, because the sets cannot say whether it was a manoeuvre, a poor fit or two objects mixed up.
7. **Feed and brief.** One feed item for each satellite listed, unless a relocation item or a listed orbit change already tells of it. It is
   prominence `standard` for a change in the last 7 days and `background` after that. Each brief file carries the ones that
   changed, or were confirmed, in its period as `geo-move` rows.
8. **What it can't see.** Changes under about 0.3 m/s along the track, and changes of tilt or shape alone. About 2 rocket bodies or pieces of
   debris in 1,000 pass the rule in 30 days, so a listed change can be an error in the element sets.

Test and pass marks: `docs/validation/belt-moves.md`. File: `/data/geo/belt-moves.json`. Tests: `tests/test_belt_moves.py`.

## One list of moves on both pages (`orbit-2.109`, 28 Dec 2026)
The GEO page's belt board and the Orbit changes page each listed moves by a rule of their own. Over the 30 days to 28 December 2026 they agreed on
14 satellites. The board alone had 11, and the Orbit changes page alone had 7.
1. **Why they differed.** Of the board's 11, seven had a change of tilt or shape with no lasting change of height, and four had left and come back
   within days. Of the other page's 7, five have a listed role and were drifting with no change found, and two are outside CelesTrak's active list,
   which the board reads.
2. **One list.** The board now shows `/data/geo/belt-moves.json`, the file the Orbit changes page draws, with the same groups and sentences. Each
   satellite links to its row there (`/changes#sat-<number>`). So do the board's drifting satellites and the listed satellites on the move,
   where they have a row. Each row on the Orbit changes page links back to the globe with that satellite selected.
3. **The finer rule** (`orbit/maneuver.py`, `globe.json`'s `belt.changes`) stands folded under the list, for changes of tilt and moves undone
   within days. It leaves out the satellites whose move the list already has. Its data and thresholds are unchanged.
4. **Several odd sets in a row.** The list's rule (`orbit/beltmoves.py`) changes in two ways. A step needs the support of the next two sets. And
   a satellite is not listed when it is holding again within 1 degree of where it held before, if the drift in between began 30 days or less
   before its first step. A move is therefore listed one set later than before.
5. **The finer rule and odd sets.** When a later set went back to the old orbit within five days, the orbit had gone back in 60% of cases and the
   change held in the rest. No rule was found that tells them apart, so the pages say that such a change can be withdrawn.

Tests and pass marks: `docs/validation/belt-moves.md`. Tests: `tests/test_belt_moves.py`, `tests/test_geo_page.py`
(`test_belt_board_shows_the_list_of_moves`).

## Dates without a year in NOAA's notices (`orbit-2.110`, 29 Dec 2026)
Some of NOAA's notices of manoeuvres write a date without its year. The lane `planned` read such a date in the year of the notice's issue. A
notice of 31 December about 1 January therefore lost its burn time, and one of 1 January about 31 December was read a year late.
1. **Rule.** A date without a year is in the year that puts it nearest the notice's issue. A date that states its year is read as written.
2. **Notices already held** are read again by the new rule, a few at each update run.

Tests: `tests/test_planned.py` (`test_a_date_without_a_year_on_the_other_side_of_new_year`).

## The belt by region (`orbit-2.111`, 29 Dec 2026)
The brief files list moves by region and do not say what is over a region. `orbit/georegions.py` writes `/data/geo/regions.json`
(`orbit-geo-regions/1`): for each region, the satellites over its part of the belt now, and those that came in, left, moved within it or
passed through in 1, 7 and 30 days. It is worked out from element sets Orbit already holds, with no request.
1. **Regions** are the brief files' five, with the same longitudes and the same test (`brief.over`). They overlap, so their counts cannot be added.
2. **A longitude is the point on the equator below the satellite.** It does not say what the satellite covers, serves or is for. It is the mean
   longitude in the satellite's newest element set, given with that set's time, and nothing is carried forward. For a tilted orbit it is the
   middle of a daily figure of eight.
3. **Counted now:** payloads that are on CelesTrak's active list, have a listed role, or are on the list of moves. They are given by owner
   country and by listed role, and as holding (under 0.1 degree a day) or drifting. Other payloads near the belt are only counted. A drifting
   satellite with no set for over 3 days is in `last_seen` and not in the count, because its place now is unknown.
4. **Moves** come only from the belt-wide list (`orbit/beltmoves.py`). The last set before the period is compared with the newest one. A
   satellite not on that list is never called an arrival or a departure, even when the count changes.
5. **Two crossings are not given:** by a satellite that has gone under 1 degree in all, and by one that held its place at both ends less than
   1 degree apart. Such a satellite rocks over the edge of a region and has not moved into it.
6. **When it crossed** is `between`, the two sets on either side of the edge. `may_be_earlier` marks a crossing whose first set is from before the
   period. `late` marks one from before the period whose move was only confirmed inside it.
7. **How far it went** is `moved_deg`. It is null when a gap between sets is long enough for half a turn of the belt, because the way it went is
   then a guess.
8. **What it can't see.** A change of height under 8 km, a satellite that crossed a region between two sets, and a new satellite before its
   sixth set. The list of moves can hold an error in the element sets, and so can this file.

First run, on the element sets read at 03:16 UTC on 29 December 2026: 154 satellites over the Americas, 148 over Europe and Russia, 82 over the
Middle East, 128 over Africa and 249 over the Indo-Pacific. Two crossed out of Europe and Russia into the Americas in the last day, IRNSS 1G
and USA 340. USA 340 has no set between 21 and 28 December, so it is marked as possibly earlier.

Tests: `tests/test_georegions.py`, `tests/test_contracts.py`.

## One region on the GEO page (`orbit-2.112`, 29 Dec 2026)
The GEO page has a card, "Satellites over one region", that draws one region of `/data/geo/regions.json`. The code is
`site_src/geo/regions.js`. It counts nothing that the file does not hold, except how many of a country's satellites drift.
1. **Link.** `geo.html?region=middle-east#over-region` opens the card on a region. The keys are the file's: `americas`, `europe-russia`,
   `middle-east`, `africa` and `indo-pacific`. `&period=1d` or `&period=30d` opens another period than 7 days. An unknown region opens the first.
2. **Now.** The region's sentence, the count by country with holding and drifting apart, and a folded table of every counted satellite from west to
   east. Each row gives the longitude, the drift, the tilt and the time of the element set, and marks a set over 3 days old.
3. **Not in the count.** The drifting satellites with no recent set are named with their last place and its time. Payloads that are off the active
   list are given as numbers.
4. **Changes.** The numbers for 1, 7 and 30 days, then each satellite of the chosen period with the file's sentence, its first and last positions
   and the sets on either side of the crossing. `late`, `stale` and a `moved_deg` of null are said in words. `may_be_earlier` is in the file's sentence.
5. **A drifting satellite near an edge.** When its rate and the age of its newest set would put it outside the region by the time of the file, the
   row says so. It stays in the count, because the count uses each satellite's newest set and carries nothing forward.
6. **Beside it.** What a longitude means, what the list can't see and what the words mean are the file's own text.

Test: `tests/test_geo_page.py`.

## Reentry misses in days and hours, and the window first (`orbit-2.113`, 29 Dec 2026)
1. **The lead's line on finished reentries** says what its 24 hours cover: the TIP messages USSPACECOM issued in that time. When the
   object of such a message came down more than 24 hours ago, the line says so.
2. **Each miss** is written in minutes under an hour, in hours and minutes under a day, and in days and hours beyond that. It comes with
   the age of the prediction it is measured from, which is the newest one Orbit read before the reentry (`lead_h` in `tip_check`). An
   old prediction misses by more than a new one, so a miss without that age can't be read. USSPACECOM may have issued a later message
   that Orbit did not read. An object's page uses the same words. The numbers in `tip_check` have not changed.
3. **"Next down" on the home page** gives the window first, as the two times it lies between, and then the time until it opens or closes. That
   wait is given to 5 minutes for a window under an hour either side, to an hour for a longer one, and to a day for one of a day
   or more when the wait is two days or more. The middle of the window follows as a plain time.
4. **The satellite map** opens closer in, so the Earth fills just over half of the frame's height. The button that loads it on a phone is
   44 px high, the list under it says that it loads with the globe, and each value in the list has its column's name on a phone.
5. **What Orbit says of itself.** Orbit gives what was measured or reported, flags behaviour by published rules, and does not say why a
   satellite moved. The home page, the README and this file use those words.

Tests: `tests/test_lead.py` (a case over 48 hours) and `tests/test_orbit.py` (the card).

## Callout scores: firing and silence apart (`orbit-2.114`, 29 Dec 2026)
1. **The score** beside each callout rule gives the published cases where the rule should fire apart from those where it should stay silent. C1 fired
   in 6 of 8 and stayed silent in 4 of 4, and two of its six are 0.0 km matches from identical element sets. C6 fired in 3 of 3 and stayed silent in 1
   of 1. No rule, limit or default has changed.
2. **The recent count.** `data/geo/callouts.json` gives each rule's cases by kind, its new callouts a week when it was scored and in the days
   shown, and the frozen limit of 10 a week. The GEO page shows the recent count beside that limit. The count switches nothing on or off.
3. **Which came first.** The Results section of `docs/validation/geo-callouts.md` gives the commit that froze the rules, the checks that ran on it and
   who set each time.

Test: `tests/test_callout_scores.py`.

## Two changes that nearly cancel (`orbit-2.115`, 29 Dec 2026)
When a listed plane change near the geostationary belt nearly undoes the listed one before it, the newer one says so: "This nearly reverses the change
listed for 20 to 23 December." Both changes stay listed at their sizes, and the sentence gives no cause.
1. **Which changes are compared** (`orbit/maneuver.py`, `reversals`; GEO only). A listed change that is mainly cross-track is compared with the listed
   cross-track change just before it for the same object. Both have to be on the 30-day list. In-track changes are left out, because a satellite that
   starts and then stops a drift has moved along the belt in between.
2. **How each is measured.** The turn of the orbit plane is the orbit normal after the change less the normal before it, with the object's steady
   drift removed, as in "GEO north-south episodes at their net size". Each side is the median of up to 3 sets, and they cross no other listed change and
   no gap of 48 hours. The orbit normal is used because near zero inclination two changes of inclination can cancel while the plane has turned twice.
3. **The rule.** The two turns added together leave a quarter or less of the smaller one, and the newer change starts 15 days or less after the older
   one ends. The change then carries `reverses`: the older change's `from` and `to`, and `left_ms`, the plane change the two leave together.
4. **What it leaves out.** The sum holds the two changes alone, so whatever the orbit did between them is not in it. It does not say whether either
   change is real. Element sets that switch between two orbits give such pairs, and so does a satellite that is moved and moved back.
5. **How often.** The rule and its limit of 10% were written down before the count. On the stored sets of 552 active payloads near the belt, 89 of 4,437
   listed cross-track changes from 15 July to 29 December 2026 get the sentence (2.0%). Luch (Olymp) 2's change of 26 to 28 December is one of them. That
   case suggested the rule, so it is no test of it.
6. **Where it shows.** The home page's lead, the list of watched satellites on the changes page, the object's page, the feed item's summary and the brief.

Test: `tests/test_reversals.py`.

## The globe on the home page (`orbit-2.116`, 29 Dec 2026)
The home page opens on a globe with every satellite on CelesTrak's active list. The code is in `site_src/homeglobe/`, and `orbit/globedata.py`
writes its two data files from files the site already publishes. No new request is made.
1. **What it draws.** The scene stands still against the stars, and Earth turns in it. The sunlit side is worked out for the time on the page. A
   worker runs SGP4 for every satellite at real speed about every 150 seconds, and the graphics card carries each dot along its orbit in between
   with the f and g series. That stays within 0.31 km of SGP4 at 150 seconds for every satellite of 29 Dec 2026 (median 0.13 km). When the clock
   runs 60 or 600 times faster the passes are further apart in page time, and the dots are less exact. The spin moves only the camera. The dots are
   drawn far larger than satellites, and the globe is not a tracking product. The page says all of this.
2. **`data/globe-sats.json`** holds the element sets in columns, about half the compressed size of `sats.json`. Epochs are kept to 0.01 second,
   angles to 0.001 degree in low orbit and 0.0001 degree above it, eccentricity to 6 decimals, mean motion to 6 decimals in low orbit and 7 above
   it, and BSTAR to 5 figures. On the file of 29 Dec 2026 the rounding moved a place by 0.06 km in the median and 0.33 km at most in the first day,
   and by 0.6 km at most after three days. A payload of a recent launch takes the newer of its two public sets. A satellite that has reentered is
   left out, and nothing is drawn past a predicted reentry.
3. **Drag.** The globe keeps BSTAR, the drag term of each set, except for Starlink satellites at a mean height of 450 km or more, where it is zero.
   The rule follows a test: take an older set, carry it to the time of the same object's next set, and measure the distance between the two (median,
   then 90th percentile, in km). A manoeuvre between the sets spoils a case, so the median counts most.

   | Objects | Time between sets | Pairs | BSTAR kept | BSTAR zero |
   |---|---|---|---|---|
   | Active, low orbit, Starlink at 450-520 km | 0.3 days or more, mostly under 1 | 3,779 | 1.53, 7.0 | 1.20, 6.2 |
   | Active, low orbit, Starlink under 450 km | 0.3 days or more, mostly under 1 | 1,057 | 3.10, 30.3 | 11.86, 82.4 |
   | Active, low orbit under 450 km, no large constellation | 0.3 days or more, mostly under 1 | 220 | 0.28, 2.3 | 1.42, 10.8 |
   | Active, low orbit, all | 0.3 days or more, mostly under 1 | 7,573 | 0.85, 7.5 | 0.84, 12.3 |
   | Rocket bodies and debris, low orbit | 0.5 to 1.5 days | 3,782 | 0.2, 0.7 | 0.3, 3.0 |
   | Rocket bodies and debris, low orbit | 1.5 to 3.5 days | 4,498 | 0.3, 1.8 | 1.1, 9.9 |
   | Rocket bodies and debris, low orbit | 3.5 to 6.5 days | 513 | 1.2, 8.9 | 6.8, 36.3 |
   | Rocket bodies and debris, long stretched orbits | 1.5 to 3.5 days | 597 | 1.3, 8.3 | 3.2, 56.6 |
   | Rocket bodies and debris, near GEO | 1.5 to 3.5 days | 181 | 0.8, 5.0 | 0.8, 5.0 |
   | Rocket bodies and debris, medium orbit | 1.5 to 3.5 days | 131 | 0.4, 4.9 | 0.4, 7.6 |

   With the rule, all active satellites in low orbit give 0.66 and 6.8. The dated copies of the active satellites start on 28 Dec 2026, so they test
   about one day only. The longer spans come from the dated copies of rocket bodies and debris of 26 and 28 Dec 2026, which can't manoeuvre. The
   satellite map lower on the page still leaves drag out, so the two can differ by a few kilometres.
4. **Names.** `data/globe-news.json` names the satellites newly added to the list of moves in the GEO belt, any satellite the lead's orbit-change
   line names, and the reentries the lead names whose predicted time is still ahead. Those names are yellow. The two crewed stations have white
   names. A belt list more than 3 days older than the snapshot is left out. The build writes the file before the belt list exists, and
   `tools/geo_page.py` writes it again with the belt moves. The card of a reentering satellite says that its place is rough.
5. **The launch view** shows the newest launch of the last 14 days that meets this rule, and there is no button when none does. The payload is
   outside low orbit, with a tilt of 10 degrees or more. Between 4 and 12 active satellites have the same owner, the same orbit class, a tilt within
   2 degrees, a mean motion within 2% and an eccentricity within 0.1. Those that the catalog numbers in the same series as the payload are used, or
   all of them when that series has too few or too many. They are called by the name CelesTrak gives every one of them in brackets, and otherwise
   described as satellites of that country with their catalog names. The view says that the new orbital plane lies in the widest gap between theirs
   only when that is so, with every plane turned to the same time at the rate Earth's bulge gives.
6. **Colours.** Dots are #3987e5 for the United States, #d95926 for China, #199e70 for Russia and #a7adb5 for everyone else, on #03050b. In the
   dataviz validator, with all pairs compared, the worst pair is 9.4 for colour-blind vision and 17.9 for normal vision, and each colour has a
   contrast of at least 3:1. Yellow, #ffe08a, leaves those worst pairs unchanged, and it is used for names, their lines and the ground track, and
   never for an owner. A launched satellite's orbit is white, and its family's orbits have the owner's colour.
7. **Moving it.** An upright swipe scrolls the page and a sideways drag turns the globe. Two fingers zoom and tilt it. The mouse wheel scrolls the
   page, and it zooms with the Ctrl key held. The buttons and the keyboard do the same. In full screen every touch and the wheel go to the globe.
   With reduced motion set, the globe starts without the spin and views change at once. No frame is drawn while the globe is off screen or the tab
   is hidden.
8. **The clock** says whether it is live. It can be paused, run up to 600 times faster and moved a day either way. Times follow the site's Time
   menu.
9. **When it can't start.** Without 3D graphics, or when a file fails, a sentence takes the globe's place. The list of named satellites under the
   globe is a list of links to their pages and doesn't need the globe.
10. **Page order.** On a phone the lead comes straight after the globe, then the search and the counts, "Next down" and the satellite map. On a wide
    screen the search and the counts come first, and the lead and "Next down" stand beside the map. This replaces the order of `orbit-2.67`. The
    satellite map keeps its filters, list and links. It loads when it is scrolled to, and a link with one of its settings (`?con=gps`, for example)
    goes to it.
11. **Pictures and stars.** NASA's Blue Marble Next Generation for December 2004, NASA's 2016 picture of city lights, and the Yale Bright Star
    Catalogue to magnitude 6.5. They are fixed files in the repository. Credits and terms are on the page and in `sources.json`.

Tests: `tests/test_homeglobe.py`, and the reading order in `tests/test_orbit.py` (`test_reading_order_markup`).

## The launch behind a high count (`orbit-2.117`, 30 Dec 2026)
1. **What is named.** A 30-day count of payloads or reentries that is above all of its earlier windows names the launch that supplied more than half
   of it, and how many objects that launch supplied. On 30 December 2026 the count of 32 payloads for the United Kingdom was one launch, 2026-278,
   which carried 32 OneWeb satellites.
2. **Where it comes from.** The snapshot's own rows of launches and reentries, which are read from the same GCAT files as the count. When those
   rows hold more objects than the count, nothing is named.
3. **What names none.** A count of launches, because one launch adds one to it, and a count that is low.
4. **What stays the same.** The rule that flags a count, the item's id and its tier. `measures.main_launch` holds the launch's tag, date and mission
   name, and the number of objects.

Test: `tests/test_anomaly.py` (`MainLaunch`).

## What a listed change shows in each orbit (`orbit-2.118`, 30 Dec 2026)
The results of the detector's tests were in this file and in `docs/validation`, and the site gave only part of them.
1. **The changes page** gives the results for synchronous, medium and low orbit above "How to read this".
2. **The constellations page** gives the medium-orbit pair beside the test against CODE's list: 0.24 listed changes per object-month on satellites and
   0.21 on rocket bodies and debris, which cannot manoeuvre. One listed change in medium orbit is therefore weak evidence of a manoeuvre.
3. **An object's page** says so when it lists a change of an object in medium orbit.
4. **The figures** are those of `docs/validation/maneuver-calibration.md` and `docs/validation/leo-maneuvers.md`, and a test compares the pages with
   those files. No rule, threshold or listed item changes.
5. **"How to read this"** and the other fold lines of its kind are 32 px high on a phone. They were 20 px.

Test: `tests/test_change_limits.py`.

## Empty lists and zeros say whether the source was read (`orbit-2.119`, 30 Dec 2026)
An empty list could not be told apart from a source that had not been read.
1. **The launch, reentry, breakup, withdrawn-change and TIP-check lists** use the kit's four sentences when they are empty
   (`docs/empty-results.md` in the kit): nothing found, some sources not read, no current data, or not covered.
2. **A count** shows 0 only when every source behind it was read in the last 48 hours. Otherwise it shows a dash.
3. **The page reads** `data/health.json`, which is the feed's `health` block, and the update run checks the feed and
   `index.html` with `tic.py empty` before the deploy.

Test: `tests/test_empty_states.py`.
