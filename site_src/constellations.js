/* Constellations page (orbit-2.91): reads data/constellations.json (orbit/constellations.py) and draws its tables. Counts are
   GCAT's status letters; an absent count or change stays blank, never a zero. No inline scripts or styles (CSP). */
(function () {
  "use strict";
  var T = window.TicTime, doc = null;
  var BIG = { US: "us", CN: "cn", RU: "ru" };
  var GROUPS = [["operational", "Operational orbit"], ["raising", "Raising"], ["drifting", "Plane drift"],
    ["off_station", "Off station"], ["retiring", "Lowering to reentry"], ["failed", "Failed"],
    ["graveyard", "Graveyard orbit"], ["unstated", "No letter"]];
  var PERIODS = [["1d", "1 day"], ["7d", "7 days"], ["30d", "30 days"]];

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function n(x) { return typeof x === "number" ? x.toLocaleString("en-US") : ""; }
  function signed(x) { return x > 0 ? "+" + n(x) : x < 0 ? "−" + n(-x) : "0"; }
  function day(iso) {
    var p = iso.split("-"), m = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    return Number(p[2]) + " " + m[Number(p[1]) - 1];
  }
  function name(c) {
    var b = el("span"), s = el("span", "cc g-" + (BIG[c.country] || "other"));
    if (c.country) {
      var img = document.createElement("img");
      img.src = "flags/" + c.country.toLowerCase() + ".svg"; img.alt = ""; img.loading = "lazy"; img.width = 16; img.height = 12;
      img.onerror = function () { if (img.parentNode) img.parentNode.removeChild(img); };
      s.appendChild(img);
    }
    s.appendChild(document.createTextNode(c.country || c.state));
    b.appendChild(s);
    b.appendChild(document.createTextNode(" "));
    var a = el("a", "", c.name);
    a.href = c.gcat_page; a.title = "GCAT's own page for this constellation";
    b.appendChild(a);
    return b;
  }
  /* cells: a node, a string, or a number (right-aligned); the first column is the row's name. */
  function table(head, rows, words) {
    var t = el("table"), tr = el("tr"), th = el("thead"), tb = el("tbody");
    head.forEach(function (h, i) { tr.appendChild(el("th", i && !words ? "num" : "", h)); });
    th.appendChild(tr); t.appendChild(th);
    rows.forEach(function (cells) {
      var r = el("tr");
      cells.forEach(function (c, i) {
        var td = el("td", i && !words ? "num" : "");
        td.setAttribute("data-label", head[i]);
        if (c && c.nodeType) td.appendChild(c); else td.textContent = typeof c === "number" ? n(c) : c || "";
        r.appendChild(td);
      });
      tb.appendChild(r);
    });
    t.appendChild(tb);
    return t;
  }
  function change(c, period) {
    var x = c.change && c.change[period];
    if (!x) return "";
    var b = el("span", "", signed(x.operational) + " operational");
    var more = [["in orbit", x.in_orbit], ["lowering", x.retiring], ["failed", x.failed]].filter(function (p) { return p[1]; })
      .map(function (p) { return signed(p[1]) + " " + p[0]; });
    b.appendChild(el("br"));
    b.appendChild(el("span", "muted small", (more.length ? more.join(", ") + "; " : "") + "since " + day(x.since)));
    return b;
  }
  function draw() {
    if (!doc) return;
    var cs = (doc.constellations || []).slice().sort(function (a, b) { return b.operational - a.operational; });
    if (!cs.length) { $("cn-now").textContent = doc.empty || "No counts yet: they come with Orbit's next reading of GCAT."; return; }
    $("cn-asof").textContent = "GCAT's copy of " + doc.gcat_updated.replace(/ (\d\d)(\d\d):\d\d$/, " $1:$2 UTC") +
      ", read " + (T ? T.format(doc.read_at, { year: true }) : doc.read_at) + ".";
    var used = GROUPS.filter(function (g) { return cs.some(function (c) { return c[g[0]]; }); });
    var now = $("cn-now"), chg = $("cn-chg"), let_ = $("cn-let"), lim = $("cn-limits");
    [now, chg, let_, lim].forEach(function (x) { x.textContent = ""; });
    now.appendChild(table(["Constellation", "In orbit", "Working"].concat(used.map(function (g) { return g[1]; })),
      cs.map(function (c) { return [name(c), c.in_orbit, c.working].concat(used.map(function (g) { return c[g[0]]; })); })));
    chg.appendChild(table(["Constellation"].concat(PERIODS.map(function (p) { return p[1]; }), ["Launched, 30 days", "Reentered, 30 days"]),
      cs.map(function (c) {
        return [c.name].concat(PERIODS.map(function (p) { return change(c, p[0]); }), [c.dated["30d"].launched, c.dated["30d"].reentered]);
      })));
    var group = {};
    GROUPS.forEach(function (g) { (doc.groups[g[0]] || []).forEach(function (l) { group[l] = g[1]; }); });
    let_.appendChild(table(["Letter", "GCAT's meaning", "Column here"], Object.keys(doc.letters).map(function (l) {
      return [l, doc.letters[l], group[l]];
    }), true));
    doc.limits.forEach(function (x) { lim.appendChild(el("li", "", x)); });
  }
  if (T && T.mountSettings) T.mountSettings($("time-settings"));
  if (T && T.onChange) T.onChange(draw);
  fetch("data/constellations.json", { cache: "no-cache" }).then(function (r) {
    if (!r.ok || (r.headers.get("content-type") || "").indexOf("json") < 0) throw new Error("not on the site yet");
    return r.json();
  }).then(function (d) { doc = d; draw(); }).catch(function () {
    $("cn-now").textContent = "The constellation file is not on the site yet.";
  });
})();
