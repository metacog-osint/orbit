/* "Satellites over one region" on the GEO page (orbit-2.112): reads data/geo/regions.json (orbit/georegions.py) and draws one region of it.
   The address keeps the choice: geo.html?region=middle-east#over-region, with &period=30d for another period than 7 days.
   Names link to the object page. A button with data-pick selects the satellite on the globe (globe.js listens for it, and also reloads
   the page when the time zone changes). No inline scripts or styles (CSP). */
(function () {
  "use strict";
  var T = window.TicTime, doc = null, region = "", period = "7d", country = "";
  var BIG = { US: "us", CN: "cn", RU: "ru", SU: "ru" };
  var SPAN = { "1d": "the last day", "7d": "the last 7 days", "30d": "the last 30 days" };
  var KINDS = [["came_in", "Came in"], ["left", "Left"], ["moved_within", "Moved within the region"], ["passed_through", "Passed through"]];

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function put(e) { for (var i = 1; i < arguments.length; i++) e.append(arguments[i]); return e; }
  function when(iso) { return T ? T.format(iso, { year: true }) : iso.slice(0, 16).replace("T", " ") + " UTC"; }
  function lon(x) { return Math.abs(x).toFixed(2) + "°" + (x < 0 ? "W" : "E"); }
  function many(n, one, more) { return n + " " + (n === 1 ? one : more); }

  function mark(cc) {  // flag, code and the owner's colour; an organization has its code only
    var org = cc.indexOf("I-") === 0, s = el("span", "cc g-" + (BIG[cc] || "other"));
    if (/^[A-Z]{2}$/.test(cc) && cc !== "SU") {
      var img = el("img");
      img.src = "flags/" + cc.toLowerCase() + ".svg"; img.alt = ""; img.loading = "lazy"; img.width = 16; img.height = 12;
      img.onerror = function () { img.remove(); };
      s.append(img);
    }
    s.append(org ? cc.slice(2) : cc);
    return s;
  }
  function owner(cc, name) { return put(el("span"), mark(cc), name === cc ? "Owner code " + cc : name); }
  function object(norad, name) {
    var a = el("a", "obj-link", name);
    a.href = "object.html?n=" + norad;
    return a;
  }
  function onGlobe(norad, name, text) {
    var b = el("button", "linkish", text || "Show on the globe");
    b.type = "button"; b.setAttribute("data-pick", norad); b.setAttribute("aria-label", "Show " + name + " on the globe");
    return b;
  }
  function names(ids) {  // linked names, separated by commas
    var s = el("span");
    ids.forEach(function (n, i) { if (i) s.append(", "); s.append(object(n, doc.satellites[n].name)); });
    return s;
  }
  function table(id, heads, rows, cls, fold) {  // each cell is text or an element; a number column is marked in `heads` as [name, true]
    var t = el("table"), h = el("tr"), b = el("tbody"), w = el("div", cls);
    t.id = id;
    if (fold) t.setAttribute("data-tic-fold", "");
    if (fold === "find") t.setAttribute("data-tic-fold-find", "");
    heads.forEach(function (x) { var c = el("th", x[1] ? "num" : "", x[0]); c.scope = "col"; h.append(c); });
    rows.forEach(function (r) {
      var tr = el("tr");
      r.forEach(function (x, i) { var c = put(el("td", heads[i][1] ? "num" : ""), x); c.setAttribute("data-label", heads[i][0]); tr.append(c); });
      b.append(tr);
    });
    t.append(put(el("thead"), h), b);
    return put(w, t);
  }

  // The satellites counted over the region, west to east.
  function counted(r) {
    var west = r.longitude[0], along = function (x) { return (x.lon - west + 720) % 360; };
    return r.now.by_country.reduce(function (a, c) { return a.concat(c.satellites); }, []).map(function (n) { return doc.satellites[n]; })
      .sort(function (a, b) { return along(a) - along(b); });
  }
  function countries(r, all) {
    return table("or-countries", [["Country"], ["Satellites", true], ["Holding", true], ["Drifting", true], ["Names"]], r.now.by_country.map(function (c) {
      var own = all.filter(function (x) { return x.country === c.country; }), few = own.length > 5 ? own.slice(0, 4) : own;
      var cell = names(few.map(function (x) { return x.norad; }));
      if (own.length > few.length) {
        var b = el("button", "linkish", "Show all " + own.length);
        b.type = "button";
        b.setAttribute("aria-label", "Show all " + own.length + " satellites of " + c.name + " in the next table");
        b.addEventListener("click", function () {
          country = c.country; $("or-country").value = country; satellites(all);
          $("or-list").open = true;
          $("or-list-h").scrollIntoView({ block: "start" }); $("or-country").focus({ preventScroll: true });
        });
        put(cell, " and " + (own.length - few.length) + " more. ", b);
      }
      var drifting = own.filter(function (x) { return x.state === "drifting"; }).length;
      return [owner(c.country, c.name), String(c.count), String(own.length - drifting), String(drifting), cell];
    }), "tbl-wrap", true);
  }
  // A drifting satellite whose newest set is hours or days old can be past the edge by now. Its place is not carried forward, only this is said.
  function gone(x) {
    var a = doc.regions[region].longitude, days = (Date.parse(doc.at_utc) - Date.parse(x.set_at)) / 864e5;
    var at = (x.lon - a[0] + 720) % 360 + x.drift_deg_day * days;
    return x.state === "drifting" && (at < 0 || at > a[1] - a[0]);
  }
  function satellites(all) {
    var keep = all.filter(function (x) { return !country || x.country === country; });
    $("or-sats-box").replaceChildren(table("or-sats", [["Satellite"], ["Country"], ["Longitude", true], ["Movement"], ["Tilt", true], ["Element set"], ["Globe"]], keep.map(function (x) {
      var who = put(el("span"), object(x.norad, x.name)), set = el("span", "", when(x.set_at)), d = Math.abs(x.drift_deg_day);
      if (x.role) who.append(" ", el("span", "geo-role", "Listed role: " + x.role));
      if (!x.active) who.append(" ", el("span", "muted small", "It is not on CelesTrak's active list."));
      if (x.stale) set.append(" ", el("span", "badge badge-warn", "over 3 days old"));
      var how = el("span", "", x.state === "holding" ? "Holding" : "Drifting " + d.toFixed(1) + "° a day " + (x.drift_deg_day < 0 ? "west" : "east"));
      if (gone(x)) how.append(" ", el("span", "muted small", "At that rate it would have left the region since its newest set."));
      return [who, owner(x.country, x.country_name), lon(x.lon), how,
        x.inclination_deg.toFixed(1) + "°", set, onGlobe(x.norad, x.name, "Show")];
    }), "tbl-wrap", "find"));
  }
  function apart(r) {  // what is over the region and not in the count
    var n = r.now, f = document.createDocumentFragment(), off = n.not_active.holding + n.not_active.drifting;
    if (n.by_role.length) {
      var p = put(el("p", "small"), "Satellites here with a ");
      var a = el("a", "", "listed role"); a.href = "#roles"; p.append(a, ": ");
      n.by_role.forEach(function (x, i) { p.append(i ? "; " : "", x.role + " (" + x.count + "): ", names(x.satellites)); });
      f.append(put(p, "."));
    }
    if (n.last_seen.length) {
      var q = put(el("p", "small"), (n.last_seen.length === 1 ? "One drifting satellite is" : n.last_seen.length + " drifting satellites are") +
        " not counted, because there has been no public element set for more than 3 days and the position now is unknown: ");
      n.last_seen.forEach(function (k, i) {
        var x = doc.satellites[k];
        q.append(i ? "; " : "", object(k, x.name), " (" + x.country_name + "), last at " + lon(x.lon) + " on " + when(x.set_at));
      });
      f.append(put(q, "."));
    }
    if (off) f.append(el("p", "small", "Other payloads that are not on CelesTrak's active list were above these longitudes too: " + n.not_active.holding +
      " holding their place and " + n.not_active.drifting + " drifting. They are not in the numbers above."));
    return f;
  }

  function changeRow(what, x) {
    var li = put(el("li"), mark(x.country), " " + x.text), more = el("div", "muted small"), b = x.between, s = [];
    s.push("Its element sets put it at " + lon(x.from.lon) + " on " + when(x.from.t) + " and at " + lon(x.to.lon) + " on " + when(x.to.t) + ".");
    if (b && what === "passed_through") s.push(b[0] === b[1] ? "It has one set over the region, from " + when(b[0]) + "." : "Its sets over the region run from " + when(b[0]) + " to " + when(b[1]) + ".");
    else if (b) s.push("It crossed the edge between the sets of " + when(b[0]) + " and " + when(b[1]) + ".");
    if (x.moved_deg === null) s.push("How far it went is not given, because a gap between its element sets is too long to tell.");
    if (x.late) s.push("It crossed before the period, and the element sets that confirm the move came inside the period.");
    if (x.stale) s.push("It has had no public element set for more than 3 days, so its position now is unknown.");
    if (x.role) s.push("Listed role: " + x.role + ".");
    var list = el("a", "", "Row in the list of moves");
    list.href = "changes.html#sat-" + x.norad;
    put(more, s.join(" ") + " ", object(x.norad, "Object page"), " · ", list, " · ", onGlobe(x.norad, x.name));
    return put(li, more);
  }
  function changes(r) {
    var box = $("or-changes"), c = r.change[period], all = 0;
    [].forEach.call(document.querySelectorAll("#over-region [data-period]"), function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-period") === period)); });
    box.replaceChildren(table("or-counts", [["Change"], ["1 day", true], ["7 days", true], ["30 days", true]], KINDS.map(function (k) {
      return [k[1]].concat(["1d", "7d", "30d"].map(function (p) { return String(r.change[p][k[0]].length); }));
    }), "tw", false));
    box.append(el("p", "small", "The list below is for " + SPAN[period] + ", from " + when(doc.periods[period].from) + " to " + when(doc.periods[period].to) + "."));
    KINDS.forEach(function (k) {
      var rows = c[k[0]];
      if (!rows.length) return;
      all += rows.length;
      var ul = el("ul", "brief-list");
      ul.id = "or-" + k[0]; ul.setAttribute("data-tic-fold", "4 10"); ul.setAttribute("aria-label", k[1]);
      rows.forEach(function (x) { ul.append(changeRow(k[0], x)); });
      box.append(el("h4", "", k[1] + " (" + rows.length + ")"), el("p", "muted small", doc.reading[k[0]]), put(el("div"), ul));
    });
    if (!all) box.append(el("p", "", "Orbit's list of satellites that moved has none that came in, left, moved within or passed through this region in " + SPAN[period] +
      ". What that list can miss is under \"What this list can't see\"."));
  }

  function address() {
    var q = new URLSearchParams(location.search);
    q.set("region", region);
    if (period === "7d") q.delete("period"); else q.set("period", period);
    return "?" + q.toString();
  }
  function link() { $("or-link").href = "geo.html" + address() + "#over-region"; }
  function keep() {  // the globe's own state stays in the address (#g=...)
    history.replaceState(null, "", location.pathname + address() + (location.hash.indexOf("#g=") === 0 ? location.hash : "#over-region"));
    link();
  }
  function draw() {
    var r = doc.regions[region], all = counted(r), sel = el("select"), n = r.now;
    $("or-region").value = region;
    $("or-h").textContent = "Satellites over one region: " + r.name;
    $("or-text").textContent = r.text;
    $("or-asof").textContent = "Worked out " + when(doc.at_utc) + (doc.elements_fetched_utc ? " from element sets that Orbit read " + when(doc.elements_fetched_utc) : "") + "." +
      (n.count ? " The sets behind this count date from " + when(n.oldest_set) + " to " + when(n.newest_set) + "." : "") + " Times are in your time zone. The dates in the sentence above and in the sentences on moves are UTC.";
    if (country && !n.by_country.some(function (c) { return c.country === country; })) country = "";
    sel.id = "or-country";
    [["", "All countries (" + n.count + ")"]].concat(n.by_country.map(function (c) { return [c.country, c.name + " (" + c.count + ")"]; })).forEach(function (x) {
      var o = el("option", "", x[1]); o.value = x[0]; sel.append(o);
    });
    sel.value = country;
    sel.addEventListener("change", function () { country = sel.value; satellites(all); });
    var fold = el("details", "bb-fold"), h = el("h3", "", "Each satellite, from west to east"), box = el("div"), was = $("or-list");
    fold.id = "or-list"; fold.open = !!(was && was.open);
    h.id = "or-list-h"; box.id = "or-sats-box";
    $("or-now").replaceChildren(el("h3", "", "By country"), countries(r, all),
      put(fold, put(el("summary"), h), put(el("p", "brief-ctl"), put(el("label"), "Country ", sel)), box), apart(r));
    satellites(all);
    changes(r);
    link();
  }
  function fail(why) {
    $("or-text").textContent = why;
    ["or-ctl", "or-body"].forEach(function (id) { $(id).hidden = true; });
  }
  function start(d) {
    if (!d) return fail("The file for this card could not be read. Orbit's update run writes it.");
    if (d.error || !d.regions) return fail("The satellites over each region were not worked out on Orbit's last run" + (d.error ? ": " + d.error : "") + ".");
    doc = d;
    var q = new URLSearchParams(location.search), keys = Object.keys(d.regions);
    region = keys.indexOf(q.get("region")) >= 0 ? q.get("region") : keys[0];
    if (SPAN[q.get("period")]) period = q.get("period");
    keys.forEach(function (k) { var o = el("option", "", d.regions[k].name); o.value = k; $("or-region").append(o); });
    $("or-over").textContent = "A satellite is over a region by this rule. " + d.reading.over;
    ["counted", "holding", "drifting"].forEach(function (k) {
      $("or-terms").append(el("dt", "", k.charAt(0).toUpperCase() + k.slice(1)), el("dd", "", d.reading[k]));
    });
    d.limits.forEach(function (x) { $("or-limits").append(el("li", "", x)); });
    $("or-credits").textContent = d.credits.map(function (x) { return x.replace(/\.?$/, "."); }).join(" ");
    $("or-region").addEventListener("change", function () { region = this.value; keep(); draw(); });
    [].forEach.call(document.querySelectorAll("#over-region [data-period]"), function (b) {
      b.addEventListener("click", function () { period = b.getAttribute("data-period"); keep(); changes(doc.regions[region]); });
    });
    $("or-ctl").hidden = false; $("or-body").hidden = false;
    draw();
  }
  fetch("data/geo/regions.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }).then(start);
})();
