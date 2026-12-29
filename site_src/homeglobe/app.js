// The globe at the top of the home page. The scene is inertial: Earth turns under the stars, the satellites move on their
// orbits, and the spin moves only the camera. Lengths are Earth radii and Y is Earth's axis.
//
// engine.js places every satellite with SGP4 in a worker, once every few minutes of page time. Between two passes the graphics
// card carries each dot along its orbit (shaders.js), so nothing jumps. The rules are in doctrine/method.md, "The globe on the
// home page".
import * as THREE from "../vendor/three/build/three.module.min.js";
import * as S from "./shaders.js";
import { unpack, satrec, compute, carry, gstime, RE, MU } from "./engine.js";
import { $, make, getJson, news, stamp, dated, sentence } from "./names.js";

const DEG = Math.PI / 180, DAY = 86400000, WIDE = 900;
const here = (path) => new URL(path, import.meta.url).href;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const still = matchMedia("(prefers-reduced-motion: reduce)");
const stage = $("hg"), view = $("hg-view"), touch = $("hg-scene"), canvas = $("hg-gl"), dock = $("hg-dock"), card = $("hg-card");

const store = {
  get(key, otherwise) {
    try { return JSON.parse(localStorage.getItem("orbit-globe-" + key)) ?? otherwise; } catch { return otherwise; }
  },
  set(key, value) {
    try { localStorage.setItem("orbit-globe-" + key, JSON.stringify(value)); } catch { /* storage is off: the choice lasts for this visit */ }
  },
};
const options = { detail: store.get("detail", "auto"), names: store.get("names", true), fps: store.get("fps", false) };

// The clock ---------------------------------------------------------------------------------------------------------

const clock = { base: Date.now(), from: Date.now(), rate: 1 };
const simNow = () => clock.base + (Date.now() - clock.from) * clock.rate;
function setClock(ms, rate) { Object.assign(clock, { base: ms, from: Date.now(), rate }); }
const isLive = () => clock.rate === 1 && Math.abs(simNow() - Date.now()) < 1500;

// The scene ---------------------------------------------------------------------------------------------------------

const gl = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
gl.setClearColor(0x03050b);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, 0.05, 900), sun = new THREE.Vector3(1, 0, 0);

const blank = new THREE.DataTexture(new Uint8Array([6, 12, 26, 255]), 1, 1);
blank.needsUpdate = true;
const earthLook = { uDay: { value: blank }, uNight: { value: blank }, uSun: { value: sun } };
const earth = new THREE.Mesh(new THREE.SphereGeometry(1, 128, 96),
  new THREE.ShaderMaterial({ vertexShader: S.earthVert, fragmentShader: S.earthFrag, uniforms: earthLook }));
earth.scale.y = 0.99665;                                 // Earth is flattened at the poles
earth.renderOrder = 2;
const air = new THREE.Mesh(new THREE.SphereGeometry(1.066, 96, 64), new THREE.ShaderMaterial({ vertexShader: S.airVert,
  fragmentShader: S.airFrag, uniforms: { uSun: { value: sun } }, transparent: true, depthWrite: false, depthTest: false,
  side: THREE.BackSide, blending: THREE.AdditiveBlending }));
air.renderOrder = 1;
scene.add(air, earth);

const lineMaterial = (color, opacity) => new THREE.LineBasicMaterial({ color, transparent: true, opacity, depthWrite: false });
const colouredMaterial = (opacity) => new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity, depthWrite: false });
function addLine(line, order, parent = scene) {
  line.renderOrder = order;
  line.frustumCulled = false;
  line.visible = false;
  parent.add(line);
  return line;
}
const GEO = 42164 / RE;
const ring = addLine(new THREE.Line(new THREE.BufferGeometry().setFromPoints(Array.from({ length: 257 }, (_, k) =>
  new THREE.Vector3(GEO * Math.cos(k / 128 * Math.PI), 0, GEO * Math.sin(k / 128 * Math.PI)))), lineMaterial(0x9fb4d0, 0.3)), 3);
ring.visible = true;
const navLines = addLine(new THREE.LineSegments(new THREE.BufferGeometry(), colouredMaterial(0.2)), 3);
const launchLines = addLine(new THREE.LineSegments(new THREE.BufferGeometry(), colouredMaterial(0.85)), 3);
const orbit = addLine(new THREE.Line(new THREE.BufferGeometry(), lineMaterial(0xffffff, 0.75)), 4);
const track = addLine(new THREE.Line(new THREE.BufferGeometry(), lineMaterial(0xffe08a, 0.9)), 4, earth);

