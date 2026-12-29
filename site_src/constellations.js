/* Constellations page (orbit-2.92; navigation satellites from orbit-2.96): reads data/constellations.json (orbit/constellations.py)
   and data/navhealth.json (orbit/navhealth.py) and draws their tables. Counts are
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
  /* Navigation satellites (orbit-2.96): data/navhealth.json (orbit/navhealth.py). Times are the messages' own. */
  var nav = null;
  function cc(code, words) {
    var s = el("span", "cc g-" + (BIG[code] || "other"));
    if (code) {
      var img = document.createElement("img");
      img.src = "flags/" + code.toLowerCase() + ".svg"; img.alt = ""; img.width = 16; img.height = 12;
      img.onerror = function () { if (img.parentNode) img.parentNode.removeChild(img); };
      s.appendChild(img);
    }
    s.appendChild(document.createTextNode(words));
    return s;
  }
  function sat(r) {
    var b = el("span", "", r.system + " " + r.prn);
    b.appendChild(el("br"));
    var a = el(r.norad ? "a" : "span", "small", (r.name || "not named by IGS") + (r.norad ? " (" + r.norad + ")" : ""));
    if (r.norad) { a.href = "object.html?n=" + r.norad; a.title = "Object page"; }
    b.appendChild(a);
    return b;
  }
  function when(iso) { return T ? T.format(iso) : iso.replace("T", " "); }
  function days(run) { return (run.at_least ? "at least " : "") + run.days + (run.days === 1 ? " day" : " days"); }
  function fold(t) { t.setAttribute("data-tic-fold", ""); return t; }
  function span(r) {
    if (r.first_flagged === r.last_flagged) return when(r.first_flagged);
    return when(r.first_flagged) + " to " + when(r.last_flagged);
  }
  var KIND = { flagged: "Newly flagged", returned: "No longer flagged", reassigned: "Number reassigned" };
  function what(c) {
    if (c.change === "flagged") return n(c.flagged) + " of " + n(c.messages) + " messages, " + span(c);
    if (c.change === "returned") return "After " + days(c.was_flagged) + " with a flag";
    return "Was " + (c.was_name || "another satellite") + " (" + c.was_norad + ")";
  }
  /* What to say when the newest day is more than 3 days old (orbit-2.107); "" when it is not. */
  function lateWords(iso, now) {
    var age = Math.floor((now - Date.parse(iso + "T00:00:00Z")) / 86400000);
    return age > 3 ? "Behind: the newest day here is " + age + " days old. Orbit has not yet read a whole file for any later day." : "";
  }
  function drawNav() {
    if (!nav) return;
    if (!nav.day) { $("nh-systems").textContent = "No day has been read yet."; return; }
    $("nh-day").textContent = day(nav.day) + " " + nav.day.slice(0, 4) + " (UTC day)";
    $("nh-file").href = "data/navhealth/" + nav.day + ".json";
    $("nh-late").textContent = lateWords(nav.day, Date.now());
    $("nh-late").hidden = !$("nh-late").textContent;
    ["nh-systems", "nh-flagged", "nh-changes", "nh-raw", "nh-limits"].forEach(function (id) { $(id).textContent = ""; });
    $("nh-systems").appendChild(table(["System", "Broadcasting", "Not flagged", "Flagged all day", "Flagged in part",
      "Few messages", "No message"], nav.systems.map(function (s) {
      var q = s.not_flagged === null;
      return [cc(s.country, s.system)].concat([s.in_file, q ? "not judged" : s.not_flagged, q ? "" : s.flagged_all_day,
        q ? "" : s.flagged_part_of_day, q ? "" : s.too_few_messages], [s.not_in_file.join(", ") || "none"]);
    })));
    if (nav.flagged.length) {
      $("nh-flagged").appendChild(fold(table(["Satellite", "Messages flagged", "First and last", "Signals", "Days in a row"],
        nav.flagged.map(function (r) {
          return [sat(r), n(r.flagged) + " of " + n(r.messages), span(r), r.signals[0] === "satellite" ? "whole satellite" : r.signals.join(", "),
            days(r.run)];
        }), true)));
    } else $("nh-flagged").textContent = "No satellite carried a flag.";
    if (nav.changes.length) {
      $("nh-changes").appendChild(fold(table(["Day", "Satellite", "Change", "Detail"], nav.changes.map(function (c) {
        return [day(c.day), sat(c), KIND[c.change], what(c)];
      }), true)));
    } else $("nh-changes").textContent = nav.days_held < 2 ? "Changes come with the second day read." : "No change in the days held.";
    $("nh-raw").appendChild(table(["QZSS satellite", "Values sent (messages)"], nav.raw.map(function (r) {
      return [sat(r), Object.keys(r.codes).map(function (k) { return k + " (" + n(r.codes[k]) + ")"; }).join(", ")];
    }), true));
    $("nh-few").textContent = nav.few.length ? "Too few messages to judge: " + nav.few.map(function (r) {
      return r.system + " " + r.prn + " (" + r.messages + ")"; }).join(", ") + "." : "";
    nav.limits.forEach(function (x) { $("nh-limits").appendChild(el("li", "", x)); });
  }
  /* Navigation satellites' manoeuvres (orbit-2.101): data/nav-maneuvers.json (orbit/navburns.py). Times are CODE's own. */
  var burns = null;
  function drawBurns() {
    if (!burns) return;
    ["nm-count", "nm-list", "nm-limits"].forEach(function (id) { $(id).textContent = ""; });
    if (!burns.read_at) { $("nm-list").textContent = "CODE's list has not been read yet."; return; }
    $("nm-count").textContent = Object.keys(burns.counts).sort().reverse().map(function (y) {
      var c = burns.counts[y], names = Object.keys(c).sort(function (a, b) { return c[b] - c[a]; });
      var parts = names.map(function (s) { return c[s] + " " + s; }), total = names.reduce(function (t, s) { return t + c[s]; }, 0);
      return "CODE lists " + total + (total === 1 ? " manoeuvre in " : " manoeuvres in ") + y + ": " +
        (parts.length > 1 ? parts.slice(0, -1).join(", ") + " and " : "") + parts[parts.length - 1] + ".";
    }).join(" ") + " Orbit last asked for the list on " + when(burns.read_at) + ".";
    $("nm-list").appendChild(fold(table(["Time", "Satellite", "Operator's country"], burns.maneuvers.map(function (r) {
      return [(r.approximate ? "About " : "") + (T ? T.format(r.at, { year: true }) : when(r.at)), sat(r), r.country ? cc(r.country, r.country) : ""];
    }), true)));
    burns.limits.forEach(function (x) { $("nm-limits").appendChild(el("li", "", x)); });
  }
  /* Manoeuvres NOAA announces (orbit-2.105): data/planned-maneuvers.json (orbit/planned.py). */
  var plans = null;
  function planned(r) {          // the burn time where stated, else the window, else the days
    if (r.burns.length) return r.burns.map(function (b) { return stamp(b.from); }).join(", ");
    if (r.window) return "Between " + stamp(r.window.from) + (r.window.to ? " and " + stamp(r.window.to) : " and a time not given");
    if (!r.days.length) return "Time not read";
    return r.days.map(day).join(", ") + " " + r.days[r.days.length - 1].slice(0, 4) + " (UTC days)";
  }
  function stamp(iso) { return T ? T.format(iso, { year: true }) : when(iso); }
  function size(s) {
    if (typeof s.dv_ms === "number") return s.dv_ms + " m/s";
    if (typeof s.sma_m === "number") return "About " + Math.abs(s.sma_m) + " m " + (s.sma_m < 0 ? "lower" : "higher");
    return "Not stated";
  }
  function ends(r) {             // when the announced time is over
    var last = r.burns.length ? r.burns[r.burns.length - 1] : r.window;
    if (last) return Date.parse(last.to || last.from);
    return r.days.length ? Date.parse(r.days[r.days.length - 1] + "T00:00:00Z") + 864e5 : 0;
  }
  function drawPlans() {
    if (!plans) return;
    ["pm-count", "pm-list", "pm-limits"].forEach(function (id) { $(id).textContent = ""; });
    if (!plans.read_at) { $("pm-list").textContent = "NOAA's notices have not been read yet."; return; }
    var rows = plans.announced.filter(function (r) { return !r.replaced_by; }), now = Date.now();
    var ahead = rows.filter(function (r) { return ends(r) > now; }).length;
    $("pm-count").textContent = (ahead ? n(ahead) + (ahead === 1 ? " announced manoeuvre is" : " announced manoeuvres are") + " still ahead."
      : "No announced manoeuvre is still ahead.") + " NOAA's list was last read on " + when(plans.read_at) + "." +
      (plans.unread.length ? " Notices that could not be read: " + n(plans.unread.length) + "." : "");
    $("pm-list").appendChild(fold(table(["Planned time", "Satellite", "Manoeuvre", "Size as stated", "Notice"], rows.map(function (r) {
      var who = el("span"), a = el(r.norad ? "a" : "span", "", r.satellite || "Not named"), link = el("a", "", "Posted " + when(r.issued));
      if (r.norad) { a.href = "object.html?n=" + r.norad; a.title = "Object page"; }
      who.appendChild(a);
      if (r.orbit && r.orbit !== "low orbit") who.appendChild(document.createTextNode(" (" + r.orbit + ")"));
      link.href = r.url;
      return [planned(r) + (r.contradicts_itself ? ". The notice's times disagree." : ""), who, r.kind || "Type not stated", size(r.size),
        r.after_the_fact ? after(link) : link];
    }), true)));
    plans.limits.forEach(function (x) { $("pm-limits").appendChild(el("li", "", x)); });
  }
  function after(link) {
    var s = el("span");
    s.appendChild(link); s.appendChild(document.createTextNode(", after the planned time"));
    return s;
  }
  /* Orbit's detector against CODE's list (orbit-2.104): nav-maneuver-score.json, written by tools/nav_burn_score.py. */
  function drawScore(d) {
    var g = Object.keys(d.groups).map(function (k) { return d.groups[k]; });
    function row(what, of) { return [what].concat(g.map(of)); }
    $("ns-count").textContent = "The test covers public element sets up to " + day(d.until) + " " + d.until.slice(0, 4) +
      ". A manoeuvre can be tested when enough element sets lie around it.";
    $("ns-table").appendChild(table(["Count"].concat(g.map(function (b) { return b.name; })), [
      row("First element set", function (b) { return day(b.first_set.slice(0, 10)); }),
      row("Satellites", function (b) { return b.satellites; }),
      row("Manoeuvres CODE lists in the period", function (b) { return b.maneuvers.length; }),
      row("Of those, testable", function (b) { return b.testable; }),
      row("Testable and found within " + d.rule.tolerance_h + " hours", function (b) { return b.found; }),
      row("Testable and found within " + d.rule.wide_h + " hours", function (b) { return b.found_72h; }),
      row("Changes Orbit lists that match no manoeuvre", function (b) { return b.unmatched_count; }),
      row("Satellites with such a change", function (b) { return b.unmatched_satellites; })
    ]));
    d.limits.forEach(function (x) { $("ns-limits").appendChild(el("li", "", x)); });
  }
  if (T && T.mountSettings) T.mountSettings($("time-settings"));
  if (T && T.onChange) T.onChange(function () { draw(); drawNav(); drawBurns(); drawPlans(); });
  function json(r) {
    if (!r.ok || (r.headers.get("content-type") || "").indexOf("json") < 0) throw new Error("not on the site yet");
    return r.json();
  }
  fetch("data/navhealth.json", { cache: "no-cache" }).then(json).then(function (d) { nav = d; drawNav(); }).catch(function () {
    $("nh-systems").textContent = "The navigation file is not on the site yet.";
  });
  fetch("data/nav-maneuvers.json", { cache: "no-cache" }).then(json).then(function (d) { burns = d; drawBurns(); }).catch(function () {
    $("nm-list").textContent = "The manoeuvre file is not on the site yet.";
  });
  fetch("data/planned-maneuvers.json", { cache: "no-cache" }).then(json).then(function (d) { plans = d; drawPlans(); }).catch(function () {
    $("pm-list").textContent = "The file of announced manoeuvres is not on the site yet.";
  });
  fetch("nav-maneuver-score.json", { cache: "no-cache" }).then(json).then(drawScore).catch(function () {
    $("ns-table").textContent = "The test's file could not be read.";
  });
  fetch("data/constellations.json", { cache: "no-cache" }).then(json).then(function (d) { doc = d; draw(); }).catch(function () {
    $("cn-now").textContent = "The constellation file is not on the site yet.";
  });
})();
