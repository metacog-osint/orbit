// Orbit's page row scrolls sideways on a phone (style.css): bring the current page's link into view.
(function () {
  var nav = document.querySelector(".page-nav"), here = nav && nav.querySelector('[aria-current="page"]');
  if (!here || nav.scrollWidth <= nav.clientWidth) return;
  nav.scrollLeft = Math.max(0, here.offsetLeft - nav.offsetLeft - (nav.clientWidth - here.offsetWidth) / 2);
})();

// A link to a folded part of a page (geo.html#howto-callouts, or anything inside a closed <details>) opens its fold
// and lands on it, on load and when the address changes.
(function () {
  function land() {
    var id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (e) { return; }
    var t = id && document.getElementById(id), opened = false;
    for (var d = t && t.closest("details:not([open])"); d; d = d.parentElement && d.parentElement.closest("details:not([open])")) {
      d.open = true;
      opened = true;
    }
    if (opened) t.scrollIntoView({ block: "start" });
  }
  land();
  window.addEventListener("hashchange", land);
})();