const starLook = { uPx: { value: 1 } };
async function stars() {
  const [ra, dec, mag, bv] = (await getJson(here("stars.json"))).data;
  const place = new Float32Array(ra.length * 3), colour = new Float32Array(ra.length * 3);
  ra.forEach((degrees, i) => {
    const a = degrees * DEG, d = dec[i] * DEG, warm = clamp((bv[i] + 0.2) / 1.6, 0, 1);
    place.set([500 * Math.cos(d) * Math.cos(a), 500 * Math.sin(d), -500 * Math.cos(d) * Math.sin(a)], i * 3);
    colour.set([0.72 + 0.28 * warm, 0.82 + 0.06 * (1 - warm), 1 - 0.32 * warm], i * 3);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(place, 3));
  g.setAttribute("mag", new THREE.BufferAttribute(new Float32Array(mag), 1));
  g.setAttribute("col", new THREE.BufferAttribute(colour, 3));
  const points = new THREE.Points(g, new THREE.ShaderMaterial({ vertexShader: S.starVert, fragmentShader: S.starFrag,
    uniforms: starLook, transparent: true, depthWrite: false }));
  points.renderOrder = 0;
  points.frustumCulled = false;
  scene.add(points);
  wake();
}

function sunAt(ms) {                                     // a low-precision solar position, good to about 0.01 degree
  const n = ms / DAY + 2440587.5 - 2451545, g = (357.528 + 0.9856003 * n) * DEG, tilt = (23.439 - 4e-7 * n) * DEG;
  const lon = (280.46 + 0.9856474 * n + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * DEG;
  sun.set(Math.cos(lon), Math.sin(tilt) * Math.sin(lon), -Math.cos(tilt) * Math.sin(lon));
}

// Groups of satellites and views --------------------------------------------------------------------------------------

// Nine groups share the shader's tables. `size` is the dot's size and `far` is how much it shrinks as the view moves out.
const GROUP = {
  star: { index: 0, size: 1.35 }, big: { index: 1, size: 1.7 }, leo: { index: 2, size: 2.1 }, nav: { index: 3, size: 4.4 },
  geo: { index: 4, size: 3.2 }, high: { index: 5, size: 3 }, news: { index: 6, size: 9 }, mark: { index: 7, size: 8 },
  family: { index: 8, size: 3 },
};
const FAR = [1, 1, 1, 0.3, 0.22, 0.4, 0.15, 0.3, 0.4];
const BRIGHT = [0.6, 0.7, 0.85, 1, 0.95, 0.9, 1, 1, 0.9];   // each group's strength when every satellite is shown
const CONSTELLATION = {
  starlink: ["star", "Starlink"], oneweb: ["big", "OneWeb"], kuiper: ["big", "Kuiper"], guowang: ["big", "Guowang"],
  qianfan: ["big", "Qianfan"], iridium: ["leo", "Iridium"], gps: ["nav", "GPS"], galileo: ["nav", "Galileo"],
  beidou: ["nav", "BeiDou"], glonass: ["nav", "GLONASS"],
};
const ORBITS = { leo: "Low orbit", geo: "Geostationary ring or near it", meo: "Medium orbit", heo: "Long, stretched orbit" };
const groupOf = (kind) => CONSTELLATION[kind]?.[0] || (kind === "leo" || kind === "geo" ? kind : "high");

// A view lights some groups and dims the rest. `reach` is how far out it must see, in Earth radii; `el` is its tilt.
const VIEWS = {
  all: { name: "All satellites" },
  launch: { name: "", on: [8], el: 14, tall: true },
  geo: { name: "Geostationary ring", on: [4], reach: 6.75, el: 24 },
  nav: { name: "Navigation", on: [3], reach: 4.75, el: 26 },
  star: { name: "Starlink", on: [0] },
  big: { name: "Other large constellations", on: [1] },
  leo: { name: "Other low orbits", on: [2] },
  news: { name: "In the news", on: [6], reach: 6.9, el: 30 },
};

const css = getComputedStyle(stage);
const COLOUR = Object.fromEntries(["us", "cn", "ru", "other"].map((k) =>
  [k, new THREE.Color().setStyle(css.getPropertyValue("--hg-" + k).trim(), THREE.LinearSRGBColorSpace)]));
const colourOf = (cc) => COLOUR[{ US: "us", CN: "cn", RU: "ru", SU: "ru" }[cc] || "other"];

const look = {
  uDt: { value: 0 }, uPx: { value: 1 }, uNear: { value: 1 }, uMu: { value: MU },
  uShow: { value: [...BRIGHT] }, uSize: { value: Array(9).fill(1) }, uFar: { value: FAR },
};
const dots = new THREE.BufferGeometry();
const points = new THREE.Points(dots, new THREE.ShaderMaterial({ vertexShader: S.satVert, fragmentShader: S.satFrag,
  uniforms: look, transparent: true, depthWrite: false }));
points.frustumCulled = false;
points.renderOrder = 5;
points.visible = false;
scene.add(points);

let rows = [], names = [], newsDoc = null, satsDoc = null, groups = null;
let shown = "all", picked = -1;
const byId = new Map(), counts = {};

// The camera --------------------------------------------------------------------------------------------------------

// az and el are degrees in the inertial frame and d is the distance. `goal` is where an eased move is heading, and it is
// null when the visitor has control. cx, cy and F place the globe on the page and are eased towards `to`.
const c = { az: 0, el: 16, d: 5, vaz: 0, vel: 0, goal: null, r: 5, rpx: 200, w: 1, h: 1, cx: 0, cy: 0, F: 900, free: 1 };
const to = { cx: 0, cy: 0, F: 900 };
const TAN = Math.tan(12 * DEG);                         // the globe's free area is 24 degrees across its smaller side
const SPIN = 2;                                         // degrees of view a second
let spin = !still.matches, spinNow = 0, heldUntil = 0, full = false, light = options.detail === "light";

// Following a satellite: the camera circles it at a heading (a), a height angle (e) and a distance (d). m blends from the
// globe's view (0) to the satellite's (1), and `off` carries the camera over when another satellite is chosen.
const fol = { on: false, m: 0, a: 205, e: 32, d: 0.6, p: null, off: new THREE.Vector3() };
const UP = new THREE.Vector3(0, 1, 0);

const distanceFor = (px, r = 1) => Math.hypot(r, r * to.F / px);
const homeDistance = () => distanceFor(c.free * 0.475);
// The width to fit a ring into: the page's, unless the ring seen from this height angle would then be too tall for it.
const ringWidth = (el) => Math.min(c.w, 1100, c.free / Math.sin(el * DEG) / 1.3);
function viewDistance(v) {
  const { reach, tall, el } = VIEWS[v];
  return reach ? distanceFor((tall ? c.free : ringWidth(el)) * 0.47, reach) : homeDistance();
}
const near = (a, b) => b + Math.round((a - b) / 360) * 360;   // the turn of b closest to a

let boxes = [], floor = 0;                              // what the names must keep clear of, and the height at the bottom that is covered
function layout() {
  const box = view.getBoundingClientRect();
  if (!box.width || !box.height) return;
  c.w = box.width; c.h = box.height;
  const wide = c.w >= WIDE, over = wide || full, head = $("hg-head").offsetHeight;
  // On a narrow page the card takes the dock's place, and what does not fit there covers the bottom of the globe.
  floor = over ? dock.offsetHeight : 0;
  if (!wide && !card.hidden) floor = Math.max(0, card.offsetHeight + 8 - (over ? 0 : dock.offsetHeight));
  stage.style.setProperty("--hg-floor", floor + "px");
  const top = wide ? 18 : Math.min(head - 14, c.h * 0.3);
  const bottom = Math.min(over && card.hidden ? floor - 16 : floor + 12, c.h * 0.66);
  const height = Math.max(120, c.h - top - bottom);
  c.free = Math.min(c.w, height);
  to.F = c.free / 2 / TAN;
  to.cx = c.w / 2;
  to.cy = top + height / 2 + (VIEWS[shown].tall && !fol.on ? c.free * 0.16 : 0);
  if (wide && !VIEWS[shown].reach) {                     // clear of the title on the left, or of the card on the right
    to.cx = card.hidden ? Math.max(c.w / 2, Math.min(400 + c.free * 0.475, c.w - c.free * 0.56))
      : Math.max(c.free * 0.5, Math.min(c.w / 2, c.w - 385 - c.free * 0.49));
  }
  if (still.matches || !c.cx) Object.assign(c, to);
  gl.setPixelRatio(Math.min(devicePixelRatio || 1, light ? 1 : 2));
  gl.setSize(c.w, c.h, false);
  look.uPx.value = starLook.uPx.value = gl.getPixelRatio();
  boxes = ["hg-head", "hg-card", "hg-tools", "hg-jump"].map((id) => $(id).getBoundingClientRect()).filter((b) => b.width)
    .map((b) => [b.left - box.left, b.top - box.top, b.right - box.left, b.bottom - box.top]);
  wake();
}

function placeCamera() {
  const e = c.el * DEG, a = c.az * DEG;
  cam.position.set(c.d * Math.cos(e) * Math.cos(a), c.d * Math.sin(e), -c.d * Math.cos(e) * Math.sin(a));
  cam.up.copy(UP);
  cam.lookAt(0, 0, 0);
  if (fol.p && fol.m > 0.001) placeBesideSatellite();
  cam.fov = 2 * Math.atan(c.h / 2 / c.F) / DEG;
  cam.aspect = c.w / c.h;
  cam.setViewOffset(c.w, c.h, c.w / 2 - c.cx, c.h / 2 - c.cy, c.w, c.h);
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld();
  c.r = cam.position.length();
  c.rpx = c.F / Math.sqrt(Math.max(c.r * c.r - 1, 0.05));
  look.uNear.value = clamp(c.rpx / 190, 0.1, 2.4);
}

function placeBesideSatellite() {
  const from = cam.position.clone(), turned = cam.quaternion.clone();
  const p = fol.p.clone().add(fol.off), out = p.clone().normalize();
  const east = new THREE.Vector3().crossVectors(UP, out).normalize(), north = new THREE.Vector3().crossVectors(out, east);
  const a = fol.a * DEG, e = fol.e * DEG;
  const level = north.multiplyScalar(Math.cos(a)).addScaledVector(east, Math.sin(a));
  const goal = p.clone().addScaledVector(level, Math.cos(e) * fol.d).addScaledVector(out, Math.sin(e) * fol.d);
  if (goal.length() < 1.04) goal.setLength(1.04);        // stay above the ground
  cam.up.copy(out).multiplyScalar(Math.cos(e)).addScaledVector(level, -Math.sin(e));
  cam.position.copy(goal);
  cam.lookAt(p);
  const s = fol.m * fol.m * (3 - 2 * fol.m);             // ease in and out
  const turn = new THREE.Quaternion().setFromUnitVectors(from.clone().normalize(), goal.clone().normalize());
  const length = from.length() * (goal.length() / from.length()) ** s;
  cam.position.copy(from.normalize().applyQuaternion(new THREE.Quaternion().slerp(turn, s)).multiplyScalar(length));
  cam.quaternion.copy(turned.slerp(cam.quaternion, s));
}

function go(goal) {
  c.vaz = c.vel = 0;
  if (still.matches) { Object.assign(c, goal); c.goal = null; } else c.goal = goal;
  wake();
}

function face(i) {                                       // turn the globe until a satellite is on the near side
  const p = at(i, simNow());
  if (!p) return;
  const az = Math.atan2(-p.z, p.x) / DEG, lat = Math.asin(p.y / p.length()) / DEG, far = p.length() > 2;
  go({ az: near(c.az, az + (far ? 48 : 0)), el: far ? 26 : clamp(lat * 0.7, -50, 50),
    d: far ? distanceFor(ringWidth(26) * 0.47, Math.max(6.9, p.length())) : homeDistance() });
}

function follow(on) {
  const p = picked >= 0 && at(picked, simNow());
  if (on && !p) return;
  fol.on = on;
  if (on) {
    const far = p.length() > 2;
    Object.assign(fol, { a: 205, e: far ? 74 : 38, d: far ? 2.6 : 0.95 });
    fol.off.set(0, 0, 0);
    if (fol.m < 0.01) fol.p = null;
    face(picked);
  }
  if (still.matches) fol.m = on ? 1 : 0;
  heldUntil = 0;
  card.classList.toggle("hg-mini", on);
  card.scrollTop = 0;
  $("hg-follow").textContent = on ? "Stop following" : "Follow";
  $("hg-north").hidden = !on;
  layout();
}

// Pictures and detail -------------------------------------------------------------------------------------------------

const loader = new THREE.TextureLoader();
const picture = (file) => loader.loadAsync(here("tex/" + file)).then((t) => {
  t.colorSpace = THREE.NoColorSpace;
  t.wrapS = THREE.RepeatWrapping;
  t.anisotropy = Math.min(8, gl.capabilities.getMaxAnisotropy());
  return t;
});
async function pictures(size) {
  const [day, night] = await Promise.all([picture(`day-${size}.webp`), picture(`night-${size}.webp`)]);
  for (const [uniform, t] of [[earthLook.uDay, day], [earthLook.uNight, night]]) {
    if (uniform.value !== blank) uniform.value.dispose();
    uniform.value = t;
  }
  wake();
}

let sharp = false;
function sharpen() {                                     // the larger pictures, once the globe is drawn large enough to show them
  if (sharp || light || 2 * c.rpx * gl.getPixelRatio() < 1100 || gl.capabilities.maxTextureSize < 4096) return;
  if (navigator.connection?.saveData && options.detail !== "full") return;
  sharp = true;
  pictures("4k").catch(() => {});
}
function detail() {
  if (options.detail !== "auto") light = options.detail === "light";
  $("hg-detail-now").textContent = light
    ? "The globe is using light detail: fewer pixels, smaller Earth pictures and at most 30 frames a second."
    : "The globe is using full detail.";
  layout();
}

// Placing the satellites ------------------------------------------------------------------------------------------------

let worker = null, recs = null, busy = false, pass = null;

// How many milliseconds of page time one SGP4 pass covers on each side. At real speed that keeps a dot within 1 km of SGP4.
const half = () => (clock.rate >= 600 ? 600000 : clock.rate >= 60 ? 200000 : 150000);

// Seconds from the pass to a time. After a jump in time the limit holds the dots where they are until the next pass.
const since = (ms) => clamp((ms - pass.ms) / 1000, -900, 900);

function at(i, ms) {
  const p = pass && i >= 0 && carry(pass, i, since(ms));
  return p ? new THREE.Vector3(...p) : null;
}

function take(result) {
  busy = false;
  pass = result;
  for (const [name, values] of [["position", pass.pos], ["vel", pass.vel]]) {
    const a = dots.getAttribute(name);
    a.array.set(values);
    a.needsUpdate = true;
  }
  if (!points.visible) {
    points.visible = true;
    drawNavOrbits();
    drawLaunchOrbits();
    say();
  }
  if (picked >= 0) drawOrbit();
  wake();
}
function ask(ms) {
  if (busy || !rows.length) return;
  busy = true;
  if (worker) worker.postMessage({ ms });
  else if (recs) setTimeout(() => take(compute(recs, ms)), 0);
}
function refresh(ms) {                                   // ask ahead of time when the clock runs fast
  const H = half(), d = pass ? ms - pass.ms : Infinity;
  if (Math.abs(d) > H || (clock.rate > 1 && d > H / 2)) ask(ms + (clock.rate > 1 ? H * 0.9 : 0));
}

function startEngine() {
  const onPage = () => { worker = null; recs = rows.map(satrec); busy = false; ask(simNow()); };
  try {
    worker = new Worker(here("worker.js"), { type: "module" });
    worker.onerror = () => { if (!pass) onPage(); };
    worker.onmessage = (e) => { if (e.data.ready) { busy = false; ask(simNow()); } else take(e.data); };
    busy = true;
    worker.postMessage({ rows });
  } catch {
    onPage();
  }
}

// Orbits and the ground track --------------------------------------------------------------------------------------------

function ellipse(i, steps) {                             // the orbit through a satellite's place and velocity, as a closed line
  const j = i * 3, r = new THREE.Vector3().fromArray(pass.pos, j), v = new THREE.Vector3().fromArray(pass.vel, j);
  if (r.lengthSq() < 0.5) return null;
  const h = new THREE.Vector3().crossVectors(r, v);
  const ev = new THREE.Vector3().crossVectors(v, h).divideScalar(MU).sub(r.clone().normalize()), e = ev.length();
  const a = 1 / (2 / r.length() - v.lengthSq() / MU);
  const P = e > 1e-5 ? ev.normalize() : r.clone().normalize(), Q = h.normalize().cross(P), out = [];
  for (let k = 0; k <= steps; k++) {
    const E = k / steps * 2 * Math.PI;
    out.push(P.clone().multiplyScalar(a * (Math.cos(E) - e)).addScaledVector(Q, a * Math.sqrt(1 - e * e) * Math.sin(E)));
  }
  return out;
}
function drawOrbits(lines, list, steps) {                // list: [satellite, [red, green, blue]]
  const place = [], colour = [];
  for (const [i, rgb] of list) {
    const e = ellipse(i, steps);
    if (!e) continue;
    for (let k = 0; k < steps; k++) { place.push(e[k], e[k + 1]); colour.push(...rgb, ...rgb); }
  }
  lines.geometry.setFromPoints(place);
  lines.geometry.setAttribute("color", new THREE.Float32BufferAttribute(colour, 3));
}
function drawNavOrbits() {
  const list = [];
  rows.forEach((r, i) => { if (groupOf(r.kind) === "nav") list.push([i, colourOf(r.cc).toArray()]); });
  drawOrbits(navLines, list, 96);
}
function drawLaunchOrbits() {
  if (!newsDoc?.launch) return;
  const { norad, family_norads: family } = newsDoc.launch, has = (k) => byId.has(k);
  drawOrbits(launchLines, [...family.filter(has).map((k) => [byId.get(k), colourOf(rows[byId.get(k)].cc).toArray().map((v) => v * 0.75)]),
    ...[norad].filter(has).map((k) => [byId.get(k), [1, 1, 1]])], 200);
}

let trackAt = 0;
function drawTrack(ms) {                                 // the ground under one satellite, half an orbit each way, a day at most
  trackAt = ms;
  const rec = [satrec(rows[picked])], length = Math.min(DAY, DAY / rows[picked].n), line = [];
  for (let k = 0; k <= 240; k++) {
    const t = ms + (k / 240 - 0.5) * length, [x, y, z] = compute(rec, t).pos, g = gstime(new Date(t));
    if (x || y || z) line.push(new THREE.Vector3(x * Math.cos(g) - z * Math.sin(g), y, x * Math.sin(g) + z * Math.cos(g)).setLength(1.004));
  }
  track.visible = line.length > 1;
  if (track.visible) track.geometry.setFromPoints(line);
}
function drawOrbit() {
  const now = simNow();
  if (!track.visible || Math.abs(now - trackAt) > DAY / rows[picked].n / 8) drawTrack(now);
  const e = ellipse(picked, 256);
  if (e) orbit.geometry.setFromPoints(e);
  orbit.visible = !!e;
}

// Words -------------------------------------------------------------------------------------------------------------

const number = (x) => Math.round(x).toLocaleString("en-US");
const ORGANISATION = { "I-EU": "European Union", "I-ESA": "European Space Agency", "I-EUM": "EUMETSAT", "I-ARAB": "Arabsat",
  "I-INM": "Inmarsat", "I-RASC": "RASCOM (African states)", SU: "Soviet Union" };
let regions = null;
try { regions = new Intl.DisplayNames(["en"], { type: "region" }); } catch { /* the code is shown */ }
const owner = (cc) => (!cc ? "Not given in the catalog" : ORGANISATION[cc] || (/^[A-Z]{2}$/.test(cc) && regions?.of(cc)) || cc);
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
function day(iso) {                                      // GCAT gives a launch's UTC day, or only its month or year
  const [y, m, d] = (iso || "").split("-");
  return y ? [d && +d, m && MONTHS[m - 1], y].filter(Boolean).join(" ") + (d ? " (UTC)" : "") : "Not given";
}
const isNews = (n) => n.kind === "belt" || n.kind === "reentry" || n.kind === "launch";
const pick80 = (sorted, share) => sorted[Math.floor((sorted.length - 1) * share)];

function heights(group) {                                // the middle 80 percent of mean heights
  const all = rows.filter((r) => groupOf(r.kind) === group)
    .map((r) => Math.cbrt(398600.4418 / (r.n * 2 * Math.PI / 86400) ** 2) - RE).sort((a, b) => a - b);
  if (all.length < 10) return "";
  const step = pick80(all, 0.5) > 5000 ? 100 : 10, round = (x) => number(Math.round(x / step) * step);
  return ` Most of them are ${round(pick80(all, 0.1))} to ${round(pick80(all, 0.9))} km above the ground.`;
}

function setAges() {                                     // the ages in hours below which half and nine tenths of the sets lie
  const ages = rows.map((r) => (Date.now() - r.epoch) / 3600000).sort((a, b) => a - b);
  const words = (h) => (h < 72 ? `${Math.max(1, Math.round(h))} hours` : `${Math.round(h / 24)} days`);
  return { half: words(pick80(ages, 0.5)), most: words(pick80(ages, 0.9)) };
}

function say() {
  if (!pass) return;
  const count = (group) => number(counts[group] || 0), inNews = names.filter(isNews).length;
  const lines = {
    all: () => `The globe shows ${number(rows.length)} active satellites. Tap a dot to see what it is.`,
    launch: () => newsDoc.launch.caption,
    geo: () => `${count("geo")} satellites are in or near the ring 35,786 km up, where one orbit takes a day.`,
    nav: () => `${count("nav")} satellites belong to GPS, GLONASS, Galileo and BeiDou.${heights("nav")}`,
    star: () => `Starlink has ${count("star")} satellites.${heights("star")}`,
    big: () => `OneWeb, Kuiper, Guowang and Qianfan have ${count("big")} satellites.${heights("big")}`,
    leo: () => `${count("leo")} other satellites are in low orbits.${heights("leo")}`,
    news: () => `${inNews === 1 ? "One satellite is" : `${inNews} satellites are`} named in Orbit's news of ${stamp(Date.parse(newsDoc.at))}. `
      + "Choose a name to find it on the globe.",
  };
  $("hg-caption").textContent = lines[shown]();
  const read = Date.parse(satsDoc.read_at), days = (Date.now() - read) / DAY, age = setAges();
  $("hg-age").textContent = `Half of the element sets are less than ${age.half} old.`
    + (days > 3 ? ` The newest copy was read ${Math.floor(days)} days ago, so low satellites are drawn less accurately.` : "");
  $("hg-about-age").textContent = `Orbit read this copy of the element sets from CelesTrak at ${stamp(read)}. It reads a new copy `
    + `once a day. Half of the sets are now less than ${age.half} old, and nine in ten are less than ${age.most} old.`;
  $("hg-about-news").textContent = `The yellow names are satellites from Orbit's lead and its list of moves in the geostationary `
    + `belt, as they stood at ${stamp(Date.parse(newsDoc.at))}. The white names are the two crewed space stations.`;
}

let dragging = false;
function tick() {
  if (Math.abs(simNow() - Date.now()) > DAY && clock.rate > 1) setClock(Date.now() + DAY, 0);
  const t = simNow(), live = isLive(), off = Math.round((t - Date.now()) / 60000), m = Math.abs(off);
  $("hg-time").textContent = `Positions for ${stamp(t, true)}`;
  const speed = clock.rate === 0 ? "paused" : clock.rate === 1 ? "at real speed" : `running ${clock.rate} times faster than real time`;
  const gap = m < 1 ? "" : ` It is ${m >= 60 ? `${Math.floor(m / 60)} h ` : ""}${m % 60} min ${off > 0 ? "ahead of" : "behind"} now.`;
  $("hg-live").textContent = live ? "The clock is live and at real speed." : `The clock is not live. It is ${speed}.${gap}`;
  $("hg-live").classList.toggle("hg-is-live", live);
  for (const b of $("hg-rates").children) b.setAttribute("aria-pressed", b.dataset.rate === "live" ? live : !live && +b.dataset.rate === clock.rate);
  if (!dragging) $("hg-slide").value = clamp(off, -1440, 1440);
  if (picked >= 0) height(t);
}

// Names on the globe, the card and picking -----------------------------------------------------------------------------

const tags = [];
let ringTag = null;
function buildTags() {
  $("hg-labels").replaceChildren();
  tags.length = 0;
  for (const n of [...names].sort((a, b) => (a.kind === "mark") - (b.kind === "mark"))) {
    const e = make("button", n.label, n.kind === "mark" ? "hg-mark" : ""), line = make("i");
    e.type = "button";
    e.addEventListener("click", (event) => { if (!event.detail) pick(n.i); });   // the keyboard; a touch or the mouse goes through tap()
    $("hg-labels").append(line, e);
    tags.push({ n, e, line, w: 0 });
  }
  ringTag = make("span", "Geostationary ring");
  $("hg-labels").append(ringTag);
  for (const t of tags) t.w = t.e.offsetWidth;
  $("hg-names").replaceChildren(...names.filter(isNews).map((n) => {
    const b = make("button", n.label);
    b.type = "button";
    b.addEventListener("click", () => { pick(n.i); if (!fol.on) face(n.i); });
    return b;
  }));
}

function behindEarth(p) {
  const o = cam.position, d = p.clone().sub(o), t = clamp(-o.dot(d) / d.lengthSq(), 0, 1);
  return t < 1 && o.clone().addScaledVector(d, t).lengthSq() < 0.995;
}
function onScreenAt(p) {
  const q = p.clone().project(cam);
  return q.z > 1 || q.z < -1 ? null : { x: (q.x + 1) / 2 * c.w, y: (1 - q.y) / 2 * c.h };
}
const overlap = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];

function wantsName(n) {
  if (n.i === picked) return true;
  if (n.kind === "family") return shown === "launch";
  if (n.kind === "launch") return shown !== "nav";
  if (n.kind === "belt") return shown !== "nav" && shown !== "launch";
  return shown === "news" || (c.r < 14 && shown !== "launch");
}

function drawNames(ms) {
  const taken = [...boxes];
  const top = c.w < WIDE ? $("hg-head").offsetHeight - 22 : 8, bottom = c.h - Math.max(4, floor - 14);
  const put = (e, x, y) => { e.style.transform = `translate(${Math.round(x)}px,${Math.round(y)}px)`; e.style.visibility = "visible"; };
  for (const { n, e, line, w } of tags) {
    line.style.visibility = "hidden";
    const p = options.names && wantsName(n) && look.uShow.value[groups[n.i]] > 0.5 && at(n.i, ms);
    const s = p && !behindEarth(p) && onScreenAt(p);
    let placed = false;
    if (s && s.x > 0 && s.x < c.w && s.y > top && s.y < bottom) {
      // Beside the dot first, then above and below it, then further away with a line to the dot.
      for (const [dx, dy] of [[11, -14], [-11 - w, -14], [-w / 2, -42], [-w / 2, 13], [14, 18], [-14 - w, 18], [14, -46],
        [-14 - w, -46], [14, 48], [-14 - w, 48], [24, -78], [-24 - w, -78]]) {
        const x = s.x + dx, y = s.y + dy, box = [x - 4, y - 2, x + w + 4, y + 30];
        if (x < 4 || x + w > c.w - 4 || y < top || y + 28 > bottom || taken.some((b) => overlap(box, b))) continue;
        taken.push(box);
        put(e, x, y);
        placed = true;
        if (Math.abs(dy) > 16) {
          const ex = clamp(s.x, x + 14, x + w - 14), ey = dy < 0 ? y + 28 : y;
          line.style.width = Math.hypot(ex - s.x, ey - s.y) + "px";
          line.style.transform = `translate(${s.x}px,${s.y}px) rotate(${Math.atan2(ey - s.y, ex - s.x)}rad)`;
          line.style.visibility = "visible";
        }
        break;
      }
    }
    if (!placed) e.style.visibility = "hidden";
  }
  if (ringTag) {
    const a = (c.az + 18) * DEG, wanted = c.r > 14 && shown !== "geo" && shown !== "launch" && options.names;
    const s = wanted && onScreenAt(new THREE.Vector3(GEO * Math.cos(a), 0, -GEO * Math.sin(a)));
    const box = s && [s.x - 60, s.y + 34, s.x + 66, s.y + 56];
    if (box && box[0] > 0 && box[2] < c.w && box[3] < bottom && !taken.some((b) => overlap(box, b))) put(ringTag, box[0], box[1]);
    else ringTag.style.visibility = "hidden";
  }
  const p = picked >= 0 && at(picked, ms), s = p && !behindEarth(p) && onScreenAt(p);
  $("hg-ring").hidden = !s;
  if (s) $("hg-ring").style.transform = `translate(${s.x}px,${s.y}px)`;
}

let heightCell = null;
function height(ms) {
  if (!heightCell || !pass) return;
  const p = at(picked, ms);
  if (!p) { heightCell.textContent = "It isn't drawn at this time"; return; }
  const r = p.length(), sinLat = p.y / r, ground = RE * (1 - sinLat * sinLat / 298.257);
  heightCell.textContent = `${number(r * RE - ground)} km above the ground`;
}

function kindOf(r) {
  const own = CONSTELLATION[r.kind];
  return own ? `${own[1]}, ${own[0] === "nav" ? "navigation" : "low orbit"}` : ORBITS[r.kind] || "Very high orbit";
}

function pick(i) {
  const now = simNow();
  if (i < 0 && fol.on) follow(false);
  if (i >= 0 && fol.on && fol.p && at(i, now)) fol.off.copy(fol.p.clone().add(fol.off).sub(at(i, now)));
  picked = i;
  stage.classList.toggle("hg-picked", i >= 0);
  orbit.visible = track.visible = false;
  if (i < 0) { card.hidden = true; layout(); return; }
  const r = rows[i], n = names.find((x) => x.i === i);
  $("hg-card-name").textContent = r.name;
  const facts = [["Owner", owner(r.cc)], ["Height", ""], ["Kind", kindOf(r)],
    ["Launched", day(r.launch)], ["Element set", stamp(r.epoch)]];
  $("hg-card-facts").replaceChildren(...facts.flatMap(([k, v]) => {
    const dd = make("dd", v);
    if (k === "Height") heightCell = dd;
    return [make("dt", k), dd];
  }));
  $("hg-card-news").textContent = n ? sentence(n) : "";
  $("hg-card-link").href = `object.html?n=${r.norad}`;
  card.hidden = false;
  card.scrollTop = 0;
  $("hg-follow").disabled = !at(i, now);
  if (pass) { drawOrbit(); height(now); }
  layout();
}

function tap(x, y, finger) {                             // the drawn satellite closest to a touch, with some favour for large dots
  if (!pass) return;
  const ms = simNow(), reach = finger ? 24 : 13, m = new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
  let best = -1, score = Infinity;
  for (let i = 0; i < rows.length; i++) {
    const g = groups[i];
    if (look.uShow.value[g] < 0.12) continue;
    const p = at(i, ms);
    if (!p) continue;
    const q = p.clone().applyMatrix4(m);
    if (q.z > 1 || q.z < -1) continue;
    const d = Math.hypot((q.x + 1) / 2 * c.w - x, (1 - q.y) / 2 * c.h - y), s = d - (g > 5 ? 10 : g === 3 || g === 4 ? 5 : 0);
    if (d < reach && s < score && !behindEarth(p)) { best = i; score = s; }
  }
  pick(best);
}

// Views and full screen -------------------------------------------------------------------------------------------------

function show(v) {
  shown = v;
  for (const b of $("hg-layers").children) b.setAttribute("aria-pressed", b.dataset.view === v);
  $("hg-names").hidden = v !== "news";
  navLines.visible = v === "nav";
  launchLines.visible = v === "launch";
  if (picked >= 0) pick(-1);
  say();
  layout();
  go({ az: c.az, el: VIEWS[v].el ?? 16, d: viewDistance(v) });
}
const reset = () => { show("all"); heldUntil = 0; };

function buildViews() {
  const launch = newsDoc.launch;
  if (launch && byId.has(launch.norad)) {
    const members = [launch.norad, ...launch.family_norads].filter((k) => byId.has(k)).map((k) => rows[byId.get(k)]);
    const top = Math.max(...members.map((r) => Math.cbrt(398600.4418 / (r.n * 2 * Math.PI / 86400) ** 2) * (1 + r.e))) / RE;
    Object.assign(VIEWS.launch, { name: `${launch.name} launch`, reach: top * 0.9 });
  } else delete VIEWS.launch;
  if (!names.some(isNews)) delete VIEWS.news;
  $("hg-layers").replaceChildren(...Object.entries(VIEWS).map(([key, v]) => {
    const b = make("button", v.name);
    b.type = "button";
    b.dataset.view = key;
    b.setAttribute("aria-pressed", key === shown);
    b.addEventListener("click", () => {
      show(key);
      const row = $("hg-layers");
      row.scrollTo({ left: b.offsetLeft - (row.clientWidth - b.offsetWidth) / 2, behavior: still.matches ? "auto" : "smooth" });
    });
    return b;
  }));
}

const fenced = [];
function setFull(on) {
  if (on === full) return;
  full = on;
  stage.classList.toggle("hg-full", on);
  document.documentElement.classList.toggle("hg-lock", on);
  $("hg-open").hidden = on;
  $("hg-close").hidden = !on;
  if (on) {                                             // nothing behind the full window can be reached with the keyboard
    for (let e = stage; e !== document.body; e = e.parentElement) {
      for (const s of e.parentElement.children) if (s !== e && !s.inert) { s.inert = true; fenced.push(s); }
    }
    canvas.focus({ preventScroll: true });
  } else {
    for (const s of fenced.splice(0)) s.inert = false;
    $("hg-open").focus({ preventScroll: true });
  }
  const home = !c.goal && Math.abs(c.d / homeDistance() - 1) < 0.02;
  layout();
  if (home) go({ az: c.az, el: c.el, d: viewDistance(shown) });
}

// Input -------------------------------------------------------------------------------------------------------------

const hold = () => { heldUntil = performance.now() + 5000; c.goal = null; wake(); };
function zoom(k) {
  if (fol.on) fol.d = clamp(fol.d * k, 0.12, 8);
  else c.d = clamp(1 + (c.d - 1) * k, 2.1, 60);
}
function turn(x, y) {                                    // degrees of view, sideways and up or down
  if (fol.on) { fol.a -= x; fol.e = clamp(fol.e + y, -12, 89); } else { c.az += x; c.el = clamp(c.el + y, -85, 85); }
}

// The scene takes every touch, names included, so a drag can start on a name. In the page the browser keeps upright swipes
// for scrolling (touch-action: pan-y in homeglobe.css) and ends ours with a pointercancel.
const down = new Map();
let downOn = null, moved = 0, across = 0, turning = false, pinch = 0, lastMove = 0, tapAt = 0, tapX = 0, tapY = 0;
const slop = (e) => (e.pointerType === "mouse" ? 5 : 10);
touch.addEventListener("pointerdown", (e) => {
  if (e.button) return;
  downOn = e.target;
  touch.setPointerCapture(e.pointerId);
  if (!down.size) { moved = across = 0; turning = false; }
  down.set(e.pointerId, [e.clientX, e.clientY]);
  c.vaz = c.vel = pinch = 0;
  hold();
});
touch.addEventListener("pointermove", (e) => {
  const from = down.get(e.pointerId);
  if (!from) return;
  const dx = e.clientX - from[0], dy = e.clientY - from[1];
  down.set(e.pointerId, [e.clientX, e.clientY]);
  moved += Math.abs(dx) + Math.abs(dy);
  across += Math.abs(dx);
  // A finger has to start sideways, because an upright swipe is the page's. Once the globe turns, any direction moves it.
  turning ||= moved > slop(e) && (full || e.pointerType === "mouse" || across > moved / 2);
  const k = Math.min(0.45, 1 / c.rpx / DEG);             // the ground under the finger keeps up with it
  if (down.size === 2) {                                 // two fingers pinch, and tilt when they move up or down together
    const [a, b] = [...down.values()], gap = Math.max(10, Math.hypot(a[0] - b[0], a[1] - b[1]));
    if (pinch) zoom(pinch / gap);
    pinch = gap;
    moved = 99;
    turn(0, dy / 2 * (fol.on ? 0.4 : k));
  } else if (turning && fol.on) {
    turn(-dx * 0.4, dy * 0.4);
  } else if (turning) {
    const t = performance.now(), dt = clamp((t - lastMove) / 1000, 0.004, 0.1);
    lastMove = t;
    turn(-dx * k, dy * k);
    c.vaz = c.vaz * 0.6 - dx * k / dt * 0.4;
    c.vel = c.vel * 0.6 + dy * k / dt * 0.4;
  }
  hold();
});
function lift(e) {
  if (!down.delete(e.pointerId)) return;
  if (performance.now() - lastMove > 70 || still.matches || e.type === "pointercancel") c.vaz = c.vel = 0;
  if (e.type === "pointerup" && moved <= slop(e) && !down.size) {
    const now = performance.now(), twice = now - tapAt < 420 && Math.hypot(e.clientX - tapX, e.clientY - tapY) < 30;
    tapAt = twice ? 0 : now;
    tapX = e.clientX;
    tapY = e.clientY;
    const tag = tags.find((t) => t.e === downOn), box = view.getBoundingClientRect();
    if (twice) setTimeout(reset, 0);                     // after this handler, whose hold() would cancel the move home
    else if (tag) pick(tag.n.i);
    else tap(e.clientX - box.left, e.clientY - box.top, e.pointerType !== "mouse");
  }
  pinch = 0;
  hold();
}
touch.addEventListener("pointerup", lift);
touch.addEventListener("pointercancel", lift);
card.addEventListener("pointerdown", (e) => {            // the first tap can open the card under the finger: the second still counts
  if (performance.now() - tapAt > 420 || Math.hypot(e.clientX - tapX, e.clientY - tapY) > 30) return;
  tapAt = 0;
  setTimeout(reset, 0);
});
touch.addEventListener("touchmove", (e) => { if (e.touches.length === 2 && e.cancelable) e.preventDefault(); }, { passive: false });
touch.addEventListener("wheel", (e) => {                 // a plain wheel scrolls the page; Ctrl and the wheel, or a trackpad pinch, zooms
  if (!full && !e.ctrlKey) return;
  e.preventDefault();
  zoom(Math.exp(clamp(e.deltaY, -120, 120) * (e.ctrlKey && Math.abs(e.deltaY) < 40 ? 0.01 : 0.0016)));
  hold();
}, { passive: false });
canvas.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const step = { ArrowLeft: [-6, 0], ArrowRight: [6, 0], ArrowUp: [0, 6], ArrowDown: [0, -6] }[e.key];
  if (step) turn(...step);
  else if (e.key === "+" || e.key === "=") zoom(0.85);
  else if (e.key === "-") zoom(1.18);
  else if (e.key === "Escape" && !full) pick(-1);
  else return;
  e.preventDefault();
  hold();
});
addEventListener("keydown", (e) => { if (e.key === "Escape" && full && !document.querySelector("dialog[open]")) setFull(false); });

