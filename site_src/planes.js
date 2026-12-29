/* Sun-synchronous planes (ideas#1016): a clock dial of node local times from data/sso.json (orbit/sso.py), for all
   owners, one owner (?cc=CN) or one name family (?f=YAOGAN-43), with the count of satellites in each plane.
   No inline styles (CSP): colours come from classes in style.css. */
(function () {
  "use strict";
  var SVG = "http://www.w3.org/2000/svg";
  var q = new URLSearchParams(location.search);
  var data = null, rows = [];
  var R0 = 60, R1 = 190, H0 = 300, H1 = 1500, PLANE_MIN = 8;
  var BIG = { US: "us", CN: "cn", RU: "ru", SU: "ru" };

  if (window.TicTime) window.TicTime.mountSettings(document.getElementById("time-settings"));

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function sv(tag, attrs, text) {
    var e = document.createElementNS(SVG, tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text != null) e.textContent = text;
    return e;
  }
  function hhmm(h) {
    var m = Math.round(h * 60) % 1440, hh = Math.floor(m / 60), mm = m % 60;
    return (hh < 10 ? "0" : "") + hh + ":" + (mm < 10 ? "0" : "") + mm;
  }
  function num(x, dp) { return x == null ? "–" : Number(x).toLocaleString(undefined, { maximumFractionDigits: dp || 0 }); }
  function xy(lt, h) {  // noon at the top, clockwise
    var r = R0 + Math.max(0, Math.min(1, (h - H0) / (H1 - H0))) * (R1 - R0 - 12);
    var a = (lt - 12) / 24 * 2 * Math.PI;
    return [200 + r * Math.sin(a), 200 - r * Math.cos(a)];
  }
  function pick() {
    var mode = q.get("f") ? "f" : q.get("cc") ? "cc" : "all", v = q.get(mode) || "";
    return { mode: mode, value: v, rows: mode === "all" ? rows : rows.filter(function (r) { return (mode === "f" ? r.family : r.cc) === v; }) };
  }
  /* Planes: sorted by node time, a new plane at each gap over PLANE_MIN minutes, starting after the widest gap so a
     plane across midnight stays whole. */
  function planes(sel) {
    var s = sel.slice().sort(function (a, b) { return a.ltdn - b.ltdn; });
    if (!s.length) return [];
    var widest = 0, at = 0;
    s.forEach(function (r, i) {
      var nx = s[(i + 1) % s.length], gap = ((nx.ltdn - r.ltdn) + 24) % 24 * 60;
      if (s.length === 1 || gap > widest) { widest = gap; at = (i + 1) % s.length; }
    });
    s = s.slice(at).concat(s.slice(0, at));
    var out = [], cur = [s[0]];
    for (var i = 1; i < s.length; i++) {
      var gap = ((s[i].ltdn - s[i - 1].ltdn) + 24) % 24 * 60;
      if (gap > PLANE_MIN) { out.push(cur); cur = []; }
      cur.push(s[i]);
    }
    out.push(cur);
    return out;
  }
  function dial(sel, ps) {
    var box = document.getElementById("dial");
    box.textContent = "";
    var svg = sv("svg", { viewBox: "0 0 400 400", role: "img", "aria-label": "Clock dial of descending node local times" });
    [H0, 600, 900, 1200, H1].forEach(function (h) { svg.appendChild(sv("circle", { "class": "ring", cx: 200, cy: 200, r: xy(12, h)[1] < 200 ? 200 - xy(12, h)[1] : 0 })); });
    for (var hr = 0; hr < 24; hr++) {
      var a = xy(hr, H1 + 40), b = xy(hr, H1 + 120);
      svg.appendChild(sv("line", { "class": "tick", x1: a[0].toFixed(1), y1: a[1].toFixed(1), x2: b[0].toFixed(1), y2: b[1].toFixed(1) }));
      if (hr % 3 === 0) {
        var t = xy(hr, H1 + 330);
        svg.appendChild(sv("text", { "class": "hour", x: t[0].toFixed(1), y: t[1].toFixed(1) }, (hr < 10 ? "0" : "") + hr + ":00"));
      }
    }
    svg.appendChild(sv("circle", { "class": "sun", cx: 200, cy: 8, r: 5 }));
    sel.forEach(function (r) {
      var p = xy(r.ltdn, r.h_km);
      var c = sv("circle", { "class": "dial-dot g-" + (BIG[r.cc] || "other"), cx: p[0].toFixed(1), cy: p[1].toFixed(1), r: sel.length > 600 ? 1.6 : 3 });
      c.appendChild(sv("title", {}, r.name + " · " + (r.cc || "owner unknown") + " · descending " + hhmm(r.ltdn) + " · " + num(r.h_km) + " km"));
      svg.appendChild(c);
    });
    if (ps.length <= 40) {
      ps.forEach(function (p) {
        if (p.length < 2) return;
        var m = p[Math.floor(p.length / 2)].ltdn, t = xy(m, H1 + 200);
        svg.appendChild(sv("text", { "class": "count", x: t[0].toFixed(1), y: t[1].toFixed(1) }, String(p.length)));
      });
    }
    box.appendChild(svg);
  }
  function top(list, key, n) {
    var c = {};
    list.forEach(function (r) { var k = r[key] || "(none)"; c[k] = (c[k] || 0) + 1; });
    return Object.keys(c).sort(function (a, b) { return c[b] - c[a] || (a < b ? -1 : 1); }).slice(0, n)
      .map(function (k) { return k + " " + c[k]; }).join(", ");
  }
  function table(ps) {
    var box = document.getElementById("planes");
    box.textContent = "";
    var t = el("table"), th = el("thead"), tr = el("tr");
    ["Descending node", "Ascending node", "Satellites", "Heights", "Owners", "Name families", "Drift, min a year"].forEach(function (h) { tr.appendChild(el("th", "", h)); });
    th.appendChild(tr); t.appendChild(th);
    var tb = el("tbody");
    ps.slice().sort(function (a, b) { return b.length - a.length; }).forEach(function (p, i) {
      var row = el("tr");
      if (i >= 12) row.className = "more";
      var mid = p[Math.floor(p.length / 2)], hs = p.map(function (r) { return r.h_km; }), ds = p.map(function (r) { return r.drift_min_yr; });
      [hhmm(p[0].ltdn) + (p.length > 1 ? "–" + hhmm(p[p.length - 1].ltdn) : ""), hhmm((mid.ltdn + 12) % 24), String(p.length),
        num(Math.min.apply(null, hs)) + (p.length > 1 ? "–" + num(Math.max.apply(null, hs)) : "") + " km",
        top(p, "cc", 3), top(p, "family", 3),
        num(Math.min.apply(null, ds), 1) + (p.length > 1 ? " to " + num(Math.max.apply(null, ds), 1) : "")].forEach(function (c) {
        row.appendChild(el("td", "", c));
      });
      tb.appendChild(row);
    });
    t.appendChild(tb);
    var w = el("div", "tbl-wrap");
    w.appendChild(t);
    box.appendChild(w);
    if (ps.length > 12) {
      t.classList.add("folded");
      var b = el("button", "linkish small", "Show all " + ps.length + " planes");
      b.type = "button";
      b.addEventListener("click", function () { t.classList.remove("folded"); b.remove(); });
      box.appendChild(b);
    }
  }
  function options(mode) {
    var sel = document.getElementById("dial-value"), key = mode === "f" ? "family" : "cc", c = {};
    sel.textContent = "";
    sel.hidden = mode === "all";
    if (mode === "all") return;
    rows.forEach(function (r) { if (r[key]) c[r[key]] = (c[r[key]] || 0) + 1; });
    Object.keys(c).filter(function (k) { return mode === "cc" || c[k] >= 2; })
      .sort(function (a, b) { return c[b] - c[a] || (a < b ? -1 : 1); }).forEach(function (k) {
        var o = el("option", "", k + " (" + c[k] + ")"); o.value = k; sel.appendChild(o);
      });
    if (q.get(mode)) sel.value = q.get(mode);
  }
  function render() {
    var p = pick(), ps = planes(p.rows);
    document.getElementById("dial-mode").value = p.mode;
    options(p.mode);
    document.getElementById("dial-sum").textContent = p.rows.length + " sun-synchronous satellites" +
      (p.mode === "all" ? "" : " (" + (p.mode === "f" ? "name family " : "owner ") + p.value + ")") + " in " + ps.length +
      (ps.length === 1 ? " plane" : " planes") + ", from CelesTrak's active set read " + String(data.read_at || "").slice(0, 10) + ".";
    document.getElementById("planes-note").textContent = "A plane here: descending node times within " + PLANE_MIN +
      " minutes of the next. A crowded plane (the 10:30 morning plane holds hundreds) says little about any one satellite. " + (data.credit || "") + ".";
    dial(p.rows, ps);
    table(ps);
  }
  function go(mode, value) {
    ["cc", "f"].forEach(function (k) { q.delete(k); });
    if (mode !== "all" && value) q.set(mode, value);
    history.replaceState(null, "", "planes.html" + (q.toString() ? "?" + q.toString() : ""));
    render();
  }
  document.getElementById("dial-mode").addEventListener("change", function (e) {
    var mode = e.target.value;
    if (mode === "all") return go("all");
    var key = mode === "f" ? "family" : "cc", c = {};
    rows.forEach(function (r) { if (r[key]) c[r[key]] = (c[r[key]] || 0) + 1; });
    var first = Object.keys(c).sort(function (a, b) { return c[b] - c[a]; })[0];
    go(mode, first);
  });
  document.getElementById("dial-value").addEventListener("change", function (e) { go(document.getElementById("dial-mode").value, e.target.value); });
  fetch("data/sso.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
    if (!d || !d.rows || !d.rows.length) {
      document.getElementById("dial-sum").textContent = "The sun-synchronous file is not on the site yet.";
      return;
    }
    data = d;
    rows = d.rows.map(function (r) { var o = {}; d.fields.forEach(function (f, i) { o[f] = r[i]; }); return o; });
    render();
  });
})();
