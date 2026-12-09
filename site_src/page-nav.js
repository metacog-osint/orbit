// Orbit's page row scrolls sideways on a phone (style.css): bring the current page's link into view.
(function () {
  var nav = document.querySelector(".page-nav"), here = nav && nav.querySelector('[aria-current="page"]');
  if (!here || nav.scrollWidth <= nav.clientWidth) return;
  nav.scrollLeft = Math.max(0, here.offsetLeft - nav.offsetLeft - (nav.clientWidth - here.offsetWidth) / 2);
})();