const press = (id, action) => $(id).addEventListener("click", action);
press("hg-in", () => { zoom(0.8); hold(); });
press("hg-out", () => { zoom(1.25); hold(); });
press("hg-open", () => setFull(true));
press("hg-close", () => setFull(false));
press("hg-card-x", () => { pick(-1); canvas.focus({ preventScroll: true }); });
press("hg-follow", () => follow(!fol.on));
press("hg-north", () => { fol.a = near(fol.a, 180); fol.e = 89; heldUntil = performance.now() + 15000; wake(); });
const spinWords = () => { $("hg-spin").textContent = spin ? "Stop spin" : "Start spin"; };
press("hg-spin", () => {
  spin = !spin;
  heldUntil = 0;
  if (spin && picked >= 0 && !fol.on) pick(-1);
  spinWords();
  wake();
});
still.addEventListener("change", () => { spin = !still.matches; spinWords(); wake(); });

press("hg-clock", () => {
  const box = $("hg-times");
  box.hidden = !box.hidden;
  $("hg-clock").setAttribute("aria-expanded", !box.hidden);
  layout();
});
for (const [rate, text, spoken] of [["live", "Live", "Go back to the live time"], ["0", "Pause", "Pause the clock"], ["1", "1×", "Real speed"],
  ["10", "10×"], ["60", "60×"], ["600", "600×"]]) {
  const b = make("button", text);
  b.type = "button";
  b.dataset.rate = rate;
  b.setAttribute("aria-label", spoken || `${rate} times faster than real time`);
  b.addEventListener("click", () => {
    if (rate === "live") setClock(Date.now(), 1); else setClock(simNow(), +rate);
    tick();
    wake();
  });
  $("hg-rates").append(b);
}
$("hg-slide").addEventListener("input", (e) => {
  dragging = true;
  setClock(Date.now() + e.target.value * 60000, clock.rate > 1 ? 0 : clock.rate);
  tick();
  wake();
});
$("hg-slide").addEventListener("change", () => { dragging = false; tick(); });

