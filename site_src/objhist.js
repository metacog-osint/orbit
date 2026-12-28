/* The element-set history of an object near geostationary orbit, on its object page (method.md, "Element-set history near
   GEO"). Reads data/history/geo/index.json, then this object's file for each year it has sets in (orbit/geohistory.py). Three
   charts on one time axis: mean longitude, drift along the belt and inclination, one point per public element set. The table under
   them gives the same sets. Epochs are stored in UTC and shown in the viewer's zone (tic-time.js). No inline scripts (CSP). */
(function () {
  "use strict";
  var SVG = "http://www.w3.org/2000/svg", DAY = 86400000, GAP = 7 * DAY, FIRST_ROWS = 10;
  var PERIODS = [["30", "30 days"], ["90", "90 days"], ["all", "All"]];
  var T = window.TicTime;
  var index = null, sets = [], period = "all", allRows = false, tableOpen = false, norad = null, at = null, drawn = 0;

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function s(tag, attrs, text) {
    var e = document.createElementNS(SVG, tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function getJson(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function when(iso) { return T ? T.format(iso, { year: true }) : iso.replace("T", " "); }
  function dayOf(iso) { return T ? T.format(iso, { year: true, time: false }) : iso.slice(0, 10); }
  function wrap(x) { return ((x + 180) % 360 + 360) % 360 - 180; }
  function lonText(x, dp) {
    var v = wrap(x), t = Math.abs(v).toFixed(dp);
    return t + "°" + (Number(t) === 0 || Number(t) === 180 ? "" : v < 0 ? "W" : "E");
  }
  function signed(x, dp) { var t = Math.abs(x).toFixed(dp); return (Number(t) === 0 ? "" : x < 0 ? "−" : "+") + t; }

  /* {cols, objects} files, oldest year first, to one list of sets. */
  function rowsOf(docs, key) {
    var out = [];
    docs.forEach(function (d) {
      var c = {};
      d.cols.forEach(function (name, i) { c[name] = i; });
      (d.objects[key] || []).forEach(function (r) {
        out.push({ iso: r[c.epoch] + "Z", t: Date.parse(r[c.epoch] + "Z"), n: r[c.n], e: r[c.e], i: r[c.i], lon: r[c.lon], drift: r[c.drift_deg_day],
          raan: r[c.raan], argp: r[c.argp], ma: r[c.M] });
      });
    });
    return out.sort(function (a, b) { return a.t - b.t; });
  }
  /* Longitudes on a line without the jump at 180 degrees, unless the object goes most of the way round. */
  function unroll(list) {
    var prev = null, out = list.map(function (r) {
      prev = prev === null ? r.lon : prev + wrap(r.lon - prev);
      return prev;
    });
    var span = Math.max.apply(null, out) - Math.min.apply(null, out);
    return span > 300 ? { v: list.map(function (r) { return r.lon; }), round: true } : { v: out, round: false };
  }
  function niceStep(span, n) {
    var raw = span / n, p = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), k = raw / p;
    return (k <= 1 ? 1 : k <= 2 ? 2 : k <= 5 ? 5 : 10) * p;
  }
  function scale(v, least, floor) {
    var lo = Math.min.apply(null, v), hi = Math.max.apply(null, v), mid = (lo + hi) / 2;
    if (hi - lo < least) { lo = mid - least / 2; hi = mid + least / 2; }
    if (floor !== undefined && lo < floor) { hi += floor - lo; lo = floor; }
    var step = niceStep(hi - lo, 3);
    return { lo: Math.floor(lo / step + 1e-9) * step, hi: Math.ceil(hi / step - 1e-9) * step, step: step,
             dp: Math.max(0, Math.min(3, -Math.floor(Math.log(step) / Math.LN10 + 1e-9))) };
  }
  function timeTicks(t0, t1, width) {
    var out = [], room = Math.max(2, Math.floor(width / 80)), days = (t1 - t0) / DAY, d;
    if (days / room > 14) {                                  // the first of a month, every 1, 2, 3, 6 or 12 months
      var every = [1, 2, 3, 6, 12].filter(function (m) { return days / 30.4 / m <= room; })[0] || 12, a = new Date(t0);
      for (d = Date.UTC(a.getUTCFullYear(), 0, 1); d <= t1; d = Date.UTC(new Date(d).getUTCFullYear(), new Date(d).getUTCMonth() + every, 1))
        if (d >= t0) out.push(d);
    } else {
      var step = [1, 2, 5, 7, 14].filter(function (k) { return days / k <= room; })[0] || 14;
      for (d = Math.ceil(t1 / DAY - 1) * DAY; d >= t0; d -= step * DAY) out.unshift(d);
    }
    return out;
  }
  var MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
  function tickText(t) { var d = new Date(t); return d.getUTCDate() + " " + MONTHS[d.getUTCMonth()] + " " + d.getUTCFullYear(); }

  function chart(box, list, t0, t1) {
    var W = Math.max(280, Math.min(900, box.clientWidth || 640)), L = 62, R = 14, H = 116, HEAD = 30, FOOT = 24;
    var lon = unroll(list);
    var lonScale = scale(lon.v, 0.4);
    if (lon.round) lonScale = { lo: -180, hi: 180, step: 90, dp: 0 };
    var drift = list.map(function (r) { return r.drift; }), inc = list.map(function (r) { return r.i; });
    var panels = [
      { title: "Mean longitude", v: lon.v, y: lonScale, text: function (x) { return lonText(x, lonScale.dp); }, round: lon.round },
      { title: "Drift along the belt, degrees a day (east is positive)", v: drift, y: scale(drift.concat([0]), 0.1), zero: true },
      { title: "Inclination, degrees", v: inc, y: scale(inc, 0.1, 0) }];
    var total = panels.length * (HEAD + H) + FOOT + 8;
    var svg = s("svg", { "class": "oh-chart", viewBox: "0 0 " + W + " " + total, width: W, height: total, role: "img", tabindex: "0",
      "aria-label": "Mean longitude, drift and inclination of " + list.length + " element sets, " + dayOf(list[0].iso) + " to " + dayOf(list[list.length - 1].iso) +
        ". The arrow keys step from set to set. The table below has the same numbers." });
    function X(t) { return L + (t - t0) / (t1 - t0) * (W - L - R); }
    var ticks = timeTicks(t0, t1, W - L - R), marks = [];
    panels.forEach(function (p, k) {
      var top = 8 + k * (HEAD + H) + HEAD, h = H - 18;
      function Y(v) { return top + h - (v - p.y.lo) / (p.y.hi - p.y.lo) * h; }
      svg.appendChild(s("text", { "class": "oh-title", x: 0, y: top - 14 }, p.title));
      for (var g = p.y.lo; g <= p.y.hi + p.y.step / 1000; g += p.y.step) {
        svg.appendChild(s("line", { "class": p.zero && Math.abs(g) < p.y.step / 1000 ? "oh-zero" : "oh-grid", x1: L, x2: W - R, y1: Y(g).toFixed(1), y2: Y(g).toFixed(1) }));
        svg.appendChild(s("text", { "class": "oh-y", x: L - 6, y: (Y(g) + 4).toFixed(1), "text-anchor": "end" },
          p.text ? p.text(g) : p.zero ? signed(g, p.y.dp) : g.toFixed(p.y.dp)));
      }
      ticks.forEach(function (t) { svg.appendChild(s("line", { "class": "oh-grid", x1: X(t).toFixed(1), x2: X(t).toFixed(1), y1: top, y2: top + h })); });
      var path = "", run = 0, dots = [];
      list.forEach(function (r, i) {
        var cut = !i || r.t - list[i - 1].t > GAP || (p.round && Math.abs(p.v[i] - p.v[i - 1]) > 180);
        if (cut && run === 1) dots.push(i - 1);
        run = cut ? 1 : run + 1;
        path += (cut ? "M" : "L") + X(r.t).toFixed(1) + " " + Y(p.v[i]).toFixed(1);
      });
      if (run === 1) dots.push(list.length - 1);
      svg.appendChild(s("path", { "class": "oh-line", d: path }));
      dots.forEach(function (i) { svg.appendChild(s("circle", { "class": "oh-dot", cx: X(list[i].t).toFixed(1), cy: Y(p.v[i]).toFixed(1), r: 3 })); });
      marks.push({ y: Y, v: p.v, dot: s("circle", { "class": "oh-dot", r: 4, visibility: "hidden" }) });
    });
    ticks.forEach(function (t) {
      var x = X(t);
      if (x > L + 24 && x < W - R - 24) svg.appendChild(s("text", { "class": "oh-x", x: x.toFixed(1), y: total - 8, "text-anchor": "middle" }, tickText(t)));
    });
    var cross = s("line", { "class": "oh-cross", y1: 8 + HEAD, y2: total - FOOT - 8, visibility: "hidden" });
    svg.appendChild(cross);
    marks.forEach(function (m) { svg.appendChild(m.dot); });
    var tip = el("div", "oh-tip");
    tip.hidden = true;
    function show(i) {
      at = i;
      var r = list[i], x = X(r.t);
      cross.setAttribute("x1", x); cross.setAttribute("x2", x); cross.setAttribute("visibility", "visible");
      marks.forEach(function (m) { m.dot.setAttribute("cx", x); m.dot.setAttribute("cy", m.y(m.v[i])); m.dot.setAttribute("visibility", "visible"); });
      tip.textContent = "";
      [[lonText(r.lon, 2), "mean longitude"], [signed(r.drift, 3) + "° a day", "drift"], [r.i.toFixed(3) + "°", "inclination"]].forEach(function (f) {
        var line = el("div");
        line.appendChild(el("strong", "", f[0]));
        line.appendChild(document.createTextNode(" " + f[1]));
        tip.appendChild(line);
      });
      tip.appendChild(el("div", "muted", when(r.iso)));
      tip.hidden = false;
      var k = svg.getBoundingClientRect().width / W, w = tip.offsetWidth;
      tip.style.left = Math.max(0, Math.min(W * k - w, x * k + (x * k + w + 14 > W * k ? -w - 10 : 10))) + "px";
    }
    function hide() {
      at = null; tip.hidden = true; cross.setAttribute("visibility", "hidden");
      marks.forEach(function (m) { m.dot.setAttribute("visibility", "hidden"); });
    }
    function nearest(t) {
      var lo = 0, hi = list.length - 1;
      while (hi - lo > 1) { var m = (lo + hi) >> 1; if (list[m].t < t) lo = m; else hi = m; }
      return t - list[lo].t < list[hi].t - t ? lo : hi;
    }
    svg.addEventListener("pointermove", function (e) {
      var b = svg.getBoundingClientRect(), x = (e.clientX - b.left) / b.width * W;
      show(nearest(t0 + (x - L) / (W - L - R) * (t1 - t0)));
    });
    svg.addEventListener("pointerleave", hide);
    svg.addEventListener("blur", hide);
    svg.addEventListener("keydown", function (e) {
      var i = at === null ? list.length - 1 : at;
      if (e.key === "ArrowLeft") i = at === null ? i : Math.max(0, i - 1);
      else if (e.key === "ArrowRight") i = Math.min(list.length - 1, i + 1);
      else if (e.key === "Home") i = 0;
      else if (e.key === "End") i = list.length - 1;
      else if (e.key === "Escape") { hide(); return; }
      else return;
      e.preventDefault();
      show(i);
    });
    var hold = el("div", "oh-wrap");
    hold.appendChild(svg); hold.appendChild(tip);
    box.appendChild(hold);
  }

  function table(box, list) {
    var d = el("details", "oh-table small");
    d.open = tableOpen;
    d.appendChild(el("summary", "", "The element sets as a table"));
    d.addEventListener("toggle", function () { tableOpen = d.open; });
    var head = ["Epoch", "Mean longitude", "Drift, ° a day", "Inclination", "Eccentricity", "Revolutions a day"];
    var t = el("table"), th = el("thead"), tr = el("tr"), tb = el("tbody");
    head.forEach(function (h) { tr.appendChild(el("th", "", h)); });
    th.appendChild(tr); t.appendChild(th); t.appendChild(tb);
    var newest = list.slice().reverse();
    function fill() {
      tb.textContent = "";
      (allRows ? newest : newest.slice(0, FIRST_ROWS)).forEach(function (r) {
        var row = el("tr");
        [when(r.iso), lonText(r.lon, 2), signed(r.drift, 3), r.i.toFixed(4) + "°", r.e.toFixed(6), r.n.toFixed(6)].forEach(function (c, i) {
          var td = el("td", "", c);
          td.setAttribute("data-label", head[i]);
          row.appendChild(td);
        });
        tb.appendChild(row);
      });
    }
    fill();
    var w = el("div", "tbl-wrap");
    w.appendChild(t); d.appendChild(w);
    if (!allRows && newest.length > FIRST_ROWS) {
      var b = el("button", "linkish small", "Show all " + newest.length.toLocaleString());
      b.type = "button";
      b.addEventListener("click", function () { allRows = true; fill(); b.remove(); });
      d.appendChild(b);
    }
    box.appendChild(d);
  }

  function render() {
    var box = document.getElementById("obj-hist");
    if (!box || !sets.length) return;
    box.textContent = "";
    var end = Date.parse(index.newest_epoch), from = period === "all" ? sets[0].t : end - period * DAY;
    var list = sets.filter(function (r) { return r.t >= from; }), newest = sets[sets.length - 1];
    box.appendChild(el("p", "small muted", "Orbit holds " + sets.length.toLocaleString() + " public element sets for this object, from " + dayOf(sets[0].iso) +
      " to " + dayOf(newest.iso) + ". Each point is one set, at its epoch. Mean longitude is the place on the belt the object is over on average, " +
      "and drift is how fast that place moves."));
    var pick = el("span", "view-pick");
    pick.setAttribute("role", "group"); pick.setAttribute("aria-label", "Period");
    PERIODS.forEach(function (p) {
      var b = el("button", "", p[1]);
      b.type = "button";
      b.setAttribute("aria-pressed", String(period === p[0]));
      b.addEventListener("click", function () { period = p[0]; allRows = false; render(); box.querySelector('[aria-pressed="true"]').focus(); });
      pick.appendChild(b);
    });
    var ctl = el("div", "oh-ctl");
    ctl.appendChild(pick);
    box.appendChild(ctl);
    if (list.length > 1) {
      chart(box, list, from, Math.max(end, newest.t));
      table(box, list);
    } else {
      box.appendChild(el("p", "", (list.length ? "There is one public set" : "There is no public set") + " in this period. The newest is dated " + when(newest.iso) + "."));
    }
    box.appendChild(el("p", "small muted", "Orbit reads the sets twice a day, so a set that was replaced between two readings is missing. The line breaks where " +
      "more than 7 days pass between sets. A step can be a manoeuvre or a poor fit of one set, and the chart does not tell them apart. The dates under the chart are UTC days."));
    var src = el("p", "small muted", index.source + ". Mean longitude and drift are Orbit's arithmetic. The same sets as JSON, in a file shared with other objects: ");
    years().forEach(function (y, i) {
      if (i) src.appendChild(document.createTextNode(", "));
      var a = el("a", "", y);
      a.href = fileOf(y);
      src.appendChild(a);
    });
    src.appendChild(document.createTextNode("."));
    box.appendChild(src);
    drawn = box.clientWidth;
  }
  function years() { return Object.keys(index.objects[norad]).sort(); }
  function fileOf(y) { return "data/history/geo/" + y + "/" + ("0" + (Number(norad) % 100)).slice(-2) + ".json"; }

  norad = (new URLSearchParams(location.search).get("n") || "").trim().replace(/^S?0*(?=\d)/i, "");
  if (!/^\d+$/.test(norad)) return;
  getJson("data/history/geo/index.json").then(function (doc) {
    if (!doc || !doc.objects || !doc.objects[norad]) return;      // not near GEO since the files begin
    index = doc;
    var card = document.getElementById("obj-hist-card"), box = document.getElementById("obj-hist");
    card.hidden = false;
    box.textContent = "Loading…";
    return Promise.all(years().map(function (y) { return getJson(fileOf(y)); })).then(function (docs) {
      sets = rowsOf(docs.filter(Boolean), norad);
      if (!sets.length || docs.some(function (d) { return !d; })) { sets = []; box.textContent = "The element-set history could not be loaded."; return; }
      render();
      var r = sets[sets.length - 1];                         // the globe can draw the newest set (object.js)
      document.dispatchEvent(new CustomEvent("orbit-history", { detail: { norad: norad, elements: { epoch: r.iso.slice(0, 19), n: r.n, e: r.e, i: r.i, raan: r.raan, argp: r.argp, ma: r.ma } } }));
    });
  });
  if (T && T.onChange) T.onChange(render);
  var wait = null;
  window.addEventListener("resize", function () {
    clearTimeout(wait);
    wait = setTimeout(function () {
      var box = document.getElementById("obj-hist");
      if (sets.length && box && Math.abs(box.clientWidth - drawn) > 8) render();
    }, 150);
  });
})();
