/* Orbit changes page (orbit-2.108): reads data/geo/belt-moves.json (orbit/beltmoves.py) and draws one row per satellite, in groups, with
   its height chart and its separate steps under it. The watched satellites' finer list is app.js's. No inline scripts or styles (CSP). */
(function () {
  "use strict";
  var T = window.TicTime, doc = null, events = {}, opened = null;
  var BIG = { US: "us", CN: "cn", RU: "ru" };
  var NS = "http://www.w3.org/2000/svg";
  var REGION = null;
  try { REGION = new Intl.DisplayNames(["en"], { type: "region" }); } catch (e) { REGION = null; }

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function svg(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text != null) e.textContent = text;
    return e;
  }
  function when(iso) { return T ? T.format(iso) : iso.slice(0, 16).replace("T", " ") + " UTC"; }
  function day(iso) { return T ? T.format(iso, { time: false }) : iso.slice(0, 10); }
  function lon(x) { return Math.abs(x).toFixed(1) + "°" + (x < 0 ? "W" : "E"); }
  function signed(v) { v = Math.round(v); return v > 0 ? "+" + v : v < 0 ? "−" + (-v) : "0"; }
  /* The file's sentences hold times as [[ISO]] and spans as [[ISO|ISO]]; each is written in the reader's time zone. */
  function sentence(text) {
    return text.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, function (_, a, b) {
      if (!b) return day(a);
      return day(a) === day(b) ? "on " + day(a) : "between " + day(a) + " and " + day(b);
    });
  }
  function drift(d) { return Math.abs(d) < doc.rule.kept_deg_day ? "holding its place" : "drifting " + (d < 0 ? "west " : "east ") + Math.abs(d).toFixed(1) + "° a day"; }
  function height(low, high) {
    if (low >= 0) return low + " to " + high + " km above the belt";
    if (high <= 0) return -high + " to " + -low + " km below the belt";
    return -low + " km below to " + high + " km above the belt";
  }
  function owner(e) {
    var s = el("span", "cc g-" + (BIG[e.cc] || "other")), name = e.cc;
    if (e.cc) {
      var img = document.createElement("img");
      img.src = "flags/" + e.cc.toLowerCase() + ".svg"; img.alt = ""; img.loading = "lazy"; img.width = 16; img.height = 12;
      img.onerror = function () { if (img.parentNode) img.parentNode.removeChild(img); };
      s.appendChild(img);
      try { name = (REGION && REGION.of(e.cc)) || e.cc; } catch (x) { name = e.cc; }
    }
    s.appendChild(document.createTextNode(e.cc || e.owner || "?"));
    s.title = name || "Space-Track owner code " + (e.owner || "not given");
    return s;
  }
  function chart(e) {  // the average as a line, the low point to the high point as a band
    var P = e.track;
    if (P.length < 4) return null;
    var W = 360, H = 190, L = 46, R = 10, Tp = 12, B = 28, zone = doc.rule.zone_km;
    var t0 = Date.parse(P[0][0]), t1 = Date.parse(doc.at_utc);
    var lo = Math.min.apply(null, P.map(function (p) { return p[2]; }).concat([0]));
    var hi = Math.max.apply(null, P.map(function (p) { return p[3]; }).concat([0]));
    var step = [5, 10, 25, 50, 100, 200, 250, 500, 1000, 2500, 5000].filter(function (q) { return (hi - lo) / q <= 4.5; })[0] || 10000;
    var y0 = Math.floor(lo / step) * step, y1 = Math.max(Math.ceil(hi / step) * step, y0 + step);
    var X = function (iso) { return (L + (Date.parse(iso) - t0) / (t1 - t0) * (W - L - R)).toFixed(1); };
    var Y = function (v) { return (Tp + (y1 - v) / (y1 - y0) * (H - Tp - B)).toFixed(1); };
    var s = svg("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "class": "bm-chart",
      "aria-label": "Height of " + e.name + " above the belt from " + day(P[0][0]) + " to " + day(doc.at_utc) });
    for (var v = y0; v <= y1; v += step) {
      s.appendChild(svg("line", { x1: L, x2: W - R, y1: Y(v), y2: Y(v), "class": v === 0 ? "bm-zero" : "bm-grid" }));
      s.appendChild(svg("text", { x: L - 8, y: +Y(v) + 4, "text-anchor": "end" }, signed(v)));
    }
    for (var i = 0; i < 4; i++) {
      s.appendChild(svg("text", { x: L + (W - L - R) * i / 3, y: H - 8, "text-anchor": i === 0 ? "start" : i === 3 ? "end" : "middle" },
        day(new Date(t0 + (t1 - t0) * i / 3).toISOString())));
    }
    var pts = function (k) { return P.map(function (p) { return X(p[0]) + "," + Y(p[k]); }); };
    s.appendChild(svg("polygon", { points: pts(3).concat(pts(2).reverse()).join(" "), "class": "bm-band" }));
    var edges = [zone, -zone].filter(function (z) { return z < y1 && z > y0; });
    edges.forEach(function (z) { s.appendChild(svg("line", { x1: L, x2: W - R, y1: Y(z), y2: Y(z), "class": "bm-edge" })); });
    s.appendChild(svg("polyline", { points: pts(1).join(" "), "class": "bm-line" }));
    var f = el("figure", "bm-fig");
    f.appendChild(el("figcaption", "muted small", "Height above the belt in kilometres. The line is the average and the band runs from " +
      "the low point to the high point." + (edges.length ? " A dashed line is an edge of the protected zone." : "")));
    f.appendChild(s);
    return f;
  }
  function steps(e) {
    if (!e.steps.length) return el("p", "small", "No separate change in height is listed for this satellite.");
    var t = el("table"), th = el("thead"), tr = el("tr"), tb = el("tbody");
    var head = ["Between these two readings", "Average height", "Size"];
    head.forEach(function (h) { var c = el("th", "", h); c.scope = "col"; tr.appendChild(c); });
    th.appendChild(tr); t.appendChild(th);
    e.steps.slice().reverse().forEach(function (s) {
      var r = el("tr");
      [when(s.from) + " to " + when(s.to), signed(s.height_from) + " to " + signed(s.height_to) + " km",
        "about " + (s.dv_ms < 10 ? s.dv_ms.toFixed(1) : Math.round(s.dv_ms)) + " m/s"].forEach(function (x, i) {
        var c = el("td", "", x); c.setAttribute("data-label", head[i]); r.appendChild(c);
      });
      tb.appendChild(r);
    });
    t.appendChild(tb);
    var w = el("div", "tbl-wrap bm-steps");
    w.appendChild(t);
    return w;
  }
  function row(e, open) {
    var d = el("details", "bm-row"), s = el("summary"), a = el("span", "bm-who"), c = el("span", "bm-now");
    d.id = "sat-" + e.norad; d.open = open;
    a.appendChild(el("span", "bm-name", e.name));
    a.appendChild(owner(e));
    if (e["new"]) a.appendChild(el("span", "bm-new", "Changed this week"));
    s.appendChild(a);
    s.appendChild(el("span", "bm-text", sentence(e.text)));
    c.appendChild(el("span", "", lon(e.newest.lon) + (e.group === "unseen" ? " when last seen" : ", " + drift(e.newest.drift))));
    c.appendChild(el("span", "muted", height(e.newest.low, e.newest.high)));
    c.appendChild(el("span", "muted", "Read " + when(e.newest.t)));
    s.appendChild(c); d.appendChild(s);
    var b = el("div", "bm-more");
    if (e.statement) {
      var p = el("p", "small");
      p.appendChild(el("strong", "", "Operator’s statement. "));
      p.appendChild(document.createTextNode(e.statement.publisher + " said on " + day(e.statement.date + "T12:00:00Z") + ": " + e.statement.says + " "));
      var n = el("a", "", "Read the notice (" + e.statement.language + ")");
      n.href = e.statement.url; n.rel = "noopener"; p.appendChild(n);
      b.appendChild(p);
    }
    if (e.tilt) b.appendChild(el("p", "small", "The tilt of its orbit reads " + e.tilt.deg_from + "° in the element set of " + when(e.tilt.from) +
      " and " + e.tilt.deg_to + "° in the next one, of " + when(e.tilt.to) + ". The sets cannot say whether that was a manoeuvre, a poor " +
      "fit or two objects mixed up, so it is not listed as a change."));
    var g = el("div", "bm-two"), f = chart(e);
    if (f) g.appendChild(f);
    g.appendChild(steps(e)); b.appendChild(g);
    var links = el("p", "small"), o = el("a", "", "Everything Orbit holds on " + e.name);
    o.href = "object.html?n=" + e.norad; links.appendChild(o);
    links.appendChild(document.createTextNode(". "));
    var g2 = el("a", "", "Show it on the GEO page");
    g2.href = "geo.html#g=" + encodeURIComponent("s:" + e.norad); links.appendChild(g2);
    if (events[e.norad]) {
      links.appendChild(document.createTextNode(". "));
      var m = el("a", "", "Its " + (events[e.norad] === 1 ? "change" : events[e.norad] + " changes") + " by the finer test for watched satellites");
      m.href = "#mv-" + e.norad; links.appendChild(m);
    }
    b.appendChild(links); d.appendChild(b);
    return d;
  }
  function draw() {
    var box = $("belt-body");
    if (!box || !doc) return;
    if (doc.error || !doc.satellites) {
      $("belt-lede").textContent = "";
      box.textContent = "The list of moves was not worked out on Orbit's last run.";
      return;
    }
    var all = doc.satellites, fresh = all.filter(function (e) { return e["new"]; }).map(function (e) { return e.name; });
    var names = fresh.slice(0, 6), more = fresh.length - names.length;
    if (more) names.push(more + " more");
    $("belt-lede").textContent = all.length + (all.length === 1 ? " satellite is listed. " : " satellites are listed. ") +
      (fresh.length ? (fresh.length === 1 ? "One of them" : fresh.length + " of them") + " changed orbit in the last seven days: " +
        (names.length > 1 ? names.slice(0, -1).join(", ") + " and " : "") + names[names.length - 1] + "." :
        "None of them changed orbit in the last seven days.");
    $("belt-asof").textContent = "Worked out " + when(doc.at_utc) + " from " + doc.payloads.toLocaleString("en-US") +
      " payloads near the belt. Dates and times are in your time zone.";
    var keep = opened || (all.length ? [String(all[0].norad)] : []);
    box.textContent = "";
    doc.groups.forEach(function (g) {
      if (!g.count) return;
      var s = el("section", "bm-group"), h = el("h3", "", g.title + " "), list = el("div", "bm-list");
      h.appendChild(el("span", "muted", "(" + g.count + ")"));
      s.appendChild(h); s.appendChild(el("p", "muted", g.what));
      all.filter(function (e) { return e.group === g.key; }).forEach(function (e) { list.appendChild(row(e, keep.indexOf(String(e.norad)) >= 0)); });
      s.appendChild(list); box.appendChild(s);
    });
    var ul = $("belt-limits");
    ul.textContent = "";
    doc.limits.forEach(function (x) { ul.appendChild(el("li", "", x)); });
    if (!opened) follow();
  }
  function follow() {  // #sat-<number> opens that row; #maneuvers and #mv-<number> open the watched satellites' list
    var id = location.hash.slice(1);
    if (/^(maneuvers|maneuver-body|mv-\d+)$/.test(id)) $("watched-fold").open = true;
    var x = /^(sat|mv)-\d+$/.test(id) && $(id);
    if (x) { if (x.tagName === "DETAILS") x.open = true; x.scrollIntoView(); }
  }
  function redraw() {
    opened = [].map.call(document.querySelectorAll(".bm-row[open]"), function (d) { return d.id.slice(4); });
    draw();
  }
  follow();
  window.addEventListener("hashchange", follow);
  if (T && T.onChange) T.onChange(redraw);
  var get = function (u) { return fetch(u, { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); };
  get("data/geo/belt-moves.json").then(function (d) { doc = d || { error: "not read" }; draw(); });
  get("data/snapshot.json").then(function (s) {
    var ev = ((s || {}).maneuvers || {}).events || [], low = ev.filter(function (e) { return e.regime === "LEO"; });
    ev.forEach(function (e) { events[e.norad] = (events[e.norad] || 0) + 1; });
    if (s) {
      $("low-orbit").textContent = low.length ? "The finer test lists " + low.length + (low.length === 1 ? " change" : " changes") +
        " in low orbit in the last 30 days: " + low.map(function (e) { return e.gcat_name || e.name; })
        .filter(function (x, i, a) { return a.indexOf(x) === i; }).join(", ") + "." :
        "No orbit change is listed for the watched satellites in low orbit in the last 30 days.";
      $("watched-count").textContent = "Show the " + (ev.length === 1 ? "one change" : ev.length + " changes") + " the finer test lists";
    }
    if (doc) { redraw(); }
  });
})();