for (const [button, dialog] of [["hg-set", "hg-options"], ["hg-info", "hg-about"]]) {
  press(button, () => $(dialog).showModal());
  $(dialog).addEventListener("click", (e) => { if (e.target === $(dialog) || e.target.classList.contains("hg-done")) $(dialog).close(); });
}
$("hg-detail").value = options.detail;
$("hg-detail").addEventListener("change", (e) => { store.set("detail", options.detail = e.target.value); slow.length = 0; detail(); });
$("hg-show-names").checked = options.names;
$("hg-show-names").addEventListener("change", (e) => { store.set("names", options.names = e.target.checked); wake(); });
$("hg-show-fps").checked = options.fps;
$("hg-fps").hidden = !options.fps;
$("hg-show-fps").addEventListener("change", (e) => { store.set("fps", options.fps = e.target.checked); $("hg-fps").hidden = !options.fps; });

// Frames ------------------------------------------------------------------------------------------------------------

let raf = 0, previous = 0, drawn = 0, awake = 0, inSight = true, frames = 0, secondAt = 0;
const slow = [], perf = { gap: [], cpu: [] };
const running = () => inSight && !document.hidden;
const spinning = (t) => spin && t > heldUntil && (picked < 0 || fol.on) && !down.size && !c.goal && !document.querySelector("dialog[open]");
const moving = (t) => spinning(t) || c.goal || (fol.on ? fol.m < 0.999 || clock.rate > 0 : fol.m > 0.001) || down.size
  || Math.abs(c.vaz) + Math.abs(c.vel) > 0.5 || clock.rate > 1 || t < awake;

