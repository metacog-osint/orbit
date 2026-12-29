/* Orbit's GEO globe (geo.html): every object near GEO from data/geo/globe.json (tools/geo_page.py), placed with
   satellite.js (SGP4/SDP4, the same propagation the tracks use), observed tracks from data/geo/tracks-<N>d.json and
   coastlines from geo/land.json (Natural Earth). Moved from Noisefloor's /geo page in step 4 of
   doctrine/geo-move-plan.md (18 Nov 2026); three.js and satellite.js are self-hosted in vendor/ (geo.html's import
   map). Noisefloor's CelesTrak board (geo.json) did not move: "Board findings" became SWF's RPO pairs and the
   region's arrivals and departures, both from globe.json. Earth-fixed frame. Positions are good to tens of kilometres at GEO.
   Beams are hypothetical: a circular main lobe G = Gm - 3(psi/psi_half)^2 dB (the form ITU-R S.1528 gives after S.672),
   beamwidth about 70 lambda/D, projected from the satellite's position. Footprint files an analyst loads stay in their
   browser: nothing is uploaded. */
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import * as satellite from "satellite.js";

const $ = (id) => document.getElementById(id);
if ($("globe")) main();

function main() {
  "use strict";
  // Orbit's CSP has no 'unsafe-inline' for styles, so markup carries data-css and this applies it through the CSSOM
  const cssFix = (n) => {
    if (n.nodeType !== 1) return;
    if (n.dataset.css) n.style.cssText = n.dataset.css;
    n.querySelectorAll("[data-css]").forEach((e) => { e.style.cssText = e.dataset.css; });
  };
  new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(cssFix))).observe(document.body, { childList: true, subtree: true });
  const RE = 6378.137, GEO_ALT = 35786, GEO_R = (RE + GEO_ALT) / RE, DEG = Math.PI / 180, SIDEREAL = 360.98564736629;
  // Drift along the belt, deg a day east: the mean motion against Earth's turn, plus the slow turn of perigee and node
  // (orbit/maneuver.py geo_drift, the same constants; a test holds the two equal).
  const DRIFT_J2 = 0.001082616, DRIFT_MU = 398600.4418, DRIFT_LUNISOLAR = 0.00638;
  const driftOf = (n, e, inc) => {
    const i = inc * DEG, s = Math.sin(i), c = Math.cos(i);
    const p = Math.cbrt(DRIFT_MU / Math.pow(n * 2 * Math.PI / 86400, 2)) * (1 - e * e);
    return n * 360 - SIDEREAL + 1.5 * n * 360 * DRIFT_J2 * Math.pow(RE / p, 2) * (2 - 2.5 * s * s - c) -
      DRIFT_LUNISOLAR * (1 - 1.5 * s * s + 0.75 * s * c * Math.tan(i / 2));
  };
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  // Point colours: the site's owner tokens at their dark values (style.css), since the globe is a dark canvas in both
  // themes. Points are compared with every other point, so a mode holds at most these three hues and the grey, the
  // set that passes the dataviz validator with all pairs on SPACE (method.md, "The GEO globe's colours").
  const HUE = ["#3987e5", "#d95926", "#199e70"], OTHER = "#616a75";
  const OWNER_HUE = { US: HUE[0], PRC: HUE[1], CIS: HUE[2] };          // Space-Track's codes; CIS covers Russia and the USSR
  // Line colours for the panel's charts (up to five nearest objects): a line chart, keyed by a numbered list.
  const PAL = ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181"];
  const SPACE = "#0b0e12", OCEAN = "#111822", COAST = "#3a4656", GRID = "#1a222d", RING = "#2c3644", SEL = "#ffffff";
  const REGIONS = [["zone", "Protected zone"], ["graveyard", "Graveyard"], ["crossing", "Crossing the zone"], ["inclined", "Inclined"], ["below", "Below the zone"]];
  const TYPES = [["PAYLOAD", "Payload"], ["ROCKET BODY", "Rocket body"], ["DEBRIS", "Debris"], ["OTHER", "Other or unknown"]];
  const WHERE = { zone: "in the protected zone", graveyard: "in the graveyard above the zone", crossing: "on an orbit crossing the zone",
                  inclined: "on an inclined geosynchronous orbit", below: "below the zone" };
  const BANDS = [["uhf", "UHF 0.3 GHz", 0.3], ["l", "L band 1.5 GHz", 1.5], ["s", "S band 2.2 GHz", 2.2], ["c-d", "C down 4 GHz", 4], ["c-u", "C up 6 GHz", 6],
                 ["x-d", "X down 7.5 GHz", 7.5], ["x-u", "X up 8 GHz", 8], ["ku-d", "Ku down 12 GHz", 12], ["ku-u", "Ku up 14 GHz", 14],
                 ["ka-d", "Ka down 20 GHz", 20], ["ka-u", "Ka up 30 GHz", 30]];
  const beamwidth = (ghz, dia) => (70 * (0.299792458 / ghz)) / dia;      // degrees, -3 dB full width: about 70 lambda / D
  const typeKey = (t) => (t === "PAYLOAD" || t === "ROCKET BODY" || t === "DEBRIS" ? t : "OTHER");
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmtN = (x) => Number(x).toLocaleString("en-US");
  const lonTxt = (x) => Math.abs(x).toFixed(2) + "°" + (x < 0 ? "W" : "E");
  const latTxt = (x) => Math.abs(x).toFixed(2) + "°" + (x < 0 ? "S" : "N");

  // ---------------------------------------------------------------- time words: UTC first, the viewer's zone beside it
  // The zone and clock are read once below, so a change in the settings menu reloads the page.
  if (window.TicTime) { window.TicTime.mountSettings($("time-settings")); window.TicTime.onChange(() => location.reload()); }
  const TZ = window.TicTime ? window.TicTime.zone() : "UTC";
  const HC = window.TicTime && !window.TicTime.hour12() ? "h23" : "h12";
  let LT = null;
  try { LT = new Intl.DateTimeFormat("en-US", { timeZone: TZ, month: "numeric", day: "numeric", hour: "numeric", minute: "2-digit", hourCycle: HC, timeZoneName: "short" }); } catch (e) { LT = null; }
  function utcTxt(ms, year) {
    const d = new Date(ms), p = (n) => String(n).padStart(2, "0");
    return d.getUTCDate() + " " + MON[d.getUTCMonth()] + (year ? " " + d.getUTCFullYear() : "") + ", " + p(d.getUTCHours()) + ":" + p(d.getUTCMinutes()) + " UTC";
  }
  function bothTxt(ms, year) {
    if (TZ === "UTC" || !LT) return utcTxt(ms, year);
    const x = {}, d = new Date(ms);
    LT.formatToParts(d).forEach((q) => { x[q.type] = q.value; });
    const day = +x.day + " " + MON[+x.month - 1], same = day === d.getUTCDate() + " " + MON[d.getUTCMonth()];
    return utcTxt(ms, year) + " (" + (same ? "" : day + ", ") + x.hour + ":" + x.minute + (x.dayPeriod ? " " + x.dayPeriod : "") + " " + x.timeZoneName + ")";
  }
  const epochMs = (s) => Date.parse(s.length > 19 ? s.slice(0, 19) + "Z" : s + "Z");

  // ---------------------------------------------------------------- state
  const S = { objs: [], byId: new Map(), sel: [], q: "", regions: new Set(REGIONS.map((r) => r[0])), types: new Set(TYPES.map((t) => t[0])),
              activeOnly: false, color: "region", trails: "sel", win: 7, fp: "", t: null, track: null, tracks: {}, board: null, owners: {},
              strip: { x0: -180, x1: 180, y: "alt" }, beams: new Map(), aim: null, files: [],
              place: null, pickPlace: false, sun: false, over: false, dish: 0.9, ghz: 12, open: {}, rel: null, near: null, look: null, sunwins: null,
              co: null, coHash: null, coData: null, moves: null };
  function readHash() {
    if (!location.hash.startsWith("#g=")) return;
    const kv = {};
    decodeURIComponent(location.hash.slice(3)).split(";").forEach((p) => { const i = p.indexOf(":"); if (i > 0) kv[p.slice(0, i)] = p.slice(i + 1); });
    if (kv.s) S.sel = kv.s.split(",").map(Number).filter(Boolean);
    if (kv.w && ["1", "7", "30", "90"].includes(kv.w)) S.win = +kv.w;
    if (kv.tr && ["off", "sel", "all"].includes(kv.tr)) S.trails = kv.tr;
    if (kv.fp != null && ["", "0", "5", "10"].includes(kv.fp)) S.fp = kv.fp;
    if (kv.c && ["region", "type", "active", "owner"].includes(kv.c)) S.color = kv.c;
    if (kv.q) S.q = kv.q;
    if (kv.r) S.regions = new Set(kv.r.split(",").filter((r) => REGIONS.some((x) => x[0] === r)));
    if (kv.ty) S.types = new Set(kv.ty.split(",").map((t) => t.replace("_", " ")).filter((t) => TYPES.some((x) => x[0] === t)));
    if (kv.a === "1") S.activeOnly = true;
    if (kv.sun === "1") S.sun = true;
    if (kv.ov === "1") S.over = true;
    if (kv.co != null) S.coHash = kv.co.split(",").filter((x) => /^C[1-8]$/.test(x));
    if (kv.pl) {                                                          // lat~lon~name
      const p = kv.pl.split("~");
      if (p.length >= 2 && isFinite(+p[0]) && isFinite(+p[1]) && p[0] !== "" && p[1] !== "") S.place = { lat: Math.max(-90, Math.min(90, +p[0])), lon: ((+p[1] + 540) % 360) - 180, name: p.slice(2).join(" ") };
    }
    if (kv.b) kv.b.split(",").forEach((x) => {                            // norad~lat~lon~beamwidth~band~dia~levels
      const p = x.split("~");
      if (p.length < 4 || !+p[0]) return;
      S.beams.set(+p[0], { lat: +p[1], lon: +p[2], bw: Math.min(20, Math.max(0.05, +p[3])), band: p[4] || "ku-d", dia: +p[5] || 2,
                           c6: (p[6] || "").includes("6"), c10: (p[6] || "").includes("10"), manual: true });
    });
  }
  function writeHash() {
    const parts = [];
    if (S.sel.length) parts.push("s:" + S.sel.join(","));
    if (S.win !== 7) parts.push("w:" + S.win);
    if (S.trails !== "sel") parts.push("tr:" + S.trails);
    if (S.fp !== "") parts.push("fp:" + S.fp);
    if (S.color !== "region") parts.push("c:" + S.color);
    if (S.q) parts.push("q:" + S.q.replace(/[;]/g, " "));
    if (S.regions.size !== REGIONS.length) parts.push("r:" + [...S.regions].join(","));
    if (S.types.size !== TYPES.length) parts.push("ty:" + [...S.types].map((t) => t.replace(" ", "_")).join(","));
    if (S.activeOnly) parts.push("a:1");
    if (S.sun) parts.push("sun:1");
    if (S.over) parts.push("ov:1");
    if (S.co && S.coData) { const def = S.coData.rules.filter((r) => r.default_on).map((r) => r.id).join(","), cur = [...S.co].sort().join(","); if (cur !== def) parts.push("co:" + cur); }
    if (S.place) parts.push("pl:" + [S.place.lat.toFixed(3), S.place.lon.toFixed(3), (S.place.name || "").replace(/[;~,:]/g, " ")].join("~"));
    if (S.beams.size) parts.push("b:" + [...S.beams].map(([id, b]) => [id, b.lat.toFixed(2), b.lon.toFixed(2), b.bw.toFixed(2), b.band, b.dia,
      (b.c6 ? "6" : "") + (b.c10 ? "10" : "")].join("~")).join(","));
    const h = parts.length ? "#g=" + encodeURIComponent(parts.join(";")) : "";
    if (h !== location.hash && (h || location.hash.startsWith("#g="))) history.replaceState(null, "", h || location.pathname + location.search);
  }

  // ---------------------------------------------------------------- scene
  const canvas = $("g-canvas"), view = $("g-view");
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch (e) {
    $("g-status").textContent = "This browser can't draw the globe (WebGL is off or missing). The tables below hold the same data.";
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(SPACE);
  const camera = new THREE.PerspectiveCamera(35, 1, 0.0005, 400);
  camera.position.set(4, 9, 21);
  const controls = new OrbitControls(camera, canvas);
  Object.assign(controls, { enableDamping: true, dampingFactor: 0.09, minDistance: 0.003, maxDistance: 60, rotateSpeed: 0.55, zoomSpeed: 1.1 });
  if ("zoomToCursor" in controls) controls.zoomToCursor = true;
  const sc = (x, y, z) => new THREE.Vector3(x, z, -y);                     // Earth-fixed (x to 0°E, y to 90°E, z north) -> scene (y up)
  const fromLLR = (lon, lat, r) => { const c = Math.cos(lat * DEG); return sc(r * c * Math.cos(lon * DEG), r * c * Math.sin(lon * DEG), r * Math.sin(lat * DEG)); };

  const earth = new THREE.Mesh(new THREE.SphereGeometry(0.998, 96, 64), new THREE.MeshBasicMaterial({ color: OCEAN }));
  scene.add(earth);
  function lineSet(pts, color, opacity) {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    return new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color, transparent: opacity < 1, opacity }));
  }
  (function graticule() {
    const pts = [], push = (a, b) => { pts.push(a.x, a.y, a.z, b.x, b.y, b.z); };
    for (let lat = -60; lat <= 60; lat += 30) for (let lon = -180; lon < 180; lon += 3) push(fromLLR(lon, lat, 1.0005), fromLLR(lon + 3, lat, 1.0005));
    for (let lon = -180; lon < 180; lon += 30) for (let lat = -90; lat < 90; lat += 3) push(fromLLR(lon, lat, 1.0005), fromLLR(lon, lat + 3, 1.0005));
    scene.add(lineSet(pts, GRID, 1));
    const ring = [];
    for (let lon = -180; lon < 180; lon += 1) { const a = fromLLR(lon, 0, GEO_R), b = fromLLR(lon + 1, 0, GEO_R); ring.push(a.x, a.y, a.z, b.x, b.y, b.z); }
    scene.add(lineSet(ring, RING, 0.9));
  })();
  fetch("geo/land.json").then((r) => (r.ok ? r.json() : null)).then((land) => {
    if (!land) return;
    const pts = [];
    land.features.forEach((f) => {
      const polys = f.geometry.type === "MultiPolygon" ? f.geometry.coordinates : [f.geometry.coordinates];
      polys.forEach((poly) => poly.forEach((ring) => {
        for (let k = 1; k < ring.length; k++) {
          const a = fromLLR(ring[k - 1][0], ring[k - 1][1], 1.0015), b = fromLLR(ring[k][0], ring[k][1], 1.0015);
          pts.push(a.x, a.y, a.z, b.x, b.y, b.z);
        }
      }));
    });
    scene.add(lineSet(pts, COAST, 1));
    dirty = true;
  }).catch(() => {});

  function dotTexture(ring) {                                            // round dots (and a ring for the selection)
    const c = document.createElement("canvas"); c.width = c.height = 64;
    const x = c.getContext("2d");
    x.beginPath(); x.arc(32, 32, ring ? 26 : 28, 0, 2 * Math.PI);
    if (ring) { x.lineWidth = 7; x.strokeStyle = "#fff"; x.stroke(); } else { x.fillStyle = "#fff"; x.fill(); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  }
  const dotGeo = new THREE.BufferGeometry(), selGeo = new THREE.BufferGeometry();
  const dots = new THREE.Points(dotGeo, new THREE.PointsMaterial({ size: 6, sizeAttenuation: false, vertexColors: true, map: dotTexture(false), alphaTest: 0.4, transparent: true }));
  const selDots = new THREE.Points(selGeo, new THREE.PointsMaterial({ size: 15, sizeAttenuation: false, color: SEL, map: dotTexture(true), alphaTest: 0.3, transparent: true, depthTest: false }));
  selDots.renderOrder = 2;
  scene.add(dots, selDots);
  const trailGroup = new THREE.Group(), predGroup = new THREE.Group(), fpGroup = new THREE.Group(), beamGroup = new THREE.Group(), fileGroup = new THREE.Group();
  const sunGroup = new THREE.Group(), placeGroup = new THREE.Group(), overGroup = new THREE.Group(), coGroup = new THREE.Group();
  scene.add(trailGroup, predGroup, fpGroup, beamGroup, fileGroup, sunGroup, placeGroup, overGroup, coGroup);

  // ---------------------------------------------------------------- colours and filters
  const col = new THREE.Color(), bgCol = new THREE.Color(SPACE);
  function colorOf(o) {
    if (S.color === "region") return HUE[REGIONS.findIndex((r) => r[0] === o.region)] || OTHER;   // inclined, below: grey
    if (S.color === "type") return HUE[TYPES.findIndex((t) => t[0] === o.tk)] || OTHER;          // other or unknown: grey
    if (S.color === "active") return o.active ? HUE[0] : HUE[1];
    return OWNER_HUE[o.owner] || OTHER;
  }
  const shown = (o) => S.regions.has(o.region) && S.types.has(o.tk) && (!S.activeOnly || o.active);
  let terms = [], slot = null;
  // a GEO slot typed in the search box, as orbit/namepos.py's parse_slot (ideas#366): "12.5W", "12.5° W", "12 West",
  // "36E", "-12.5" (degrees east). The whole query must be the slot: "Intelsat 37e" stays a name search.
  const SLOT_WIN = 0.5;
  function parseSlot(q) {
    let m = /^\s*(\d{1,3}(?:\.\d+)?)\s*(?:°|º|deg(?:rees?)?)?\s*(w|west|e|east)\s*$/i.exec(q || ""), lon;
    if (m) lon = (m[2][0].toLowerCase() === "w" ? -1 : 1) * +m[1];
    else { m = /^\s*([+-]\s*\d{1,3}(?:\.\d+)?)\s*(?:°|º)?\s*$/.exec(q || ""); if (!m) return null; lon = +m[1].replace(/\s/g, ""); }
    if (Math.abs(lon) > 180) return null;
    return lon === -180 ? 180 : lon + 0;
  }
  const lonOf = (o) => (o.p ? geodetic(o.p).lon : o.lon);              // at the time shown; else the build's
  const atSlot = (o) => { const l = lonOf(o); return l != null && shortWay(l, slot) <= SLOT_WIN; };
  const namedSlot = (o) => (S.namePos.get(o.norad) || []).filter((x) => shortWay(x.stated, slot) <= S.nameTol);
  const matches = (o) => (slot != null ? atSlot(o) || namedSlot(o).length > 0 : !terms.length || terms.every((t) => o.key.indexOf(t) >= 0));
  // a name reduced for loose matching, as orbit/namepos.py's compact(): "Eutelsat 12 West G" -> "eutelsat12wg" (ideas#359)
  const compact = (s) => (String(s || "").toLowerCase().match(/[a-z0-9]+/g) || []).map((w) => (w === "west" ? "w" : w === "east" ? "e" : w)).join("");
  // a stated position as the name gives it: whole degrees unless the name has a decimal
  const statedTxt = (x) => (Math.abs(x) % 1 ? Math.abs(x).toFixed(1) : Math.abs(x).toFixed(0)) + "°" + (x < 0 ? "W" : x > 0 ? "E" : "");
  const shortWay = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
  // a name TIC's alias file marks current or former, as orbit/namepos.py's status_txt (ideas#376); "" otherwise
  // the operator's declared current name beside the catalogue's, when they differ (ideas#379)
  const nowTxt = (o) => (o.now ? ' <span class="small muted">now ' + esc(o.now) + "</span>" : "");
  const statusTxt = (x) => (x && x.status ? x.status + " name" + (x.until ? ", until " + dayTxt(x.until) : "") : "");
  // the other names a search matched, when the shown name alone does not match every term
  const viaNames = (o) => (!terms.length || terms.every((t) => o.name.toLowerCase().indexOf(t) >= 0) ? [] :
    o.others.filter((n) => { const l = n.toLowerCase(), c = compact(n); return terms.some((t) => l.indexOf(t) >= 0 || c.indexOf(t) >= 0); }).slice(0, 2));

  // ---------------------------------------------------------------- positions
  function satrecOf(o) {
    try {
      return satellite.json2satrec({ OBJECT_NAME: o.name, OBJECT_ID: o.cospar, EPOCH: o.epoch, MEAN_MOTION: o.n, ECCENTRICITY: o.e, INCLINATION: o.i,
        RA_OF_ASC_NODE: o.raan, ARG_OF_PERICENTER: o.argp, MEAN_ANOMALY: o.M, EPHEMERIS_TYPE: 0, CLASSIFICATION_TYPE: "U", NORAD_CAT_ID: o.norad,
        ELEMENT_SET_NO: 999, REV_AT_EPOCH: 0, BSTAR: o.bstar || 0, MEAN_MOTION_DOT: 0, MEAN_MOTION_DDOT: 0 });
    } catch (e) { return null; }
  }
  function propagated(o, date, gmst) {                                    // Earth-fixed, Earth radii
    if (!o.sr) return null;
    try {
      const pv = satellite.propagate(o.sr, date);
      if (!pv || !pv.position) return null;
      const f = satellite.eciToEcf(pv.position, gmst);
      return [f.x / RE, f.y / RE, f.z / RE];
    } catch (e) { return null; }
  }
  function tracked(o, ms) {
    const T = S.track, tr = T && T.dec.get(o.norad);
    if (!tr) return null;
    const f = (ms - T.t0) / T.step - tr.start, k = Math.floor(f), n = tr.v.length / 3;
    if (f < 0 || k > n - 1) return null;
    const a = Math.min(k, n - 1), b = Math.min(k + 1, n - 1), u = f - k, v = tr.v;
    let dl = v[3 * b] - v[3 * a]; dl = ((dl + 540) % 360) - 180;
    const lon = v[3 * a] + dl * u, lat = v[3 * a + 1] + (v[3 * b + 1] - v[3 * a + 1]) * u, dalt = v[3 * a + 2] + (v[3 * b + 2] - v[3 * a + 2]) * u;
    const r = (RE + GEO_ALT + dalt) / RE, c = Math.cos(lat * DEG);
    return [r * c * Math.cos(lon * DEG), r * c * Math.sin(lon * DEG), r * Math.sin(lat * DEG)];
  }
  const geodetic = (p) => { const r = Math.hypot(p[0], p[1], p[2]); return { lon: Math.atan2(p[1], p[0]) / DEG, lat: Math.atan2(p[2], Math.hypot(p[0], p[1])) / DEG, dalt: r * RE - RE - GEO_ALT, r }; };
  function nowMs() { return S.t == null ? Date.now() : S.t; }
  function updatePositions() {
    const ms = nowMs(), date = new Date(ms), gmst = satellite.gstime(date), useTrack = S.track && ms <= S.track.end;
    S.objs.forEach((o) => { o.p = (useTrack ? tracked(o, ms) : null) || (useTrack && S.track.dec.has(o.norad) ? null : propagated(o, date, gmst)); });
    rebuildDots();
  }

  // ---------------------------------------------------------------- draw buffers
  let drawn = [];                                                         // draw index -> object
  function rebuildDots() {
    drawn = S.objs.filter((o) => o.p && shown(o));
    const pos = new Float32Array(drawn.length * 3), cols = new Float32Array(drawn.length * 3);
    drawn.forEach((o, k) => {
      const v = sc(o.p[0], o.p[1], o.p[2]);
      pos.set([v.x, v.y, v.z], 3 * k);
      col.set(colorOf(o));
      if (!matches(o)) col.lerp(bgCol, 0.72);
      cols.set([col.r, col.g, col.b], 3 * k);
    });
    dotGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    dotGeo.setAttribute("color", new THREE.BufferAttribute(cols, 3));
    dotGeo.computeBoundingSphere();
    const sel = S.sel.map((id) => S.byId.get(id)).filter((o) => o && o.p), sp = new Float32Array(sel.length * 3);
    sel.forEach((o, k) => { const v = sc(o.p[0], o.p[1], o.p[2]); sp.set([v.x, v.y, v.z], 3 * k); });
    selGeo.setAttribute("position", new THREE.BufferAttribute(sp, 3));
    selGeo.computeBoundingSphere();
    drawFootprints();
    drawBeams();
    drawSun();
    drawPlace();
    drawOverlays();
    drawCallouts();
    legend();
    drawStrip();
    panelUpdate();
    dirty = true;
  }

  // ---------------------------------------------------------------- tracks, predictions, footprints
  function clearGroup(g) { while (g.children.length) { const c = g.children.pop(); c.geometry.dispose(); c.material.dispose(); } }
  function drawTrails() {
    clearGroup(trailGroup);
    if (S.trails === "off" || !S.track) { dirty = true; return; }
    const list = S.trails === "sel" ? S.sel.map((id) => S.byId.get(id)).filter(Boolean) : S.objs.filter(shown);
    const pts = [], cs = [];
    list.forEach((o) => {
      const tr = S.track.dec.get(o.norad);
      if (!tr) return;
      col.set(colorOf(o));
      if (S.trails === "all" && !matches(o)) col.lerp(bgCol, 0.72);
      const v = tr.v, n = v.length / 3;
      let prev = null;
      for (let k = 0; k < n; k++) {
        const r = (RE + GEO_ALT + v[3 * k + 2]) / RE, p = fromLLR(v[3 * k], v[3 * k + 1], r);
        if (prev) { pts.push(prev.x, prev.y, prev.z, p.x, p.y, p.z); cs.push(col.r, col.g, col.b, col.r, col.g, col.b); }
        prev = p;
      }
    });
    if (pts.length) {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
      g.setAttribute("color", new THREE.Float32BufferAttribute(cs, 3));
      trailGroup.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: S.trails === "all" ? 0.45 : 0.85 })));
    }
    dirty = true;
  }
  function drawPredictions() {                                            // the next 48 hours from the latest elements, dashed
    clearGroup(predGroup);
    const start = Date.now();
    S.sel.slice(0, 12).map((id) => S.byId.get(id)).filter((o) => o && o.sr).forEach((o) => {
      const pts = [];
      for (let m = 0; m <= 2880; m += 30) {
        const d = new Date(start + m * 60000), p = propagated(o, d, satellite.gstime(d));
        if (p) pts.push(sc(p[0], p[1], p[2]));
      }
      if (pts.length < 2) return;
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineDashedMaterial({ color: colorOf(o), dashSize: 0.012, gapSize: 0.01 }));
      line.computeLineDistances();
      predGroup.add(line);
    });
    dirty = true;
  }
  function drawFootprints() {                                             // where each selected satellite stands above the chosen elevation
    clearGroup(fpGroup);
    if (S.fp === "") return;
    const el = +S.fp * DEG;
    S.sel.slice(0, 12).map((id) => S.byId.get(id)).filter((o) => o && o.p).forEach((o) => {
      const g = geodetic(o.p), lam = Math.acos(Math.cos(el) / g.r) - el, f1 = g.lat * DEG, l1 = g.lon * DEG, pts = [];
      for (let k = 0; k <= 120; k++) {
        const th = (k / 120) * 2 * Math.PI, f2 = Math.asin(Math.sin(f1) * Math.cos(lam) + Math.cos(f1) * Math.sin(lam) * Math.cos(th));
        const l2 = l1 + Math.atan2(Math.sin(th) * Math.sin(lam) * Math.cos(f1), Math.cos(lam) - Math.sin(f1) * Math.sin(f2));
        pts.push(fromLLR(l2 / DEG, f2 / DEG, 1.004));
      }
      fpGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: colorOf(o) })));
    });
  }

  // ---------------------------------------------------------------- hypothetical beams
  const v3 = { dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
               sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul: (a, k) => [a[0] * k, a[1] * k, a[2] * k],
               cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]] };
  v3.unit = (a) => v3.mul(a, 1 / Math.hypot(a[0], a[1], a[2]));
  const ecefLL = (lon, lat) => { const c = Math.cos(lat * DEG); return [c * Math.cos(lon * DEG), c * Math.sin(lon * DEG), Math.sin(lat * DEG)]; };
  const visibleFrom = (Sv, lon, lat) => v3.dot(ecefLL(lon, lat), Sv) > 1;   // the point is above the satellite's horizon
  function beamContour(Sv, B, psi) {                                      // where a cone of half-angle psi around the boresight meets the Earth
    const b = v3.unit(v3.sub(B, Sv)), u = v3.unit(v3.cross(b, Math.abs(b[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0])), w = v3.cross(b, u), ss = v3.dot(Sv, Sv) - 1;
    const runs = [];
    let run = [];
    for (let k = 0; k <= 240; k++) {
      const ph = (k / 240) * 2 * Math.PI, d = v3.add(v3.mul(b, Math.cos(psi)), v3.mul(v3.add(v3.mul(u, Math.cos(ph)), v3.mul(w, Math.sin(ph))), Math.sin(psi)));
      const sd = v3.dot(Sv, d), disc = sd * sd - ss;
      if (disc < 0) { if (run.length > 1) runs.push(run); run = []; continue; }   // past the Earth's edge: the contour breaks there
      run.push(v3.add(Sv, v3.mul(d, -sd - Math.sqrt(disc))));
    }
    if (run.length > 1) runs.push(run);
    return runs;
  }
  function drawBeams() {
    clearGroup(beamGroup);
    S.beams.forEach((bm, id) => {
      const o = S.byId.get(id);
      if (!o || !o.p || !S.sel.includes(id) || !visibleFrom(o.p, bm.lon, bm.lat)) return;
      const B = ecefLL(bm.lon, bm.lat), half = (bm.bw / 2) * DEG, c = colorOf(o);
      [[3, 1], [6, 0.7], [10, 0.45]].forEach(([X, op]) => {
        if ((X === 6 && !bm.c6) || (X === 10 && !bm.c10)) return;
        const pts = [];
        beamContour(o.p, B, half * Math.sqrt(X / 3)).forEach((run) => {
          for (let k = 1; k < run.length; k++) {
            const a = sc(...v3.mul(run[k - 1], 1.004)), b = sc(...v3.mul(run[k], 1.004));
            pts.push(a.x, a.y, a.z, b.x, b.y, b.z);
          }
        });
        if (pts.length) beamGroup.add(lineSet(pts, c, op));
      });
      const s = sc(...o.p), t = sc(...v3.mul(B, 1.004));                  // a faint line from the satellite to the aim point
      beamGroup.add(lineSet([s.x, s.y, s.z, t.x, t.y, t.z], c, 0.35));
    });
    dirty = true;
  }
  function newBeam(o) {
    const g = geodetic(o.p || [GEO_R, 0, 0]);
    return { lat: 0, lon: g.lon, band: "ku-d", dia: 2, bw: beamwidth(12, 2), c6: true, c10: false, manual: false };
  }
  function beamSize(o, bm) {                                              // the -3 dB width across the line of sight, at the aim point
    const B = ecefLL(bm.lon, bm.lat), range = Math.hypot(...v3.sub(B, o.p)) * RE;
    return 2 * range * Math.tan((bm.bw / 2) * DEG);
  }

  // ---------------------------------------------------------------- footprint files the analyst loads (never uploaded)
  function parseFootprint(name, text) {
    const lines = [];
    if (/^\s*</.test(text)) {                                             // KML: every <coordinates> block, as a line
      const doc = new DOMParser().parseFromString(text, "application/xml");
      [...doc.getElementsByTagName("coordinates")].forEach((c) => {
        const pts = c.textContent.trim().split(/\s+/).map((t) => t.split(",").map(Number)).filter((p) => p.length >= 2 && isFinite(p[0]) && isFinite(p[1]));
        if (pts.length > 1) lines.push(pts);
      });
    } else {                                                              // GeoJSON: lines and polygon rings
      const j = JSON.parse(text), geoms = [];
      const walk = (x) => { if (!x) return; if (x.type === "FeatureCollection") x.features.forEach(walk); else if (x.type === "Feature") walk(x.geometry); else if (x.type === "GeometryCollection") x.geometries.forEach(walk); else geoms.push(x); };
      walk(j);
      geoms.forEach((g) => {
        if (g.type === "LineString") lines.push(g.coordinates);
        else if (g.type === "MultiLineString" || g.type === "Polygon") g.coordinates.forEach((r) => lines.push(r));
        else if (g.type === "MultiPolygon") g.coordinates.forEach((p) => p.forEach((r) => lines.push(r)));
      });
    }
    return { name, lines };
  }
  function drawFiles() {
    clearGroup(fileGroup);
    S.files.forEach((f, k) => {
      const pts = [];
      f.lines.forEach((ln) => { for (let i = 1; i < ln.length; i++) { const a = fromLLR(ln[i - 1][0], ln[i - 1][1], 1.003), b = fromLLR(ln[i][0], ln[i][1], 1.003); pts.push(a.x, a.y, a.z, b.x, b.y, b.z); } });
      if (pts.length) fileGroup.add(lineSet(pts, k % 2 ? "#f2c94c" : "#e7e9ed", 0.95));
    });
    $("g-files").innerHTML = S.files.map((f, k) => '<span class="globe-file-tag">' + esc(f.name) + ' <button type="button" class="linkish" data-file="' + k + '" aria-label="Remove ' + esc(f.name) + '">×</button></span>').join(" ");
    dirty = true;
  }
  $("g-file").addEventListener("change", (e) => {
    [...e.target.files].forEach((file) => {
      const r = new FileReader();
      r.onload = () => {
        try {
          const f = parseFootprint(file.name, String(r.result));
          if (!f.lines.length) throw new Error("no lines");
          S.files.push(f); drawFiles(); $("g-filenote").textContent = "";
        } catch (err) { $("g-filenote").textContent = file.name + ": no lines or polygons found (KML and GeoJSON are read)."; }
      };
      r.readAsText(file);
    });
    e.target.value = "";
  });
  $("g-files").addEventListener("click", (e) => { const b = e.target.closest("button[data-file]"); if (b) { S.files.splice(+b.dataset.file, 1); drawFiles(); } });


  // ---------------------------------------------------------------- G3: the sun, a place on the ground, board overlays
  const SUN_COL = "#f2c94c", SHADOW_COL = "#ff6b6b", PLACE_COL = "#e7e9ed", OMEGA = 7.2921159e-5;   // rad/s, the Earth's spin
  // Ring colours shown together: RPO red, arrival teal and one callout violet pass the dataviz validator with all pairs
  // on the dark ground (method orbit-2.53). Callouts share one colour; the rule is named on hover, in the panel and the key.
  const OVER = [["close", "#e5484d", "RPO pair (SWF): chaser and target"], ["ev", "#009fb3", "Arrival or departure, last 30 days"]];
  const ringTex = dotTexture(true), discTex = dotTexture(false);
  const ptsOf = (vs, color, size) => new THREE.Points(new THREE.BufferGeometry().setFromPoints(vs),
    new THREE.PointsMaterial({ size, sizeAttenuation: false, color, map: size > 12 ? ringTex : discTex, alphaTest: 0.3, transparent: true, depthTest: false }));
  const sunDir = (ms) => (window.NFSun ? window.NFSun.sunEcef(ms) : null);          // Earth-fixed unit vector to the sun
  function inShadow(p, s) {                                               // behind the Earth and within its cylinder of shadow
    const k = v3.dot(p, s);
    return k < 0 && Math.hypot(...v3.sub(p, v3.mul(s, k))) < 1;
  }
  function circleOn(lat, lon, lam, r) {                                   // a small circle of angular radius lam around (lat, lon)
    const f1 = lat * DEG, l1 = lon * DEG, pts = [];
    for (let k = 0; k <= 180; k++) {
      const th = (k / 180) * 2 * Math.PI, f2 = Math.asin(Math.sin(f1) * Math.cos(lam) + Math.cos(f1) * Math.sin(lam) * Math.cos(th));
      const l2 = l1 + Math.atan2(Math.sin(th) * Math.sin(lam) * Math.cos(f1), Math.cos(lam) - Math.sin(f1) * Math.sin(f2));
      pts.push(fromLLR(l2 / DEG, f2 / DEG, r));
    }
    return pts;
  }
  function drawSun() {
    clearGroup(sunGroup);
    const s = S.sun ? sunDir(nowMs()) : null;
    if (!s) { dirty = true; return; }
    const a = sc(...s), b = sc(...v3.mul(s, GEO_R * 1.35));
    sunGroup.add(lineSet([a.x, a.y, a.z, b.x, b.y, b.z], SUN_COL, 0.7));
    sunGroup.add(ptsOf([b], SUN_COL, 12));
    const sub = { lat: Math.asin(s[2]) / DEG, lon: Math.atan2(s[1], s[0]) / DEG };
    sunGroup.add(ptsOf([fromLLR(sub.lon, sub.lat, 1.003)], SUN_COL, 8));
    const term = circleOn(sub.lat, sub.lon, Math.PI / 2, 1.003);
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(term), new THREE.LineDashedMaterial({ color: SUN_COL, dashSize: 0.02, gapSize: 0.015, transparent: true, opacity: 0.8 }));
    line.computeLineDistances();
    sunGroup.add(line);
    const sh = [];                                                        // the arc of the belt inside the Earth's shadow
    for (let lon = -180; lon < 180; lon += 0.5) {
      const p = [GEO_R * Math.cos(lon * DEG), GEO_R * Math.sin(lon * DEG), 0], q = [GEO_R * Math.cos((lon + 0.5) * DEG), GEO_R * Math.sin((lon + 0.5) * DEG), 0];
      if (inShadow(p, s) && inShadow(q, s)) { const u = sc(...p), w = sc(...q); sh.push(u.x, u.y, u.z, w.x, w.y, w.z); }
    }
    if (sh.length) { const m = lineSet(sh, SHADOW_COL, 1); m.material.depthTest = false; sunGroup.add(m); }
    dirty = true;
  }
  function stationEcef(lat, lon) {                                        // km, WGS84 at sea level
    const F = 1 / 298.257223563, E2 = F * (2 - F), la = lat * DEG, lo = lon * DEG, n = RE / Math.sqrt(1 - E2 * Math.sin(la) ** 2);
    return [n * Math.cos(la) * Math.cos(lo), n * Math.cos(la) * Math.sin(lo), n * (1 - E2) * Math.sin(la)];
  }
  function lookFrom(pl, p) {                                              // bearing and elevation (degrees) and range (km) from a place
    const d = v3.sub(v3.mul(p, RE), stationEcef(pl.lat, pl.lon)), la = pl.lat * DEG, lo = pl.lon * DEG;
    const e = -Math.sin(lo) * d[0] + Math.cos(lo) * d[1];
    const n = -Math.sin(la) * Math.cos(lo) * d[0] - Math.sin(la) * Math.sin(lo) * d[1] + Math.cos(la) * d[2];
    const u = Math.cos(la) * Math.cos(lo) * d[0] + Math.cos(la) * Math.sin(lo) * d[1] + Math.sin(la) * d[2], r = Math.hypot(e, n, u);
    return { az: (Math.atan2(e, n) / DEG + 360) % 360, el: Math.asin(u / r) / DEG, range: r };
  }
  const COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];
  const bearingTxt = (az) => Math.round(az) % 360 + "° (" + COMPASS[Math.round(az / 22.5) % 16] + ")";
  const placeName = () => (S.place.name ? S.place.name : latTxt(S.place.lat) + ", " + lonTxt(S.place.lon));
  function drawPlace() {
    clearGroup(placeGroup);
    if (!S.place) { dirty = true; return; }
    const st = v3.mul(stationEcef(S.place.lat, S.place.lon), 1.002 / RE), at = sc(...st);
    placeGroup.add(ptsOf([at], PLACE_COL, 13));
    const pts = [];
    S.sel.slice(0, 12).map((id) => S.byId.get(id)).filter((o) => o && o.p && lookFrom(S.place, o.p).el > 0).forEach((o) => {
      const b = sc(...o.p); pts.push(at.x, at.y, at.z, b.x, b.y, b.z);
    });
    if (pts.length) placeGroup.add(lineSet(pts, PLACE_COL, 0.45));
    dirty = true;
  }
  function overlayItems() {                                               // SWF's RPO pairs and the region's events, by object
    const b = S.board || {}, out = { close: [], ev: [] }, seen = new Set();
    ((b.rpo || {}).pairs || []).forEach((p) => { const k = p.chaser[0] + "-" + p.target[0]; if (!seen.has(k)) { seen.add(k); out.close.push([p.chaser[0], p.target[0]]); } });
    ((b.region || {}).events || []).forEach((e) => { if (!out.ev.includes(e.norad)) out.ev.push(e.norad); });
    return out;
  }
  function drawOverlays() {
    clearGroup(overGroup);
    if (!S.over || !S.board) { dirty = true; return; }
    const it = overlayItems(), at = (id) => { const o = S.byId.get(id); return o && o.p ? o.p : null; };
    const close = [], links = [];
    it.close.forEach(([a, b]) => {
      const A = at(a), B = at(b); if (!A || !B) return;
      close.push(sc(...v3.mul(v3.add(A, B), 0.5)));
      const u = sc(...A), w = sc(...B); links.push(u.x, u.y, u.z, w.x, w.y, w.z);
    });
    if (close.length) overGroup.add(ptsOf(close, OVER[0][1], 22));
    if (links.length) overGroup.add(lineSet(links, OVER[0][1], 0.9));
    const ev = it.ev.map(at).filter(Boolean).map((p) => sc(...p));
    if (ev.length) overGroup.add(ptsOf(ev, OVER[1][1], 13.5));
    dirty = true;
  }

  // ---------------------------------------------------------------- G3: positions over a window, relative motion, charts
  function posAt(o, ms) {                                                 // the same rule as updatePositions: recorded track, else SGP4
    const T = S.track;
    if (T && ms <= T.end) return tracked(o, ms) || (T.dec.has(o.norad) ? null : propagated(o, new Date(ms), satellite.gstime(new Date(ms))));
    const d = new Date(ms);
    return propagated(o, d, satellite.gstime(d));
  }
  function sampleTimes() {                                                // [ms, predicted]: the recorded window, then 48 hours ahead
    const now = Date.now(), T = S.track, out = [];
    if (T) for (let t = Math.max(T.t0, now - S.win * 86400000); t <= Math.min(T.end, now); t += T.step) out.push([t, false]);
    for (let m = 0; m <= 2880; m += 30) out.push([now + m * 60000, true]);
    return out;
  }
  function inertialVel(o, ms, p) {                                        // velocity in Earth-fixed axes plus the Earth's spin (radii per second)
    const a = posAt(o, ms - 600000), b = posAt(o, ms + 600000), ve = a && b ? v3.mul(v3.sub(b, a), 1 / 1200) : [0, 0, 0];
    return v3.add(ve, [-OMEGA * p[1], OMEGA * p[0], 0]);
  }
  function relative(A, B) {                                               // B as seen from A: separation and radial, along-track, cross-track
    return sampleTimes().map(([t, pred]) => {
      const pa = posAt(A, t), pb = posAt(B, t);
      if (!pa || !pb) return null;
      const d = v3.mul(v3.sub(pb, pa), RE), R = v3.unit(pa), C = v3.unit(v3.cross(pa, inertialVel(A, t, pa))), I = v3.cross(C, R);
      return { t, pred, sep: Math.hypot(...d), r: v3.dot(d, R), i: v3.dot(d, I), c: v3.dot(d, C) };
    }).filter(Boolean);
  }
  function neighbours(o, n) {                                             // the n objects that come closest over the window and the next 48 hours
    const times = sampleTimes(), mine = times.map(([t]) => posAt(o, t)), rec = times.filter((x) => !x[1]).length;
    const scored = [];
    S.objs.forEach((x) => {
      if (x === o || !x.p) return;
      let min = x.p && o.p ? Math.hypot(...v3.sub(x.p, o.p)) * RE : Infinity;
      for (let k = 0; k < rec; k++) { if (!mine[k]) continue; const q = posAt(x, times[k][0]); if (q) min = Math.min(min, Math.hypot(...v3.sub(q, mine[k])) * RE); }
      scored.push([min, x]);
    });
    scored.sort((a, b) => a[0] - b[0]);
    return scored.slice(0, 15).map(([, x]) => {                           // the 15 nearest so far, then their predicted part too
      const pts = [];
      times.forEach(([t, pred], k) => { const q = posAt(x, t); if (q && mine[k]) pts.push([t, Math.hypot(...v3.sub(q, mine[k])) * RE, pred]); });
      return { o: x, pts, min: pts.reduce((m, p) => (p[1] < m[1] ? p : m), [0, Infinity]) };
    }).sort((a, b) => a.min[1] - b.min[1]).slice(0, n);
  }
  function cssVar(name, fb) { const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim(); return v || fb; }
  function niceStep(x) { const p = Math.pow(10, Math.floor(Math.log10(x))), f = x / p; return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * p; }
  function lineChart(cv, cfg) {                                           // one km axis; recorded solid, predicted dashed and shaded
    cv._cfg = cfg;
    const dpr = Math.min(window.devicePixelRatio || 1, 2), w = cv.clientWidth, h = cv.clientHeight;
    if (!w || !h) return;
    if (cv.width !== Math.round(w * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const x = cv.getContext("2d");
    x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, w, h);
    const mut = cssVar("--ink-3", "#6b7480"), grid = cssVar("--grid", "#e6e9ee"), fg = cssVar("--fg", "#141a23");
    x.font = "11px " + getComputedStyle(document.body).fontFamily;
    const L = 44, R = 8, T = 6, B = 18, pw = w - L - R, ph = h - T - B;
    let lo = Infinity, hi = -Infinity;
    cfg.series.forEach((s) => s.pts.forEach((p) => { lo = Math.min(lo, p[1]); hi = Math.max(hi, p[1]); }));
    if (!isFinite(lo)) { x.fillStyle = mut; x.fillText("No positions in this window", L, T + 14); return; }
    if (cfg.cap) hi = Math.min(hi, cfg.cap);
    const m = cfg.sym ? Math.max(Math.abs(lo), Math.abs(hi), 1) : Math.max(hi, 1), step = niceStep(m / (cfg.sym ? 2 : 4));
    hi = Math.ceil(m / step) * step; lo = cfg.sym ? -hi : 0;
    const X = (t) => L + ((t - cfg.t0) / (cfg.t1 - cfg.t0)) * pw, Y = (v) => T + (1 - (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * ph;
    x.fillStyle = cssVar("--wash", "rgba(42,111,203,0.10)"); x.fillRect(X(cfg.now), T, X(cfg.t1) - X(cfg.now), ph);
    x.strokeStyle = grid; x.lineWidth = 1; x.fillStyle = mut; x.textAlign = "right";
    for (let v = lo; v <= hi + step / 2; v += step) { x.beginPath(); x.moveTo(L, Math.round(Y(v)) + 0.5); x.lineTo(w - R, Math.round(Y(v)) + 0.5); x.stroke(); x.fillText(fmtN(Math.round(v)), L - 5, Y(v) + 4); }
    const days = (cfg.t1 - cfg.t0) / 86400000, dstep = days > 60 ? 15 : days > 20 ? 7 : days > 6 ? 2 : 1;
    x.textAlign = "center";
    for (let t = Math.ceil(cfg.t0 / 86400000) * 86400000; t <= cfg.t1; t += dstep * 86400000) {
      const d = new Date(t); if (X(t) > L + 14 && X(t) < w - R - 14) x.fillText(d.getUTCDate() + " " + MON[d.getUTCMonth()], X(t), h - 4);
    }
    cfg.series.forEach((s) => {
      x.strokeStyle = s.color; x.lineWidth = 2;
      [false, true].forEach((pred) => {
        x.setLineDash(pred ? [5, 3] : []); x.beginPath();
        let on = false, last = 0;
        s.pts.forEach((p) => {
          if (p[2] !== pred || (cfg.cap && p[1] > cfg.cap)) { on = false; return; }   // above the cap: a break, not a flat line
          const px = X(p[0]), py = Y(p[1]);
          if (on && p[0] - last <= cfg.gap) x.lineTo(px, py); else x.moveTo(px, py);
          on = true; last = p[0];
        });
        x.stroke();
      });
      x.setLineDash([]);
    });
    const tm = nowMs();
    if (tm >= cfg.t0 && tm <= cfg.t1) { x.strokeStyle = fg; x.globalAlpha = 0.55; x.beginPath(); x.moveTo(Math.round(X(tm)) + 0.5, T); x.lineTo(Math.round(X(tm)) + 0.5, T + ph); x.stroke(); x.globalAlpha = 1; }
    if (cfg.hover != null) { x.strokeStyle = mut; x.setLineDash([2, 2]); x.beginPath(); x.moveTo(Math.round(X(cfg.hover)) + 0.5, T); x.lineTo(Math.round(X(cfg.hover)) + 0.5, T + ph); x.stroke(); x.setLineDash([]); }
    cfg.X = X; cfg.L = L; cfg.pw = pw;
  }
  function chartHover(e) {                                                // the readout under a chart follows the pointer
    const cv = e.target.closest("canvas.globe-chart"); if (!cv || !cv._cfg) return;
    const cfg = cv._cfg, r = cv.getBoundingClientRect(), t = cfg.t0 + ((e.clientX - r.left - cfg.L) / cfg.pw) * (cfg.t1 - cfg.t0);
    if (t < cfg.t0 || t > cfg.t1) return;
    cfg.hover = t; lineChart(cv, cfg);
    const vals = cfg.series.map((s) => {
      let best = null; s.pts.forEach((p) => { if (!best || Math.abs(p[0] - t) < Math.abs(best[0] - t)) best = p; });
      return best && Math.abs(best[0] - t) <= cfg.gap ? [s, best] : null;
    }).filter(Boolean);
    const out = cv.parentElement.querySelector(".globe-read");
    if (out && vals.length) out.textContent = utcTxt(vals[0][1][0]) + (vals[0][1][2] ? " (predicted): " : " (recorded): ") +
      vals.map(([s, p]) => s.name + " " + fmtN(Math.round(p[1])) + " km").join(", ");
  }
  function chartLeave(e) { const cv = e.target.closest("canvas.globe-chart"); if (cv && cv._cfg) { cv._cfg.hover = null; lineChart(cv, cv._cfg); } }
  function chartFrame(series) {
    const now = Date.now(), all = series.flatMap((s) => s.pts.map((p) => p[0]));
    return { t0: Math.min(...all, now), t1: Math.max(...all, now + 1), now, gap: Math.max(S.track ? S.track.step : 0, 1800000) * 2.5 };
  }
  function relSection(A, B) {
    const rel = relative(A, B);
    if (!rel.length) return '<p class="small">No common positions for these two in this window.</p>';
    const closest = rel.reduce((m, p) => (p.sep < m.sep ? p : m), rel[0]);
    S.rel = { A, B, rel };
    return '<h4 class="globe-h4">Relative motion</h4><p class="small">' + esc(B.name) + " as seen from " + esc(A.name) + ". Closest in the window: <strong>" +
      fmtN(Math.round(closest.sep)) + " km</strong>, " + esc(bothTxt(closest.t, true)) + (closest.pred ? " (predicted)" : " (recorded)") + ".</p>" +
      '<div class="globe-chartbox"><canvas class="globe-chart" data-chart="sep" aria-label="Separation over time"></canvas><p class="small globe-read">Separation, km. Point at the chart to read it.</p></div>' +
      '<div class="globe-chartbox"><canvas class="globe-chart" data-chart="ric" aria-label="Radial, along-track and cross-track offsets over time"></canvas>' +
      '<p class="small globe-key"><i data-css="background:' + cssVar("--series-1", PAL[0]) + '"></i>Radial (up) <i data-css="background:' + cssVar("--series-2", PAL[1]) + '"></i>Along-track (ahead) <i data-css="background:' + PAL[2] + '"></i>Cross-track</p>' +
      '<p class="small globe-read">Offsets, km. Point at the chart to read it.</p></div>' +
      '<p class="small">Solid: recorded elements; dashed and shaded: the next 48 hours predicted from the latest elements. Public elements are good to tens of kilometres, so offsets under about 50 km are within the error.</p>' +
      '<p class="globe-tools"><button type="button" data-act="csv-rel">Download relative motion (CSV)</button></p>';
  }
  function drawRelCharts() {
    if (!S.rel) return;
    const rel = S.rel.rel, pts = (k) => rel.map((p) => [p.t, p[k], p.pred]);
    const sep = [{ name: "Separation", color: cssVar("--series-1", PAL[0]), pts: pts("sep") }];
    const ric = [{ name: "Radial", color: cssVar("--series-1", PAL[0]), pts: pts("r") }, { name: "Along-track", color: cssVar("--series-2", PAL[1]), pts: pts("i") },
                 { name: "Cross-track", color: PAL[2], pts: pts("c") }];
    const cs = document.querySelector('#g-panel canvas[data-chart="sep"]'), cr = document.querySelector('#g-panel canvas[data-chart="ric"]');
    if (cs) lineChart(cs, { ...chartFrame(sep), series: sep });
    if (cr) lineChart(cr, { ...chartFrame(ric), series: ric, sym: true });
  }
  function nearSection(o) {
    const box = $("g-near"); if (!box) return;
    const near = neighbours(o, 5);
    S.near = { o, near };
    if (!near.length) { box.innerHTML = '<p class="small">No other objects with positions in this window.</p>'; return; }
    const series = near.map((nb, k) => ({ name: nb.o.name, color: PAL[k], pts: nb.pts }));
    box.innerHTML = '<div class="globe-chartbox"><canvas class="globe-chart" data-chart="near" aria-label="Separation from the closest objects over time"></canvas><p class="small globe-read">Separation, km, up to 1,000 km. Point at the chart to read it.</p></div>' +
      '<ol class="globe-near">' + near.map((nb, k) => '<li><i data-css="background:' + PAL[k] + '"></i><button type="button" class="linkish" data-act="add" data-id="' + nb.o.norad + '">' + esc(nb.o.name) + "</button> " +
        esc(nb.o.owner || "?") + " · closest " + fmtN(Math.round(nb.min[1])) + " km, " + esc(utcTxt(nb.min[0])) + (nb.min[2] ? " (predicted)" : "") + "</li>").join("") + "</ol>" +
      '<p class="small">Any owner, any type, including debris. Solid: recorded; dashed: predicted. Click a name to add it to the selection.</p>' +
      '<p class="globe-tools"><button type="button" data-act="csv-near">Download (CSV)</button></p>';
    const cv = box.querySelector("canvas");
    lineChart(cv, { ...chartFrame(series), series, cap: 1000 });
  }
  function seasons(wins) {                                                // consecutive outage days grouped into seasons
    const out = [];
    wins.forEach((w) => {
      const s = out[out.length - 1];
      if (s && w.peak - s.days[s.days.length - 1].peak < 1.6 * 86400000) s.days.push(w); else out.push({ days: [w] });
    });
    return out;
  }
  function sunSection(o) {
    const box = $("g-sunwin"); if (!box || !S.place || !window.NFSun) return;
    const g = o.p ? geodetic(o.p) : null;
    if (!g) { box.innerHTML = '<p class="small">No position at this time.</p>'; return; }
    if (Math.abs(o.drift) >= 0.1) { box.innerHTML = '<p class="small">This satellite is drifting, so its sun outages move from day to day; they are worked out only for satellites holding a longitude.</p>'; return; }
    const th = window.NFSun.threshold(S.dish, S.ghz), res = window.NFSun.windows(S.place.lat, S.place.lon, g.lon, Date.now(), 366, th);
    if (res.elev <= 0) { box.innerHTML = '<p class="small">Below the horizon from ' + esc(placeName()) + ": no sun outages there.</p>"; return; }
    S.sunwins = { o, wins: res.windows, th };
    const ss = seasons(res.windows);
    box.innerHTML = '<p class="small">Sun within ' + th.toFixed(2) + "° of the satellite (half the beamwidth of a " + S.dish + " m dish at " + S.ghz + " GHz, plus the sun's radius), for a satellite sitting on the equator at " + lonTxt(g.lon) + ".</p>" +
      (ss.length ? '<ul class="globe-near">' + ss.slice(0, 2).map((s) => {
        const a = s.days[0], z = s.days[s.days.length - 1], top = s.days.reduce((m, d) => (d.minutes > m.minutes ? d : m), a);
        return "<li><strong>" + a.peak.getUTCDate() + " " + MON[a.peak.getUTCMonth()] + " – " + z.peak.getUTCDate() + " " + MON[z.peak.getUTCMonth()] + " " + z.peak.getUTCFullYear() +
          "</strong>: " + s.days.length + " days, longest " + Math.round(top.minutes) + " min, centred " + esc(bothTxt(top.peak.getTime(), true)) + "</li>";
      }).join("") + "</ul>" : '<p class="small">No outages in the next year at this threshold.</p>') +
      '<p class="globe-tools"><label>Dish <input data-sun="dish" type="number" min="0.3" max="15" step="0.1" value="' + S.dish + '"> m</label><label>at <input data-sun="ghz" type="number" min="1" max="40" step="0.5" value="' + S.ghz + '"> GHz</label>' +
      (res.windows.length ? '<button type="button" data-act="csv-sun">Daily windows (CSV)</button>' : "") + "</p>" +
      '<p class="small">The same method as Noisefloor\u2019s <a href="https://noisefloor.theintelligence.company/sun">Sun outages</a> page.</p>';
  }
  function lookTable() {                                                  // every shown object above the horizon from the place
    const rows = drawn.map((o) => ({ o, l: lookFrom(S.place, o.p) })).filter((r) => r.l.el > 0).sort((a, b) => b.l.el - a.l.el);
    S.look = rows;
    const act = rows.filter((r) => r.o.active).length;
    return '<h4 class="globe-h4">Seen from ' + esc(placeName()) + "</h4><p class=\"small\">" + fmtN(rows.length) + " of the objects shown are above the horizon (" + fmtN(act) + " listed as active), at " + esc(bothTxt(nowMs(), true)) + ". Highest first.</p>" +
      '<div class="tw"><table class="globe-list"><thead><tr><th>Object</th><th>Owner</th><th class="num">Elev.</th><th class="num">Bearing</th></tr></thead><tbody>' +
      rows.slice(0, 30).map((r) => '<tr><td><button type="button" class="linkish" data-act="pick" data-id="' + r.o.norad + '">' + esc(r.o.name) + "</button></td><td>" + esc(r.o.owner || "") +
        '</td><td class="num">' + r.l.el.toFixed(1) + '°</td><td class="num">' + Math.round(r.l.az) + "°</td></tr>").join("") + "</tbody></table></div>" +
      (rows.length > 30 ? '<p class="small">The first 30 of ' + fmtN(rows.length) + "; the CSV has them all.</p>" : "") +
      '<p class="globe-tools"><button type="button" data-act="csv-look">Look angles (CSV)</button></p>';
  }
  function download(name, head, rows) {
    const q = (v) => (/[",\n]/.test(String(v)) ? '"' + String(v).replace(/"/g, '""') + '"' : v);
    const blob = new Blob([head.join(",") + "\n" + rows.map((r) => r.map(q).join(",")).join("\n") + "\n" + '"' + S.cite + '"\n'], { type: "text/csv" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  const iso = (ms) => new Date(ms).toISOString().slice(0, 16) + "Z", stamp = () => iso(Date.now()).replace(/[:]/g, "");
  function csvRel() {
    if (!S.rel) return;
    download("geo-relative-" + S.rel.A.norad + "-" + S.rel.B.norad + "-" + stamp() + ".csv",
      ["time_utc", "kind", "from_norad", "to_norad", "separation_km", "radial_km", "along_track_km", "cross_track_km"],
      S.rel.rel.map((p) => [iso(p.t), p.pred ? "predicted" : "recorded", S.rel.A.norad, S.rel.B.norad, p.sep.toFixed(1), p.r.toFixed(1), p.i.toFixed(1), p.c.toFixed(1)]));
  }
  function csvNear() {
    if (!S.near) return;
    const rows = [];
    S.near.near.forEach((nb) => nb.pts.forEach((p) => rows.push([iso(p[0]), p[2] ? "predicted" : "recorded", S.near.o.norad, nb.o.norad, nb.o.name, nb.o.owner || "", p[1].toFixed(1)])));
    download("geo-closest-" + S.near.o.norad + "-" + stamp() + ".csv", ["time_utc", "kind", "norad", "neighbour_norad", "neighbour_name", "neighbour_owner", "separation_km"], rows);
  }
  function csvLook() {
    if (!S.look || !S.place) return;
    const t = iso(nowMs());
    download("geo-look-angles-" + stamp() + ".csv", ["norad", "name", "owner", "active", "elevation_deg", "bearing_deg", "range_km", "place", "place_lat", "place_lon", "time_utc"],
      S.look.map((r) => [r.o.norad, r.o.name, r.o.owner || "", r.o.active ? 1 : 0, r.l.el.toFixed(2), r.l.az.toFixed(2), Math.round(r.l.range), S.place.name || "", S.place.lat.toFixed(4), S.place.lon.toFixed(4), t]));
  }
  function csvSun() {
    if (!S.sunwins || !S.place) return;
    download("geo-sun-outages-" + S.sunwins.o.norad + "-" + stamp() + ".csv", ["norad", "name", "place", "place_lat", "place_lon", "threshold_deg", "start_utc", "peak_utc", "end_utc", "minutes", "closest_deg"],
      S.sunwins.wins.map((w) => [S.sunwins.o.norad, S.sunwins.o.name, S.place.name || "", S.place.lat.toFixed(4), S.place.lon.toFixed(4), S.sunwins.th.toFixed(3),
        w.start.toISOString().slice(0, 19) + "Z", w.peak.toISOString().slice(0, 19) + "Z", w.end.toISOString().slice(0, 19) + "Z", w.minutes.toFixed(1), w.sep.toFixed(3)]));
  }

  // ---------------------------------------------------------------- G4: callouts (docs/validation/geo-callouts.md, v1)
  const CO_RING = "#9475f5";
  const coRule = (id) => (S.coData ? S.coData.rules.find((r) => r.id === id) : null) || { name: id, score: "" };
  function coShown() {                                                    // enabled callouts in the 14 days up to the time shown
    if (!S.coData || !S.co) return [];
    const day = new Date(nowMs()).toISOString().slice(0, 10), from = new Date(nowMs() - 13 * 86400000).toISOString().slice(0, 10);
    return S.coData.callouts.filter((c) => S.co.has(c.r) && c.d <= day && (c.end || c.d) >= from);
  }
  function drawCallouts() {
    clearGroup(coGroup);
    const on = new Set();
    coShown().forEach((c) => [c.a, c.b].filter(Boolean).forEach((x) => {
      const o = S.byId.get(x[0]); if (o && o.p && shown(o)) on.add(o);
    }));
    if (on.size) coGroup.add(ptsOf([...on].map((o) => sc(...o.p)), CO_RING, 19));
    dirty = true;
  }
  function calloutText(c, me) {
    const other = c.b ? (c.b[0] === me ? c.a : c.b) : null;
    const who = other ? " · " + other[1] + " (" + (other[2] || "?") + ")" : "";
    let n = "";
    if (c.min_km != null) n = ", closest " + fmtN(Math.round(c.min_km)) + " km";
    else if (c.km != null) n = ", " + fmtN(Math.round(c.km)) + " km" + (c.from_km != null ? " (from " + fmtN(Math.round(c.from_km)) + ")" : "");
    else if (c.r === "C3" && c.deg != null) n = ", " + c.deg.toFixed(2) + "° apart in longitude";
    else if (c.r === "C4" && c.days != null) n = ", about " + c.days + " days away at " + Math.abs(c.drift || 0).toFixed(2) + "° a day";
    else if (c.r === "C5" && c.dv_ms != null) n = ": about " + c.dv_ms.toFixed(2) + " m/s, mostly " + (c.dominant || "") + ", between element sets of " + (c.between || []).map((x) => x.slice(5, 16).replace("T", " ")).join(" and ") + " UTC" +
      (c.gap_h ? " (across " + (c.gap_h >= 72 ? Math.round(c.gap_h / 24) + " days" : Math.round(c.gap_h) + " hours") + " without a public set, so somewhere inside)" : "");
    else if (c.r === "C5") n = ": drift changed " + (c.drift_change || 0).toFixed(3) + "° a day, inclination " + (c.inc_change || 0).toFixed(3) + "°, longitude " + (c.lon_off_deg || 0).toFixed(2) + "° off";
    else if (c.r === "C7" && (S.movers || []).some((m) => m.norad === (c.a || [])[0]))  // orbit-2.63: Luch (Olymp) 2, 1 Dec 2026
      n = " (" + c.kind + "), but it is also listed as on the move: a relocation drift can take a satellite above the zone for days, and the sets alone do not tell that from a retirement";
    else if (c.kind) n = " (" + c.kind + ")";
    const d = (s) => { const x = new Date(s + "T00:00:00Z"); return x.getUTCDate() + " " + MON[x.getUTCMonth()]; };
    return d(c.d) + (c.end && c.end !== c.d ? "–" + d(c.end) : "") + " · " + c.r + " " + coRule(c.r).name + who + n + (c.role ? " · listed " + c.role + " role" : "");
  }
  function coFor(o) {
    if (!S.coData || !S.co) return [];
    const list = S.coData.callouts.filter((c) => S.co.has(c.r) && (c.a[0] === o.norad || (c.b && c.b[0] === o.norad)));
    return list.length ? [["Callouts", list.slice(-8).reverse().map((c) => esc(calloutText(c, o.norad))).join("<br>")]] : [];
  }
  function coRecent() {
    const list = coShown().slice().sort((a, b) => (a.d < b.d ? 1 : -1)).slice(0, 20);
    if (!S.coData) return "";
    return '<h4 class="globe-h4">Callouts in the 14 days to ' + esc(utcTxt(nowMs(), true).split(",")[0]) + "</h4>" +
      (list.length ? '<ul class="globe-near">' + list.map((c) => '<li><i data-css="background:' + CO_RING + '"></i><button type="button" class="linkish" data-act="copick" data-ids="' +
        [c.a[0]].concat(c.b ? [c.b[0]] : []).join(",") + '">' + esc(c.a[1]) + "</button> " + esc(calloutText(c, c.a[0])) + "</li>").join("") + "</ul>"
        : '<p class="small">None for the rules switched on.</p>') +
      '<p class="small">Behaviour only, never intent. Each rule was tested on published cases before it was switched on; see Callouts above for the scores.</p>';
  }
  function coUI() {
    const el = $("g-callouts");
    if (!S.coData) { el.innerHTML = '<p class="small">The callouts file could not be loaded.</p>'; return; }
    el.innerHTML = "<fieldset><legend>Callouts, last 14 days</legend>" + S.coData.rules.map((r) => '<label><input type="checkbox" data-co="' + r.id + '"' +
      (S.co.has(r.id) ? " checked" : "") + '> ' + esc(r.id + " " + r.name) +
      ' <span class="small">(' + esc(r.score) + (r.new_per_week_recent == null ? "" : "; " + r.new_per_week_recent + " a week in the 14 days shown, against a limit of " +
        r.limit_per_week) + ")</span></label>").join("") + '</fieldset><p class="small">Behaviour only, never intent. ' +
      '<a href="https://github.com/metacog-osint/orbit/blob/main/docs/validation/geo-callouts.md">How each rule was tested</a>; C5 now uses Orbit\u2019s orbit-change rule (<a href="https://github.com/metacog-osint/orbit/blob/main/doctrine/method.md">method</a>).</p>';
  }

  // ---------------------------------------------------------------- picking
  const tip = $("g-tip"), box = $("g-box"), labels = $("g-labels");
  function occluded(v) {                                                  // the Earth between the camera and the point
    const c = camera.position, d = v.clone().sub(c), a = d.dot(d), b = 2 * c.dot(d), cc = c.dot(c) - 1, disc = b * b - 4 * a * cc;
    if (disc < 0) return false;
    const s = (-b - Math.sqrt(disc)) / (2 * a);
    return s > 0 && s < 1;
  }
  function screenOf(o) {
    const v = sc(o.p[0], o.p[1], o.p[2]);
    if (occluded(v)) return null;
    const q = v.clone().project(camera);
    if (q.z > 1) return null;
    const r = canvas.getBoundingClientRect();
    return { x: (q.x + 1) / 2 * r.width, y: (1 - q.y) / 2 * r.height };
  }
  function nearest(x, y, px) {
    let best = null, bd = px * px;
    drawn.forEach((o) => { const s = screenOf(o); if (!s) return; const d = (s.x - x) ** 2 + (s.y - y) ** 2; if (d < bd) { bd = d; best = o; } });
    return best;
  }
  function select(list, add) {
    const ids = list.map((o) => o.norad);
    if (add) ids.forEach((id) => { const i = S.sel.indexOf(id); if (i >= 0 && list.length === 1) S.sel.splice(i, 1); else if (i < 0) S.sel.push(id); });
    else S.sel = ids;
    selectionChanged();
  }
  function selectionChanged() { S.aim = null; canvas.classList.remove("aiming"); rebuildDots(); drawPredictions(); if (S.trails === "sel") drawTrails(); writeHash(); }
  let down = null;
  canvas.addEventListener("pointerdown", (e) => {
    const r = canvas.getBoundingClientRect();
    down = { x: e.clientX - r.left, y: e.clientY - r.top, shift: e.shiftKey, moved: false };
    if (e.shiftKey) { controls.enabled = false; canvas.setPointerCapture(e.pointerId); }
  });
  canvas.addEventListener("pointermove", (e) => {
    const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    if (down) {
      if (Math.abs(x - down.x) + Math.abs(y - down.y) > 5) down.moved = true;
      if (down.shift && down.moved) {
        box.hidden = false;
        Object.assign(box.style, { left: Math.min(x, down.x) + "px", top: Math.min(y, down.y) + "px", width: Math.abs(x - down.x) + "px", height: Math.abs(y - down.y) + "px" });
      }
      return;
    }
    const o = e.pointerType === "mouse" ? nearest(x, y, 10) : null;
    if (o) { tip.hidden = false; tip.textContent = o.name + " · " + (o.owner || "?"); Object.assign(tip.style, { left: x + 12 + "px", top: y + 12 + "px" }); }
    else tip.hidden = true;
  });
  canvas.addEventListener("pointerup", (e) => {
    if (!down) return;
    const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    if (down.shift && down.moved) {
      const x0 = Math.min(x, down.x), x1 = Math.max(x, down.x), y0 = Math.min(y, down.y), y1 = Math.max(y, down.y);
      select(drawn.filter((o) => { const s = screenOf(o); return s && s.x >= x0 && s.x <= x1 && s.y >= y0 && s.y <= y1 && matches(o); }), true);
    } else if (!down.moved && S.pickPlace) {
      const ray = new THREE.Raycaster(), hit = (ray.setFromCamera(new THREE.Vector2((x / r.width) * 2 - 1, 1 - (y / r.height) * 2), camera), ray.intersectObject(earth)[0]);
      if (hit) { const p = hit.point; setPlace({ lat: Math.asin(p.y / p.length()) / DEG, lon: Math.atan2(-p.z, p.x) / DEG, name: "" }); }
      S.pickPlace = false; canvas.classList.remove("aiming");
    } else if (!down.moved && S.aim != null) {
      const ray = new THREE.Raycaster(), hit = (ray.setFromCamera(new THREE.Vector2((x / r.width) * 2 - 1, 1 - (y / r.height) * 2), camera), ray.intersectObject(earth)[0]);
      const o = S.byId.get(S.aim), bm = S.beams.get(S.aim);
      if (hit && o && o.p && bm) {
        const p = hit.point, lat = Math.asin(p.y / p.length()) / DEG, lon = Math.atan2(-p.z, p.x) / DEG;
        if (visibleFrom(o.p, lon, lat)) { bm.lat = lat; bm.lon = lon; drawBeams(); writeHash(); panel(true); }
        else $("g-aimnote").textContent = "That point is beyond the satellite's horizon. Click a point it can see.";
      }
      if (!hit || (o && o.p && hit && visibleFrom(o.p, Math.atan2(-hit.point.z, hit.point.x) / DEG, Math.asin(hit.point.y / hit.point.length()) / DEG))) {
        S.aim = null; canvas.classList.remove("aiming");
      }
    } else if (!down.moved) {
      const o = nearest(x, y, 12);
      if (o) select([o], e.shiftKey || e.ctrlKey || e.metaKey);
      else if (!e.shiftKey) { S.sel = []; selectionChanged(); }
    }
    box.hidden = true; controls.enabled = true; down = null;
  });
  canvas.addEventListener("pointerleave", () => { tip.hidden = true; });
  let fly = null;
  function focus(o) {
    if (!o || !o.p) return;
    const target = sc(o.p[0], o.p[1], o.p[2]), dir = target.clone().normalize();
    fly = { t0: performance.now(), from: controls.target.clone(), to: target, cFrom: camera.position.clone(), cTo: target.clone().add(dir.multiplyScalar(0.15)).add(new THREE.Vector3(0, 0.01, 0)) };   // just outside it: the Earth sits behind, ready to aim at
  }
  function home() { fly = { t0: performance.now(), from: controls.target.clone(), to: new THREE.Vector3(), cFrom: camera.position.clone(), cTo: new THREE.Vector3(4, 9, 21) }; }

  // ---------------------------------------------------------------- render loop
  let dirty = true;
  function resize() {
    const w = view.clientWidth, h = view.clientHeight;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); dirty = true; drawStrip();
  }
  window.addEventListener("resize", resize);
  controls.addEventListener("change", () => { dirty = true; });
  // Selected objects' names. Each label takes the first spot (right, below, above, left of its point) that keeps 2 px
  // clear of every other label, every selected point and the view's edge; a name with no clear spot is left off the
  // globe (the panel lists every selected object).
  const LABEL_SPOTS = [[11, -8], [11, 4], [11, -20], [-11, -8]], LABEL_GAP = 2, SEL_R = 8;   // px; SEL_R: half the selected dot
  function placeLabels() {
    const html = [], pts = [];
    S.sel.slice(0, 20).forEach((id) => {
      const o = S.byId.get(id); if (!o || !o.p) return;
      const s = screenOf(o); if (!s) return;
      pts.push(s);
      html.push('<span class="globe-label">' + esc(o.name) + "</span>");
    });
    labels.innerHTML = html.join("");
    const W = view.clientWidth, H = view.clientHeight, taken = pts.map((s) => [s.x - SEL_R, s.y - SEL_R, s.x + SEL_R, s.y + SEL_R]);
    const clear = (b) => b[0] >= LABEL_GAP && b[1] >= LABEL_GAP && b[2] <= W - LABEL_GAP && b[3] <= H - LABEL_GAP &&
      taken.every((t) => b[2] + LABEL_GAP <= t[0] || t[2] + LABEL_GAP <= b[0] || b[3] + LABEL_GAP <= t[1] || t[3] + LABEL_GAP <= b[1]);
    [...labels.children].forEach((el, k) => {
      const s = pts[k], w = el.offsetWidth, h = el.offsetHeight;
      const spot = LABEL_SPOTS.map(([dx, dy]) => { const x = dx < 0 ? s.x + dx - w : s.x + dx, y = s.y + dy; return [x, y, x + w, y + h]; }).find(clear);
      if (!spot) { el.hidden = true; return; }
      taken.push(spot); el.style.left = spot[0] + "px"; el.style.top = spot[1] + "px";
    });
  }
  function frame(now) {
    if (fly) {
      const u = Math.min(1, (now - fly.t0) / 900), e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
      controls.target.lerpVectors(fly.from, fly.to, e); camera.position.lerpVectors(fly.cFrom, fly.cTo, e);
      if (u >= 1) fly = null;
      dirty = true;
    }
    if (controls.update()) dirty = true;
    if (dirty) { renderer.render(scene, camera); placeLabels(); dirty = false; }
    requestAnimationFrame(frame);
  }

  // ---------------------------------------------------------------- the belt, flat
  const strip = $("g-strip");
  function stripY(o) {
    const g = geodetic(o.p);
    return S.strip.y === "alt" ? { v: g.dalt, lo: -1500, hi: 1500 } : { v: g.lat, lo: -20, hi: 20 };
  }
  function drawStrip() {
    if (!strip) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2), w = strip.clientWidth, h = strip.clientHeight;
    if (!w || !h) return;
    if (strip.width !== Math.round(w * dpr)) { strip.width = Math.round(w * dpr); strip.height = Math.round(h * dpr); }
    const x = strip.getContext("2d");
    x.setTransform(dpr, 0, 0, dpr, 0, 0);
    x.fillStyle = SPACE; x.fillRect(0, 0, w, h);
    const { x0, x1 } = S.strip, pad = 18, X = (lon) => ((lon - x0) / (x1 - x0)) * w;
    const yr = S.strip.y === "alt" ? [-1500, 1500] : [-20, 20], Y = (v) => pad + (1 - (Math.max(yr[0], Math.min(yr[1], v)) - yr[0]) / (yr[1] - yr[0])) * (h - 2 * pad);
    if (S.strip.y === "alt") { x.fillStyle = "rgba(57,135,229,0.10)"; x.fillRect(0, Y(200), w, Y(-200) - Y(200)); }
    x.strokeStyle = RING; x.beginPath(); x.moveTo(0, Y(0)); x.lineTo(w, Y(0)); x.stroke();
    x.fillStyle = "#98a1ad"; x.font = "11px " + getComputedStyle(document.body).fontFamily;
    x.fillText(S.strip.y === "alt" ? "GEO" : "0°", 4, Y(0) - 3);
    if (S.strip.y === "alt") { x.fillText("+200 km", 4, Y(200) - 3); x.fillText("−200 km", 4, Y(-200) + 12); x.fillText("Graveyard ↑", 4, pad - 4); }
    const step = (x1 - x0) > 180 ? 30 : (x1 - x0) > 60 ? 10 : (x1 - x0) > 15 ? 2 : (x1 - x0) > 4 ? 0.5 : 0.1;
    for (let l = Math.ceil(x0 / step) * step; l <= x1; l += step) { x.fillText(lonTxt(+l.toFixed(2)).replace(".00", ""), X(l) + 2, h - 4); x.fillStyle = "#98a1ad"; }
    drawn.forEach((o) => {
      const g = geodetic(o.p); if (g.lon < x0 || g.lon > x1) return;
      col.set(colorOf(o)); if (!matches(o)) col.lerp(bgCol, 0.72);
      x.fillStyle = "#" + col.getHexString();
      x.beginPath(); x.arc(X(g.lon), Y(stripY(o).v), 2.4, 0, 2 * Math.PI); x.fill();
    });
    x.strokeStyle = SEL; x.lineWidth = 1.6; x.fillStyle = "#e7e9ed";
    S.sel.map((id) => S.byId.get(id)).filter((o) => o && o.p).forEach((o) => {
      const g = geodetic(o.p); if (g.lon < x0 || g.lon > x1) return;
      const px = X(g.lon), py = Y(stripY(o).v);
      x.beginPath(); x.arc(px, py, 5.5, 0, 2 * Math.PI); x.stroke(); x.fillText(o.name, px + 8, py - 6);
    });
  }
  if (strip) {
    let sd = null;
    const pos = (e) => { const r = strip.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, w: r.width, h: r.height }; };
    const lonAt = (px, w) => S.strip.x0 + (px / w) * (S.strip.x1 - S.strip.x0);
    strip.addEventListener("wheel", (e) => {
      e.preventDefault();
      const p = pos(e), c = lonAt(p.x, p.w), k = e.deltaY > 0 ? 1.25 : 0.8, span = Math.min(360, Math.max(0.2, (S.strip.x1 - S.strip.x0) * k));
      S.strip.x0 = Math.max(-180, c - (p.x / p.w) * span); S.strip.x1 = Math.min(180, S.strip.x0 + span); S.strip.x0 = S.strip.x1 - span;
      drawStrip();
    }, { passive: false });
    strip.addEventListener("pointerdown", (e) => { const p = pos(e); sd = { ...p, x0: S.strip.x0, x1: S.strip.x1, shift: e.shiftKey, moved: false }; strip.setPointerCapture(e.pointerId); });
    strip.addEventListener("pointermove", (e) => {
      if (!sd) return;
      const p = pos(e);
      if (Math.abs(p.x - sd.x) + Math.abs(p.y - sd.y) > 4) sd.moved = true;
      if (!sd.shift && sd.moved) {
        const span = sd.x1 - sd.x0, d = ((p.x - sd.x) / p.w) * span;
        S.strip.x0 = Math.max(-180, Math.min(180 - span, sd.x0 - d)); S.strip.x1 = S.strip.x0 + span; drawStrip();
      }
    });
    strip.addEventListener("pointerup", (e) => {
      if (!sd) return;
      const p = pos(e), w = p.w, h = p.h, pad = 18;
      const yr = S.strip.y === "alt" ? [-1500, 1500] : [-20, 20], Y = (v) => pad + (1 - (Math.max(yr[0], Math.min(yr[1], v)) - yr[0]) / (yr[1] - yr[0])) * (h - 2 * pad);
      const X = (lon) => ((lon - S.strip.x0) / (S.strip.x1 - S.strip.x0)) * w;
      const at = (o) => { const g = geodetic(o.p); return { x: X(g.lon), y: Y(stripY(o).v) }; };
      if (sd.shift && sd.moved) {
        const x0 = Math.min(p.x, sd.x), x1 = Math.max(p.x, sd.x), y0 = Math.min(p.y, sd.y), y1 = Math.max(p.y, sd.y);
        select(drawn.filter((o) => { const s = at(o); return matches(o) && s.x >= x0 && s.x <= x1 && s.y >= y0 && s.y <= y1; }), true);
      } else if (!sd.moved) {
        let best = null, bd = 81;
        drawn.forEach((o) => { const s = at(o), d = (s.x - p.x) ** 2 + (s.y - p.y) ** 2; if (d < bd) { bd = d; best = o; } });
        if (best) { select([best], e.shiftKey || e.ctrlKey || e.metaKey); if (!e.shiftKey) focus(best); }
      }
      sd = null;
    });
    $("g-sreset").addEventListener("click", () => { S.strip.x0 = -180; S.strip.x1 = 180; drawStrip(); });
    $("g-sy").addEventListener("change", (e) => { S.strip.y = e.target.value; drawStrip(); });
  }

  // ---------------------------------------------------------------- legend, panel, search
  function legend() {
    let items;
    if (S.color === "region") items = REGIONS.slice(0, HUE.length).map((r, k) => [HUE[k], r[1], drawn.filter((o) => o.region === r[0]).length])
      .concat([[OTHER, "Inclined or below the zone", drawn.filter((o) => o.region === "inclined" || o.region === "below").length]]);
    else if (S.color === "type") items = TYPES.map((t, k) => [HUE[k] || OTHER, t[1], drawn.filter((o) => o.tk === t[0]).length]);
    else if (S.color === "active") items = [[HUE[0], "Active (CelesTrak)", drawn.filter((o) => o.active).length], [HUE[1], "Not listed as active", drawn.filter((o) => !o.active).length]];
    else items = Object.keys(OWNER_HUE).map((k) => [OWNER_HUE[k], S.owners[k] ? k + " · " + S.owners[k] : k, drawn.filter((o) => o.owner === k).length])
      .concat([[OTHER, "All other owners", drawn.filter((o) => !OWNER_HUE[o.owner]).length]]);
    let extra = "";
    if (S.over && S.board) { const it = overlayItems(), n = { close: it.close.length, ev: it.ev.length };
      extra = OVER.map((v) => '<span><i class="ring" data-css="border-color:' + v[1] + '"></i>' + esc(v[2]) + " " + fmtN(n[v[0]]) + "</span>").join(""); }
    if (S.co && S.coData) { const on = S.coData.rules.filter((r) => S.co.has(r.id)); if (on.length) extra += '<span><i class="ring" data-css="border-color:' + CO_RING + '"></i>' + esc("Callout: " + on.map((r) => r.id).join(", ")) + "</span>"; }
    if (S.sun) extra += '<span><i data-css="background:' + SUN_COL + '"></i>Sun, day–night line</span><span><i class="bar" data-css="background:' + SHADOW_COL + '"></i>Belt in the Earth\u2019s shadow</span>';
    $("g-legend").innerHTML = items.map((i) => '<span><i data-css="background:' + i[0] + '"></i>' + esc(i[1]) + " " + fmtN(i[2]) + "</span>").join("") + extra;
  }
  const TYPE_WORD = { PAYLOAD: "Payload", "ROCKET BODY": "Rocket body", DEBRIS: "Debris", UNKNOWN: "Unknown", TBA: "Not yet identified" };
  function altitudes(o) {
    const a = Math.cbrt(398600.4418 / Math.pow((o.n * 2 * Math.PI) / 86400, 2));
    return [a * (1 - o.e) - RE - GEO_ALT, a * (1 + o.e) - RE - GEO_ALT];
  }
  const signed = (km) => (km >= 0 ? "+" : "−") + fmtN(Math.round(Math.abs(km))) + " km";
  function boardFor(o) {
    const b = S.board || {}, out = [];
    const rp = ((b.rpo || {}).pairs || []).filter((p) => p.chaser[0] === o.norad || p.target[0] === o.norad);
    if (rp.length) out.push(["RPO (SWF)", rp.map((p) => { const me = p.chaser[0] === o.norad, other = me ? p.target : p.chaser;
      return (me ? "Chaser of " : "Target of ") + esc(other[1]) + " · " + esc(p.when) + (p.mission ? " · " + esc(p.mission) : ""); }).join("<br>")]);
    const role = b.roles && b.roles[String(o.norad)];
    if (role) out.push(["Listed role", esc(role.role) + (role.claim ? " (" + esc(role.claim) + ")" : "") + ": " + esc(role.basis) + ". " +
      (role.status ? "Status: " + esc(roleStatus(role)) + ". " : "") + role.sources.map((s) => '<a href="' + esc(s[1]) + '">' + esc(s[0]) + "</a>").join(", ")]);
    const close = (b.close_other_owner || []).filter((p) => p.a[0] === o.norad || p.b[0] === o.norad);
    if (close.length) out.push(["Close to another owner", close.map((p) => { const other = p.a[0] === o.norad ? p.b : p.a; return esc(other[1]) + " (" + esc(other[2]) + ") " + p.km + " km"; }).join("; ")]);
    const man = (b.manoeuvres || []).filter((m) => m.id === o.norad);
    if (man.length) out.push(["Orbit changes this week", man.map((m) => esc(m.kind) + ", elements of " + esc(m.between[0].slice(5, 10)) + " to " + esc(m.between[1].slice(5, 10))).join("; ")]);
    const ev = ((b.region || {}).events || []).filter((e) => e.norad === o.norad);
    if (ev.length) out.push(["Arrivals and departures", ev.map((e) => esc(e.day) + " " + esc(e.kind)).join("; ")]);
    return out;
  }
  function lookTxt(o) {
    if (!o.p || !S.place) return "not computed at this time";
    const l = lookFrom(S.place, o.p);
    return l.el > 0 ? "elevation " + l.el.toFixed(1) + "°, bearing " + bearingTxt(l.az) + ", " + fmtN(Math.round(l.range)) + " km away"
                    : "below the horizon (elevation " + l.el.toFixed(1) + "°)";
  }
  function sunlitTxt(o) {
    const s = sunDir(nowMs());
    if (!o.p || !s) return "not computed";
    return inShadow(o.p, s) ? "in the Earth's shadow at the time shown" : "sunlit at the time shown";
  }
  let panelKey = "";
  const keyOf = () => [S.sel.join(","), [...S.beams.keys()].filter((id) => S.sel.includes(id)).join(","), S.win, S.track ? S.track.t0 : 0,
    S.place ? S.place.lat + "," + S.place.lon : "", S.sel.length ? "" : drawn.length + "/" + S.q, S.co ? [...S.co].join(",") : "-",
    S.sel.length ? "" : new Date(nowMs()).toISOString().slice(0, 10)].join("|");
  function panelUpdate() {
    const key = keyOf();
    if (key !== panelKey) { panel(true); return; }
    document.querySelectorAll("#g-panel canvas.globe-chart").forEach((cv) => { if (cv._cfg) lineChart(cv, cv._cfg); });
    const sel = S.sel.map((id) => S.byId.get(id)).filter(Boolean);
    if (sel.length === 1) {
      const o = sel[0], g = o.p ? geodetic(o.p) : null, age = (nowMs() - epochMs(o.epoch)) / 86400000, pos = $("g-pos"), ag = $("g-age");
      if (pos) pos.textContent = g ? lonTxt(g.lon) + ", " + latTxt(g.lat) + ", " + signed(g.dalt) + " from GEO" : "not computed at this time";
      if (ag) ag.textContent = (age < 1 ? Math.round(age * 24) + " hours" : age.toFixed(1) + " days") + " before the time shown";
      const lk = $("g-look"); if (lk && S.place) lk.textContent = lookTxt(o);
      const sl = $("g-sunlit"); if (sl) sl.textContent = sunlitTxt(o);
      const bs = $("g-bsize"), bm = S.beams.get(o.norad);
      if (bs && bm && o.p) bs.textContent = fmtN(Math.round(beamSize(o, bm)));
    } else {
      sel.forEach((o) => { const c = document.querySelector('#g-panel [data-lon="' + o.norad + '"]'); if (c) c.textContent = o.p ? lonTxt(geodetic(o.p).lon) : "–"; });
      const sp = $("g-sep");
      if (sp && sel.length === 2 && sel[0].p && sel[1].p) sp.textContent = fmtN(Math.round(Math.hypot(...v3.sub(sel[0].p, sel[1].p)) * RE)) + " km";
    }
  }
  function beamForm(o) {
    const bm = S.beams.get(o.norad);
    if (!bm) return '<p class="globe-tools"><button type="button" data-act="beam-on">Project a beam (hypothetical)</button></p>';
    const opt = BANDS.map((b) => '<option value="' + b[0] + '"' + (b[0] === bm.band ? " selected" : "") + ">" + esc(b[1]) + "</option>").join("");
    return '<div class="globe-beam"><h4>Hypothetical beam</h4>' +
      '<label>Band <select data-beam="band">' + opt + "</select></label>" +
      '<label>Antenna <input data-beam="dia" type="number" min="0.2" max="25" step="0.1" value="' + bm.dia + '"> m</label>' +
      '<label>Beamwidth <input data-beam="bw" type="number" min="0.05" max="20" step="0.05" value="' + bm.bw.toFixed(2) + '"> ° at −3 dB</label>' +
      '<p class="globe-tools"><button type="button" data-preset="17.4">Earth cover 17.4°</button><button type="button" data-preset="3">Regional 3°</button><button type="button" data-preset="0.6">Spot 0.6°</button></p>' +
      '<p class="globe-tools"><label><input type="checkbox" data-beam="c6"' + (bm.c6 ? " checked" : "") + '> −6 dB</label><label><input type="checkbox" data-beam="c10"' + (bm.c10 ? " checked" : "") + "> −10 dB</label></p>" +
      '<p class="globe-tools"><button type="button" data-act="aim">Click the Earth to aim</button><button type="button" data-act="beam-off">Remove beam</button></p>' +
      '<p class="small" id="g-aimnote">Aimed at ' + latTxt(bm.lat) + ", " + lonTxt(bm.lon) + '. About <span id="g-bsize">' + (o.p ? fmtN(Math.round(beamSize(o, bm))) : "–") +
      "</span> km across at −3 dB where it lands, more where it meets the Earth at a slant. A model of a circular beam, not this satellite's real coverage.</p></div>";
  }
  function panel(force) {
    if (!force) { panelUpdate(); return; }
    panelKey = keyOf();
    S.rel = null; S.near = null;
    const el = $("g-panel"), sel = S.sel.map((id) => S.byId.get(id)).filter(Boolean);
    if (!sel.length) {
      el.innerHTML = '<p class="small">Click a dot to see what it is. Shift-click adds to the selection; Shift-drag a box selects every dot inside it. Search finds names, catalogue numbers, owners and countries, or a slot such as 12.5W: what is there, what is named for it and what held it.</p>' +
        coRecent() + (S.place ? lookTable() : '<p class="small">Pick a place under "Look from" to list what can be seen from it.</p>');
      return;
    }
    const tools = '<p class="globe-tools"><button type="button" data-act="csv">Download CSV</button> <button type="button" data-act="clear">Clear selection</button>' +
      (sel.length === 1 ? ' <button type="button" data-act="focus" data-id="' + sel[0].norad + '">Fly to it</button>' : ' <button type="button" data-act="home">Whole belt</button>') + "</p>";
    if (sel.length === 1) {
      const o = sel[0], g = o.p ? geodetic(o.p) : null, [pe, ap] = altitudes(o), age = (nowMs() - epochMs(o.epoch)) / 86400000;
      const rows = [].concat(o.others.length ? [["Other names", esc(o.others.join(", ")) + ' <span class="small">(<a href="object.html?n=' + o.norad + '">which source gives which</a>)</span>']] : [])
        .concat(namePosRow(o, g)).concat([
        ["Owner", esc(S.owners[o.owner] ? S.owners[o.owner] + " (" + o.owner + ")" : o.owner || "unknown")],
        ["Type", esc(TYPE_WORD[o.type] || o.type || "unknown") + (o.active ? ", listed as active" : "")],
        ["Where", esc(WHERE[o.region] || o.region)],
        ["Position", '<span id="g-pos">' + (g ? lonTxt(g.lon) + ", " + latTxt(g.lat) + ", " + signed(g.dalt) + " from GEO" : "not computed at this time") + "</span>"],
        ["Drift", (Math.abs(o.drift) < 0.0005 ? "none" : Math.abs(o.drift).toFixed(3) + "° a day " + (o.drift < 0 ? "west" : "east"))],
        ["Inclination", o.i.toFixed(3) + "°"], ["Eccentricity", o.e.toFixed(5)],
        ["Perigee, apogee", signed(pe) + ", " + signed(ap) + " from GEO"],
        ["Elements", esc(bothTxt(epochMs(o.epoch), true)) + ', <span id="g-age">' + (age < 1 ? Math.round(age * 24) + " hours" : age.toFixed(1) + " days") + " before the time shown</span>"],
        ["Launched", esc(o.launch || "unknown")], ["Radar size", esc(o.rcs || "not given")],
        ["Sunlight", '<span id="g-sunlit">' + esc(sunlitTxt(o)) + "</span>"],
      ]).concat(S.place ? [["From " + esc(placeName()), '<span id="g-look">' + esc(lookTxt(o)) + "</span>"]] : []).concat(coFor(o)).concat(boardFor(o));
      el.innerHTML = "<h3>" + esc(o.name) + nowTxt(o) + '</h3><p class="small">Catalogue ' + o.norad + (o.cospar ? " · " + esc(o.cospar) : "") +
        ' · <a href="https://celestrak.org/satcat/table-satcat.php?CATNR=' + o.norad + '">CelesTrak record</a></p><dl class="globe-dl">' +
        rows.map((r) => "<dt>" + r[0] + "</dt><dd>" + r[1] + "</dd>").join("") + "</dl>" +
        '<details class="globe-more" data-more="near"' + (S.open.near ? " open" : "") + '><summary>Closest objects over time</summary><div id="g-near"><p class="small">Working…</p></div></details>' +
        (S.place ? '<details class="globe-more" data-more="sun"' + (S.open.sun ? " open" : "") + '><summary>Sun outages from ' + esc(placeName()) + '</summary><div id="g-sunwin"><p class="small">Working…</p></div></details>' : "") +
        beamForm(o) + tools;
      if (S.open.near) nearSection(o);
      if (S.open.sun && S.place) sunSection(o);
    } else {
      let sep = "";
      if (sel.length === 2 && sel[0].p && sel[1].p) {
        const d = Math.hypot(sel[0].p[0] - sel[1].p[0], sel[0].p[1] - sel[1].p[1], sel[0].p[2] - sel[1].p[2]) * RE;
        sep = '<p class="small">Separation at the time shown: <strong id="g-sep">' + fmtN(Math.round(d)) + " km</strong> (public elements: good to tens of km).</p>";
      }
      el.innerHTML = "<h3>" + sel.length + " selected</h3>" + sep + '<div class="tw"><table class="globe-list"><thead><tr><th>Object</th><th>Owner</th><th class="num">Longitude</th><th class="num">Drift °/day</th></tr></thead><tbody>' +
        sel.map((o) => { const g = o.p ? geodetic(o.p) : null; return '<tr data-id="' + o.norad + '"><td><button type="button" class="linkish" data-act="focus" data-id="' + o.norad + '">' + esc(o.name) + '</button></td><td>' + esc(o.owner || "") +
          '</td><td class="num" data-lon="' + o.norad + '">' + (g ? lonTxt(g.lon) : "–") + '</td><td class="num">' + (o.drift >= 0 ? "+" : "") + o.drift.toFixed(3) + "</td></tr>"; }).join("") + "</tbody></table></div>" +
        (sel.length === 2 ? relSection(sel[0], sel[1]) : "") + tools;
      if (sel.length === 2) drawRelCharts();
    }
  }
  function beamInput(e) {
    const f = e.target.dataset.beam, bm = S.beams.get(S.sel[0]); if (!f || !bm) return;
    if (f === "band" || f === "dia") {
      if (f === "band") bm.band = e.target.value; else bm.dia = Math.min(25, Math.max(0.2, +e.target.value || bm.dia));
      bm.bw = Math.min(20, Math.max(0.05, beamwidth(BANDS.find((b) => b[0] === bm.band)[2], bm.dia))); bm.manual = false;
      const i = document.querySelector('#g-panel [data-beam="bw"]'); if (i) i.value = bm.bw.toFixed(2);
    } else if (f === "bw") { const v = +e.target.value; if (v > 0) { bm.bw = Math.min(20, Math.max(0.05, v)); bm.manual = true; } }
    else bm[f] = e.target.checked;
    drawBeams(); panelUpdate(); writeHash();
  }
  $("g-panel").addEventListener("change", (e) => {
    const f = e.target.dataset.sun;
    if (f) { const v = +e.target.value; if (f === "dish" && v >= 0.3 && v <= 15) S.dish = v; if (f === "ghz" && v >= 1 && v <= 40) S.ghz = v; const o = S.byId.get(S.sel[0]); if (o) sunSection(o); return; }
    beamInput(e);
  });
  $("g-panel").addEventListener("toggle", (e) => {                       // the slower sections are worked out when opened
    const d = e.target; if (!d.dataset || !d.dataset.more) return;
    S.open[d.dataset.more] = d.open;
    const o = S.byId.get(S.sel[0]); if (!d.open || !o) return;
    if (d.dataset.more === "near") setTimeout(() => nearSection(o), 0); else if (d.dataset.more === "sun") setTimeout(() => sunSection(o), 0);
  }, true);
  $("g-panel").addEventListener("pointermove", chartHover);
  $("g-panel").addEventListener("pointerleave", chartLeave, true);
  $("g-panel").addEventListener("input", (e) => { if (e.target.dataset.beam === "bw" || e.target.dataset.beam === "dia") beamInput(e); });
  $("g-panel").addEventListener("click", (e) => {
    const pr = e.target.closest("button[data-preset]");
    if (pr) {
      const bm = S.beams.get(S.sel[0]); if (!bm) return;
      bm.bw = +pr.dataset.preset; bm.manual = true;
      const i = document.querySelector('#g-panel [data-beam="bw"]'); if (i) i.value = bm.bw.toFixed(2);
      drawBeams(); panelUpdate(); writeHash(); return;
    }
    const b = e.target.closest("button[data-act]"); if (!b) return;
    const act = b.dataset.act;
    if (act === "beam-on") { const o = S.byId.get(S.sel[0]); if (o) { S.beams.set(o.norad, newBeam(o)); drawBeams(); writeHash(); panel(true); } return; }
    if (act === "beam-off") { S.beams.delete(S.sel[0]); S.aim = null; canvas.classList.remove("aiming"); drawBeams(); writeHash(); panel(true); return; }
    if (act === "aim") { S.aim = S.sel[0]; canvas.classList.add("aiming"); $("g-aimnote").textContent = "Click a point on the Earth the satellite can see."; return; }
    if (act === "csv-rel") { csvRel(); return; }
    if (act === "csv-near") { csvNear(); return; }
    if (act === "csv-look") { csvLook(); return; }
    if (act === "csv-sun") { csvSun(); return; }
    if (act === "add") { const o = S.byId.get(+b.dataset.id); if (o && !S.sel.includes(o.norad)) { S.sel.push(o.norad); selectionChanged(); } return; }
    if (act === "pick") { const o = S.byId.get(+b.dataset.id); if (o) { select([o], false); focus(o); } return; }
    if (act === "copick") { const os = b.dataset.ids.split(",").map((x) => S.byId.get(+x)).filter(Boolean); if (os.length) { select(os, false); focus(os[0]); } return; }
    if (act === "clear") { S.sel = []; selectionChanged(); }
    else if (act === "home") home();
    else if (act === "focus") focus(S.byId.get(+b.dataset.id));
    else if (act === "csv") csv();
  });
  function csv() {
    const head = ["norad", "name", "cospar", "owner", "type", "region", "active", "lon_deg", "lat_deg", "km_from_geo", "drift_deg_per_day", "inclination_deg", "eccentricity", "epoch_utc", "time_shown_utc"];
    const t = new Date(nowMs()).toISOString().slice(0, 16) + "Z";
    const rows = S.sel.map((id) => S.byId.get(id)).filter(Boolean).map((o) => {
      const g = o.p ? geodetic(o.p) : null;
      return [o.norad, o.name, o.cospar, o.owner, o.type, o.region, o.active ? 1 : 0, g ? g.lon.toFixed(3) : "", g ? g.lat.toFixed(3) : "", g ? Math.round(g.dalt) : "",
              o.drift.toFixed(4), o.i.toFixed(4), o.e.toFixed(6), o.epoch + "Z", t].map((v) => /[",]/.test(String(v)) ? '"' + String(v).replace(/"/g, '""') + '"' : v).join(",");
    });
    const blob = new Blob([head.join(",") + "\n" + rows.join("\n") + "\n" + '"' + S.cite + '"\n'], { type: "text/csv" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "geo-selection-" + t.replace(/[:]/g, "") + ".csv"; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  const results = $("g-results");
  function searchChanged() {
    terms = S.q.toLowerCase().split(/\s+/).filter(Boolean);
    slot = parseSlot(S.q);
    rebuildDots(); if (S.trails === "all") drawTrails(); writeHash();
    if (!terms.length) { results.hidden = true; return; }
    if (slot != null) { slotResults(); return; }
    const hits = S.objs.filter(matches);
    results.innerHTML = '<li class="globe-res-head">' + fmtN(hits.length) + " match" + (hits.length === 1 ? "" : "es") +
      (hits.length ? ' <button type="button" class="linkish" data-all="1">Select all</button>' : "") + "</li>" +
      hits.slice(0, 40).map((o) => { const via = viaNames(o); return '<li><button type="button" class="linkish" data-id="' + o.norad + '">' + esc(o.name) + "</button>" + nowTxt(o) + " " +
        (via.length ? '<span class="small muted">also ' + esc(via.join(", ")) + "</span> " : "") + esc(o.owner || "") + " · " + esc(TYPE_WORD[o.type] || o.type || "") + "</li>"; }).join("");
    results.hidden = false;
  }
  // A slot query's list (ideas#366): within SLOT_WIN of the slot at the time shown, named for it (a name is not a
  // position), and the payloads that held it since the element history starts (geo_page.held_stays).
  function slotResults() {
    const regionWord = (r) => ((REGIONS.find((x) => x[0] === r) || [])[1] || r || "").toLowerCase();
    const item = (o, txt) => '<li><button type="button" class="linkish" data-id="' + o.norad + '">' + esc(o.name) + "</button>" + nowTxt(o) + " " + txt + "</li>";
    const there = S.objs.filter(atSlot).map((o) => [o, shortWay(lonOf(o), slot)]).sort((a, b) => a[1] - b[1]);
    const named = S.objs.filter((o) => namedSlot(o).length);
    const H = (S.globe && S.globe.held) || {};
    const held = (H.rows || []).filter((r) => shortWay(r[3], slot) <= SLOT_WIN && S.byId.has(r[0]))
      .sort((a, b) => (b[2] < a[2] ? -1 : b[2] > a[2] ? 1 : b[1] < a[1] ? -1 : 1));
    const n = S.objs.filter(matches).length;
    let h = '<li class="globe-res-head">Slot ' + esc(statedTxt(slot) || "0°") + ": " + fmtN(there.length) + " within " + SLOT_WIN + "° at the time shown" +
      (n ? ' <button type="button" class="linkish" data-all="1">Select all</button>' : "") + "</li>";
    h += there.slice(0, 40).map(([o]) => item(o, esc(lonTxt(lonOf(o))) + " · " + esc(regionWord(o.region)) + " · " +
      (Math.abs(o.drift) < 0.1 ? "holding its longitude" : esc(rateTxt(o.drift))) + (o.active ? " · active" : ""))).join("");
    h += '<li class="globe-res-head">Named for it, within ' + S.nameTol + "° (" + fmtN(named.length) + '): <span class="small muted">a name is not a position; most such names are former names</span></li>';
    h += named.map((o) => { const l = lonOf(o), d = l == null ? null : shortWay(l, slot);
      return item(o, namedSlot(o).map((x) => "“" + esc(x.name) + "”" + (x.status ? " (" + esc(statusTxt(x)) + ")" : "")).join(", ") + " · " + (d == null ? "no position" : d <= SLOT_WIN ? "there now" : "now " + esc(lonTxt(l)) + ", " + d.toFixed(1) + "° away")); }).join("");
    if (H.rows) {
      h += '<li class="globe-res-head">Held it, ' + esc(H.from) + " to " + esc(H.to) + " (UTC days; " + fmtN(held.length) + '): <span class="small muted">payloads holding a longitude within ' +
        H.hold_deg + "° for " + H.min_days + " days or more</span></li>";
      h += held.slice(0, 40).map((r) => item(S.byId.get(r[0]), esc(r[1]) + " to " + (r[2] === H.to ? "now" : esc(r[2])) + " · " + esc(lonTxt(r[3])))).join("");
    }
    if (String(S.q).indexOf(".") < 0) h += '<li class="small muted">Names round a slot to the whole degree (Eutelsat’s “12 West” is 12.5° W): try the half degree too.</li>';
    results.innerHTML = h;
    results.hidden = false;
  }
  let qTimer = null;
  $("g-q").addEventListener("input", (e) => { clearTimeout(qTimer); qTimer = setTimeout(() => { S.q = e.target.value.trim(); searchChanged(); }, 150); });
  $("g-q").addEventListener("keydown", (e) => { if (e.key === "Escape") { e.target.value = ""; S.q = ""; searchChanged(); } });
  results.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.all) select(S.objs.filter((o) => matches(o) && o.p), false);
    else { const o = S.byId.get(+b.dataset.id); select([o], false); focus(o); }
    results.hidden = true;
  });
  document.addEventListener("click", (e) => { if (!e.target.closest(".globe-search")) results.hidden = true; });

  // ---------------------------------------------------------------- controls
  function filtersUI() {
    const box = (name, val, label, on) => '<label><input type="checkbox" data-f="' + name + '" value="' + esc(val) + '"' + (on ? " checked" : "") + "> " + esc(label) + "</label>";
    $("g-filters").innerHTML = '<fieldset><legend>Where</legend>' + REGIONS.map((r) => box("region", r[0], r[1], S.regions.has(r[0]))).join("") + "</fieldset>" +
      '<fieldset><legend>Type</legend>' + TYPES.map((t) => box("type", t[0], t[1], S.types.has(t[0]))).join("") + "</fieldset>" +
      '<fieldset><legend>Status</legend>' + box("active", "1", "Active only (CelesTrak's list)", S.activeOnly) + "</fieldset>";
  }
  $("g-filters").addEventListener("change", (e) => {
    const c = e.target; if (!c.dataset.f) return;
    if (c.dataset.f === "region") { if (c.checked) S.regions.add(c.value); else S.regions.delete(c.value); }
    else if (c.dataset.f === "type") { if (c.checked) S.types.add(c.value); else S.types.delete(c.value); }
    else S.activeOnly = c.checked;
    rebuildDots(); if (S.trails === "all") drawTrails(); writeHash();
  });
  $("g-color").addEventListener("change", (e) => { S.color = e.target.value; rebuildDots(); drawTrails(); drawPredictions(); writeHash(); });
  $("g-trails").addEventListener("change", (e) => { S.trails = e.target.value; drawTrails(); writeHash(); });
  $("g-fp").addEventListener("change", (e) => { S.fp = e.target.value; drawFootprints(); dirty = true; writeHash(); });
  $("g-win").addEventListener("change", (e) => { S.win = +e.target.value; loadWindow(); writeHash(); });
  $("g-sun").addEventListener("change", (e) => { S.sun = e.target.checked; drawSun(); legend(); writeHash(); });
  $("g-over").addEventListener("change", (e) => { S.over = e.target.checked; drawOverlays(); legend(); writeHash(); });
  $("g-callouts").addEventListener("change", (e) => {
    const r = e.target.dataset.co; if (!r || !S.co) return;
    if (e.target.checked) S.co.add(r); else S.co.delete(r);
    drawCallouts(); legend(); writeHash(); panel(true);
  });
  let PLACES = [];
  function setPlace(pl) {
    S.place = pl; $("g-place").value = pl ? (pl.name || pl.lat.toFixed(3) + ", " + pl.lon.toFixed(3)) : ""; $("g-noplace").hidden = !pl;
    drawPlace(); writeHash(); panel(true);
  }
  $("g-place").addEventListener("change", (e) => {
    const v = e.target.value.trim(), hit = PLACES.find((p) => p[0].toLowerCase() === v.toLowerCase());
    const m = v.match(/^\s*(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)\s*$/);
    if (!v) setPlace(null);
    else if (hit) setPlace({ lat: hit[1], lon: hit[2], name: hit[0] });
    else if (m && Math.abs(+m[1]) <= 90 && Math.abs(+m[2]) <= 180) setPlace({ lat: +m[1], lon: +m[2], name: "" });
    else $("g-placenote").textContent = "Pick a city from the list, or type latitude, longitude (such as 35.7, 51.4).";
    if (hit || m || !v) $("g-placenote").textContent = "";
  });
  $("g-pick").addEventListener("click", () => { S.pickPlace = true; S.aim = null; canvas.classList.add("aiming"); $("g-placenote").textContent = "Click a point on the Earth."; });
  $("g-noplace").addEventListener("click", () => setPlace(null));
  fetch("geo/places.json").then((r) => (r.ok ? r.json() : null)).then((j) => {
    if (!j) return;
    PLACES = j.places.filter((p) => isFinite(p[1]) && isFinite(p[2]));
    $("g-places").innerHTML = PLACES.map((p) => '<option value="' + esc(p[0]) + '">').join("");
  }).catch(() => {});

  // time: the recorded past from the tracks, the next 48 hours predicted from the latest elements
  const tIn = $("g-t");
  let playing = null, liveTimer = null;
  function timeLabel() {
    const ms = nowMs(), live = S.t == null, past = ms < Date.now() - 60000;
    $("g-tlabel").innerHTML = esc(bothTxt(ms, true)) + ' <span class="globe-tag">' + (live ? "now" : past ? "recorded" : "predicted") + "</span>";
  }
  function setTime(minutesFromNow) {
    S.t = minutesFromNow === 0 ? null : Date.now() + minutesFromNow * 60000;
    timeLabel(); updatePositions();
  }
  tIn.addEventListener("input", () => { stopPlay(); setTime(+tIn.value); });
  $("g-now").addEventListener("click", () => { stopPlay(); tIn.value = 0; setTime(0); });
  function stopPlay() { if (playing) { clearInterval(playing); playing = null; $("g-play").textContent = "Play"; } }
  $("g-play").addEventListener("click", () => {
    if (playing) { stopPlay(); return; }
    if (+tIn.value >= +tIn.max) tIn.value = tIn.min;
    $("g-play").textContent = "Pause";
    const span = +tIn.max - +tIn.min, stepMin = Math.max(+tIn.step, span / 300);
    playing = setInterval(() => {
      const v = Math.min(+tIn.max, +tIn.value + stepMin);
      tIn.value = v; setTime(v);
      if (v >= +tIn.max) stopPlay();
    }, 100);
  });
  function setSlider() {
    const step = S.win === 1 ? 15 : S.win === 7 ? 60 : S.win === 30 ? 240 : 720;
    tIn.min = -S.win * 1440; tIn.max = 2880; tIn.step = Math.min(step, 60);
    if (+tIn.value < +tIn.min) { tIn.value = 0; setTime(0); }
  }
  function loadWindow() {
    setSlider();
    const meta = S.globe.tracks[String(S.win)];
    if (!meta) { S.track = null; drawTrails(); updatePositions(); return; }
    const done = (T) => { S.track = T; drawTrails(); updatePositions(); };
    if (S.tracks[S.win]) { done(S.tracks[S.win]); return; }
    $("g-status").dataset.loading = "1";
    fetch("data/geo/" + meta.file, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).then((j) => {
      if (!j) return;
      const T = { t0: Date.parse(j.start_utc.replace("Z", ":00Z")), step: j.step_min * 60000, dec: new Map() };
      T.end = T.t0 + (j.samples - 1) * T.step;
      Object.keys(j.tracks).forEach((k) => {
        const a = j.tracks[k], v = new Float32Array(a.length - 1);
        let lon = 0, lat = 0, dalt = 0;
        for (let i = 1; i < a.length; i += 3) {
          if (i === 1) { lon = a[1]; lat = a[2]; dalt = a[3]; } else { lon = ((lon + a[i] + 18000) % 36000 + 36000) % 36000 - 18000; lat += a[i + 1]; dalt += a[i + 2]; }
          v[i - 1] = lon / 100; v[i] = lat / 100; v[i + 1] = dalt;
        }
        T.dec.set(+k, { start: a[0], v });
      });
      S.tracks[S.win] = T; delete $("g-status").dataset.loading;
      done(T);
    }).catch(() => {});
  }

  // ---------------------------------------------------------------- tables under the globe
  const EV_WORD = { new: "Newly catalogued", returned: "Back in the public catalogue", arrived: "Entered the zone", "left up": "Raised to the graveyard",
                    "left down": "Lowered below the zone", left: "Left the zone", gone: "Dropped out of the list", quiet: "No new elements for over 7 days" };
  const pick = (ids, label) => '<button type="button" class="linkish" data-pick="' + ids.join(",") + '">' + esc(label) + "</button>";
  const dayTxt = (s) => { const x = new Date(s + "T00:00:00Z"); return x.getUTCDate() + " " + MON[x.getUTCMonth()] + " " + x.getUTCFullYear(); };
  // orbit-2.64: day files the build could not read are named, and their events are missing from the list
  const unreadTxt = (reg) => (reg.unread || []).length ? " " + fmtN(reg.unread.length) + (reg.unread.length === 1 ? " day file" : " day files") +
    " could not be read (" + esc(reg.unread.map((f) => f.slice(0, 10)).join(", ")) + "), so " + (reg.unread.length === 1 ? "its" : "their") + " events are missing." : "";
  // A listed role's status in words: "active as of Feb 2026" or "retired as of 14 Aug 2023", then who says so.
  function roleStatus(r) {
    const d = String(r.status_date || ""), m = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/.exec(d);
    const when = m ? (m[3] ? +m[3] + " " : "") + MON[+m[2] - 1] + " " + m[1] : d;
    return r.status + (when ? " as of " + when : "") + (r.status_note ? " (" + r.status_note + ")" : "");
  }
  // orbit-2.75: the Belt board's parts fold under their headings, each heading with its count
  const partN = (id, n) => { if ($(id)) $(id).textContent = n == null ? "" : " (" + fmtN(n) + ")"; };
  // A section's first table opens on a wide screen and starts closed on a phone, where its rows stack (orbit-2.75).
  // A link into a fold has already opened it (page-nav.js, tic-fold.js).
  function openWide() {
    if (matchMedia("(max-width: 34rem)").matches) return;
    document.querySelectorAll("details[data-open-wide]").forEach((d) => { d.open = true; });
  }
  // orbit-2.73: every table on the page opens in tic-fold's window, about ten rows tall, with "Show all N"
  function table(head, rows) {
    return '<div class="tw"><table data-tic-fold><thead><tr>' + head.map((h) => "<th>" + esc(h) + "</th>").join("") + "</tr></thead><tbody>" + rows.join("") + "</tbody></table></div>";
  }
  function tables(g) {
    const rpo = g.rpo || {}, pairs = rpo.pairs || [];
    if ($("geo-rpo")) $("geo-rpo").innerHTML = (pairs.length ? table(["Chaser", "Target", "When (SWF)", "Mission", "Listed by SWF as", ""], pairs.map((p) =>
      "<tr><td>" + pick([p.chaser[0]], p.chaser[1]) + '<br><span class="small muted">SWF: ' + esc(p.chaser[2]) + "</span></td><td>" + pick([p.target[0]], p.target[1]) +
      '<br><span class="small muted">SWF: ' + esc(p.target[2]) + "</span></td><td>" + esc(p.when) + (p.ongoing ? " (ongoing)" : "") + "</td><td>" + esc(p.mission || "") +
      "</td><td>" + esc(p.tab === "military" ? "Military/Intelligence" : p.tab === "commercial" ? "Commercial/Civil" : p.tab) + "</td><td>" + pick([p.chaser[0], p.target[0]], "Both on the globe") + "</td></tr>"))
      : "<p>No RPO pair in SWF's sheet has both satellites near GEO in today's list" + (rpo.sheet ? "" : " (the sheet was not read)") + ".</p>") +
      '<p class="small">' + fmtN(pairs.length) + " pairs; " + fmtN(rpo.one_end_only || 0) + " more rows of the sheet have only one satellite near GEO and are not drawn. Source: " +
      esc(rpo.source || "Secure World Foundation") + (rpo.updated ? ", sheet last updated " + esc(rpo.updated) : "") + (rpo.sheet ? ' (<a href="' + esc(rpo.sheet) + '">sheet</a>' +
      (rpo.report ? ', <a href="' + esc(rpo.report) + '">report</a>' : "") + ")" : "") + ". Names are SWF's, matched to catalogue numbers by Orbit's RPO lane. " +
      "Positions are today's; an RPO in SWF's sheet may be years old, so a pair drawn far apart says nothing about the past activity.</p>";
    const reg = g.region || {}, evs = reg.events || [];
    if ($("geo-region-counts") && g.counts) {
      const tot = (k) => Object.values(g.counts[k] || {}).reduce((a, b) => a + b, 0);
      $("geo-region-counts").textContent = "On " + dayTxt(g.region_day) + ": " + fmtN(tot("zone")) + " in the protected zone, " + fmtN(tot("graveyard")) + " in the graveyard, " +
        fmtN(tot("crossing")) + " crossing the zone, " + fmtN(tot("inclined")) + " inclined, " + fmtN(tot("below")) + " below it.";
    }
    if ($("geo-region")) $("geo-region").innerHTML = evs.length ? table(["Day", "Object", "Owner", "Type", "What happened", "Region"], evs.map((e) =>
      "<tr><td>" + esc(dayTxt(e.day)) + "</td><td>" + pick([e.norad], e.name || String(e.norad)) + "</td><td>" + esc(e.owner || "") + "</td><td>" + esc(TYPE_WORD[e.type] || e.type || "") +
      "</td><td>" + esc(EV_WORD[e.kind] || e.kind) + "</td><td>" + esc(e.region || "") + "</td></tr>")) +
      '<p class="small">' + fmtN(evs.length) + " from " + esc(dayTxt(reg.from)) + " to " + esc(dayTxt(reg.to)) + "." + unreadTxt(reg) + "</p>" :
      "<p>None from " + esc(dayTxt(reg.from || g.region_day)) + "." + unreadTxt(reg) + "</p>";
    const roles = g.roles || {}, ids = Object.keys(roles);
    if ($("geo-roles")) $("geo-roles").innerHTML = ids.length ? table(["Object", "Role", "Basis", "Status", "Sources"], ids.map((k) => {
      const r = roles[k], o = S.byId.get(+k);
      return "<tr><td>" + (o ? pick([+k], o.name) : esc(k) + ' <span class="small muted">(not near GEO today)</span>') + "</td><td>" + esc(r.role) +
        (r.claim ? '<br><span class="small muted">' + esc(r.claim) + "</span>" : "") + "</td><td>" + esc(r.basis) + "</td><td>" + (r.status ? esc(roleStatus(r)) : "") + "</td><td>" +
        (r.sources || []).map((x) => '<a href="' + esc(x[1]) + '">' + esc(x[0]) + "</a>").join(", ") + "</td></tr>";
    })) : "<p>None.</p>";
    beltTables(g.belt);
    moverCards(g.belt && g.belt.movers);
    gapCards(g.set_gaps);
    nameTable(g);
    openWide();
  }
  // ---------------------------------------------------------------- names that state a position (orbit/namepos.py, ideas#361)
  // The card row: each name that states a longitude, against the position at the time shown.
  function namePosRow(o, g) {
    const list = S.namePos.get(o.norad) || [];
    if (!list.length) return [];
    const lon = g ? g.lon : null;
    const parts = list.map((x) => {
      const d = lon == null ? null : shortWay(x.stated, lon);
      return "“" + esc(x.name) + "”" + (x.status ? " (" + esc(statusTxt(x)) + ")" : "") + " is named for " + statedTxt(x.stated) + (d == null ? "" : d <= S.nameTol ? ", its slot now" : ", about " + d.toFixed(1) + "° from here");
    });
    const off = lon != null && list.some((x) => shortWay(x.stated, lon) > S.nameTol);
    return [["Name and position", parts.join("; ") + (off ? '<br><span class="small muted">A name that states another position is most often a former name: operators rename a satellite when they move it, and catalogues may keep the old name. Names give the slot only to the whole degree (Eutelsat’s “12 West” is 12.5° W).</span>' : "")]];
  }
  // The belt board's table: satellites CelesTrak lists as active with a name more than the tolerance from where they are.
  function nameTable(g) {
    const el = $("geo-names"); if (!el) return;
    const np = g.name_positions || {};
    if (np.error) { el.innerHTML = "<p>Not built this run (" + esc(np.error) + ").</p>"; return; }
    const tol = np.tolerance_deg || 1, off = (np.rows || []).filter((r) => r[3] != null && r[4] > tol);
    const isAct = (k) => (S.byId.get(k) || {}).active;
    const act = [...new Set(off.filter((r) => isAct(r[0])).map((r) => r[0]))], rest = new Set(off.filter((r) => !isAct(r[0])).map((r) => r[0]));
    partN("belt-names-n", act.length);
    const fits = (k) => (S.namePos.get(k) || []).filter((x) => x.apart != null && x.apart <= tol).map((x) => x.name + (x.status ? " (" + statusTxt(x) + ")" : ""));
    el.innerHTML = (act.length ? foldTable(["Satellite", "Owner", "Where it is", "Drift", "Names that state another position", "A name that fits"], act.map((k) => {
      const o = S.byId.get(k), m = fits(k), mine = off.filter((r) => r[0] === k);
      return "<tr><td>" + pick([k], o.name) + "</td><td>" + esc(o.owner || "") + '</td><td class="num">' + lonTxt(mine[0][3]) + '</td><td class="num">' +
        (Math.abs(o.drift) < 0.1 ? "none" : esc(rateTxt(o.drift))) + "</td><td>" + mine.map((r) => esc(r[1]) + " (" + statedTxt(r[2]) + ", " + r[4].toFixed(1) + "° away" + (r[5] ? "; " + esc(statusTxt({ status: r[5], until: r[6] })) : "") + ")").join("; ") +
        "</td><td>" + (m.length ? esc(m.join(", ")) : "none in the catalogue") + "</td></tr>";
    })) : "<p>None.</p>") +
      '<p class="small">Names from every source in TIC’s satellite catalogue; positions from each satellite’s newest public element set at ' + esc(bothTxt(Date.parse(np.at_utc.replace("Z", ":00Z")), true)) +
      ". A name is listed when it states a longitude more than " + tol + "° from the satellite; names give the slot only to the whole degree (Eutelsat’s “12 West” is 12.5° W), so distances are to the named degree. " + fmtN(rest.size) + " objects not listed as active (most in the graveyard band) also carry such names; their cards show them.</p>";
  }
  // ---------------------------------------------------------------- belt board (tools/geo_belt.py; from Noisefloor's board, step 5)
  const ROLE_WORD = { inspection: "inspection-capable", servicing: "servicing" };
  const roleTag = (r) => (r ? ' <span class="small muted">(' + esc(ROLE_WORD[r] || r) + ")</span>" : "");
  const KIND_WORD = { "started drifting": "Started drifting", "stopped drifting": "Stopped drifting", "drift rate changed": "Drift rate changed",
                      "inclined orbit changed": "Inclination changed on an inclined orbit" };
  const TERM_WORD = { "in-track": "mostly along the orbit", "cross-track": "mostly across the orbit", eccentricity: "mostly in the orbit's shape" };
  const rateTxt = (x) => { const v = Math.abs(x); return v.toFixed(v < 0.1 ? 3 : 2) + "° a day " + (x < 0 ? "west" : "east"); };
  const incTxt = (x) => x.toFixed(x < 1 ? 3 : 2) + "°";
  function spanCell(a, b) {
    const d = (s) => s.slice(0, 10), da = +a.slice(8, 10), db = +b.slice(8, 10), ma = MON[+a.slice(5, 7) - 1], mb = MON[+b.slice(5, 7) - 1];
    const txt = d(a) === d(b) ? dayTxt(d(b)) : a.slice(0, 7) === b.slice(0, 7) ? da + "–" + db + " " + mb + " " + b.slice(0, 4)
      : a.slice(0, 4) === b.slice(0, 4) ? da + " " + ma + " – " + db + " " + mb + " " + b.slice(0, 4) : dayTxt(d(a)) + " – " + dayTxt(d(b));
    return '<td title="Element sets of ' + esc(utcTxt(epochMs(a), true)) + " and " + esc(utcTxt(epochMs(b), true)) + '">' + esc(txt) + "</td>";
  }
  function moved(c) {
    const out = [];
    if (Math.abs(c.drift[1] - c.drift[0]) >= 0.0005) out.push("drift " + rateTxt(c.drift[0]) + " → " + rateTxt(c.drift[1]));
    if (Math.abs(c.inc[1] - c.inc[0]) >= 0.0005) out.push("inclination " + incTxt(c.inc[0]) + " → " + incTxt(c.inc[1]));
    return out;
  }
  // two-set rule (tools/geo_belt.py two_set_mark, method orbit-2.38): objects with too few sets for Orbit's rule, listed apart
  const TWO_SET_WORD = { "moved inside the gap": "Moved and stopped inside the gap", "drift changed, held either side": "Drift changed, held on both sides" };
  const gapTxt = (h) => (h < 48 ? Math.round(h) + " hours" : Math.round(h / 24) + " days");
  function twoSet(ms, days) {
    if (!ms.length) return "";
    return '<h4>Seen between two sets: satellites with too few sets for Orbit’s rule</h4>' +
      table(["Between", "Satellite", "Owner", "Gap", "What changed"], ms.map((m) => "<tr>" + spanCell(m.between[0], m.between[1]) + "<td>" + pick([m.norad], m.name) + roleTag(m.role) +
        "</td><td>" + esc(m.owner || "") + '</td><td class="num">' + esc(gapTxt(m.gap_h)) + "</td><td><strong>" + esc(TWO_SET_WORD[m.kind] || KIND_WORD[m.kind] || m.kind) + ".</strong> " +
        esc("Drift " + rateTxt(m.drift[0]) + " → " + rateTxt(m.drift[1])) + "; longitude " + lonTxt(m.lon[0]) + " → " + lonTxt(m.lon[1]) + ", where a steady change of drift would have put it at " + lonTxt(m.lon_natural) +
        '. <span class="small muted">' + esc(m.sets + " public sets held; it happened somewhere in the " + gapTxt(m.gap_h) + " between these two.") + "</span></td></tr>")) +
      '<p class="small">These satellites have too few public element sets for Orbit’s rule, so their changes are listed here, apart from the changes above. A pair of consecutive sets is listed when the drift changed by more than a 0.25 m/s burn would change it, the satellite started or stopped drifting, or its longitude is off the path natural drift explains, each with an allowance that grows with the gap. Pairs that ended in the last ' + days + " days.</p>";
  }
  // the belt-wide list of moves (data/geo/belt-moves.json, orbit-2.109): the file the Orbit changes page draws, so both pages say the same
  const movesOk = () => !!(S.moves && !S.moves.error && S.moves.satellites);
  const moveOf = (id) => (movesOk() ? S.moves.satellites.find((e) => e.norad === id) : null);
  const moveLink = (id, label) => '<a href="changes.html#sat-' + id + '">' + esc(label) + "</a>";
  const moveDay = (iso) => shortParts(epochMs(iso.replace("Z", "")))[0].replace(",", "");   // "28 Dec", in the reader's zone
  const moveTxt = (s) => s.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (_, a, b) => (!b ? moveDay(a) : moveDay(a) === moveDay(b) ? "on " + moveDay(a) : "between " + moveDay(a) + " and " + moveDay(b)));
  const moveGroup = (e) => ((S.moves.groups || []).find((g) => g.key === e.group) || {}).title || "Moved";
  function moveCell(id) {   // the drifting table's last column
    if (!movesOk()) return "–";
    const e = moveOf(id);
    return !e ? "No change listed" : moveLink(id, e.role_only ? "No change listed" : e.group === "unseen" ? "Moved, then no recent reading" : moveGroup(e));
  }
  function moveTable() {
    if (!movesOk()) return '<p>The list of moves could not be read. It is also on the <a href="changes.html">Orbit changes</a> page.</p>';
    const ms = S.moves.satellites;
    return (ms.length ? table(["Satellite", "Owner", "Longitude at its newest set", "What the element sets show"], ms.map((e) => "<tr><td>" + pick([e.norad], e.name) + roleTag(e.role) + '</td><td data-l="Owner">' + esc(e.owner || "") +
      '</td><td class="num" data-l="Longitude at its newest set">' + lonTxt(e.newest.lon) + "</td><td><strong>" + esc(moveGroup(e)) + ".</strong> " + esc(moveTxt(e.text)) + " " + moveLink(e.norad, "Chart and readings") + "</td></tr>")).replace("<table data-tic-fold>", '<table data-tic-fold class="mv-sum">') : "<p>No satellite is listed.</p>") +
      '<p class="small">This is the list on the <a href="changes.html">Orbit changes</a> page, and each link opens the satellite’s row there. Dates are in your time zone.</p>';
  }
  function beltTables(b) {
    if (!$("geo-belt-status")) return;
    if (!b || b.error) {
      $("geo-belt-status").textContent = "The belt board was not built in the last update" + (b && b.error ? " (" + b.error + ")" : "") + ".";
      ["geo-close", "geo-changes", "geo-drift"].forEach((id) => { $(id).textContent = ""; });
      return;
    }
    const c = b.counts;
    $("geo-belt-status").innerHTML = "<strong>" + fmtN(b.objects) + "</strong> active satellites at " + esc(bothTxt(epochMs(b.at_utc.replace("Z", "")), true)) + ": " +
      fmtN(c["station-kept"]) + " station-kept, " + fmtN(c.inclined) + " inclined, " + fmtN(c.drifting) + " drifting.";
    const pairs = b.close_other_owner || [];
    partN("belt-close-n", b.close_other_owner_count != null ? b.close_other_owner_count : pairs.length);
    $("geo-close").innerHTML = (pairs.length ? table(["Apart", "Satellite", "Owner", "Near", "Owner", "Longitude", "What the roles say", ""], pairs.map((p) =>
      '<tr><td class="num">' + fmtN(p.km) + " km</td><td>" + pick([p.a[0]], p.a[1]) + roleTag(p.a[3]) + "</td><td>" + esc(p.a[2] || "") + "</td><td>" + pick([p.b[0]], p.b[1]) + roleTag(p.b[3]) +
      "</td><td>" + esc(p.b[2] || "") + '</td><td class="num">' + lonTxt(p.lon) + "</td><td>" + esc(p.kind) + (p.age_days > 3 ? " (elements " + Math.round(p.age_days) + " days old)" : "") +
      "</td><td>" + pick([p.a[0], p.b[0]], "Both on the globe") + "</td></tr>")) : "<p>None within 100 km.</p>") +
      '<p class="small">' + (b.close_other_owner_count > pairs.length ? "The closest " + fmtN(pairs.length) + " of " + fmtN(b.close_other_owner_count) + " are listed. " : "") +
      fmtN(b.close_same_owner_count) + " more pairs within 100 km share an owner code and are not listed. Public elements place a satellite to within tens of kilometres, so a few kilometres apart does not mean touching.</p>";
    const told = new Set(movesOk() ? S.moves.satellites.filter((e) => !e.role_only).map((e) => e.norad) : []), left = (list) => (list || []).filter((x) => !told.has(x.norad));
    const kept = (b.changes || []).filter((x) => x.kind === "station-keeping"), rare = left(b.changes).filter((x) => x.kind !== "station-keeping"), keep = left(kept);
    const head = ["Between", "Satellite", "Owner", "Longitude", "What changed"];
    const rows = (list, kind) => list.map((x) => "<tr>" + spanCell(x.between[0], x.between[1]) + "<td>" + pick([x.norad], x.name) + roleTag(x.role) + "</td><td>" + esc(x.owner || "") +
      '</td><td class="num">' + (x.lon == null ? "–" : lonTxt(x.lon)) + "</td><td>" + (kind ? "<strong>" + esc(KIND_WORD[x.kind] || x.kind) + ".</strong> " : "") +
      esc(x.dv_ms.toFixed(2) + " m/s, " + (TERM_WORD[x.dominant] || x.dominant)) + (moved(x).length ? "; " + esc(moved(x).join("; ")) : "") +
      (x.gap_h ? '. <span class="small muted">Measured across ' + Math.round(x.gap_h) + " hours without a public set; it happened somewhere inside.</span>" : ".") + "</td></tr>");
    const n = b.change_counts || {}, routine = (n["station-keeping"] || 0) - (kept.length - keep.length), nj = left(b.not_judged);
    partN("belt-changes-n", movesOk() ? S.moves.satellites.length : null);
    $("geo-changes").innerHTML = moveTable() + '<details class="globe-more"><summary>Changes of tilt and smaller changes in the last 7 days, by a finer rule (' + fmtN(rare.length) + ")</summary>" +
      '<p class="small">This rule looks for changes that the list above cannot see, such as a change of the orbit’s tilt or a move undone within days. ' + (told.size ? "Satellites whose move is listed above are left out. " : "") +
      "It is less certain than the list above, and a change here can be withdrawn when later element sets do not support it. In a test on rocket bodies and debris, which cannot manoeuvre, it marked far more of them than the rule above did. " +
      'None of those objects is on this board, so <a href="https://github.com/metacog-osint/orbit/blob/main/docs/validation/belt-moves.md">the test</a> gives no error rate for the satellites here.</p>' +
      (rare.length ? table(head, rows(rare, true)) : "<p>None other than station-keeping.</p>") +
      (keep.length ? '<details class="globe-more"><summary>Routine station-keeping (' + fmtN(routine) + (routine > keep.length ? ", the newest " + fmtN(keep.length) + " listed" : "") + ")</summary>" + table(head, rows(keep, false)) + "</details>" : "") +
      twoSet(left(b.two_set), ((b.method || {}).two_set || {}).days || 30) +
      (nj.length ? '<details class="globe-more"><summary>Not judged: too few public element sets (' + fmtN(nj.length) + ")</summary>" +
        table(["Satellite", "Owner", "Sets held", "Last two sets", "Drift", "Inclination"], nj.map((u) => "<tr><td>" + pick([u.norad], u.name) + roleTag(u.role) + "</td><td>" + esc(u.owner || "") +
          '</td><td class="num">' + fmtN(u.sets) + "</td>" + (u.between ? spanCell(u.between[0], u.between[1]) + "<td>" + esc(rateTxt(u.drift[0]) + " → " + rateTxt(u.drift[1])) + "</td><td>" +
          esc(incTxt(u.inc[0]) + " → " + incTxt(u.inc[1])) + "</td>" : "<td>–</td><td>–</td><td>–</td>") + "</tr>")) +
        '<p class="small">Under 10 pairs of sets is too few to know this satellite\u2019s usual change between sets, so its last two sets are shown as they are, with no judgment.</p></details>' : "") +
      '<p class="small">Changes that ended in the last ' + (b.method ? b.method.change_days : 7) + " days, by the finer rule (see How to read this page).</p></details>";
    const dr = b.drifting || [];
    partN("belt-drift-n", dr.length);
    $("geo-drift").innerHTML = dr.length ? table(["Satellite", "Owner", "Longitude", "Drift", "Move in the last 30 days"], dr.map((d) => "<tr><td>" + pick([d.norad], d.name) + roleTag(d.role) + "</td><td>" + esc(d.owner || "") +
      '</td><td class="num">' + (d.lon == null ? "–" : lonTxt(d.lon)) + '</td><td class="num">' + esc(rateTxt(d.drift)) + "</td><td>" + moveCell(d.norad) + "</td></tr>")) : "<p>None.</p>";
  }
  // relocation tracker (tools/geo_tracker.py, method orbit-2.27): wording as chosen on 24 Nov 2026
  const when = (s) => esc(bothTxt(epochMs(s.replace("Z", "")), true));
  const hoursTxt = (h) => (h < 48 ? Math.round(h) + " hours" : Math.round(h / 24) + " days");
  const heightTxt = (km) => (Math.abs(km) < 1 ? "at geostationary altitude" : "about " + fmtN(Math.round(Math.abs(km))) + " km " + (km > 0 ? "above" : "below") + " geostationary altitude");
  // terms in place (ideas#322): why a height off geostationary means a drift, in the direction it does
  const heightWhy = (km) => (Math.abs(km) < 1 ? "" : ' <span class="small muted">(' + (km > 0 ? "Higher than geostationary, an orbit takes longer than the Earth's turn, so the satellite slips west"
    : "Lower than geostationary, an orbit is quicker than the Earth's turn, so the satellite slips east") + ": about 0.013° a day for each km.)</span>");
  const fromNow = (s) => { const h = (tms(s) - Date.now()) / 36e5; return h < 0 ? "passed" : h < 48 ? "in " + Math.max(1, Math.round(h)) + " h" : "in " + (h / 24).toFixed(1) + " days"; };
  function lastDayTxt(m) {
    const d = m.last_day;
    if (!d) return "";
    const BW = { none: "no braking", "braking seen": "braking seen", steady: "a steady stop projection" };
    const parts = [];
    if (!d.new_sets) parts.push("no new public set");
    else {
      parts.push(fmtN(d.new_sets) + (d.new_sets === 1 ? " new public set" : " new public sets"));
      if (d.drift_before != null && Math.abs(Math.abs(d.drift_before) - Math.abs(m.newest.drift)) >= 0.01)
        parts.push("drift " + esc(rateTxt(d.drift_before)) + " in the set before them, " + esc(rateTxt(m.newest.drift)) + " now");
      else if (d.drift_before != null) parts.push("drift unchanged");
    }
    const b = (m.brake || {}).state;
    if (d.brake_before && b && b !== d.brake_before) parts.push((BW[d.brake_before] || d.brake_before) + " before, " + (BW[b] || b) + " now");
    return '<p class="small"><strong>Last 24 hours:</strong> ' + parts.join("; ") + ".</p>";
  }
  const ownName = (o) => (S.owners[o] ? String(S.owners[o]) : "");
  const ownTag = (o) => (o ? ' <abbr class="small muted" title="' + esc(ownName(o) || o) + '">' + esc(o) + "</abbr>" : "");
  const namesTxt = (os) => os.map((x) => pick([x.norad], x.name) + ownTag(x.owner)).join(", ");
  const nearTxt = (xs) => xs.map((x) => pick([x.norad], x.name) + " (" + x.deg.toFixed(2) + "°)").join(", ");
  const tms = (s) => epochMs(String(s).replace("Z", ""));
  // a pass-by time on a phone: the viewer's zone only, full UTC on hover or tap (ideas#321)
  function shortParts(ms) {
    if (TZ === "UTC" || !LT) { const u = utcTxt(ms, false).split(", "); return [u[0] + ",", u[1]]; }
    const x = {};
    LT.formatToParts(new Date(ms)).forEach((q) => { x[q.type] = q.value; });
    return [+x.day + " " + MON[+x.month - 1] + ",", x.hour + ":" + x.minute + (x.dayPeriod ? " " + x.dayPeriod : "") + " " + x.timeZoneName];
  }
  const twoLines = (p) => '<span class="mv-nw">' + esc(p[0]) + '</span> <span class="mv-nw">' + esc(p[1]) + "</span>";
  const timeCell = (s, rel) => { const ms = tms(s), u = utcTxt(ms, true); return '<td><button type="button" class="mv-tt" title="' + esc(u) + '" data-alt="' + esc(twoLines(u.split(", ").map((x, k) => (k ? x : x + ",")))) + '">' + twoLines(shortParts(ms)) + "</button>" +
    (rel ? '<span class="mv-fn small muted">' + esc(rel) + "</span>" : "") + "</td>"; };
  function ownerKey(ps) {
    const codes = [...new Set(ps.flatMap((p) => p.objects.map((x) => x.owner)).filter(Boolean))].sort();
    if (!codes.length) return "";
    return '<details class="globe-more"><summary>Owner codes in this table (' + fmtN(codes.length) + ')</summary><p class="small">' +
      codes.map((c) => "<strong>" + esc(c) + "</strong> " + esc(ownName(c) || "not in CelesTrak's list")).join("; ") + ".</p></details>";
  }
  function moverState(m) {
    if (m.stale) return "No public set for over 3 days" + (BRAKE_SEEN[(m.brake || {}).in_sets] ? "; braking seen in its last sets" : "");
    const b = m.brake || {};
    if (b.state === "steady") return "Braking: stop projected near " + lonTxt(b.projected_lon);
    if (b.state === "braking seen") return "Braking seen";
    return "Moving " + m.direction;
  }
  function moverSummary(ms) {
    return table(["Satellite", "Now", "Drift", "Newest set", "State", "Move in the last 30 days"], ms.map((m) => '<tr><td><a href="#movers-' + m.norad + '">' + esc(m.name) + "</a></td>" +
      '<td class="num" data-l="Now">' + (m.stale ? "no position" : lonTxt(m.now.lon) + ' <span class="small muted">extrapolated</span>') + '</td><td class="num" data-l="Drift">' + esc(rateTxt(m.newest.drift)) +
      '</td><td data-l="Newest set">' + esc(hoursTxt(m.newest.age_h)) + ' old</td><td data-l="State">' + esc(moverState(m)) + '</td><td data-l="Move in the last 30 days">' + moveCell(m.norad) + "</td></tr>")).replace("<table data-tic-fold>", '<table data-tic-fold class="mv-sum">');
  }
  // the longitude-against-time chart (ideas#321): sets as dots, gaps without a public set shaded, the newest rate
  // carried forward dashed to "now" and 7 days on, station-kept satellites ahead marked. Labels that would touch a
  // mark or another label are left out; the table below the chart lists every slot.
  const DAY = 864e5;
  const wrap180 = (x) => ((((x + 180) % 360) + 360) % 360) - 180;
  const axLon = (x, dp) => { const w = wrap180(x), a = Math.abs(w); return a.toFixed(dp) + "°" + (a < 1e-9 || Math.abs(a - 180) < 1e-9 ? "" : w < 0 ? "W" : "E"); };
  const mvStep = (span, n) => { const raw = span / n, p = Math.pow(10, Math.floor(Math.log10(raw))); return [1, 2, 5, 10].map((k) => k * p).find((s) => s >= raw); };
  const f1 = (x) => x.toFixed(1);
  function moverChart(m, W) {
    const tr = m.track;
    if (m.stale || !m.now || !tr || !(tr.sets || []).length) return "";
    const fs = 12, cw = fs * 0.6, H = W < 520 ? 230 : 260, L = 46, R = 10, T = 8, B = 24;
    const pw = W - L - R, ph = H - T - B;
    if (pw < 120) return "";
    const pts = tr.sets.map((p) => ({ t: tms(p[0]), lon: p[1] }));
    pts.forEach((p, k) => { p.u = k ? pts[k - 1].u + wrap180(p.lon - pts[k - 1].lon) : p.lon; });
    const nw = pts[pts.length - 1], U = (lon) => nw.u + wrap180(lon - nw.lon);
    const v = m.newest.drift, tN = tms(m.newest.t), tNow = tms(m.now.at), t0 = Math.min(tms(tr.from), pts[0].t), t1 = tNow + 7 * DAY;
    const b = m.brake || {}, steady = b.state === "steady", atT = (t) => nw.u + (v * (t - tN)) / DAY;
    const ys = pts.map((p) => p.u).concat([steady ? U(b.projected_lon) : atT(t1)]).concat(m.departure ? [U(m.departure.lon)] : []);
    let y0 = Math.min(...ys), y1 = Math.max(...ys);
    const pad = Math.max(0.3, (y1 - y0) * 0.06);
    y0 -= pad; y1 += pad;
    const X = (t) => L + ((t - t0) / (t1 - t0)) * pw, Y = (lon) => T + ((y1 - lon) / (y1 - y0)) * ph;
    const boxes = [], hit = (a) => boxes.some((q) => a[0] < q[2] + 2 && a[2] + 2 > q[0] && a[1] < q[3] + 2 && a[3] + 2 > q[1]);
    const mark = (x, y, r) => boxes.push([x - r, y - r, x + r, y + r]);
    const markSeg = (xa, ya, xb, yb) => { const n = Math.max(1, Math.ceil(Math.hypot(xb - xa, yb - ya) / 6)); for (let k = 0; k <= n; k++) mark(xa + ((xb - xa) * k) / n, ya + ((yb - ya) * k) / n, 1.5); };
    const labels = [];
    const place = (cands, cls, title) => {                        // the first candidate that touches nothing, else none
      for (const c of cands) {
        const w = c.text.length * cw, x0 = c.anchor === "end" ? c.x - w : c.anchor === "middle" ? c.x - w / 2 : c.x, a = [x0, c.y - fs * 0.8, x0 + w, c.y + fs * 0.2];
        if (a[0] < 0 || a[2] > W || a[1] < 0 || a[3] > H || hit(a)) continue;
        boxes.push(a);
        labels.push('<text class="' + cls + '" x="' + f1(c.x) + '" y="' + f1(c.y) + '"' + (c.anchor !== "start" ? ' text-anchor="' + c.anchor + '"' : "") + ">" +
          (title ? "<title>" + esc(title) + "</title>" : "") + esc(c.text) + "</text>");
        return true;
      }
      return false;
    };
    const o = [];
    // grid and axes
    const st = mvStep(y1 - y0, Math.max(3, Math.floor(ph / 36))), dp = st < 1 ? 1 : 0;
    for (let y = Math.ceil(y0 / st) * st; y <= y1 + 1e-9; y += st) {
      const yy = f1(Y(y));
      o.push('<line class="mv-grid" x1="' + L + '" x2="' + (L + pw) + '" y1="' + yy + '" y2="' + yy + '"/>');
      labels.push('<text class="mv-ax" x="' + (L - 6) + '" y="' + f1(Y(y) + fs * 0.35) + '" text-anchor="end">' + esc(axLon(y, dp)) + "</text>");
    }
    const span = (t1 - t0) / DAY, need = (64 / pw) * span, stepD = [1, 2, 3, 5, 7, 14, 28, 56].find((s) => s >= need) || 91;
    for (let d = Math.ceil(Math.ceil(t0 / DAY) / stepD) * stepD; d * DAY <= t1; d += stepD) {
      const x = X(d * DAY), dt = new Date(d * DAY), txt = dt.getUTCDate() + " " + MON[dt.getUTCMonth()];
      if (x - (txt.length * cw) / 2 < 0 || x + (txt.length * cw) / 2 > W) continue;
      o.push('<line class="mv-axis" x1="' + f1(x) + '" x2="' + f1(x) + '" y1="' + (T + ph) + '" y2="' + (T + ph + 4) + '"/>');
      labels.push('<text class="mv-ax" x="' + f1(x) + '" y="' + (T + ph + 4 + fs) + '" text-anchor="middle">' + esc(txt) + "</text>");
    }
    o.push('<line class="mv-axis" x1="' + L + '" x2="' + (L + pw) + '" y1="' + (T + ph) + '" y2="' + (T + ph) + '"/>');
    boxes.push([0, T + ph, W, H]);                               // the axis labels' band
    boxes.push([0, 0, L, H]);
    // gaps with no public set
    const west = v < 0, depEdgeY = west ? T + fs + 2 : T + ph - 6, freeEdgeY = west ? T + ph - 6 : T + fs + 2, gapLab = [];
    for (let k = 1; k < pts.length; k++) {
      const a = pts[k - 1], c = pts[k];
      if (c.t - a.t < 2 * DAY) continue;
      const xa = X(a.t), xc = X(c.t);
      o.push('<rect class="mv-gap" x="' + f1(xa) + '" y="' + T + '" width="' + f1(xc - xa) + '" height="' + ph + '"><title>No public element set for ' + esc(hoursTxt((c.t - a.t) / 36e5)) + "</title></rect>");
      const g = "no public set, " + hoursTxt((c.t - a.t) / 36e5);
      if (g.length * cw + 8 <= xc - xa) gapLab.push([(xa + xc) / 2, g]);       // only a label that fits inside its gap
    }
    // estimated start of the move
    const est = ((m.departure || {}).estimated_start || []).map((e) => tms(e.t)).sort((p, q) => p - q);
    if (est.length) {
      const xa = X(est[0]), xb = X(est[est.length - 1]);
      if (xb - xa > 1) o.push('<rect class="mv-startband" x="' + f1(xa) + '" y="' + T + '" width="' + f1(xb - xa) + '" height="' + ph + '"/>');
      [xa, xb].forEach((x) => o.push('<line class="mv-start" x1="' + f1(x) + '" x2="' + f1(x) + '" y1="' + T + '" y2="' + (T + ph) + '"/>'));
      boxes.push([xa - 1, T, xb + 1, T + ph]);
    }
    // the sets and the lines between them (none across a gap)
    for (let k = 1; k < pts.length; k++) {
      const a = pts[k - 1], c = pts[k];
      if (c.t - a.t >= 2 * DAY) continue;
      o.push('<line class="mv-line" x1="' + f1(X(a.t)) + '" y1="' + f1(Y(a.u)) + '" x2="' + f1(X(c.t)) + '" y2="' + f1(Y(c.u)) + '"/>');
      markSeg(X(a.t), Y(a.u), X(c.t), Y(c.u));
    }
    pts.forEach((p) => { o.push('<circle class="mv-set" cx="' + f1(X(p.t)) + '" cy="' + f1(Y(p.u)) + '" r="3"><title>' + esc(utcTxt(p.t, true) + ": " + lonTxt(p.lon)) + "</title></circle>"); mark(X(p.t), Y(p.u), 3); });
    // carried forward: the newest rate to now and 7 days on, or the steady stop projection
    const passTicks = [];
    if (steady) {
      const ys2 = Y(U(b.projected_lon));
      o.push('<line class="mv-stopline" x1="' + f1(X(tN)) + '" x2="' + (L + pw) + '" y1="' + f1(ys2) + '" y2="' + f1(ys2) + '"/>');
      markSeg(X(tN), ys2, L + pw, ys2);
    } else {
      o.push('<line class="mv-coast" x1="' + f1(X(tN)) + '" y1="' + f1(Y(nw.u)) + '" x2="' + (L + pw) + '" y2="' + f1(Y(atT(t1))) + '"/>');
      markSeg(X(tN), Y(nw.u), L + pw, Y(atT(t1)));
      const xn = X(tNow), yn = Y(atT(tNow));
      o.push('<circle class="mv-now" cx="' + f1(xn) + '" cy="' + f1(yn) + '" r="4"><title>' + esc("Now, extrapolated: " + lonTxt(m.now.lon)) + "</title></circle>");
      mark(xn, yn, 4);
      (m.passes || []).forEach((p) => {
        const tc = tms(p.coast);
        if (tc > t1) return;
        const x = X(tc), y = Y(U(p.lon));
        o.push('<line class="mv-pass" x1="' + f1(x) + '" x2="' + f1(x) + '" y1="' + f1(y - 4) + '" y2="' + f1(y + 4) + '"/>');
        mark(x, y, 4);
        passTicks.push({ x: x, y: y, p: p });
      });
    }
    // labels, most useful first
    if (!steady) {
      const xn = X(tNow), yn = Y(atT(tNow)), at = (txt) => (west ? [{ x: xn + 7, y: yn - 8, anchor: "start", text: txt }, { x: xn - 7, y: yn + 16, anchor: "end", text: txt }, { x: xn, y: yn + 18, anchor: "middle", text: txt }]
        : [{ x: xn + 7, y: yn + 16, anchor: "start", text: txt }, { x: xn - 7, y: yn - 8, anchor: "end", text: txt }, { x: xn, y: yn - 10, anchor: "middle", text: txt }]);
      if (!place(at("now (extrapolated)"), "mv-lab")) place(at("now"), "mv-lab");
    } else {
      const ys2 = Y(U(b.projected_lon)), txt = "stop projected near " + lonTxt(b.projected_lon);
      place([{ x: L + pw - 4, y: ys2 - 6, anchor: "end", text: txt }, { x: L + pw - 4, y: ys2 + 15, anchor: "end", text: txt }], "mv-lab");
    }
    if (est.length) {
      const xa = X(est[0]), xb = X(est[est.length - 1]), txt = "move began (estimated)";
      place([{ x: xa - 4, y: freeEdgeY, anchor: "end", text: txt }, { x: xb + 4, y: freeEdgeY, anchor: "start", text: txt },
             { x: xa - 4, y: depEdgeY, anchor: "end", text: txt }, { x: xb + 4, y: depEdgeY, anchor: "start", text: txt }], "mv-lab");
    }
    gapLab.forEach((g) => place([{ x: g[0], y: depEdgeY, anchor: "middle", text: g[1] }, { x: g[0], y: freeEdgeY, anchor: "middle", text: g[1] }], "mv-lab"));
    let named = 0;
    passTicks.forEach((s) => {                                   // nearest first, at most 4 named
      if (named >= 4) return;
      const os = s.p.objects, full = os.map((x) => x.name).join(", ") + " at " + lonTxt(s.p.lon);
      let txt = os[0].name + (os.length > 1 ? " +" + (os.length - 1) : "");
      if (txt.length > 22) txt = txt.slice(0, 21) + "…";
      const c = west ? [{ x: s.x + 6, y: s.y - 5, anchor: "start", text: txt }, { x: s.x - 6, y: s.y + 14, anchor: "end", text: txt }]
        : [{ x: s.x + 6, y: s.y + 14, anchor: "start", text: txt }, { x: s.x - 6, y: s.y - 5, anchor: "end", text: txt }];
      if (place(c, "mv-slot", full)) named += 1;
    });
    const aria = "Longitude of " + m.name + " against time: public element sets from " + utcTxt(pts[0].t, true) + " to " + utcTxt(tN, true) +
      (steady ? ", then a steady stop projection near " + lonTxt(b.projected_lon) : ", then the newest rate carried forward to " + utcTxt(t1, true) + ", marked extrapolated") + ".";
    return '<svg class="mv-chart" viewBox="0 0 ' + W + " " + H + '" width="' + W + '" height="' + H + '" role="img" aria-label="' + esc(aria) + '">' + o.join("") + labels.join("") + "</svg>" +
      '<p class="small muted mv-key"><span class="mv-k mv-k-set"></span>public element set <span class="mv-k mv-k-gap"></span>no public set' +
      (est.length ? ' <span class="mv-k mv-k-start"></span>move began (estimated)' : "") +
      (steady ? ' <span class="mv-k mv-k-coast"></span>stop projected at constant braking'
        : ' <span class="mv-k mv-k-coast"></span>at the last measured rate (extrapolated) <span class="mv-k mv-k-now"></span>now <span class="mv-k mv-k-pass"></span>station-kept satellites passed at that rate (dates in the table; not every one is named)') +
      ". Axis dates are UTC days; east is up.</p>";
  }
  function drawMoverCharts() {
    document.querySelectorAll("#geo-movers .mv-chartbox").forEach((box) => {
      const m = (S.movers || []).find((x) => String(x.norad) === box.dataset.norad);
      if (m) box.innerHTML = moverChart(m, Math.max(300, Math.floor(box.clientWidth || 700)));
    });
  }
  let moverResize = null;
  window.addEventListener("resize", () => { clearTimeout(moverResize); moverResize = setTimeout(drawMoverCharts, 200); });
  const BRAKE_SEEN = { "braking seen": 1, steady: 1 };
  // orbit-2.63: the set before the newest, and the object's own set cadence before it left its stop
  function previousTxt(m) {
    const p = m.previous;
    if (!p) return "";
    return " The set before, " + when(p.t) + ": " + lonTxt(p.lon) + ", drifting " + esc(rateTxt(p.drift)) + ", " + heightTxt(p.dh_km) + ".";
  }
  function cadenceTxt(m) {
    const c = m.cadence;
    if (!c) return "";
    return '<p class="small"><strong>Public set cadence:</strong> ' + fmtN(c.sets) + " sets in the " + (m.departure ? "90 days to its last set at its stop" : "90 days to its newest set") +
      " (" + when(c.from) + " to " + when(c.to) + "), a median of " + esc(hoursTxt(c.median_h)) + " apart, the longest gap " + esc(hoursTxt(c.longest_h)) +
      ". The newest set is now " + esc(hoursTxt(m.newest.age_h)) + " old.</p>";
  }
  function moverCard(m) {
    const n = m.newest, out = ['<h3 class="mv-h" id="movers-' + m.norad + '">' + pick([m.norad], m.name) + roleTag(m.role) + ownTag(m.owner) + "</h3>"];
    out.push("<p><strong>Newest element set:</strong> " + when(n.t) + ", " + hoursTxt(n.age_h) + " old: " + lonTxt(n.lon) + ", drifting " + esc(rateTxt(n.drift)) + ", " + heightTxt(n.dh_km) + "." + heightWhy(n.dh_km) + (moveOf(m.norad) ? " Its height over the last 30 days is in " + moveLink(m.norad, "its row on the Orbit changes page") + "." : ""));
    if (m.stale) {   // orbit-2.63: no position, dates or projection, but what the sets measured stays on the card
      const b = m.brake || {};
      out.push(previousTxt(m) + " No public set for over 3 days, so Orbit shows no position now, no dates and no stop projection.</p>" + lastDayTxt(m));
      if (BRAKE_SEEN[b.in_sets]) out.push("<p><strong>Braking seen</strong> in its last sets (the drift fell, set of " + when(b.at) + "); with a set this old, Orbit projects no stop.</p>");
      out.push(departureTxt(m) + cadenceTxt(m));
      return out.join("") + stopsTable(m);
    }
    out.push(" <strong>Now:</strong> about " + lonTxt(m.now.lon) + " at " + when(m.now.at) + ", <em>extrapolated</em> at that rate.</p>" + lastDayTxt(m));
    out.push(departureTxt(m) + cadenceTxt(m));
    out.push('<div class="mv-chartbox" data-norad="' + m.norad + '"></div>');
    return moverRest(m, out);
  }
  function departureTxt(m) {
    const out = [], d = m.departure;
    if (d) {
      const est = d.estimated_start || [], ts = est.map((e) => epochMs(e.t.replace("Z", ""))).sort((a, b) => a - b);
      out.push("<p><strong>Left " + lonTxt(d.lon) + ":</strong> its last set there was " + when(d.last_held_set) + ".");
      if (ts.length) {
        out.push(" The move began about " + esc(bothTxt(ts[0], true)) + (ts.length > 1 && ts[ts.length - 1] - ts[0] > 6e4 ? " to " + esc(bothTxt(ts[ts.length - 1], true)) : "") +
          ' <span class="small muted">(estimated from the drift rates of ' + (est.length > 1 ? "its first two moving sets" : "its first moving set") + ", assuming it sped up evenly from rest)</span>.");
      }
      if (d.gap_to_first_moving_h >= 48) out.push(" No public set from then until the first set showing the move, " + hoursTxt(d.gap_to_first_moving_h) + " later.");
      out.push("</p>");
    } else {
      out.push("<p>Orbit’s element sets show no stop for it: it drifts in every set Orbit holds (" + fmtN(m.moving_sets) + ").</p>");
    }
    return out.join("");
  }
  function moverRest(m, out) {
    const b = m.brake || {};
    if (b.state === "steady") {
      out.push("<p><strong>Braking:</strong> the drift is falling. At a constant rate of braking it would stop at about <strong>" + lonTxt(b.projected_lon) + "</strong> (the set of " + when(b.at) +
        "; the one before gave " + lonTxt(b.previous_lon) + "). " + (b.near && b.near.length ? "Station-kept satellites within 2°: " + nearTxt(b.near) + "." : "No station-kept satellite within 2°.") +
        ' <span class="small muted">On Luch (Olymp) 2’s long moves such projections came 7.6 to 8.6 days before arrival and were off by 0.5 to 4.6°.</span></p>');
      return out.join("") + stopsTable(m);
    }
    if (b.state === "braking seen") out.push("<p><strong>Braking seen</strong> in the newest sets; no steady stop projection yet.</p>");
    const ps = m.passes || [], accel = (m.cases || []).indexOf("speeding up") >= 0;
    out.push("<h4>At the last measured rate</h4>");
    if (ps.length) {
      const head = ["Longitude", "Satellites there", "Degrees ahead", "At the last measured rate", "From now"].concat(accel ? ["Still speeding up"] : []);
      out.push(foldTable(head, ps.map((p) => '<tr><td class="num mv-t">' + lonTxt(p.lon) + "</td><td>" + namesTxt(p.objects) + '</td><td class="num">' + p.deg_ahead.toFixed(1) + "°</td>" + timeCell(p.coast, fromNow(p.coast)) + '<td class="mv-nw">' + esc(fromNow(p.coast)) + "</td>" +
        (accel ? (p.speeding_up ? timeCell(p.speeding_up) : "<td>–</td>") : "") + "</tr>")).replace("<table data-tic-fold>", '<table data-tic-fold class="mv-pass-t">'));
      out.push(ownerKey(ps));
    } else {
      out.push("<p>No station-kept satellite ahead within 45 days at this rate.</p>");
    }
    const notes = [];
    if (m.passed_since_newest) notes.push(fmtN(m.passed_since_newest) + (m.passed_since_newest > 1 ? " slots" : " slot") + " passed at this rate since the newest set, not listed.");
    if (m.passes_more) notes.push(fmtN(m.passes_more) + " more slots within 45 days, not listed.");
    notes.push(accel ? "Two cases: the newest rate held, and the rate still rising as between the last two sets (" + esc(String(m.speeding_up.rate_change)) + "° a day per day), to at most 4.5° a day."
      : m.moving_sets < 3 ? "One case: the newest rate held (" + fmtN(m.moving_sets) + (m.moving_sets === 1 ? " moving set" : " moving sets") + " so far; the still-speeding-up case needs 3 whose rates rise in turn)."
        : "One case: the newest rate held (the rates of its last 3 sets do not rise in turn).");
    notes.push("Times in your zone; tap one for UTC. No braking included (see the note at the top of this section).");
    out.push('<p class="small">' + notes.join(" ") + "</p>");
    return out.join("") + stopsTable(m);
  }
  function stopsTable(m) {
    const st = m.stops || [];
    if (!st.length) return "";
    return '<h4>Stops in Orbit’s element sets (' + fmtN(st.length) + ")</h4>" +
      table(["Longitude", "From", "To", "Days", "Nearest station-kept satellites then"], st.map((s) => '<tr><td class="num">' + lonTxt(s.lon) + (s.kind === "turnaround" ? " (turned)" : "") +
        "</td><td>" + when(s.arrival) + "</td><td>" + when(s.departure) + '</td><td class="num">' + s.days.toFixed(1) + "</td><td>" + nearTxt(s.neighbours) + "</td></tr>")) +
      '<p class="small">A stop is a run of sets drifting under 0.1° a day for 2 days or more, or “(turned)” where the drift reversed; the nearest station-kept satellites are placed by their own sets at the time the stop ended (now, for a current one). ' +
      "Orbit’s GEO element sets start on 1 July 2026, so the first stop listed may have begun earlier.</p>";
  }
  const foldTable = table;
  function moverCards(t) {
    if (!$("geo-movers")) return;
    if (!t || t.error) { $("geo-movers").textContent = "Not built in the last update" + (t && t.error ? " (" + t.error + ")" : "") + "."; return; }
    const ms = (t.movers || []).slice().sort((a, b) => (a.stale === b.stale ? 0 : a.stale ? 1 : -1));
    S.movers = ms;
    const r = t.rules || {};
    const caveat = '<p class="small mv-caveat"><strong>How to read this section.</strong> An element set is a published fit of a satellite’s orbit at one moment (its epoch); ' +
      "for these satellites Space-Track publishes them at irregular intervals, sometimes weeks apart. " + esc(t.note) + " Dates come in up to two cases: at the last measured rate, and, with " +
      fmtN(r.min_accel_sets || 3) + " moving sets whose rates rise in turn, still speeding up (to at most " + (r.peak_cap || 4.5) + "° a day). " + esc(t.braking_note) +
      " A newest set more than " + fmtN(r.max_age_days || 3) + " days old gives no position and no dates.</p>";
    // orbit-2.73: each satellite's account folds, closed, under its name; the summary table above links to each
    const fold = (c) => { const i = c.indexOf("</h3>") + 5; return '<details class="mv-fold"><summary>' + c.slice(0, i) + "</summary>" + c.slice(i) + "</details>"; };
    $("geo-movers").innerHTML = (ms.length ? moverSummary(ms) + caveat + ms.map((m) => fold(moverCard(m))).join("") : "<p>No satellite with a listed role is drifting along the belt.</p>") +
      '<p class="small">At ' + when(t.at_utc) + ". " + esc(t.attribution) + "</p>";
    document.querySelectorAll("#geo-movers .mv-fold").forEach((d) => d.addEventListener("toggle", () => { if (d.open) drawMoverCharts(); }));
    const want = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    const shut = want && want.closest("#geo-movers details:not([open])");
    if (shut) { shut.open = true; want.scrollIntoView({ block: "start" }); }
    drawMoverCharts();
  }
  // listed satellites with no recent public set (tools/geo_gaps.py, method orbit-2.40): worded about the source,
  // never the satellite, since a satellite can move while no set is published
  const daysTxt = (h) => { const d = h / 24; return (d >= 10 ? String(Math.round(d)) : d.toFixed(1)) + " days"; };
  const setAt = (s) => lonTxt(s.lon) + ", drift " + esc(rateTxt(s.drift));
  const lab = (cell, l) => cell.replace("<td", '<td data-l="' + l + '"');   // a phone stacks the row, each cell labelled
  function dayRange(a, b) {                                                // "12–29 Oct 2026", "21 Oct – 15 Nov 2026"
    const [ya, ma, da] = a.slice(0, 10).split("-"), [yb, mb, db] = b.slice(0, 10).split("-");
    if (ya !== yb) return dayTxt(a.slice(0, 10)) + " – " + dayTxt(b.slice(0, 10));
    return ma === mb ? +da + "–" + +db + " " + MON[+mb - 1] + " " + yb : +da + " " + MON[+ma - 1] + " – " + +db + " " + MON[+mb - 1] + " " + yb;
  }
  function gapsHeld(o) {
    const g = o.gaps || {}, from = o.first_set ? " in Orbit’s sets from " + esc(dayTxt(o.first_set.slice(0, 10))) : "";
    if (!g.count) return "none" + from;
    return fmtN(g.count) + from + (g.count > 1 ? "; the longest " : ": ") + esc(daysTxt(g.longest_days * 24)) + ", " + esc(dayRange(g.longest[0], g.longest[1]));
  }
  function gapCards(t) {
    const el = $("geo-set-gaps");
    if (!el) return;
    if (!t || t.error) { el.textContent = "Not built in the last update" + (t && t.error ? " (" + t.error + ")" : "") + "."; return; }
    const os = t.objects || [], silent = os.filter((o) => o.silent), back = t.back || [], qd = t.quiet_days || 7;
    const read = t.read_utc ? "the element sets Orbit read at " + when(t.read_utc) : "Orbit’s GEO day file of " + esc(dayTxt(t.region_day));
    // orbit-2.75: the caveat's first sentence stays in sight; the rest folds under it
    const caveat = '<details class="bb-fold sg-why"><summary class="small"><strong>No public set is not the same as no movement.</strong></summary><p class="small mv-caveat">' + esc(t.note) +
      " An element set is a published fit of a satellite’s orbit at one moment (its epoch); Space-Track’s public data holds them for these satellites at irregular intervals, and for some none for weeks." +
      " Luch (Olymp) 2 had no public set from 15 Oct to 21 Nov 2026 and had left 62° E when its sets came back.</p></details>";
    const quietT = silent.length ? '<details class="bb-fold" data-open-wide><summary><h3>Newest public set ' + qd + ' days old or more<span class="bb-n"> (' + fmtN(silent.length) + ")</span></h3></summary>" + foldTable(["Satellite", "Newest public set", "Age", "Where that set put it", "Earlier gaps of " + qd + " days or more"], silent.map((o) =>
      "<tr><td>" + pick([o.norad], o.name) + roleTag(o.role) + ownTag(o.owner) + "</td>" + (o.newest ? lab(timeCell(o.newest.t), "Newest set") + '<td class="num" data-l="Age">' + esc(daysTxt(o.newest.age_h)) +
        '</td><td data-l="At that set">' + setAt(o.newest) + "</td>" : '<td>none held</td><td class="num">–</td><td>–</td>') + '<td data-l="Earlier gaps">' + gapsHeld(o) + "</td></tr>"))
      .replace("<table data-tic-fold>", '<table data-tic-fold class="sg-t">') + "</details>"
      : "<p>Every satellite with a listed role has a public set under " + qd + " days old in " + read + ".</p>";
    // orbit-2.75: the sets that came back fold, closed, under their heading with their count
    const backT = back.length ? '<details class="bb-fold"><summary><h3>A public set again after ' + qd + " days or more with none newer in Orbit’s files, in the last " + fmtN(t.back_days || 30) + " days" +
      '<span class="bb-n"> (' + fmtN(back.length) + ")</span></h3></summary>" +
      foldTable(["Satellite", "Set before", "Set after", "Apart", "First in Orbit’s files", "Before → after"], back.map((b) =>
        "<tr><td>" + pick([b.norad], b.name) + roleTag(b.role) + ownTag(b.owner) + "</td>" + lab(timeCell(b.before.t), "Set before") + lab(timeCell(b.after.t), "Set after") + '<td class="num" data-l="Apart">' + esc(daysTxt(b.gap_days * 24)) +
        (b.late ? ' <span class="small muted">(it reached Orbit’s files late)</span>' : "") +
        '</td><td data-l="First in Orbit’s files">' + esc(dayTxt(b.first_read.day)) + '</td><td data-l="Before → after">' + setAt(b.before) + " → " + setAt(b.after) + "</td></tr>"))
        .replace("<table data-tic-fold>", '<table data-tic-fold class="sg-t">') +
      '<p class="small">“Apart” is the time between the two sets’ epochs. “First in Orbit’s files” is the day of the GEO run whose day file first carried the newer set; a set can reach Orbit’s files a day or more after its epoch, so one under ' + qd + " days after the set before can still end " + qd + " days or more with none newer in Orbit’s files. " +
      "The longitudes are each set’s own (low-inclination formula), so a change says where the sets put the satellite, not when or how it moved.</p></details>" : "";
    const allT = '<details class="globe-more"><summary>Newest public set of every listed satellite (' + fmtN(os.length) + ")</summary>" +
      table(["Satellite", "Newest public set", "Age", "Sets held", "Gaps of " + qd + " days or more"], os.map((o) => "<tr><td>" + pick([o.norad], o.name) + roleTag(o.role) + "</td>" +
        (o.newest ? lab(timeCell(o.newest.t), "Newest set") + '<td class="num" data-l="Age">' + esc(daysTxt(o.newest.age_h)) + "</td>" : '<td data-l="Newest set">none held</td><td data-l="Age">–</td>') +
        '<td class="num" data-l="Sets held">' + fmtN(o.sets) + '</td><td data-l="Gaps">' + gapsHeld(o) + "</td></tr>")).replace("<table data-tic-fold>", '<table data-tic-fold class="sg-t">') + "</details>";
    el.innerHTML = caveat + quietT + backT + allT + '<p class="small">At ' + when(t.at_utc) + ", from " + read + ". Times in your zone; tap one for UTC. " + esc(t.attribution) + "</p>";
  }
  document.addEventListener("click", (e) => {
    const t = e.target.closest("button.mv-tt");
    if (!t) return;
    const alt = t.dataset.alt;
    t.dataset.alt = t.innerHTML;
    t.innerHTML = alt;
  });
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-pick]");
    if (!b) return;
    const os = b.dataset.pick.split(",").map((x) => S.byId.get(+x)).filter(Boolean);
    if (!os.length) return;
    if (os.length > 1 && !S.over) { S.over = true; $("g-over").checked = true; drawOverlays(); legend(); }
    select(os, false); focus(os[0]); $("globe").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  // A late or missed pull, said in words (orbit-2.91). The page is rebuilt up to four hours after a pull, so data on
  // time can be up to about 16 hours old here; `pulls` holds what was known when the page was built.
  const PULL_LATE_H = 16.5;
  function pullNote(g) {
    const p = g.pulls, el = $("g-pulls");
    if (!p || !el) return;
    const at = Date.parse(p.pulled_utc || ""), age = (Date.now() - at) / 3600000, m = p.last_missed;
    if (isFinite(at) && p.state === "up" && age <= PULL_LATE_H && !m) { el.hidden = true; return; }
    const why = m ? " The last try since then, " + bothTxt(Date.parse(m.at), true) + ", made no pull: " + String(m.reason || m.outcome).replace(/\.$/, "") + "." : "";
    el.textContent = (isFinite(at) ? (p.state !== "up" || age > PULL_LATE_H ? "GEO data is running late: " : "A GEO pull was missed: ") +
      "the newest pull shown is " + Math.round(age) + " hours old, and one is due every " + p.every_h + " hours." : "No GEO pull was found.") + why;
    el.hidden = false;
  }

  // ---------------------------------------------------------------- load
  readHash();
  ["g-color", "g-trails", "g-fp", "g-win"].forEach((id) => { const v = { "g-color": S.color, "g-trails": S.trails, "g-fp": S.fp, "g-win": String(S.win) }[id]; $(id).value = v; });
  $("g-q").value = S.q;
  $("g-sun").checked = S.sun; $("g-over").checked = S.over;
  if (S.place) { $("g-place").value = S.place.name || S.place.lat.toFixed(3) + ", " + S.place.lon.toFixed(3); $("g-noplace").hidden = false; }
  filtersUI();
  const getJson = (u) => u.then((r) => (r.ok ? r.json() : null)).catch(() => null);
  Promise.all([getJson(fetch("data/geo/globe.json", { cache: "no-cache" })), getJson(fetch("data/geo/belt-moves.json", { cache: "no-cache" }))]).then(([g, moves]) => {
    S.moves = moves;
    if (!g) { $("g-status").textContent = "The globe data could not be loaded."; ["geo-rpo", "geo-region", "geo-roles", "geo-belt-status", "geo-close", "geo-changes", "geo-drift", "geo-movers", "geo-set-gaps"].forEach((id) => { if ($(id)) $(id).textContent = "Not loaded."; }); return; }
    const board = { roles: g.roles || {}, region: g.region || {}, rpo: g.rpo || {} };
    S.globe = g; S.board = board; S.owners = g.owners || {}; S.cite = g.source;
    const cols = g.cols, roleIds = new Set(Object.keys((board || {}).roles || {}).map(Number));
    const npos = g.name_positions || {};
    S.namePos = new Map(); S.nameTol = npos.tolerance_deg || 1;
    (npos.rows || []).forEach((r) => { if (!S.namePos.has(r[0])) S.namePos.set(r[0], []); S.namePos.get(r[0]).push({ name: r[1], stated: r[2], lon: r[3], apart: r[4], status: r[5] || "", until: r[6] || "" }); });
    S.objs = g.objects.map((row) => {
      const o = {}; cols.forEach((c, k) => { o[c] = row[k]; });
      o.tk = typeKey(o.type); o.drift = driftOf(o.n, o.e, o.i); o.sr = satrecOf(o);
      o.others = (g.names || {})[String(o.norad)] || [];
      o.now = (g.now_names || {})[String(o.norad)] || "";
      const role = roleIds.has(o.norad) ? board.roles[String(o.norad)].role : "";
      o.key = [o.name, o.norad, o.cospar, o.owner, S.owners[o.owner], TYPE_WORD[o.type], o.region, role, o.active ? "active" : ""]
        .concat(o.others, [o.name].concat(o.others).map(compact)).join(" ").toLowerCase();
      return o;
    });
    S.objs.forEach((o) => S.byId.set(o.norad, o));
    S.sel = S.sel.filter((id) => S.byId.has(id));
    $("g-status").innerHTML = "<strong>" + fmtN(S.objs.length) + "</strong> objects near GEO from Space-Track, elements fetched " + esc(bothTxt(Date.parse(g.elements_fetched_utc.replace("Z", ":00Z")), true)) +
      ". Positions are good to tens of kilometres. Tracks show what the published elements said at each time; the dashed line is the next 48 hours predicted from the latest elements.";
    pullNote(g);
    resize(); timeLabel(); tables(g);
    terms = S.q.toLowerCase().split(/\s+/).filter(Boolean);
    loadWindow(); drawPredictions();
    if (terms.length) searchChanged();
    fetch("data/geo/callouts.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((co) => {
      S.coData = co;
      S.co = new Set(co ? (S.coHash || co.rules.filter((r) => r.default_on).map((r) => r.id)) : []);
      coUI(); drawCallouts(); legend(); panel(true);
    });
    clearInterval(liveTimer);
    liveTimer = setInterval(() => { if (S.t == null) { timeLabel(); updatePositions(); } }, 30000);
    requestAnimationFrame(frame);
  });
}
