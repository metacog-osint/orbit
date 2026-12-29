// Starts the globe at the top of the home page once it is on screen, says so when it can't, and takes a link that carries
// one of the satellite map's settings to that map.
import { $, nameList } from "./names.js";

const stage = $("hg");

export function fail(text) {
  if (stage.classList.contains("hg-full")) $("hg-close").click();
  stage.classList.add("hg-off");
  $("hg-time").textContent = text;
}

function canDraw() {
  try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; }
}

async function start() {
  if (!canDraw()) {
    fail("This browser can't start 3D graphics, so the globe isn't drawn. The rest of the page works without it.");
    return;
  }
  try {
    await (await import("./app.js")).run();
  } catch (e) {
    console.error(e);
    fail("The globe could not be loaded, so it isn't drawn. The rest of the page works without it.");
  }
}

new IntersectionObserver((seen, io) => {
  if (!seen.some((s) => s.isIntersecting)) return;
  io.disconnect();
  start();
}).observe(stage);
nameList();

// satmap.js reads these from the address. Scrolling to the map starts it. The scroll is repeated once the page has loaded,
// because the cards above the map grow as their data arrives.
const MAP_KEYS = ["own", "cls", "con", "obj", "nostar", "new", "marked", "cc", "from", "to", "view", "track", "lines", "labels", "n"];
const query = new URLSearchParams(location.search);
if ((!location.hash || location.hash === "#sat-map") && MAP_KEYS.some((k) => query.has(k))) {
  const map = $("sat-map");
  let moved = false;
  const show = () => { if (!moved) map.scrollIntoView(); };
  for (const type of ["wheel", "touchstart", "pointerdown", "keydown"]) addEventListener(type, () => { moved = true; }, { once: true, passive: true });
  show();
  $("sm-load")?.click();
  const grow = new ResizeObserver(show);
  grow.observe($("home-grid"));
  setTimeout(() => grow.disconnect(), 6000);
}