function wake() {
  awake = performance.now() + 700;
  if (!raf && running()) { previous = 0; raf = requestAnimationFrame(frame); }
}

function moveCamera(dt, t) {
  const settle = 1 - Math.exp(-dt * 6);
  for (const k of ["cx", "cy", "F"]) c[k] += (to[k] - c[k]) * settle;
  if (c.goal) {
    const k = 1 - Math.exp(-dt * 3.4), g = c.goal;
    c.az += (g.az - c.az) * k;
    c.el += (g.el - c.el) * k;
    c.d *= (g.d / c.d) ** k;
    if (Math.abs(g.az - c.az) + Math.abs(g.el - c.el) < 0.15 && Math.abs(g.d / c.d - 1) < 0.003) c.goal = null;
  } else if (!down.size) {                               // the globe runs on after a flick and slows down
    c.az += c.vaz * dt;
    c.el = clamp(c.el + c.vel * dt, -85, 85);
    const k = Math.exp(-dt * 3);
    c.vaz *= k;
    c.vel *= k;
    if (Math.abs(c.vaz) + Math.abs(c.vel) < 0.5) c.vaz = c.vel = 0;
  }
  spinNow += ((spinning(t) ? SPIN : 0) - spinNow) * Math.min(1, dt * 2.5);
  if (Math.abs(spinNow) < 0.01) spinNow = 0;
  if (fol.on) fol.a += spinNow * 2 * dt; else c.az -= spinNow * dt;
}

