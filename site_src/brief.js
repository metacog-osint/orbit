/* Orbit's "What changed" page (orbit-2.90): draws data/brief/{1d,7d,30d}.json (orbit/brief.py). The rows' sentences carry
   UTC dates; the page's own times are in the viewer's zone (tic-time.js). The address keeps the choice: #period=30d&region=africa. */
(function () {
  "use strict";
  var T = window.TicTime, docs = {}, period = "7d", region = "", onlyNew = false;
  var SPAN = { "1d": "The last day", "7d": "The last 7 days", "30d": "The last 30 days" };
  var HEAD = { breakup: "Breakups in orbit", "geo-move": "Moves along the geostationary belt", "orbit-change": "Orbit changes in watched satellites",
    correction: "Corrections", launch: "Put in orbit", neighbours: "New neighbours", reentry: "Reentries",
    "reentry-forecast": "Predicted reentries", constellation: "Communications constellations",
    count: "The last 30 days against the usual range" };

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function when(iso) { return T ? T.format(iso, { year: true }) : iso.slice(0, 16).replace("T", " ") + "Z"; }

  function readHash() {
    var q = new URLSearchParams(location.hash.slice(1));
    if (SPAN[q.get("period")]) period = q.get("period");
    region = q.get("region") || "";
    onlyNew = q.get("new") === "1";
  }
  function writeHash() {
    var q = new URLSearchParams();
    q.set("period", period);
    if (region) q.set("region", region);
    if (onlyNew) q.set("new", "1");
    history.replaceState(null, "", "#" + q.toString());
  }
  function rowItem(r, doc) {
    var li = el("li"), src = doc.sources[r.source] || {}, bits = [];
    li.appendChild(el("span", "brief-mark " + (r.status === "new" ? "is-new" : ""), r.status === "new" ? "New" : "Standing"));
    li.appendChild(document.createTextNode(" " + r.text + " "));
    var a = el("a", "", "Details");
    a.href = r.link.replace(/^https:\/\/orbit\.theintelligence\.company\//, "");
    li.appendChild(a);
    r.regions.forEach(function (g) { bits.push(doc.regions[g.region].name + " by " + g.by); });
    li.appendChild(el("div", "muted small", "Source: " + (src.publisher || r.source) + ", data of " + when(r.as_of) + "." +
      (bits.length ? " Region: " + bits.join("; ") + "." : "")));
    return li;
  }
  function draw() {
    var doc = docs[period], body = $("br-body"), sel = $("br-region");
    [].forEach.call(document.querySelectorAll("[data-period]"), function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-period") === period));
    });
    $("br-h").textContent = SPAN[period];
    $("br-new").checked = onlyNew;
    if (!doc) return;
    if (sel.options.length === 1) {
      Object.keys(doc.regions).forEach(function (k) {
        var o = el("option", "", doc.regions[k].name);
        o.value = k;
        sel.appendChild(o);
      });
    }
    if (region && !doc.regions[region]) region = "";
    sel.value = region;
    $("br-asof").textContent = when(doc.period.from) + " to " + when(doc.period.to) + ".";
    $("br-rule").textContent = doc.region_rule;
    $("method").textContent = doc.method_version;
    var keep = doc.rows.filter(function (r) {
      return (!onlyNew || r.status === "new") && (!region || r.regions.some(function (g) { return g.region === region; }));
    });
    $("br-note").textContent = keep.length + " of " + doc.rows.length + " rows shown, " +
      keep.filter(function (r) { return r.status === "new"; }).length + " of them new.";
    body.textContent = "";
    if (!keep.length) body.appendChild(el("p", "muted small", "Orbit holds no row for this choice. That is not proof that nothing happened: see what is missing below."));
    var groups = Object.keys(HEAD).map(function (k) { return { k: k, rows: keep.filter(function (r) { return r.kind === k; }) }; })
      .filter(function (g) { return g.rows.length; });
    var isNew = function (g) { return g.rows.some(function (r) { return r.status === "new"; }); };
    groups.filter(isNew).concat(groups.filter(function (g) { return !isNew(g); })).forEach(function (g) {  // new first
      var k = g.k, rows = g.rows;
      var ul = el("ul", "brief-list");
      body.appendChild(el("h3", "", HEAD[k] + " (" + rows.length + ")"));
      body.appendChild(el("p", "muted small", doc.reading[k] + " " + rows[0].credit.replace(/\.?$/, ".")));
      rows.forEach(function (r) { ul.appendChild(rowItem(r, doc)); });
      body.appendChild(ul);
    });
    var gaps = $("br-gaps");
    gaps.textContent = "";
    (doc.gaps.length ? doc.gaps : ["Nothing known to be missing."]).forEach(function (g) { gaps.appendChild(el("li", "", g)); });
  }
  function load() {
    draw();
    if (docs[period]) return;
    var want = period;
    fetch("data/brief/" + want + ".json", { cache: "no-cache" }).then(function (r) {
      if (!r.ok || (r.headers.get("content-type") || "").indexOf("json") < 0) throw new Error("not on the site yet");
      return r.json();
    }).then(function (d) { docs[want] = d; if (want === period) draw(); }).catch(function () {
      if (want === period) $("br-body").textContent = "This period's file could not be read. Orbit's update run writes it.";
    });
  }
  function choose(change) { change(); writeHash(); load(); }

  if (T && T.mountSettings) T.mountSettings($("time-settings"));
  if (T && T.onChange) T.onChange(draw);
  [].forEach.call(document.querySelectorAll("[data-period]"), function (b) {
    b.addEventListener("click", function () { choose(function () { period = b.getAttribute("data-period"); }); });
  });
  $("br-region").addEventListener("change", function () { var v = this.value; choose(function () { region = v; }); });
  $("br-new").addEventListener("change", function () { var v = this.checked; choose(function () { onlyNew = v; }); });
  window.addEventListener("hashchange", function () { readHash(); load(); });
  readHash();
  load();
})();
