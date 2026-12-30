/* Orbit's object page (orbit-2.20, 18 Nov 2026; design in the private planning notes).
   object.html?n=<NORAD number> or ?j=<GCAT JCAT id>. Reads the TIC satellite catalog's shard for the object
   (data/catalog/, unpacked by the update run from release `catalog`) and its rules note, plus Orbit's own snapshot
   and daily archive. Every value names its source; sources that disagree are shown side by side and never merged.
   Times are stored UTC and shown in the viewer's zone (tic-time.js). No inline scripts (CSP). */
(function () {
  "use strict";
  var T = window.TicTime;
  var q = new URLSearchParams(location.search);
  var KEY = (q.get("n") || q.get("j") || "").trim().toUpperCase().replace(/^S0*(?=\d)/, "").replace(/^0+(?=\d)/, "");
  var NUMBERED = /^\d+$/.test(KEY);
  var shard = null, rules = null, man = null, snap = null, arc = null, obj = null, movers = null, itu = null, unreg = null;
  var nbrs = null, sso = null, fleet = null, hist = null;   // hist: the newest set of the element-set history (objhist.js)
  var BLACKOUT = "https://blackout.theintelligence.company";

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function fmt(iso) { return !iso ? "" : T ? T.format(iso, {}) : iso.replace("T", " "); }
  /* A date as the source gives it (a day, no time): written with its year and never moved to another time zone. */
  var DATE = null;
  try { DATE = new Intl.DateTimeFormat(undefined, { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" }); } catch (e) { DATE = null; }
  function day(d) {
    if (!d) return "";
    var s = String(d).slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return String(d);
    return DATE ? DATE.format(new Date(s + "T12:00:00Z")) : s;
  }
  function num(x, dp) { return x == null ? "–" : Number(x).toLocaleString(undefined, { maximumFractionDigits: dp == null ? 0 : dp }); }
  var REGION = null;
  try { REGION = new Intl.DisplayNames(["en"], { type: "region" }); } catch (e) { REGION = null; }
  function country(cc) { try { return (cc && cc.length === 2 && REGION && REGION.of(cc)) || cc; } catch (e) { return cc; } }
  function link(text, href, ext) { var a = el("a", "", text); a.href = href; if (ext) a.rel = "noopener"; return a; }
  function objHref(key) { return "object.html?" + (/^\d+$/.test(String(key)) ? "n=" : "j=") + encodeURIComponent(key); }
  function table(head, rows) {
    var t = el("table"), th = el("thead"), tr = el("tr");
    head.forEach(function (h) {
      var c = el("th", "", Array.isArray(h) ? h[0] : h);
      if (Array.isArray(h)) c.title = h[1];
      tr.appendChild(c);
    });
    head = head.map(function (h) { return Array.isArray(h) ? h[0] : h; });
    th.appendChild(tr); t.appendChild(th);
    var tb = el("tbody");
    rows.forEach(function (r) {
      var row = el("tr");
      r.forEach(function (c, i) {
        var td = el("td");
        td.setAttribute("data-label", head[i]);
        if (c instanceof Node) td.appendChild(c); else td.textContent = c == null ? "" : c;
        row.appendChild(td);
      });
      tb.appendChild(row);
    });
    t.appendChild(tb);
    var w = el("div", "tbl-wrap");
    w.appendChild(t);
    return w;
  }
  /* Text with its web addresses as links, each shown by its site's name: a full address would push the other columns narrow. */
  function linked(text) {
    var s = el("span");
    String(text).split(/(https:\/\/[^\s)]+)/).forEach(function (part, i) {
      if (i % 2) s.appendChild(link(part.split("/")[2].replace(/^www\./, ""), part, true));
      else if (part) s.appendChild(document.createTextNode(part));
    });
    return s;
  }
  /* A glossary link on the hub (theintelligence.company/glossary/), with the analyst term as hover text. */
  function gl(text, id, hover) {
    var a = link(text, "https://theintelligence.company/glossary/#" + id);
    if (hover) a.title = hover;
    return a;
  }
  /* How far a section's records are checked, in plain words, from the source the section reads. Orbit makes no
     prediction of its own: a TIP prediction is USSPACECOM's. The scheme word stays as hover text. */
  var CHECKED = {
    tip: ["Forecast by USSPACECOM", "USSPACECOM's own reentry prediction (Tracking and Impact Prediction message), quoted, not checked by Orbit."],
    gcat: ["Catalog record", "GCAT's record, as GCAT states it: a catalog compiled by its editor from many sources."],
    change: ["Measured, not confirmed", "Orbit's own measurement from public element sets. Not a confirmed manoeuvre: no operator statement is held."],
    mover: ["Measured, partly estimated", "Places from public element sets; today's place and any stopping point are extrapolated from the drift rate."],
    swf: ["Reported by Secure World Foundation", "From SWF's public sheet; SWF's names matched to catalog numbers by Orbit."],
    un: ["Official record", "Declared by a state to the UN Register of objects launched into outer space."],
    itu: ["Linked by review", "The filing is the administration's own record; its link to this object is a reviewed judgment (see the Basis column)."],
    calc: ["Calculated from public element sets", "Orbit's arithmetic on published element sets. The operator has not stated these figures."],
    blackout: ["Listed by Blackout", "Blackout's own list of which operator runs the satellite. Orbit does not check it."]
  };
  function sub(box, title, intro, kind) {
    var s = el("div", "obj-sub");
    var h = el("h3");
    (Array.isArray(title) ? title : [title]).forEach(function (x) { h.appendChild(x instanceof Node ? x : document.createTextNode(x)); });
    if (kind && CHECKED[kind]) {
      var b = el("span", "badge", CHECKED[kind][0]);
      b.title = CHECKED[kind][1];
      h.appendChild(document.createTextNode(" "));
      h.appendChild(b);
    }
    s.appendChild(h);
    if (intro) s.appendChild(el("p", "small muted", intro));
    box.appendChild(s);
    return s;
  }
  function shardName(key) {
    if (/^\d+$/.test(key)) return "n" + Math.floor(parseInt(key, 10) / 1000) + ".json";
    var m = /^([A-Z])0*(\d+)$/.exec(key);
    return m ? "j" + m[1] + Math.floor(parseInt(m[2], 10) / 1000) + ".json" : null;
  }
  function getJson(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }

  /* Compact records (tic-catalog/2): `read` left out when it is the source's read date, `ref` when it is the object's
     own key in that source, `basis` when "attributed" (the shard's record_defaults). Put them back. */
  function full(rec) {
    var r = Object.assign({}, rec), src = (shard.sources || {})[r.source] || {};
    if (!r.read) r.read = src.read || null;
    if (!r.basis) r.basis = "attributed";
    if (!r.ref) r.ref = r.source === "gcat-mcdowell" ? obj.jcat : (r.source === "space-track" || r.source === "celestrak-satcat") ? obj.norad : null;
    return r;
  }
  function recs(field) {
    var r = ((obj && obj[field]) || []).map(full);
    if (field !== "decay_date") return r;
    var gone = {};
    ((obj && obj.decayed) || []).forEach(function (x) { if (x.value) gone[x.source] = 1; });
    return r.filter(function (x) { return gone[x.source]; });  // GCAT gives a date for docked or grouped objects too
  }
  function nowName() {
    var shown = (obj.name || "").trim().toLowerCase(), got = "";
    recs("names").forEach(function (x) {
      var v = (x.value || "").trim();
      if (!got && v && x.status === "current" && x.basis === "declared" && v.toLowerCase() !== shown) got = v;
    });
    return got;
  }
  function label(src) { var s = (rules && rules.sources || {})[src] || {}; return s.label || src; }
  function rankOf(src) { var i = ((rules && rules.rank) || []).indexOf(src); return i < 0 ? 99 : i; }

  var GCAT_STATUS = { O: "in orbit", R: "reentered", D: "deorbited", L: "landed", E: "exploded", C: "collided" };
  var OPS = { "+": "operational", "-": "nonoperational", P: "partially operational", B: "backup or standby", S: "spare",
    X: "extended mission", D: "decayed or deorbited", "?": "unknown" };
  var TYPES = { payload: "payload", rocket: "rocket stage", debris: "debris", component: "component" };

  // ---------------------------------------------------------------- header
  function head() {
    var name = obj ? obj.name : holdingsName() || (NUMBERED ? "NORAD " + KEY : KEY);
    document.title = name + " · Orbit · The Intelligence Company";
    document.getElementById("obj-name").textContent = name;
    var now = obj ? nowName() : "";  // the operator's declared current name, beside the catalogue's (ideas#379)
    if (now) document.getElementById("obj-name").appendChild(el("span", "small muted", " now " + now));
    var subl = document.getElementById("obj-sub"), facts = document.getElementById("obj-facts");
    subl.textContent = ""; facts.textContent = "";
    var bits = [NUMBERED ? "NORAD " + KEY : "GCAT " + KEY + " (no NORAD number)"];
    if (obj) {
      var ids = uniq(recs("intldes").map(function (r) { return r.value; }));
      if (ids.length) bits.push("COSPAR " + ids.join(" or "));
      if (obj.type) bits.push(TYPES[obj.type] || obj.type);
      if (NUMBERED && obj.jcat) bits.push("GCAT " + obj.jcat);
    }
    subl.textContent = bits.join(" · ");
    if (!obj) return;
    function fact(dt, dd) { facts.appendChild(el("dt", "", dt)); var d = el("dd"); if (dd instanceof Node) d.appendChild(dd); else d.textContent = dd; facts.appendChild(d); }
    function each(field, show) {
      var r = recs(field).sort(function (a, b) { return rankOf(a.source) - rankOf(b.source); });
      if (!r.length) return null;
      var d = el("span");
      r.forEach(function (x, i) {
        if (i) d.appendChild(document.createTextNode("; "));
        d.appendChild(document.createTextNode(show(x) + " "));
        d.appendChild(el("span", "src", "(" + label(x.source) + ")"));
      });
      return d;
    }
    var st = each("status", function (x) { return (GCAT_STATUS[x.value] ? GCAT_STATUS[x.value] + ", " : "") + "status " + x.value; });
    if (st) fact("Status", st);
    var gone = recs("decayed").filter(function (x) { return x.value; });
    if (gone.length) {
      fact("Left orbit", each("decay_date", function (x) { return day(x.value); }) || "yes, by " + gone.map(function (x) { return label(x.source); }).join(", "));
    }
    var ops = each("ops_status", function (x) { return OPS[x.value] ? OPS[x.value] + " (" + x.value + ")" : x.value; });
    if (ops) fact("Operational status", ops);
    var ow = each("owner", function (x) { return (x.name && x.name !== x.value ? x.name + " (" + x.value + ")" : x.value); });
    if (ow) fact("Owner", ow);
    var stt = each("state", function (x) { return (x.value.length === 2 ? country(x.value) + " (" + x.value + ")" : x.value) +
      (x.cmp && x.cmp !== x.value ? ", compared as " + x.cmp : "") + (x.nocompare ? ", not compared" : ""); });
    if (stt) fact("State", stt);
    var ld = each("launch_date", function (x) { return day(x.value); });
    if (ld) {
      var tag = (recs("launch_tag")[0] || {}).value;
      if (tag) {
        ld.appendChild(document.createTextNode(" · launch " + tag + " "));
        ld.appendChild(link("in Launch's history", "https://launch.theintelligence.company/#history?st=launched&q=" +
          encodeURIComponent(tag) + "&sel=" + encodeURIComponent("gcat:" + tag), true));
      }
      fact("Launched", ld);
    }
    if (obj.program) fact("Programme", [].concat(obj.program).map(function (p) { return p.value || p; }).join(", ") + " (TIC alias file)");
    stale();
  }
  function uniq(a) { var s = {}; return a.filter(function (x) { if (x == null || s[x]) return false; s[x] = 1; return true; }); }
  function stale() {
    var box = document.getElementById("obj-stale");
    if (!man) return;
    var h = rules && rules.stale_after_hours || 36;
    var read = Date.parse((man.catalog_read || "") + "T23:59:59Z");
    var age = (Date.now() - read) / 3600000;
    var g = ((shard.sources || {})["gcat-mcdowell"] || {}).updated;
    box.textContent = "TIC satellite catalog built " + day(man.catalog_read) + (g ? " from GCAT's copy of " + g + " UTC" : "") +
      "; on this site since " + fmt(man.unpacked_at) + "." + (age > h ? " That is over " + h + " hours old: values may have changed since." : "");
  }

  // ---------------------------------------------------------------- orbit
  function regime(p, a, inc) {
    if (p == null) return "";
    if (a == null) return "an escape or deep-space path (no apogee given)";
    if (a < 2000) return "low Earth orbit (LEO, below about 2,000 km)";
    if (p > 35286 && a < 36286) return "geostationary or near it (GEO, about 35,786 km)" + (inc > 1 ? ", inclined " + num(inc, 1) + "°" : "");
    if (p >= 2000 && a < 35286) return "medium Earth orbit (MEO, between LEO and GEO)";
    if (p < 2000) return "an elliptical orbit with its perigee in LEO and its apogee higher (often called HEO)";
    return "above geostationary";
  }
  function orbitRecs() {
    return recs("orbit").filter(function (r) { return r.value && r.value.perigee_km != null; })
      .sort(function (a, b) { return rankOf(a.source) - rankOf(b.source); });
  }
  function orbitCard() {
    var box = document.getElementById("obj-orbit");
    box.textContent = "";
    var r = orbitRecs();
    if (!obj) return box.appendChild(el("p", "muted small", "The TIC catalog's record is not on the site, so no orbit is shown."));
    if (!r.length) return box.appendChild(el("p", "muted small", "No source in the catalog gives an orbit for this object."));
    box.appendChild(table(["Source", ["Perigee × apogee", "Lowest and highest points above the Earth's surface"],
      ["Inclination", "Angle between the orbit and the equator"], ["Period", "Time for one orbit"], "Dated",
      ["Kind of orbit", "Reads as: the orbit class these numbers fall in"]], r.map(function (x) {
      var v = x.value, src = (shard.sources || {})[x.source] || {};
      var dated = x.source === "gcat-mcdowell" ? (v.elements_date ? "elements of " + day(v.elements_date) : "") :
        x.source === "celestrak-satcat" ? (src.file_time ? "file of " + src.file_time : "read " + day(x.read)) : day(x.read);
      return [label(x.source) + (v.op_orbit ? " (class " + v.op_orbit + ")" : "") + (v.orbit_type && v.orbit_type !== "ORB" ? " (" + v.orbit_type + ")" : ""),
        num(v.perigee_km) + " × " + (v.apogee_km == null ? "–" : num(v.apogee_km)) + " km", v.inc_deg == null ? "–" : num(v.inc_deg, 2) + "°",
        v.period_min ? num(v.period_min, 1) + " min" : "", dated, regime(v.perigee_km, v.apogee_km, v.inc_deg)];
    })));
    var g = r.filter(function (x) { return x.source === "gcat-mcdowell"; })[0];
    if (g && g.value.elements_date && Date.now() - Date.parse(g.value.elements_date) > 365 * 86400000) {
      box.appendChild(el("p", "small muted", "GCAT's elements here are from " + day(g.value.elements_date) +
        ": GCAT keeps an orbit from a set date, which can be years old for objects that have since moved or decayed."));
    }
  }

  // ---------------------------------------------------------------- globe (option A: sets Orbit already holds)
  function sets() {
    var n = NUMBERED ? KEY : obj && obj.norad != null ? String(obj.norad) : null, out = [];
    if (!n || !snap) return out;
    var rs = ((snap.reentry_sets || {}).sets || {})[n];
    var tip = ((snap.decay || {}).objects || []).filter(function (x) { return String(x.norad) === n; })[0];
    if (rs) out.push({ el: Object.assign({ norad: +n }, rs), src: "Space-Track.org (USSPACECOM) element set, fetched with the TIP lane",
      window: tip && !tip.passed ? { from: new Date(Date.parse(tip.decay_epoch) - Math.min(tip.window_min || 60, 1440) * 60000).toISOString(),
        to: new Date(Date.parse(tip.decay_epoch) + Math.min(tip.window_min || 60, 1440) * 60000).toISOString(), lat: tip.lat, lon: tip.lon } : null });
    ((snap.maneuvers || {}).events || []).forEach(function (e) {
      if (String(e.norad) === n && e.elements) out.push({ el: Object.assign({ norad: +n }, e.elements), src: "Space-Track.org (USSPACECOM) element set, the newest Orbit holds for a listed orbit change" });
    });
    var by = (snap.payload_sets || {}).by_launch || {};
    Object.keys(by).forEach(function (k) {
      by[k].forEach(function (o) { if (String(o.norad) === n && o.elements) out.push({ el: Object.assign({ norad: +n }, o.elements), src: "CelesTrak's last-30-days group (18th Space Defense Squadron data)" }); });
    });
    if (hist && hist.norad === n) out.push({ el: Object.assign({ norad: +n }, hist.elements), src: "Space-Track.org (USSPACECOM) element set, the newest in the element-set history" });
    out.sort(function (a, b) { return Date.parse(b.el.epoch + (/Z$/.test(b.el.epoch) ? "" : "Z")) - Date.parse(a.el.epoch + (/Z$/.test(a.el.epoch) ? "" : "Z")); });
    return out;
  }
  function globeCard() {
    var box = document.getElementById("obj-globe-body");
    box.textContent = "";
    var s = sets()[0];
    if (s) {
      var ep = s.el.epoch + (/Z$/.test(s.el.epoch) ? "" : "Z");
      box.appendChild(el("p", "small", (s.window ? "Its ground track over TIP's window, drag kept, with TIP's point at the predicted time. " :
        "Its path over one orbit centred on when you open the globe (a day at GEO), its place then, and its ground track (dashed). ") +
        "Worked forward in time with SGP4, the standard model for public orbital elements, from the " + s.src + " dated " + fmt(ep) +
        ". A drawing for orientation, not a tracking product; " +
        "not for operational use."));
      var b = el("button", "linkish", "Show on the globe (about 6 MB, once)");
      b.type = "button";
      b.addEventListener("click", function () {
        var g = document.getElementById("obj-globe");
        g.hidden = false; b.disabled = true; b.textContent = "Loading the globe…";
        import("./globe.js").then(function (m) {
          return m.createObjectGlobe(g, { elements: s.el, name: obj ? obj.name : document.getElementById("obj-name").textContent, window: s.window });
        }).then(function (api) {
          b.remove();
          if (!api.drawn.orbit && !api.drawn.window) box.appendChild(el("p", "small muted", "SGP4 could not use this element set, so nothing is drawn."));
          box.appendChild(el("p", "small muted", api.ion ? "Imagery: Cesium ion (Bing Maps)." : "Imagery: Natural Earth II, shipped with CesiumJS."));
        }).catch(function (e) { b.textContent = "The globe could not load (" + e + ")."; g.hidden = true; });
      });
      box.appendChild(b);
      return;
    }
    box.appendChild(el("p", "small", "Orbit holds no element set (the published numbers that fix an orbit at one time) for this object: " +
      "it keeps sets only for new launches' payloads " +
      "(CelesTrak's last-30-days group), objects with an open TIP window, satellites with a listed orbit change and objects near geostationary orbit. " +
      "The drawing shows the orbit's size, shape and tilt from the stated numbers; where the orbit's plane points and " +
      "where the object is along it are not known from these."));
    var r = orbitRecs()[0];
    if (r) box.appendChild(drawing(r));
  }
  /* Side view to scale: the Earth, the orbit's ellipse with the Earth's centre at one focus, and a second panel with the
     equator and the orbit's plane at its inclination. */
  function drawing(r) {
    var v = r.value, R = 6371, NS = "http://www.w3.org/2000/svg";
    var wrap = el("figure", "orb-fig");
    if (v.apogee_km == null) { wrap.appendChild(el("p", "small muted", "No apogee given (an escape or deep-space path), so no drawing.")); return wrap; }
    var rp = R + v.perigee_km, ra = R + v.apogee_km, a = (rp + ra) / 2, e = (ra - rp) / (ra + rp), b = a * Math.sqrt(1 - e * e);
    var W = 320, H = 300, cy = 150, scale = 140 / Math.max(a, 1.2 * R), earthX = 160 + a * e * scale;
    function svg(w, h) { var s = document.createElementNS(NS, "svg"); s.setAttribute("viewBox", "0 0 " + w + " " + h); s.setAttribute("role", "img"); return s; }
    function add(s, tag, at) { var x = document.createElementNS(NS, tag); Object.keys(at).forEach(function (k) { x.setAttribute(k, at[k]); }); s.appendChild(x); return x; }
    var s1 = svg(W, H);
    s1.setAttribute("aria-label", "The orbit's shape to scale: perigee " + num(v.perigee_km) + " km, apogee " + num(v.apogee_km) + " km.");
    // the ellipse centred in the panel, the Earth's centre at its right focus, so perigee is at the right end
    add(s1, "ellipse", { cx: 160, cy: cy, rx: a * scale, ry: b * scale, "class": "orb-path" });
    add(s1, "circle", { cx: earthX, cy: cy, r: R * scale, "class": "orb-earth" });
    var tp = add(s1, "text", { x: Math.min(W - 2, 160 + a * scale), y: cy - b * scale * 0.2 - 8, "class": "orb-txt", "text-anchor": "end" });
    tp.textContent = "perigee " + num(v.perigee_km) + " km";
    var ta = add(s1, "text", { x: Math.max(2, 160 - a * scale), y: cy + b * scale * 0.2 + 18, "class": "orb-txt" });
    ta.textContent = "apogee " + num(v.apogee_km) + " km";
    var s2 = svg(W, 160);
    s2.setAttribute("aria-label", "The orbit's tilt against the equator: " + num(v.inc_deg, 1) + " degrees.");
    add(s2, "circle", { cx: 160, cy: 80, r: 46, "class": "orb-earth" });
    add(s2, "line", { x1: 40, y1: 80, x2: 280, y2: 80, "class": "orb-eq" });
    var t = (v.inc_deg || 0) * Math.PI / 180;
    add(s2, "line", { x1: 160 - 120 * Math.cos(t), y1: 80 + 120 * Math.sin(t) * 0.6, x2: 160 + 120 * Math.cos(t), y2: 80 - 120 * Math.sin(t) * 0.6, "class": "orb-plane" });
    var te = add(s2, "text", { x: 282, y: 76, "class": "orb-txt", "text-anchor": "end" }); te.textContent = "equator";
    var ti = add(s2, "text", { x: 160, y: 150, "class": "orb-txt", "text-anchor": "middle" }); ti.textContent = "inclination " + num(v.inc_deg, 1) + "°";
    wrap.appendChild(s1); wrap.appendChild(s2);
    wrap.appendChild(el("figcaption", "small muted", "To scale, from " + label(r.source) + "'s perigee, apogee and inclination. The tilt panel " +
      "is drawn edge-on and foreshortened."));
    return wrap;
  }

  // ---------------------------------------------------------------- what Orbit holds
  function mine(x) {
    var n = NUMBERED ? KEY : obj && obj.norad != null ? String(obj.norad) : null;
    var j = obj ? obj.jcat : NUMBERED ? null : KEY;
    return (n && x.norad != null && String(x.norad) === n) || (j && x.jcat && x.jcat === j);
  }
  function holdingsName() {
    if (!snap) return null;
    var lists = [(snap.decay || {}).objects, (snap.maneuvers || {}).events, snap.reentries, snap.breakups];
    for (var i = 0; i < lists.length; i++) {
      var h = (lists[i] || []).filter(mine)[0];
      if (h) return h.gcat_name || h.name;
    }
    return null;
  }
  function ituLinks(n) { return n && itu && itu.objects ? itu.objects[n] || [] : []; }
  // Registrations with the United Nations reviewed for this object's COSPAR id (method orbit-2.50)
  function registrations() {
    var out = [], seen = {};
    recs("intldes").forEach(function (r) {
      var c = String(r.value || "").toUpperCase();
      if (seen[c] || !unreg || !unreg.objects || !unreg.objects[c]) return;
      seen[c] = true;
      unreg.objects[c].forEach(function (x) { out.push(x); });
    });
    return out;
  }
  function filedFor(lon) { return lon === 0 ? "0°" : Math.abs(lon) + "° " + (lon < 0 ? "W" : "E"); }
  function holds() {
    var box = document.getElementById("obj-holds");
    box.textContent = "";
    if (!snap) return box.appendChild(el("p", "muted small", "Orbit's snapshot did not load, so its records are not shown."));
    var n = NUMBERED ? KEY : obj && obj.norad != null ? String(obj.norad) : null, any = false;
    // TIP: every message Orbit kept (daily archive since tip_check.kept_since) and this run's reply
    if (n) {
      var msgs = {}, list = [];
      Object.keys((arc && arc.days) || {}).forEach(function (d) { (arc.days[d].tip || []).forEach(function (m) { msgs[m[4]] = m; }); });
      (((snap.decay || {}).all_messages) || []).forEach(function (m) { msgs[m[4]] = m; });
      Object.keys(msgs).forEach(function (k) { if (String(msgs[k][0]) === n) list.push(msgs[k]); });
      var tip = ((snap.decay || {}).objects || []).filter(mine)[0];
      var chk = ((snap.tip_check || {}).objects || []).filter(mine)[0];
      if (list.length || tip || chk) {
        any = true;
        var s = sub(box, [tip && !tip.passed ? "When it is expected to come back down (" : "When it was predicted to come back down (", gl("TIP", "tip-message", "Tracking and Impact Prediction message"), ")"],
          "United States Space Command's Tracking and Impact Prediction messages on Space-Track.org, " +
          "quoted, not checked. Each gives a predicted time and a window: how far either side of it the reentry may fall. " +
          "Orbit keeps every message it has read since " + fmt((snap.tip_check || {}).kept_since) + ".", "tip");
        if (tip) {
          s.appendChild(el("p", "small", (tip.passed ? "Window closed. " : "Window open. ") + "Newest message " + fmt(tip.msg_epoch) + ": predicted " +
            fmt(tip.decay_epoch) + " ±" + (tip.window_min >= 120 ? (tip.window_min / 60).toFixed(1).replace(/\.0$/, "") + " h" : tip.window_min + " min") + (tip.lat != null ? ", at " + Math.abs(tip.lat).toFixed(1) + "°" + (tip.lat < 0 ? "S " : "N ") +
            Math.abs(tip.lon).toFixed(1) + "°" + (tip.lon < 0 ? "W" : "E") : "") + (tip.direction ? ", " + tip.direction : "") +
            (tip.high_interest ? "; USSPACECOM flags it high interest" : "") + "."));
        }
        if (chk && chk.after) {
          var span = function (m) {  // in the largest units that read well, as the lead writes it
            m = Math.abs(m);
            var one = function (n, u) { return n + " " + u + (n === 1 ? "" : "s"); };
            if (m < 60) return one(m, "minute");
            if (m >= 1440) m = Math.round(m / 60) * 60;
            var a = m >= 1440 ? [Math.floor(m / 1440), "day", m % 1440 / 60, "hour"] : [Math.floor(m / 60), "hour", m % 60, "minute"];
            return one(a[0], a[1]) + (a[2] ? " " + one(a[2], a[3]) : "");
          };
          s.appendChild(el("p", "small", "TIP's message after the reentry (" + fmt(chk.after.msg_epoch) + ") puts it down at " + fmt(chk.after.decay_epoch) +
            (chk.offset_min != null ? ", " + (chk.offset_min ? span(chk.offset_min) + (chk.offset_min > 0 ? " later than" : " earlier than") : "at the time of") +
              " the last prediction Orbit read" + (chk.lead_h != null ? ", issued " + (chk.lead_h >= 48 ? Math.round(chk.lead_h / 24) + " days" :
              span(chk.lead_h < 1 ? Math.round(chk.lead_h * 60) : Math.round(chk.lead_h) * 60)) + " before the reentry" : "") + ", and " +
              (chk.inside ? "inside" : "outside") + " its window" : "") + (chk.gcat && (chk.gcat.time || chk.gcat.date) ? "; GCAT gives " +
              (chk.gcat.time ? fmt(chk.gcat.time) : day(chk.gcat.date)) + (chk.gcat.uncertain ? " (marked uncertain)" : "") : "") + "."));
        }
        list.sort(function (a, b) { return a[1] < b[1] ? 1 : -1; });
        if (list.length) s.appendChild(table(["Issued", "Predicted reentry", ["Give or take", "Window: the uncertainty either side of the predicted time"]], list.map(function (m) {
          return [fmt(m[1]), fmt(m[2]), m[3] >= 120 ? "±" + (m[3] / 60).toFixed(1).replace(/\.0$/, "") + " h" : "±" + m[3] + " min"];
        })));
      }
    }
    var re = (snap.reentries || []).filter(mine)[0];
    if (re) {
      any = true;
      sub(box, [gl("Reentry", "reentry", "Falling back into the atmosphere"), " in ", gl("GCAT", "gcat", "General Catalog of Artificial Space Objects (J. McDowell)")], "GCAT dates it " + (re.reentry_time ? fmt(re.reentry_time) : day(re.reentry_date)) +
        (re.reentry_uncertain ? " (GCAT marks the time uncertain)" : "") + ".", "gcat");
    }
    var mv = ((snap.maneuvers || {}).events || []).filter(mine);
    if (mv.length) {
      any = true;
      var first = {};
      Object.keys((arc && arc.days) || {}).sort().forEach(function (d) {
        Object.keys(((arc.days[d].maneuver || {}).listed) || {}).forEach(function (k) { if (!first[k]) first[k] = d; });
      });
      var sm = sub(box, [gl("Orbit changes", "manoeuvre", "A listed change may be a manoeuvre: a deliberate change of orbit. Orbit does not confirm one.")],
        "Space-Track.org (USSPACECOM) element sets; Intelligence Company analysis. A listed change means the " +
        "published orbit moved by more than its element sets usually move: not a confirmed manoeuvre, a statement of intent or a warning. " +
        "Not reviewed or endorsed by USSPACECOM; not for operational use.", "change");
      var reverses = function (r) {  // orbit/maneuver.py, reversals(): this change nearly cancels the listed one before it
        if (!r) return "";
        var o = { time: false, zoneName: false }, a = T ? T.format(r.from, o) : r.from.slice(0, 10), b = T ? T.format(r.to, o) : r.to.slice(0, 10);
        return ". This nearly reverses the change listed for " + a + (a === b ? "" : " to " + b) + ".";
      };
      sm.appendChild(table(["Between", "Change", "First listed"], mv.map(function (e) {
        return [fmt(e.from) + " and " + fmt(e.to), "about " + (e.dv_ms >= 10 ? Math.round(e.dv_ms) : e.dv_ms.toFixed(2)) + " m/s, mostly " + e.dominant +
          "; orbit size (semi-major axis) " + (e.da_km > 0 ? "+" : "") + e.da_km.toFixed(1) + " km, tilt (inclination) " + (e.di_deg > 0 ? "+" : "") + e.di_deg + "°" + reverses(e.reverses),
          day(first[e.norad + ":" + (e.from || "").slice(0, 10)])];
      })));
      if (mv.some(function (e) { return e.regime === "MEO"; })) sm.appendChild(el("p", "small",  // method orbit-2.118
        "This object is in medium orbit, where one listed change is weak evidence of a manoeuvre. Over about a month to 28 December 2026, " +
        "Orbit's rule listed 0.24 changes per object-month (one object followed for a month) on satellites there, and 0.21 on rocket " +
        "bodies and debris, which cannot manoeuvre."));
      var to = link("On Orbit's page", "./#mv-" + n);
      sm.appendChild(to);
    }
    // relocation tracker (method orbit-2.27): the GEO page's section for this object, in short
    var mover = n && movers && !movers.error ? (movers.movers || []).filter(function (m) { return String(m.norad) === n; })[0] : null;
    if (mover) {
      any = true;
      var nw = mover.newest, lonT = function (x) { return Math.abs(x).toFixed(2) + "°" + (x < 0 ? "W" : "E"); };
      var age = nw.age_h < 48 ? Math.round(nw.age_h) + " hours" : Math.round(nw.age_h / 24) + " days";
      var sg = sub(box, ["On the move along the ", gl("GEO belt", "geo-belt", "Geostationary belt: the ring about 35,786 km above the equator where a satellite keeps pace with the Earth and seems to hang still")], mover.note, "mover");
      var lines = ["Newest element set " + fmt(nw.t) + ", " + age + " old: " + lonT(nw.lon) + ", drifting " + Math.abs(nw.drift).toFixed(2) + "° a day " +
        mover.direction + "."];
      if (mover.stale) lines.push("No public set for over 3 days, so Orbit shows no position now and no dates.");
      else lines.push("Now about " + lonT(mover.now.lon) + " at " + fmt(mover.now.at) + ", extrapolated at that rate.");
      var dep = mover.departure;
      if (dep) {
        var est = (dep.estimated_start || []).map(function (e) { return e.t; }).sort();
        lines.push("Left " + lonT(dep.lon) + " after its set of " + fmt(dep.last_held_set) + (est.length ? "; the move began about " + fmt(est[0]) +
          (est.length > 1 && est[est.length - 1] !== est[0] ? " to " + fmt(est[est.length - 1]) : "") + " (estimated from the drift rates, assuming it sped up evenly from rest)" : "") + ".");
      }
      if (mover.brake && mover.brake.state === "steady") lines.push("Braking: at a constant rate of braking it would stop at about " + lonT(mover.brake.projected_lon) + ".");
      lines.forEach(function (t) { sg.appendChild(el("p", "", t)); });
      sg.appendChild(link("Pass-by dates and stops on the GEO page", "geo.html#movers"));
    }
    // Blackout's GEO operator map (data/satcom-geo-fleet.json, blackout-satcom-geo-fleet/1): only the NORAD numbers it lists
    var ops = n && fleet && fleet.format === "blackout-satcom-geo-fleet/1" ? (fleet.fleets || []).filter(function (f) {
      return (f.satellites || []).some(function (s) { return String(s.norad) === n; });
    }) : [];
    if (ops.length) {
      any = true;
      var sb = sub(box, "Operator's traffic on Blackout", "Blackout's list of GEO satellites it maps to an operator (its own reading; " +
        "Orbit does not set it). The page shows that operator's internet-traffic and status reports beside Orbit's region events.", "blackout");
      ops.forEach(function (f) {
        var p = el("p", "");
        p.appendChild(link(f.operator + " on Blackout's Satellite tab", BLACKOUT + "/#satcom/geo-" + encodeURIComponent(f.id), true));
        sb.appendChild(p);
      });
    }
    var rpo = (((snap.rpo || {}).rows) || []).filter(function (r) {
      var g = r.gcat || {};
      return (g.target || []).concat(g.chaser || []).some(mine);
    });
    if (rpo.length) {
      any = true;
      var sr = sub(box, "Rendezvous and proximity operations", "One spacecraft deliberately meeting or flying close to another. " +
        "From Secure World Foundation's public RPO sheet (CC BY-NC 4.0), sheet updated " +
        day((snap.rpo || {}).updated) + ". SWF's names matched to catalog numbers by Orbit (" + ((snap.rpo || {}).matched_on === "catalog" ?
        "the TIC catalog's names" : "GCAT's names") + " and the alias file).", "swf");
      sr.appendChild(table(["When", "Role", "Other object", "Type", "Orbit"], rpo.map(function (r) {
        var g = r.gcat || {}, isT = (g.target || []).some(mine), other = isT ? (g.chaser || []) : (g.target || []);
        var o = el("span");
        if (other.length) other.forEach(function (x, i) {
          if (i) o.appendChild(document.createTextNode(", "));
          o.appendChild(link(x.cat_name || x.name, objHref(x.norad || x.jcat)));
        });
        else o.textContent = (isT ? r.chaser : r.target) || "not given";
        var w = r.when || {};
        return [(w.start || r.date_text || "") + (w.end && w.end !== w.start ? " to " + w.end : "") + (w.ongoing ? ", ongoing" : ""),
          isT ? "target or client" : "chaser or servicer", o, r.mission_type || "", r.orbit || ""];
      })));
    }
    var un = registrations();
    if (un.length) {
      any = true;
      var su = sub(box, "Registered with the United Nations", unreg.about, "un");
      su.appendChild(table(["Declared name", "Declared by", "Registration document", "GSO location registered", "Read"], un.map(function (x) {
        return [x.name, x.state + " to the UN Register", link(x.symbol, x.link, true), x.gso || "not given", day(x.read)];
      })));
    }
    // ITU filings linked to this object by review (method orbit-2.42): the reviewed entries of itu-links.yml only
    var il = ituLinks(n);
    if (il.length) {
      any = true;
      var si = sub(box, "ITU filings linked by review", itu.about + " " + itu.link_note, "itu");
      var ft = table([["Filing", "The network name the administration gave its filing"], "Administration", "Filed for", "Served", "Basis", "Evidence"], il.map(function (x) {
        var ev = el("ul", "plain small");
        x.evidence.forEach(function (t) { var li = el("li"); li.appendChild(linked(t)); ev.appendChild(li); });
        var b = el("span", "", x.basis); b.title = (itu.bases || {})[x.basis] || "";
        b.appendChild(el("div", "pl", "reviewed " + day(x.reviewed)));
        return [link(x.network, x.link, true), x.adm + (x.org ? " / " + x.org : ""), filedFor(x.slot),
          x.from || x.to ? (x.from ? day(x.from) : "?") + " to " + (x.to ? day(x.to) : "the latest evidence") : "dates not given", b, ev];
      }));
      ft.classList.add("whole-words");
      si.appendChild(ft);
    }
    var cc = snap.catalog_changes || {}, cat = [];
    (cc.late_groups || []).forEach(function (g) { (g.objects || []).forEach(function (o) { if (mine(o)) cat.push("New entry in GCAT, from launch " + g.launch_tag + " (" + day(g.launch_date) + "), over 30 days after it."); }); });
    (cc.owner_changes || []).forEach(function (c) {
      if (!mine(c)) return;
      cat.push("Changed in GCAT: " + Object.keys(c.fields || {}).map(function (k) { return k + " " + (c.fields[k][0] || "–") + " → " + (c.fields[k][1] || "–"); }).join(", ") + ".");
    });
    (cc.removed_objects || []).forEach(function (o) { if (mine(o)) cat.push("Removed from GCAT's catalog."); });
    (cc.newly_numbered_objects || []).forEach(function (o) { if (mine(o)) cat.push("Given a NORAD number."); });
    if (cat.length) {
      any = true;
      var sc = sub(box, "Catalog changes", "Between Orbit's readings of GCAT of " + fmt(cc.previous_reading_at) + " and its latest.", "gcat");
      var ul = el("ul", "plain small"); cat.forEach(function (t) { ul.appendChild(el("li", "", t)); }); sc.appendChild(ul);
    }
    var br = (snap.breakups || []).filter(mine)[0];
    if (br) { any = true; sub(box, "Breakup", "GCAT marks it " + ({ E: "exploded", C: "collided" }[br.status] || br.status) + " on " + day(br.breakup_date) + ".", "gcat"); }
    var tag = obj ? (recs("launch_tag")[0] || {}).value : null;
    var la = tag && (snap.launches || []).filter(function (l) { return l.launch_tag === tag; })[0];
    if (la) {
      any = true;
      var st = la.site || {};
      sub(box, "Launch", [la.vehicle + (la.variant ? " " + la.variant : ""), la.flight || la.mission, st.name || la.site_code,
        la.time ? fmt(la.time) : day(la.date), la.outcome].filter(Boolean).join(" · ") + ". From GCAT; Orbit lists launches of the last 30 days.", "gcat");
    }
    box.appendChild(el("p", "small muted", (any ? "" : "Orbit holds nothing " + (hist ? "else on this object beyond its catalog record and its element-set history. " : "on this object beyond its catalog record. ")) +
      "What Orbit keeps: TIP messages since " + fmt((snap.tip_check || {}).kept_since) + "; orbit changes in the satellites it watches over the last " +
      ((snap.maneuvers || {}).window_days || 30) + " days; element sets of objects near geostationary orbit since 1 Jul 2026; GCAT's changes between its last two readings; launches and reentries of the last 30 days; " +
      "SWF's RPO sheet; ITU filings linked to an object by review. Snapshot of " + fmt(snap.generated_at) + "."));
  }

  // ---------------------------------------------------------------- names and sources (the catalog's rules note)
  function names() {
    var box = document.getElementById("obj-names");
    box.textContent = "";
    if (!obj) {
      box.appendChild(el("p", "muted small", shard && shard.missing ? "This key is not in the TIC satellite catalog's copy on this site." :
        "The TIC satellite catalog is not on this site yet, so names and sources cannot be shown."));
      return;
    }
    var R = rules || {}, B = R.basis || {}, NF = R.name_fields || {};
    if ((R.fields || {}).name) box.appendChild(el("p", "small muted", R.fields.name));
    var rows = recs("names").sort(function (a, b) { return rankOf(a.source) - rankOf(b.source); }).map(function (x) {
      var nm = el("span", "", x.value + (x.uncertain ? " ?" : ""));
      if (x.status) nm.appendChild(el("div", "pl", x.status + " name" + (x.until ? ", until " + day(x.until) : "")));
      if (x.qualifier) nm.appendChild(el("div", "pl", "qualifier " + x.qualifier + " (the source's own, kept as written)"));
      var src = el("span", "", label(x.source));
      if (x.field) { var f = el("div", "pl", x.field); f.title = NF[x.field] || ""; src.appendChild(f); }
      if (x.cited) src.appendChild(el("div", "pl", "cites " + label(x.cited)));
      var ref = el("span");
      if (x.source === "wikidata" && x.ref) ref.appendChild(link(x.ref, "https://www.wikidata.org/wiki/" + encodeURIComponent(x.ref), true));
      else if (x.source === "aliases" && x.ref) ref.textContent = "line " + x.ref;
      else ref.textContent = x.ref || "";
      var b = B[x.basis] || {};
      var bs = el("span", "", b.label || x.basis); bs.title = b.means || "";
      return [nm, src, bs, day(x.read), ref];
    });
    box.appendChild(table(["Name", "Source", "Basis", "Read", "Ref"], rows));
    var bl = el("ul", "plain small muted");
    Object.keys(B).forEach(function (k) { bl.appendChild(el("li", "", (B[k].label || k) + ": " + (B[k].means || ""))); });
    box.appendChild(bl);
    // Each source's record, side by side
    var FIELDS = [["intldes", "COSPAR ID"], ["launch_date", "Launch date"], ["state", "State"], ["owner", "Owner"], ["status", "GCAT status"],
      ["ops_status", "Operational status"], ["decayed", "Left orbit"], ["decay_date", "Decay date"]];
    var srcs = uniq(FIELDS.reduce(function (acc, f) { return acc.concat(recs(f[0]).map(function (x) { return x.source; })); }, []))
      .sort(function (a, b) { return rankOf(a) - rankOf(b); });
    if (srcs.length) {
      var rws = FIELDS.filter(function (f) { return recs(f[0]).length; }).map(function (f) {
        var cells = [f[1]];
        srcs.forEach(function (s) {
          var v = recs(f[0]).filter(function (x) { return x.source === s; }).map(function (x) {
            var t = typeof x.value === "boolean" ? (x.value ? "yes" : "no") : String(x.value);
            return t + (x.uncertain ? " ?" : "") + (x.placeholder ? " (placeholder)" : "") + (x.nocompare ? " (not compared)" : "");
          });
          cells.push(uniq(v).join("; "));
        });
        return cells;
      });
      var h = sub(box, "Each source's record", "Values as each source gives them. " + (((R.fields || {}).state) || ""));
      h.appendChild(table(["Field"].concat(srcs.map(label)), rws));
    }
    var dis = obj.disagreements || [];
    if (dis.length) {
      var D = R.disagreements || {}, sd = sub(box, "Sources differ", D.about || "");
      var ul = el("ul", "plain small");
      dis.forEach(function (d) {
        var li = el("li");
        li.appendChild(el("strong", "", (FIELDS.filter(function (f) { return f[0] === d.field; })[0] || [0, d.field])[1] + ": "));
        li.appendChild(document.createTextNode((d.claims || []).map(function (c) {
          return (typeof c.value === "boolean" ? (c.value ? "yes" : "no") : c.value) + (c.as_given && c.as_given.join("") !== String(c.value) ? " (as given: " + c.as_given.join(", ") + ")" : "") +
            " by " + (c.sources || []).map(label).join(", ");
        }).join("; ") + ". "));
        if ((D.fields || {})[d.field]) li.appendChild(el("span", "muted", D.fields[d.field]));
        ul.appendChild(li);
      });
      sd.appendChild(ul);
    }
    var key = NUMBERED ? KEY : obj.jcat;
    var sw = (shard.swaps || []).filter(function (w) {
      return Object.keys(w.claims || {}).some(function (s) { return (w.claims[s] || []).map(String).indexOf(String(key)) >= 0; });
    });
    if (sw.length) {
      var ss = sub(box, "Name swaps", typeof R.swaps === "string" ? R.swaps : "");
      var ul2 = el("ul", "plain small");
      sw.forEach(function (w) {
        var li = el("li", "", "“" + w.name + "”: ");
        Object.keys(w.claims).forEach(function (s, i) {
          if (i) li.appendChild(document.createTextNode("; "));
          li.appendChild(document.createTextNode(label(s) + " gives it to "));
          w.claims[s].forEach(function (k, j) { if (j) li.appendChild(document.createTextNode(", ")); li.appendChild(link(String(k), objHref(k))); });
        });
        li.appendChild(document.createTextNode(" (" + (w.status || "open") + ")."));
        ul2.appendChild(li);
      });
      ss.appendChild(ul2);
    }
  }

  // ---------------------------------------------------------------- sources and citations
  function cite() {
    var box = document.getElementById("obj-cite");
    box.textContent = "";
    var ul = el("ul", "plain small");
    if (obj) {
      var used = uniq(Object.keys(obj).reduce(function (acc, k) {
        return Array.isArray(obj[k]) ? acc.concat(obj[k].map(function (x) { return x && x.source; })) : acc;
      }, [])).sort(function (a, b) { return rankOf(a) - rankOf(b); });
      used.forEach(function (s) {
        var r = (rules.sources || {})[s] || {}, sh = (shard.sources || {})[s] || {};
        var li = el("li");
        li.appendChild(el("strong", "", r.label || s));
        li.appendChild(document.createTextNode(": " + (r.about || "") + " " + (sh.citation || r.citation || "") +
          (sh.read || r.read ? " Read " + day(sh.read || r.read) + "." : "") + " "));
        if (r.url) li.appendChild(link(r.url.replace(/^https?:\/\//, ""), r.url, true));
        ul.appendChild(li);
      });
      if (NUMBERED) {
        var li2 = el("li", "", "Elsewhere: ");
        li2.appendChild(link("CelesTrak's SATCAT record", "https://celestrak.org/satcat/table-satcat.php?CATNR=" + encodeURIComponent(KEY), true));
        uniq(recs("names").concat(recs("intldes")).filter(function (x) { return x.source === "wikidata" && x.ref; }).map(function (x) { return x.ref; }))
          .forEach(function (qid) { li2.appendChild(document.createTextNode(" · ")); li2.appendChild(link("Wikidata " + qid, "https://www.wikidata.org/wiki/" + qid, true)); });
        ul.appendChild(li2);
      }
    }
    if (registrations().length) {
      var li4 = el("li");
      li4.appendChild(el("strong", "", "UN Register"));
      li4.appendChild(document.createTextNode(": " + unreg.credit + ". "));
      li4.appendChild(link("UNOOSA Online Index", unreg.index, true));
      ul.appendChild(li4);
    }
    var nk = NUMBERED ? KEY : obj && obj.norad != null ? String(obj.norad) : null;
    if (ituLinks(nk).length) {
      var li3 = el("li");
      li3.appendChild(el("strong", "", "ITU"));
      li3.appendChild(document.createTextNode(": " + itu.credit + ". Each filing links to its page on "));
      li3.appendChild(link("ITU Space Explorer", "https://www.itu.int/go/ITUSpaceExplorer", true));
      li3.appendChild(document.createTextNode("; the link from a filing to this object is TIC's."));
      ul.appendChild(li3);
    }
    ul.appendChild(el("li", "", "Orbit's own records: Space-Track.org TIP messages and element sets (USSPACECOM, 18th Space Defense Squadron), " +
      "redistributed under USSPACECOM's blanket approval for basic SSA data; orbit-change analysis by The Intelligence Company, not reviewed or " +
      "endorsed by USSPACECOM. GCAT (CC BY 4.0). Secure World Foundation (CC BY-NC 4.0). Not for operational use."));
    box.appendChild(ul);
  }

  /* Plane and neighbours (ideas#1015, #1016): the node's local time for a sun-synchronous satellite, its drift and
     height trend, each with its basis (data/sso.json); for a payload of the last 30 days' launches, the active
     satellites that share its plane and height (data/neighbours.json). Observations of orbits only: sharing a plane
     says nothing of purpose. */
  function hhmm(h) {
    if (h == null) return "–";
    var m = Math.round(h * 60) % 1440, hh = Math.floor(m / 60), mm = m % 60;
    return (hh < 10 ? "0" : "") + hh + ":" + (mm < 10 ? "0" : "") + mm;
  }
  function signed(x, dp) { return x == null ? "–" : (x > 0 ? "+" : x < 0 ? "−" : "") + num(Math.abs(x), dp); }
  function ssoRow() {
    if (!sso || !NUMBERED) return null;
    var F = sso.fields || [], rows = sso.rows || [], lo = 0, hi = rows.length - 1, k = +KEY;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1, v = rows[mid][0];
      if (v === k) { var o = {}; F.forEach(function (f, i) { o[f] = rows[mid][i]; }); return o; }
      if (v < k) lo = mid + 1; else hi = mid - 1;
    }
    return null;
  }
  function planeCard() {
    var card = document.getElementById("obj-plane-card"), box = document.getElementById("obj-plane");
    box.textContent = "";
    var s = ssoRow(), n = nbrs && NUMBERED ? (nbrs.objects || {})[KEY] : null;
    card.hidden = !s && !n;
    if (s) {
      var a = sub(box, "Sun-synchronous orbit", "A sun-synchronous orbit turns with the Sun, so the satellite crosses " +
        "the equator at about the same local time every day. Figures from CelesTrak's set of " + day(s.epoch) +
        " (18th Space Defense Squadron data); the arithmetic is Orbit's.", "calc");
      var dl = el("dl", "obj-facts");
      function fact(t, v, basis) {
        dl.appendChild(el("dt", "", t));
        var dd = el("dd", "", v);
        if (basis) dd.appendChild(el("span", "small muted", " · " + basis));
        dl.appendChild(dd);
      }
      fact("Node local time", "descending " + hhmm(s.ltdn) + ", ascending " + hhmm(s.ltan),
        "local mean solar time where it crosses the equator southbound and northbound");
      fact("Drift of that time", signed(s.drift_min_yr, 1) + " min a year",
        "the node's turn at this height and inclination (Earth's oblateness, J2 and J4) less the mean Sun's; " +
        "from one set, so a planned drift and an unplanned one read the same");
      if (s.status) fact("Orbit upkeep, as measured", s.status, "Orbit's reading of the daily CelesTrak sets it keeps " +
        "(18th Space Defense Squadron data); about the orbit, not whether the satellite works");
      fact("Mean height", num(s.h_km, 1) + " km at " + num(s.i, 2) + "°", "from the set's mean motion");
      fact("Height trend", signed(s.trend_m_day, 1) + " m a day",
        s.trend_basis === "daily" ? "slope of " + s.trend_sets + " daily sets over " + num(s.trend_days, 1) + " days" :
          "from the set's own decay term, which is noisy; the trend from daily sets starts after " +
          ((sso.rules || {}).history_min_sets || 7) + " days of them (" + (s.trend_sets || 0) + " so far)");
      if (s.family_median_h_km != null) {
        fact("Against its name family", signed(s.h_km - s.family_median_h_km, 1) + " km from the median of " +
          s.family_n + " sun-synchronous " + s.family + " satellites (" + num(s.family_median_h_km, 1) + " km)",
          "families are read from names, not from any operator's list");
      }
      var life = (sso.design_life || {})[KEY];
      if (life) {
        var dd = null;
        dl.appendChild(el("dt", "", "Design life"));
        dd = el("dd", "", num(life.years, 1) + " years; ");
        dd.appendChild(link(life.source, life.url, true));
        dd.appendChild(el("span", "small muted", " (read " + life.read + "): “" + life.says + "”"));
        dl.appendChild(dd);
      } else {
        fact("Design life", "not shown", "no reviewed source for it yet");
      }
      a.appendChild(dl);
      var p = el("p", "small");
      p.appendChild(link("Its node time among " + (s.family ? s.family + "'s" : "its owner's") + " planes on the clock dial",
        "planes.html?" + (s.family ? "f=" + encodeURIComponent(s.family) : "cc=" + encodeURIComponent(s.cc || ""))));
      a.appendChild(p);
    }
    if (n) {
      var tol = nbrs.tolerances || {};
      var b = sub(box, "Neighbours", "Active satellites in this object's plane and at its height, from its newest set (epoch " +
        fmt(n.epoch.slice(0, 19) + "Z") + ") against CelesTrak's active set of " + day(nbrs.active_read_at) +
        ". In the plane: inclination within " + tol.i_deg + "° and " + (n.sso ? "node local time within " +
        tol.node_local_time_min + " min" : "node within " + tol.node_deg + "°") + "; neighbours also within " + tol.h_km +
        " km of its mean height (" + num(n.h_km, 1) + " km). Objects of its own launch are left out. Sharing a plane is " +
        "an observation of orbits, not of purpose; a crowded plane says little.", "calc");
      var own = Object.keys(n.in_plane_by_owner || {}).map(function (c) { return (c === "unknown" ? "owner unknown" : country(c)) + " " + n.in_plane_by_owner[c]; });
      b.appendChild(el("p", "", "Shares a plane with " + n.in_plane + (n.in_plane === 1 ? " active satellite" : " active satellites") +
        (own.length ? " (" + own.join(", ") + ")" : "") + "; " + n.neighbours + " of them within " + tol.h_km + " km of its height."));
      if ((n.groups || []).length) {
        b.appendChild(table(["Owner", "Name family", "At its height", "Nearest along the orbit"], n.groups.map(function (g) {
          return [g.cc ? country(g.cc) : "unknown", g.family || "(no name yet)", String(g.count), signed(g.nearest_phase, 1) + "°"];
        })));
        b.appendChild(table(["Satellite", "Δ inclination", n.sso ? "Δ node time" : "Δ node", "Δ height", "Phase"], (n.list || []).map(function (r) {
          return [link(r.name, objHref(r.norad)), signed(r.di, 3) + "°", n.sso ? signed(r.dnode * 4, 1) + " min" : signed(r.dnode, 2) + "°",
            signed(r.dh_km, 1) + " km", signed(r.phase, 1) + "°"];
        })));
        b.appendChild(el("p", "small muted", "Phase: how far ahead (+) or behind (−) along the orbit each neighbour is, " +
          "at this object's epoch, carried there with SGP4's secular rates. Its set and theirs are up to a day or two apart."));
      }
      b.appendChild(el("p", "small muted", "In a back-test on dedicated launches of 2023-2026 (current sets, each launch left out), " +
        "the nearest family at the same height carried the satellite's own family name in about 1 in 10, and was listed in about 1 in 7; " +
        "most new series fly in a plane of their own. Method: doctrine/method.md, “Neighbours of a new object”."));
    }
    if (card.hidden) return;
    box.appendChild(el("p", "small muted", (nbrs || sso || {}).credit || ""));
  }

  function render() {
    head(); orbitCard(); planeCard(); globeCard(); holds(); names(); cite();
  }
  if (T && T.mountSettings) T.mountSettings(document.getElementById("time-settings"));
  if (T && T.onChange) T.onChange(render);
  document.addEventListener("orbit-history", function (e) {
    hist = e.detail;
    if (!snap) return;                                      // the first render below picks it up
    if (document.getElementById("obj-globe").hidden) globeCard();
    holds();
  });

  if (!KEY || !shardName(KEY)) {
    document.getElementById("obj-name").textContent = "Find an object";
    document.getElementById("obj-sub").textContent = "Search by any source's name, a NORAD number (25544), a COSPAR ID (1998-067A) or GCAT's id for an object without a NORAD number (A04907).";
    ["obj-orbit-card", "obj-plane-card", "obj-globe-card", "obj-holds-card", "obj-names-card", "obj-cite-card"].forEach(function (id) { document.getElementById(id).hidden = true; });
    var inp = document.getElementById("obj-q"); if (inp) inp.focus();
    return;
  }
  Promise.all([getJson("data/catalog/" + shardName(KEY)), getJson("data/catalog/rules.json"), getJson("data/catalog/index.json"),
    getJson("data/snapshot.json"), getJson("data/archive.json"), getJson("data/geo/movers.json"), getJson("data/itu-links.json"), getJson("data/un-register.json"),
    getJson("data/neighbours.json"), NUMBERED ? getJson("data/sso.json") : null,
    NUMBERED ? getJson(BLACKOUT + "/data/satcom-geo-fleet.json") : null]).then(function (r) {
    rules = r[1]; man = r[2]; snap = r[3]; arc = r[4]; movers = r[5]; itu = r[6]; unreg = r[7]; nbrs = r[8]; sso = r[9]; fleet = r[10];
    shard = r[0] && rules ? r[0] : r[0] === null && rules && man ? { missing: true, sources: {}, swaps: [] } : null;
    obj = shard && !shard.missing ? (shard.objects || {})[KEY] || null : null;
    if (shard && !obj) shard.missing = true;  // the shard is here but this key is not in it
    render();
    if (shard && shard.missing) {
      document.getElementById("obj-sub").textContent += " · not in the TIC satellite catalog's copy on this site";
    }
  });
})();