function moveFollow(dt, ms) {
  const p = fol.on && at(picked, ms);
  if (fol.on && pass && !p) follow(false);               // it left the sky, for example at its predicted reentry
  if (p) fol.p = p;
  fol.m += ((fol.on ? 1 : 0) - fol.m) * (still.matches ? 1 : 1 - Math.exp(-dt * 2.6));
  if (fol.m < 0.002 && !fol.on) fol.m = 0;
  fol.off.multiplyScalar(Math.exp(-dt * 4));
}

function lightGroups(dt) {
  const on = VIEWS[shown].on, k = still.matches ? 1 : 1 - Math.exp(-dt * 6);
  for (let i = 0; i < 9; i++) {
    const bright = !on ? BRIGHT[i] : on.includes(i) || i === 6 ? 1 : i === 7 ? (c.r > 14 ? 0.12 : 1) : i < 3 ? 0.07 : 0.16;
    const size = on?.includes(i) ? (i === 8 ? 2.6 : 1.35) : 1;
    look.uShow.value[i] += (bright - look.uShow.value[i]) * k;
    look.uSize.value[i] += (size - look.uSize.value[i]) * k;
  }
  ring.material.opacity = (shown === "geo" || shown === "news" ? 0.4 : 0.22) * clamp((c.r - 6) / 6, 0, 1);
}

