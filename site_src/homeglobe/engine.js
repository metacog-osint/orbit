// Places satellites with SGP4 (satellite.js) from their public element sets. worker.js runs this for the home page's globe,
// and app.js runs it on the page when a worker can't start. Lengths are Earth radii; times are milliseconds.
import { json2satrec } from "../vendor/satellite.js/io.js";
import { propagate, gstime } from "../vendor/satellite.js/propagation.js";
export { gstime };

export const RE = 6378.137;                 // km, Earth's equatorial radius: the unit of every length on the globe
export const MU = 398600.4418 / RE ** 3;    // Earth's gravity in Earth radii cubed per second squared

// The satellite file holds columns (orbit/globedata.py). One object per satellite is easier to read from here on.
export function unpack(doc) {
  const zero = Date.parse(doc.epoch0);
  const col = Object.fromEntries(doc.cols.map((name, k) => [name, doc.data[k]]));
  return col.norad.map((norad, i) => {
    const row = { norad, until: Date.parse(doc.until[norad]) || null };
    for (const name of doc.cols) row[name] = col[name][i];
    row.epoch = zero + row.t * 10;
    return row;
  });
}

export function satrec(row) {
  try {
    const rec = json2satrec({ NORAD_CAT_ID: row.norad, EPOCH: new Date(row.epoch).toISOString(), MEAN_MOTION: row.n,
      ECCENTRICITY: row.e, INCLINATION: row.i, RA_OF_ASC_NODE: row.raan, ARG_OF_PERICENTER: row.argp, MEAN_ANOMALY: row.ma,
      BSTAR: row.bstar || 0, MEAN_MOTION_DOT: 0, MEAN_MOTION_DDOT: 0 });
    if (row.until) rec.until = row.until;
    return rec;
  } catch {
    return null;
  }
}

// Position and velocity of every satellite at one time, in an inertial frame with Y along Earth's axis. A satellite that is
// past its predicted reentry, or whose set SGP4 refuses, gets zeros, and the globe doesn't draw it.
export function compute(recs, ms) {
  const date = new Date(ms), n = recs.length;
  const pos = new Float32Array(n * 3), vel = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const rec = recs[i];
    if (!rec || rec.until < ms) continue;
    const s = propagate(rec, date), p = s && s.position, v = s && s.velocity;
    if (!p || !v || !(p.x * p.x + p.y * p.y + p.z * p.z > (RE + 80) ** 2)) continue;
    pos[i * 3] = p.x / RE; pos[i * 3 + 1] = p.z / RE; pos[i * 3 + 2] = -p.y / RE;
    vel[i * 3] = v.x / RE; vel[i * 3 + 1] = v.z / RE; vel[i * 3 + 2] = -v.y / RE;
  }
  return { ms, pos, vel };
}

// Carries satellite i along its orbit for t seconds from an SGP4 pass, by the f and g series. The vertex shader in
// shaders.js does the same sum. Returns [x, y, z], or null for a satellite the pass did not place.
export function carry(pass, i, t) {
  const P = pass.pos, V = pass.vel, j = i * 3, x = P[j], y = P[j + 1], z = P[j + 2], r2 = x * x + y * y + z * z;
  if (r2 < 0.5) return null;
  const vx = V[j], vy = V[j + 1], vz = V[j + 2], r = Math.sqrt(r2), t2 = t * t;
  const u = MU / (r2 * r), p = (x * vx + y * vy + z * vz) / r2, q = (vx * vx + vy * vy + vz * vz) / r2 - u;
  const f = 1 - u * t2 / 2 + u * p * t2 * t / 2 + u * (3 * q - 15 * p * p + u) * t2 * t2 / 24;
  const g = t - u * t2 * t / 6 + u * p * t2 * t2 / 4;
  return [x * f + vx * g, y * f + vy * g, z * f + vz * g];
}

// The longitude (degrees east) under a place in the inertial frame.
export function longitude([x, , z], ms) {
  const lon = (Math.atan2(-z, x) - gstime(new Date(ms))) * 180 / Math.PI;
  return ((lon % 360) + 540) % 360 - 180;
}
