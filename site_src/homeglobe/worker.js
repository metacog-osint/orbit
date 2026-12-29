// Runs SGP4 for every satellite away from the page, so the globe doesn't stutter. It gets the rows once, then a time per pass.
import { satrec, compute } from "./engine.js";

let recs = null;
onmessage = (e) => {
  if (e.data.rows) {
    recs = e.data.rows.map(satrec);
    postMessage({ ready: true });
    return;
  }
  const t0 = performance.now(), pass = compute(recs, e.data.ms);
  pass.took = performance.now() - t0;
  postMessage(pass, [pass.pos.buffer, pass.vel.buffer]);
};