function frame(t) {
  raf = 0;
  if (!running()) return;
  raf = requestAnimationFrame(frame);
  const live = moving(t);
  if (t - drawn < (live ? (light ? 31 : 0) : 480)) return;   // when nothing moves, two frames a second are enough
  const gap = previous ? t - previous : 16, dt = Math.min(gap, 100) / 1000, began = performance.now(), ms = simNow();
  previous = drawn = t;
  moveCamera(dt, t);
  refresh(ms);
  sunAt(ms);
  earth.rotation.y = gstime(new Date(ms));
  if (pass) look.uDt.value = since(ms);
  moveFollow(dt, ms);
  lightGroups(dt);
  placeCamera();
  gl.render(scene, cam);
  drawNames(ms);
  frames++;
  if (t - secondAt > 990) {
    if (options.fps) $("hg-fps").textContent = `${Math.round(frames * 1000 / (t - secondAt))} frames a second`;
    frames = 0;
    secondAt = t;
    tick();
    sharpen();
  }
  if (live && gap < 1000) measure(gap, performance.now() - began);
}

function measure(gap, cpu) {                             // sixty slow frames in a row switch automatic detail to light
  perf.gap.push(gap);
  perf.cpu.push(cpu);
  if (perf.gap.length > 600) { perf.gap.shift(); perf.cpu.shift(); }
  if (options.detail !== "auto" || light || !pass) return;
  slow.push(gap);
  if (slow.length < 60) return;
  const middle = slow.sort((a, b) => a - b)[30];
  slow.length = 0;
  if (middle > 42) { light = true; detail(); }
}

