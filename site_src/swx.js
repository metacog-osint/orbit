/* Orbit: the space environment beside the records (orbit-2.82, readers orbit-2.83, orbit/swx.py).

   The values are Noisefloor's, the suite's spectrum program, which collects them from NOAA and publishes them under
   contract nf-swx/1. This script never asks NOAA or any other source. It reads two files:
     data/swx.json   Orbit's own copy from its last run: 35 days of Kp with the storm windows in them, daily Ap and
                     F10.7, and the reading as it stood then;
     current.json    Noisefloor's file itself, from the reader's browser, for the newest reading.
   A file older than its own validity (three hours), or one whose NOAA source is marked stale, is "no current
   reading", never "quiet". Past values stay on the chart as history however old the file is.

   Two panels, each drawn only where its element is on the page:
     #swx-reentry  Kp, Ap and F10.7 on the time axis of the reentry predictions that are still open;
     #swx-geo      GOES electron and proton flux, NOAA's measurements at geostationary orbit.
   Environment only: nothing here is given as the cause of a change, and no effect is put on a named satellite.
   No inline styles or scripts (the site's CSP); sizes are SVG attributes. */
(function () {
  "use strict";
  var T = window.TicTime;
  var LIVE = "https://noisefloor.theintelligence.company/data/swx/current.json";
  var NF_PAGE = "https://noisefloor.theintelligence.company/sun";
  var SVG = "http://www.w3.org/2000/svg";
  var H3 = 3 * 3600000, DAY = 86400000;
  var own = null;      // data/swx.json
  var live = null;     // Noisefloor's current.json, reduced
  var liveState = "pending";  // pending | ok | failed
  var snap = null;     // Orbit's snapshot, handed over by app.js (the open reentry predictions)

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function s(tag, attrs, text) {
    var e = document.createElementNS(SVG, tag);
    for (var k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function fmt(iso, opts) {
    if (!iso) return "";
    return T ? T.format(iso, opts || {}) : String(iso).replace("T", " ").replace(":00Z", "Z");
  }
  function zoneName() { return T && T.zoneLabel ? T.zoneLabel() : "UTC"; }
  function num(x) { return typeof x === "number" && isFinite(x) ? x : null; }
  function ms(iso) { var t = Date.parse(iso); return isNaN(t) ? null : t; }
  function isoOf(t) { return new Date(t).toISOString().replace(/\.\d+Z$/, "Z"); }

  /* NOAA's G scale from Kp, as orbit/swx.py reads it: thirds, so a 5- (4.67) is Kp 5 and a 9- (8.67) is G4. */
  function gLevel(kp) {
    if (num(kp) === null || kp < 0 || kp > 9.01) return null;
    if (kp >= 8.99) return 5;
    if (kp >= 7.66) return 4;
    if (kp >= 6.66) return 3;
    if (kp >= 5.66) return 2;
    if (kp >= 4.66) return 1;
    return 0;
  }
  function gText(g) { return g === null || g === undefined ? "" : g > 0 ? "G" + g : "below G1"; }
  function kpText(kp) { return num(kp) === null ? "" : kp.toFixed(2).replace(/\.00$/, "").replace(/(\.\d)0$/, "$1"); }
  function flux(v) {
    if (num(v) === null) return "";
    if (v >= 100) return Math.round(v).toLocaleString();
    if (v >= 10) return v.toFixed(1);
    return v.toPrecision(2).replace(/\.?0+$/, "");
  }

  /* Noisefloor's file to the shape of Orbit's own copy. Missing keys leave gaps; nothing is filled in. */
  function reduce(doc) {
    if (!doc || typeof doc !== "object" || String(doc.contract || "").split("/")[0] !== "nf-swx") return null;
    var sc = doc.scales || {}, g = sc.G || {}, S = sc.S || {}, ind = doc.indices || {}, p = doc.particles || {};
    function rows(list, forecast) {
      return (Array.isArray(list) ? list : []).map(function (r) {
        var t = ms(r && (r.start || r.t || r.time)), kp = num(r && r.kp);
        return t === null || kp === null ? null :
          { t: isoOf(t), kp: kp, status: forecast ? "forecast" : String(r.kind || r.status || "observed").toLowerCase() };
      }).filter(Boolean);
    }
    var ap = {}, a = ind.ap || {}, genDay = String(doc.generated || "").slice(0, 10);
    // the daily rows carry no kind and are NOAA's estimates; the one day NOAA calls observed wins (ap_rows in swx.py)
    if (a.estimated && a.estimated.day && num(a.estimated.ap) !== null)
      ap[String(a.estimated.day).slice(0, 10)] = { ap: a.estimated.ap, status: "estimated" };
    (Array.isArray(a.daily) ? a.daily : []).forEach(function (r) {
      if (r && r.day && num(r.ap) !== null && String(r.kind || r.status || "") !== "forecast")
        ap[String(r.day).slice(0, 10)] = { ap: r.ap, status: String(r.kind || r.status || "estimated") };
    });
    if (a.observed && a.observed.day && num(a.observed.ap) !== null)
      ap[String(a.observed.day).slice(0, 10)] = { ap: a.observed.ap, status: "observed" };
    Object.keys(ap).forEach(function (day) { if (genDay && day >= genDay) ap[day].partial = true; });
    var f107 = {};
    (((ind.f107 || {}).daily) || []).forEach(function (r) {
      if (r && r.day && num(r.sfu) !== null) f107[String(r.day).slice(0, 10)] = r.sfu;
    });
    function series(stem) {  // one list of hours, each with the highest value of both particles
      return (Array.isArray(p.series) ? p.series : []).map(function (r) {
        var t = ms(r && r.start), v = num(r && r[stem + "_max"]);
        return t === null || v === null || v < 0 ? null : [isoOf(t), v];
      }).filter(Boolean).sort(function (x, y) { return x[0] < y[0] ? -1 : 1; });
    }
    function part(stem, timeKey) {
      var v = num(p[stem + "_pfu"]), ser = series(stem);
      if (v === null && !ser.length) return null;
      var spans = (p.series_satellites || {})[stem], sats = [];
      (Array.isArray(spans) ? spans : []).forEach(function (x) {
        if (x && x.satellite && sats.indexOf(x.satellite) < 0) sats.push(x.satellite);
      });
      return { value: v !== null ? v : ser[ser.length - 1][1], t: p[timeKey] || (ser.length ? ser[ser.length - 1][0] : null),
               unit: "pfu", satellite: p[timeKey.split("_")[0] + "_satellite"] || p.satellite || null, series: ser, satellites: sats };
    }
    var stale = (doc.sources || []).some(function (x) { return x && x.stale && /noaa/i.test(String(x.id)); });
    var eff = (doc.effects || {}).spacecraft;
    return {
      contract: doc.contract, generated: doc.generated || null, valid_for_s: num(doc.valid_for_s) || 10800, stale: stale,
      g: { now: num(g.now), text: g.text || null, kp: num(g.kp), kp_status: g.kp_kind || null,
           kp_window_end: g.kp_window_end || null, max_24h: num(g.max_24h),
           forecast: (Array.isArray(g.forecast) ? g.forecast : []).map(function (f) {
             return { day: String(f.day || "").slice(0, 10), g: num(f.max), kp_max: num(f.kp_max) };
           }).filter(function (f) { return f.day; }) },
      s: { now: num(S.now), text: S.text || null },
      kp_3h: rows(ind.kp_3h, false), kp_forecast: rows(ind.kp_forecast, true), ap: ap, f107: f107,
      particles: { electrons_2mev: part("electrons_2mev", "electrons_time"),
                   protons_10mev: part("protons_10mev", "protons_time"),
                   electrons_alert_pfu: num(p.electrons_alert_pfu) },
      spacecraft_line: eff && typeof eff === "object" ? eff.text || null : typeof eff === "string" ? eff : null,
      spacecraft_stale: !!(doc.effects || {}).stale,
      sources: doc.sources || []
    };
  }

  /* The reading the page shows: Noisefloor's own file when the browser got a newer one, else Orbit's copy. Kp
     history is the two together; an observed value is never replaced by an estimated one. */
  function view() {
    var base = own && own.contract ? own : null;
    var newer = live && (!base || !base.generated || (live.generated && live.generated >= base.generated));
    var r = newer ? live : base;
    if (!r) return null;
    var kp = {};
    ((base || {}).kp_3h || []).concat(live ? live.kp_3h : []).forEach(function (x) {
      var old = kp[x.t];
      if (!(old && old.status === "observed" && x.status !== "observed")) kp[x.t] = x;
    });
    var ap = {}, f107 = {}, k;
    for (k in (base || {}).ap || {}) ap[k] = base.ap[k];
    for (k in (live || {}).ap || {}) if (!(ap[k] && ap[k].status === "observed" && live.ap[k].status !== "observed")) ap[k] = live.ap[k];
    for (k in (base || {}).f107 || {}) f107[k] = base.f107[k];
    for (k in (live || {}).f107 || {}) f107[k] = live.f107[k];
    var gen = ms(r.generated), age = gen === null ? null : Date.now() - gen;
    var srcStale = newer ? r.stale : (r.sources || []).some(function (x) { return x && x.stale && /noaa/i.test(String(x.id)); });
    return {
      from: newer ? "live" : "copy", generated: r.generated, current: age !== null && age <= (r.valid_for_s || 10800) * 1000 &&
        age > -3600000 && !srcStale,
      g: r.g || {}, s: r.s || {}, particles: r.particles || {}, spacecraft_line: r.spacecraft_line,
      kp_3h: Object.keys(kp).sort().map(function (t) { return kp[t]; }), kp_forecast: r.kp_forecast || [],
      ap: ap, f107: f107, windows: (base || {}).windows || [], mark: (base || {}).mark || {}
    };
  }

  function finalKp(r) { return r.status === "observed" || r.status === "definitive"; }
  function kpNote(r) {  // whose value it is, and how settled
    if (r.status === "forecast") return " (NOAA's forecast)";
    if (r.source === "gfz") return " (GFZ's " + r.status + " value)";
    return r.status === "observed" ? "" : " (" + r.status + ")";
  }
  function apText(a) {
    if (!a) return "no value held";
    var note = [a.status === "observed" ? "" : a.status, a.partial ? "part of the day" : ""].filter(Boolean).join(", ");
    return a.ap + (note ? " (" + note + ")" : "");
  }
  function staleLine(v) {
    return "No current reading: Noisefloor's newest file is from " + fmt(v.generated) + ", older than the three hours it " +
      "is valid for. What follows is what that file held, not the present.";
  }
  function sourceLine(v) {
    var p = el("p", "muted small swx-src");
    p.appendChild(document.createTextNode("Read from "));
    var a = el("a", "", "Noisefloor");
    a.href = NF_PAGE; a.rel = "noopener";
    p.appendChild(a);
    p.appendChild(document.createTextNode("'s space weather file of " + fmt(v.generated) +
      (v.from === "live" ? "" : " (Orbit's copy from its last run" + (liveState === "failed" ? "; the newer file could not be read from this browser" : "") + ")") +
      ". The planetary K index, the A index, F10.7 and GOES particle flux are NOAA Space Weather Prediction Center's. " +
      "Orbit reads Noisefloor's file and asks NOAA nothing."));
    return p;
  }

  /* ---- Reentries: Kp, Ap and F10.7 on the time axis of the open predictions ------------------------------- */
  var BACK_DAYS = 7, AHEAD_DAYS = 3;
  function midnights(t0, t1) {  // midnights of the viewer's zone inside the span, as epoch ms
    var zone = T && T.zone ? T.zone() : "UTC", out = [], f;
    try { f = new Intl.DateTimeFormat("en-GB", { timeZone: zone, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }); }
    catch (e) { f = new Intl.DateTimeFormat("en-GB", { timeZone: "UTC", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }); }
    for (var t = Math.ceil(t0 / 900000) * 900000; t <= t1; t += 900000) {
      if (f.format(new Date(t)) === "00:00") { out.push(t); t += 22 * 3600000; }
    }
    return out;
  }
  function openPredictions() {
    var objs = ((snap || {}).decay || {}).objects || [];
    return objs.filter(function (x) { return !x.passed && ms(x.decay_epoch) !== null; }).sort(function (a, b) {
      return a.decay_epoch < b.decay_epoch ? -1 : 1;
    });
  }

  function reentryPanel() {
    var box = document.getElementById("swx-reentry");
    if (!box) return;
    var v = view();
    box.textContent = "";
    if (!v) {
      box.appendChild(el("p", "muted small", liveState === "pending" ? "Reading Noisefloor's space weather file…" :
        "No space weather reading: Orbit holds no copy of Noisefloor's file yet and it could not be read from this browser."));
      return;
    }
    var now = Date.now();
    var head = el("p", "small swx-now");
    if (v.current && num(v.g.kp) !== null) {
      // NOAA's current G, R and S levels are in the shared line at the top of the page (tic-swx.js)
      head.appendChild(el("strong", "", "Kp " + kpText(v.g.kp)));
      head.appendChild(document.createTextNode(" for the 3 hours to " + fmt(v.g.kp_window_end) +
        (v.g.kp_status && v.g.kp_status !== "observed" ? " (NOAA's " + v.g.kp_status + " value)" : "") + ". "));
      var fc = (v.g.forecast || []).filter(function (f) { return f.g !== null; });
      if (fc.length) head.appendChild(document.createTextNode("NOAA's forecast of the highest level, by UTC day: " + fc.map(function (f) {
        return fmt(f.day + "T12:00:00Z", { time: false, zoneName: false }) + " " + (f.g > 0 ? "G" + f.g : "below G1");
      }).join(", ") + "."));
    } else {
      head.className = "small swx-now swx-stale";
      head.textContent = staleLine(v);
    }
    box.appendChild(head);

    var t1 = Math.ceil(now / H3) * H3 + AHEAD_DAYS * DAY, t0 = Math.floor(now / H3) * H3 - BACK_DAYS * DAY;
    (v.kp_forecast || []).forEach(function (r) { var t = ms(r.t) + H3; if (t > t1 && t < now + 5 * DAY) t1 = t; });
    var kp = v.kp_3h.filter(function (r) { var t = ms(r.t); return t >= t0 && t < t1; });
    var held = {};
    kp.forEach(function (r) { held[r.t] = 1; });
    var fcast = (v.current ? v.kp_forecast : []).filter(function (r) { var t = ms(r.t); return t >= t0 && t < t1 && !held[r.t] && t + H3 > now; });
    var preds = openPredictions();
    preds.forEach(function (p) {  // every open prediction's time is on the axis, up to six days out
      var c = Math.ceil((ms(p.decay_epoch) + H3) / H3) * H3;
      if (c > t1 && c <= now + 6 * DAY) t1 = c;
    });

    var W = Math.max(280, Math.min(1040, box.clientWidth || 720)), L = 40, R = 12, PW = W - L - R;
    var narrow = W < 560;  // a phone: short titles, the long ones are in "How to read this"
    var lanes = Math.min(preds.length, 6);
    var yTip = 16, hTip = lanes ? lanes * 16 + 6 : 18;
    var yKp = yTip + hTip + 26, hKp = 112;
    var yAp = yKp + hKp + 34, hAp = 50;
    var yF = yAp + hAp + 36, hF = 50;
    var Hh = yF + hF + 26;
    function x(t) { return L + (t - t0) / (t1 - t0) * PW; }
    var svg = s("svg", { viewBox: "0 0 " + W + " " + Hh, width: W, height: Hh, class: "swx-chart", role: "img",
      "aria-label": "Kp, Ap and F10.7 over the last " + BACK_DAYS + " days and NOAA's Kp forecast, with the reentry " +
        "predictions still open on the same time axis. The table below holds the same values." });

    // day grid and labels, in the viewer's zone
    var mids = midnights(t0, t1), every = PW / Math.max(1, mids.length) < 46 ? 2 : 1;
    mids.forEach(function (t, i) {
      svg.appendChild(s("line", { x1: x(t), x2: x(t), y1: yTip - 4, y2: yF + hF, class: "swx-grid" }));
      if (i % every === 0 && x(t) < W - R - 30) svg.appendChild(s("text", { x: x(t) + 3, y: Hh - 8, class: "swx-tick" },
        fmt(isoOf(t), { time: false, zoneName: false })));
    });
    // now
    if (now > t0 && now < t1) {
      svg.appendChild(s("line", { x1: x(now), x2: x(now), y1: yTip - 4, y2: yF + hF, class: "swx-nowline" }));
      svg.appendChild(s("text", { x: x(now) + 4, y: yKp - 8, class: "swx-tick" }, fcast.length ? (narrow ? "forecast →" : "now · NOAA's forecast →") : "now"));
    }

    // row 1: open reentry predictions (time and window)
    svg.appendChild(s("text", { x: L, y: yTip - 6, class: "swx-title" }, !preds.length ? "No reentry prediction with a window still open" :
      narrow ? "Open reentry predictions (TIP)" :
      "Reentry predictions with a window still open (USSPACECOM TIP): predicted time and window"));
    preds.slice(0, lanes).forEach(function (p, i) {
      var c = ms(p.decay_epoch), half = (p.window_min || 0) * 60000, y = yTip + 8 + i * 16;
      var a = Math.max(t0, c - half), b = Math.min(t1, c + half);
      if (b > a) svg.appendChild(s("line", { x1: x(a), x2: x(b), y1: y, y2: y, class: "swx-tipspan" }));
      if (c >= t0 && c <= t1) svg.appendChild(s("circle", { cx: x(c), cy: y, r: 4, class: "swx-tipdot" }));
      var label = (p.name || "NORAD " + p.norad), lx = Math.min(Math.max(x(Math.min(c + half, t1)) + 6, L), W - R);
      var right = lx + label.length * 6.2 > W - R;
      svg.appendChild(s("text", right ? { x: Math.max(L, x(Math.max(a, t0)) - 6), y: y + 4, class: "swx-lab", "text-anchor": "end" } :
        { x: lx, y: y + 4, class: "swx-lab" }, label));
    });
    if (preds.length > lanes) svg.appendChild(s("text", { x: W - R, y: yTip - 6, class: "swx-tick", "text-anchor": "end" },
      "+" + (preds.length - lanes) + (narrow ? " more" : " more in the table below")));

    // row 2: Kp, 3-hour values, 0 to 9
    function yk(k) { return yKp + hKp - k / 9 * hKp; }
    svg.appendChild(s("text", { x: L, y: yKp - 8, class: "swx-title" }, narrow ? "Kp (3-hour values)" : "Kp, the planetary K index (3-hour values, 0 to 9)"));
    [0, 3, 6, 9].forEach(function (k) {
      svg.appendChild(s("line", { x1: L, x2: W - R, y1: yk(k), y2: yk(k), class: k ? "swx-grid" : "swx-axis" }));
      svg.appendChild(s("text", { x: L - 6, y: yk(k) + 4, class: "swx-tick", "text-anchor": "end" }, String(k)));
    });
    svg.appendChild(s("line", { x1: L, x2: W - R, y1: yk(4.67), y2: yk(4.67), class: "swx-thresh" }));
    svg.appendChild(s("text", { x: W - R, y: yk(4.67) - 4, class: "swx-tick", "text-anchor": "end" }, narrow ? "G1 (Kp 5)" : "G1 storm level starts here (Kp 5)"));
    var bw = Math.max(1.5, PW * H3 / (t1 - t0) - 2);
    function bar(r, cls) {
      var h = Math.max(1.5, r.kp / 9 * hKp), g = gLevel(r.kp);
      svg.appendChild(s("rect", { x: x(ms(r.t)) + 1, y: yKp + hKp - h, width: bw, height: h, rx: Math.min(2, bw / 2),
        class: cls + (g > 0 ? " storm" : "") }));
    }
    kp.forEach(function (r) { bar(r, "swx-kp" + (finalKp(r) ? "" : " est")); });
    fcast.forEach(function (r) { bar(r, "swx-kp fc"); });
    // one label per storm window: its level over its highest bar
    var wins = [], cur = null;
    kp.forEach(function (r) {
      var g = gLevel(r.kp), t = ms(r.t);
      if (!g) return;
      if (cur && t - cur.end < 9 * 3600000) { cur.end = t + H3; if (r.kp > cur.kp) { cur.kp = r.kp; cur.at = t; } }
      else { cur = { end: t + H3, kp: r.kp, at: t }; wins.push(cur); }
    });
    wins.forEach(function (w) {
      svg.appendChild(s("text", { x: x(w.at) + bw / 2 + 1, y: Math.max(yKp + 9, yk(w.kp) - 4), class: "swx-lab strong", "text-anchor": "middle" },
        "G" + gLevel(w.kp)));
    });
    if (!kp.length) svg.appendChild(s("text", { x: L + 6, y: yKp + hKp / 2, class: "swx-tick" }, "No Kp value held for these days"));

    // rows 3 and 4: daily Ap and F10.7 (UTC days, as NOAA gives them)
    function daily(y0, h, title, vals, cls, line) {
      svg.appendChild(s("text", { x: L, y: y0 - 15, class: "swx-title" }, title));
      svg.appendChild(s("line", { x1: L, x2: W - R, y1: y0 + h, y2: y0 + h, class: "swx-axis" }));
      var pts = [];
      for (var d = Math.floor(t0 / DAY) * DAY; d < t1; d += DAY) {
        var key = isoOf(d).slice(0, 10), val = vals[key];
        if (val !== undefined && val !== null && d + DAY > t0) pts.push({ d: d, v: typeof val === "object" ? val.ap : val, est: typeof val === "object" && val.status !== "observed" });
      }
      if (!pts.length) { svg.appendChild(s("text", { x: L + 6, y: y0 + h / 2 + 4, class: "swx-tick" }, "No value held for these days")); return; }
      var hi = Math.max.apply(null, pts.map(function (p) { return p.v; })), lo = line ? Math.min.apply(null, pts.map(function (p) { return p.v; })) : 0;
      var top = line ? hi + Math.max(2, (hi - lo) * 0.25) : Math.max(8, hi * 1.15), bot = line ? Math.max(0, lo - Math.max(2, (hi - lo) * 0.25)) : 0;
      function yy(val) { return y0 + h - (val - bot) / (top - bot) * h; }
      svg.appendChild(s("text", { x: L - 6, y: y0 + 4, class: "swx-tick", "text-anchor": "end" }, String(Math.round(top))));
      svg.appendChild(s("text", { x: L - 6, y: y0 + h + 4, class: "swx-tick", "text-anchor": "end" }, String(Math.round(bot))));
      var path = "";
      pts.forEach(function (p, i) {
        var a = Math.max(x(p.d), L), b = Math.min(x(p.d + DAY), W - R), mid = (a + b) / 2;
        if (line) {
          path += (i && pts[i - 1].d === p.d - DAY ? "L" : "M") + mid.toFixed(1) + " " + yy(p.v).toFixed(1);
          svg.appendChild(s("circle", { cx: mid, cy: yy(p.v), r: 3, class: cls + "-dot" }));
        } else if (b - a > 3) {
          svg.appendChild(s("rect", { x: a + 1, y: yy(p.v), width: b - a - 2, height: Math.max(1.5, y0 + h - yy(p.v)), rx: 2, class: cls + (p.est ? " est" : "") }));
        }
        if (i === pts.length - 1 || p.v === hi) svg.appendChild(s("text", { x: Math.min(mid, W - R - 10), y: Math.max(y0 + 2, yy(p.v) - 5), class: "swx-lab", "text-anchor": "middle" }, String(Math.round(p.v))));
      });
      if (line) svg.insertBefore(s("path", { d: path, class: cls }), svg.querySelector("." + cls + "-dot"));
    }
    daily(yAp, hAp, narrow ? "Ap (one value a UTC day)" : "Ap, the daily A index (one value a UTC day)", v.ap, "swx-ap", false);
    daily(yF, hF, narrow ? "F10.7 (solar flux units, a UTC day)" :
      "F10.7, the Sun's radio flux at 10.7 cm (solar flux units, one value a UTC day)", v.f107, "swx-f107", true);

    // hover: the values under the pointer
    var cross = s("line", { x1: 0, x2: 0, y1: yTip - 4, y2: yF + hF, class: "swx-cross", visibility: "hidden" });
    svg.appendChild(cross);
    var wrap = el("div", "swx-chart-wrap"), tip = el("div", "swx-tip");
    tip.hidden = true;
    function at(clientX) {
      var rect = svg.getBoundingClientRect(), px = (clientX - rect.left) * (W / rect.width);
      if (px < L || px > W - R) { tip.hidden = true; cross.setAttribute("visibility", "hidden"); return; }
      var t = t0 + (px - L) / PW * (t1 - t0), slot = Math.floor(t / H3) * H3, key = isoOf(slot), day = isoOf(Math.floor(t / DAY) * DAY).slice(0, 10);
      var row = kp.concat(fcast).filter(function (r) { return r.t === key; })[0];
      tip.textContent = "";
      tip.appendChild(el("strong", "", fmt(key) + " to " + fmt(isoOf(slot + H3), { date: false })));
      tip.appendChild(el("div", "", row ? "Kp " + kpText(row.kp) + ", " + gText(gLevel(row.kp)) + kpNote(row) : "Kp: no value held"));
      var a = v.ap[day], f = v.f107[day];
      tip.appendChild(el("div", "", "UTC day " + day + ": Ap " + apText(a) +
        ", F10.7 " + (f !== undefined ? f : "no value held")));
      preds.forEach(function (p) {
        var c = ms(p.decay_epoch), half = (p.window_min || 0) * 60000;
        if (slot + H3 >= c - half && slot <= c + half) tip.appendChild(el("div", "", "In the window of " + (p.name || "NORAD " + p.norad) +
          ": predicted " + fmt(p.decay_epoch)));
      });
      tip.hidden = false;
      cross.setAttribute("x1", px); cross.setAttribute("x2", px); cross.setAttribute("visibility", "visible");
      var left = (px / W) * rect.width;
      tip.style.left = Math.max(0, Math.min(rect.width - 250, left + 12)) + "px";  // CSSOM, which the CSP allows
      tip.style.top = "8px";
    }
    svg.addEventListener("pointermove", function (e) { at(e.clientX); });
    svg.addEventListener("pointerdown", function (e) { at(e.clientX); });
    svg.addEventListener("pointerleave", function () { tip.hidden = true; cross.setAttribute("visibility", "hidden"); });
    wrap.appendChild(svg); wrap.appendChild(tip);
    box.appendChild(wrap);

    var key = el("p", "small muted swx-key");
    [["swx-k grey", "Kp below storm level"], ["swx-k storm", "Kp at G1 or above (NOAA's G level written over the peak)"],
     ["swx-k est", "paler: an estimated value (NOAA's newest Kp, and most daily Ap)"],
     ["swx-k fc", "outline: NOAA's forecast, not a measurement"]].forEach(function (k) {
      var sp = el("span", "swx-key-item"); sp.appendChild(el("i", k[0])); sp.appendChild(document.createTextNode(k[1])); key.appendChild(sp);
    });
    key.appendChild(el("span", "swx-key-item", "Times in " + zoneName() + "; Ap and F10.7 are per UTC day."));
    box.appendChild(key);

    // the same values as a table
    var det = el("details", "how small"), sum = el("summary", "", "The same values as a table");
    det.appendChild(sum);
    var tb = el("table"), th = el("thead"), hr = el("tr");
    ["UTC day", "Highest Kp", "NOAA G level", "Ap", "F10.7 (sfu)"].forEach(function (h, i) { hr.appendChild(el("th", i ? "num" : "", h)); });
    th.appendChild(hr); tb.appendChild(th);
    var body = el("tbody");
    for (var d = Math.floor((t1 - DAY) / DAY) * DAY; d >= Math.floor(t0 / DAY) * DAY; d -= DAY) {
      var day = isoOf(d).slice(0, 10);
      var obs = kp.filter(function (r) { return r.t.slice(0, 10) === day; }), fc2 = fcast.filter(function (r) { return r.t.slice(0, 10) === day; });
      if (!obs.length && !fc2.length && v.ap[day] === undefined && v.f107[day] === undefined) continue;
      var top = Math.max.apply(null, (obs.length ? obs : fc2).map(function (r) { return r.kp; }));  // measured values first
      var tr = el("tr");
      tr.appendChild(el("td", "", day + (obs.length ? "" : fc2.length ? " (forecast)" : "")));
      tr.appendChild(el("td", "num", obs.length || fc2.length ? kpText(top) + (obs.length && obs.length < 8 ? " (" + obs.length + " of 8 values)" : "") : "no value held"));
      tr.appendChild(el("td", "num", obs.length || fc2.length ? gText(gLevel(top)) : ""));
      tr.appendChild(el("td", "num", apText(v.ap[day])));
      tr.appendChild(el("td", "num", v.f107[day] !== undefined ? String(v.f107[day]) : "no value held"));
      body.appendChild(tr);
    }
    tb.appendChild(body);
    var tw = el("div", "tbl-wrap"); tw.appendChild(tb); det.appendChild(tw);
    box.appendChild(det);
    box.appendChild(sourceLine(v));
  }

  /* ---- GEO belt: GOES particle flux, NOAA's measurements at geostationary orbit ---------------------------- */
  function fluxChart(series, level, label) {  // hourly values on a log scale against NOAA's level
    var W = 520, Hh = 166, L = 46, R = 10, T0 = 28, B = 24, PW = W - L - R, PH = Hh - T0 - B;
    var ts = series.map(function (p) { return ms(p[0]); }), t0 = ts[0], t1 = ts[ts.length - 1];
    if (!(t1 > t0)) return null;
    var vals = series.map(function (p) { return Math.max(p[1], 0.01); });
    var lo = Math.floor(Math.log10(Math.min.apply(null, vals.concat([level / 10])))), hi = Math.ceil(Math.log10(Math.max.apply(null, vals.concat([level * 2]))));
    function x(t) { return L + (t - t0) / (t1 - t0) * PW; }
    function y(val) { return T0 + PH - (Math.log10(Math.max(val, Math.pow(10, lo))) - lo) / (hi - lo) * PH; }
    var svg = s("svg", { viewBox: "0 0 " + W + " " + Hh, class: "swx-chart swx-flux", role: "img", "aria-label": label });
    for (var e = lo; e <= hi; e++) {
      svg.appendChild(s("line", { x1: L, x2: W - R, y1: y(Math.pow(10, e)), y2: y(Math.pow(10, e)), class: e === lo ? "swx-axis" : "swx-grid" }));
      svg.appendChild(s("text", { x: L - 6, y: y(Math.pow(10, e)) + 4, class: "swx-tick", "text-anchor": "end" }, Math.pow(10, e).toLocaleString()));
    }
    svg.appendChild(s("line", { x1: L, x2: W - R, y1: y(level), y2: y(level), class: "swx-thresh" }));
    svg.appendChild(s("text", { x: L, y: 12, class: "swx-tick" }, "Dashed line: NOAA's level, " + level.toLocaleString() + " pfu"));
    // an hour with no value breaks the line rather than being drawn across
    svg.appendChild(s("path", { class: "swx-f107", d: series.map(function (p, i) { return (i && ts[i] - ts[i - 1] < 1.5 * 3600000 ? "L" : "M") + x(ms(p[0])).toFixed(1) + " " + y(p[1]).toFixed(1); }).join("") }));
    svg.appendChild(s("text", { x: L, y: Hh - 6, class: "swx-tick" }, fmt(series[0][0])));
    svg.appendChild(s("text", { x: W - R, y: Hh - 6, class: "swx-tick", "text-anchor": "end" }, fmt(series[series.length - 1][0])));
    return svg;
  }
  function geoPanel() {
    var box = document.getElementById("swx-geo");
    if (!box) return;
    var v = view();
    box.textContent = "";
    if (!v) {
      box.appendChild(el("p", "muted small", liveState === "pending" ? "Reading Noisefloor's space weather file…" :
        "No reading: Orbit holds no copy of Noisefloor's space weather file yet and it could not be read from this browser."));
      return;
    }
    if (!v.current) box.appendChild(el("p", "small swx-stale", staleLine(v)));
    var p = v.particles || {}, alertAt = num(p.electrons_alert_pfu) || 1000;
    var tiles = el("div", "swx-tiles");
    function tile(title, r, level, levelText, above) {
      var t = el("div", "swx-tile");
      t.appendChild(el("div", "swx-tile-h", title));
      if (!r || num(r.value) === null) {
        t.appendChild(el("div", "swx-tile-v muted", "No reading"));
        t.appendChild(el("div", "pl", "Noisefloor's file holds no value for this."));
      } else {
        t.appendChild(el("div", "swx-tile-v" + (v.current ? "" : " muted"), flux(r.value) + " pfu"));
        t.appendChild(el("div", "pl", (v.current ? "" : "Last value held, not the present. ") + "Measured " + fmt(r.t) + (r.satellite ? " by " + r.satellite : "") + "."));
        t.appendChild(el("div", "pl", (r.value >= level ? above : "Below " + levelText) + " (" + level.toLocaleString() + " pfu)."));
        if (r.series && r.series.length > 3) {
          var ch = fluxChart(r.series, level, title + ", hourly values against NOAA's level of " + level + " pfu");
          if (ch) {
            t.appendChild(ch);
            t.appendChild(el("div", "pl", "Highest value in each hour" + (r.satellites && r.satellites.length ? ", by " + r.satellites.join(" then ") : "") +
              "; logarithmic scale."));
          }
        } else {
          t.appendChild(el("div", "pl", "One reading: this file holds no series of past hours."));
        }
      }
      tiles.appendChild(t);
    }
    tile("Electrons, 2 MeV and above", p.electrons_2mev, alertAt, "the level at which NOAA issues its electron flux alert",
      "At or above the level at which NOAA issues its electron flux alert");
    tile("Protons, 10 MeV and above", p.protons_10mev, 10, "NOAA's S1, the first level of its solar radiation storm scale",
      "At or above NOAA's S1, the first level of its solar radiation storm scale");
    box.appendChild(tiles);
    if (v.current && v.spacecraft_line) {
      var q = el("p", "small");
      q.appendChild(el("strong", "", "Noisefloor's line on satellite operations, from NOAA's scales: "));
      q.appendChild(document.createTextNode(v.spacecraft_line));
      box.appendChild(q);
    }
    box.appendChild(sourceLine(v));
  }

  function render() { reentryPanel(); geoPanel(); }
  window.OrbitSwx = {
    setSnapshot: function (d) { snap = d; if (!own && d && d.swx && d.swx.contract) own = d.swx; render(); },
    gText: gText, kpText: kpText
  };

  if (!document.getElementById("swx-reentry") && !document.getElementById("swx-geo")) return;
  if (T && T.onChange) T.onChange(render);
  var timer = null;
  window.addEventListener("resize", function () { clearTimeout(timer); timer = setTimeout(reentryPanel, 150); });
  fetch("data/swx.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) { if (d && d.contract) own = d; }).catch(function () { /* the live file may still answer */ })
    .then(function () {
      render();
      var ctl = typeof AbortController === "function" ? new AbortController() : null;
      var stop = setTimeout(function () { if (ctl) ctl.abort(); }, 10000);
      return fetch(LIVE, ctl ? { signal: ctl.signal } : {}).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
        clearTimeout(stop);
        live = reduce(d);
        liveState = live ? "ok" : "failed";
      });
    }).catch(function () { liveState = "failed"; }).then(render);
})();