// Start -------------------------------------------------------------------------------------------------------------

async function satellites() {
  const caption = $("hg-caption");
  caption.textContent = "The satellites are loading.";
  [satsDoc, newsDoc] = await Promise.all([getJson("data/globe-sats.json"), news()]);
  const now = Date.now();
  rows = unpack(satsDoc).filter((r) => !r.until || now < r.until);          // past its predicted reentry: no longer drawn
  const have = new Set(rows.map((r) => r.norad));
  names = newsDoc.names.filter((n) => have.has(n.norad)).map((n) => ({ ...n }));
  const special = new Map(names.map((n) => [n.norad, n]));
  const groupFor = (r) => {
    const n = special.get(r.norad);
    return GROUP[n ? (isNews(n) ? "news" : n.kind) : groupOf(r.kind)];
  };
  rows.sort((a, b) => groupFor(a).index - groupFor(b).index);                 // drawn in this order, so the named ones end on top
  const n = rows.length, colour = new Float32Array(n * 3), size = new Float32Array(n);
  groups = new Float32Array(n);
  rows.forEach((r, i) => {
    const g = groupFor(r), key = groupOf(r.kind);
    byId.set(r.norad, i);
    counts[key] = (counts[key] || 0) + 1;
    colour.set(colourOf(r.cc).toArray(), i * 3);
    groups[i] = g.index;
    size[i] = g.size;
    if (special.has(r.norad)) special.get(r.norad).i = i;
  });
  const changing = (k) => new THREE.BufferAttribute(new Float32Array(n * k), k).setUsage(THREE.DynamicDrawUsage);
  dots.setAttribute("position", changing(3));
  dots.setAttribute("vel", changing(3));
  dots.setAttribute("col", new THREE.BufferAttribute(colour, 3));
  dots.setAttribute("layer", new THREE.BufferAttribute(groups, 1));
  dots.setAttribute("base", new THREE.BufferAttribute(size, 1));
  caption.textContent = "The places of the satellites are being computed.";
  buildTags();
  buildViews();
  startEngine();
}

export async function run() {
  new IntersectionObserver((seen) => { inSight = seen.at(-1).isIntersecting; slow.length = 0; wake(); }).observe(view);
  document.addEventListener("visibilitychange", () => { slow.length = 0; wake(); });
  const resized = new ResizeObserver(() => {
    const settled = !c.goal && Math.abs(c.d / viewDistance(shown) - 1) < 0.02;
    layout();
    if (settled) go({ az: c.az, el: c.el, d: viewDistance(shown) });
  });
  for (const e of [view, dock, $("hg-head")]) resized.observe(e);
  window.TicTime.onChange(() => { tick(); say(); if (picked >= 0) pick(picked); });

  stage.classList.add("hg-on");
  spinWords();
  sunAt(simNow());
  c.az = Math.atan2(-sun.z, sun.x) / DEG + 68;           // open on the day side, with the line between day and night in view
  layout();
  c.d = homeDistance();
  tick();
  setInterval(() => { if (running()) tick(); }, 1000);
  wake();
  stars().catch(() => {});
  window.__orbitGlobe = { c, fol, options, perf, clock, pick, show, at, byId, onScreenAt, simNow, setFull, gl,
    get pass() { return pass; }, get rows() { return rows; }, get light() { return light; }, get full() { return full; }, get names() { return names; } };
  const seen = pictures("2k").catch(() => { $("hg-note").textContent = "The pictures of Earth could not be loaded, so the globe is plain blue."; });
  try {
    await satellites();
  } catch (e) {
    console.error(e);
    $("hg-caption").textContent = "The satellite file could not be loaded, so the globe shows Earth without satellites.";
  }
  await seen;
  detail();
}
