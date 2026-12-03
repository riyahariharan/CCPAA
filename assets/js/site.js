/* CCPAA site behaviour: menu, header, guilloche drawing, the engraved hero, rights finder, ledger. */
(function () {
  "use strict";
  var SVGNS = "http://www.w3.org/2000/svg";
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia("(pointer: fine)").matches;

  // Mobile menu
  var btn = document.querySelector(".menu-btn");
  var nav = document.getElementById("site-nav");
  if (btn && nav) {
    var label = btn.querySelector(".menu-label");
    var setOpen = function (open) {
      btn.setAttribute("aria-expanded", String(open));
      nav.classList.toggle("open", open);
      if (label) label.textContent = open ? "Close" : "Menu";
    };
    btn.addEventListener("click", function () { setOpen(btn.getAttribute("aria-expanded") !== "true"); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && btn.getAttribute("aria-expanded") === "true") { setOpen(false); btn.focus(); }
    });
    window.matchMedia("(min-width: 1121px)").addEventListener("change", function (m) { if (m.matches) setOpen(false); });
  }

  // Header rule once the page scrolls
  // Header: tucks away while reading down, returns as soon as you scroll up
  var header = document.querySelector(".site-header");
  if (header) {
    var lastY = window.scrollY, ticking = false;
    var onScroll = function () {
      var y = window.scrollY;
      header.classList.toggle("scrolled", y > 8);
      var menuOpen = btn && btn.getAttribute("aria-expanded") === "true";
      if (y < header.offsetHeight * 1.5 || menuOpen) header.classList.remove("tucked");
      else if (y > lastY + 4) header.classList.add("tucked");
      else if (y < lastY - 4) header.classList.remove("tucked");
      if (Math.abs(y - lastY) > 4) lastY = y;
      ticking = false;
    };
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
    }, { passive: true });
    onScroll();
  }

  // Guilloche: fine engraved line patterns, drawn here so the pages stay light
  function path(d, w) {
    var p = document.createElementNS(SVGNS, "path");
    p.setAttribute("d", d);
    p.setAttribute("fill", "none");
    p.setAttribute("stroke", "currentColor");
    p.setAttribute("stroke-width", w);
    p.setAttribute("vector-effect", "non-scaling-stroke");
    return p;
  }
  document.querySelectorAll("[data-guilloche]").forEach(function (svg) {
    var kind = svg.getAttribute("data-guilloche");
    var g = document.createElementNS(SVGNS, "g");
    var i, j, t, d, pts;
    if (kind === "rosette") {
      var n = Number(svg.getAttribute("data-lines")) || 56, k = 13, amp = 0.15, R = 390, c = 400;
      for (j = 0; j < n; j++) {
        var phase = 2 * Math.PI * j / n;
        pts = [];
        for (i = 0; i <= 360; i++) {
          t = 2 * Math.PI * i / 360;
          var r = R * (1 - amp + amp * Math.cos(k * t + phase)) * (1 - 0.07 * Math.cos(3 * t - 2 * phase));
          pts.push((c + r * Math.cos(t)).toFixed(1) + "," + (c + r * Math.sin(t)).toFixed(1));
        }
        g.appendChild(path("M" + pts.join("L") + "Z", ".5"));
      }
      for (j = 0; j < 3; j++) {
        d = R * (0.56 - j * 0.06);
        g.appendChild(path("M" + (c - d) + "," + c + "a" + d + "," + d + " 0 1,0 " + 2 * d + ",0a" + d + "," + d + " 0 1,0 " + (-2 * d) + ",0", ".5"));
      }
    }
    svg.appendChild(g);
  });

  // The engraved state: the type is a still image; a lens of brighter type follows a fine pointer.
  // Only transforms change, so the browser moves layers instead of repainting the map.
  var plate = document.querySelector(".engraving");
  var lens = plate && plate.querySelector(".lens");
  if (plate && lens && finePointer) {
    var inner = lens.querySelector("img");
    var zone = plate.closest(".hero") || plate;
    var R = 100, tx = 0, ty = 0, cx = 0, cy = 0, raf = 0;
    var size = function () {
      var r = plate.getBoundingClientRect();
      plate.style.setProperty("--fw", r.width + "px");
      plate.style.setProperty("--fh", r.height + "px");
    };
    size();
    window.addEventListener("resize", size);
    var place = function () {
      lens.style.transform = "translate3d(" + (cx - R).toFixed(1) + "px," + (cy - R).toFixed(1) + "px,0)";
      inner.style.transform = "translate3d(" + (R - cx).toFixed(1) + "px," + (R - cy).toFixed(1) + "px,0)";
    };
    var tick = function () {
      cx += (tx - cx) * (calm ? 1 : 0.22);
      cy += (ty - cy) * (calm ? 1 : 0.22);
      place();
      raf = Math.abs(tx - cx) + Math.abs(ty - cy) > 0.4 ? requestAnimationFrame(tick) : 0;
    };
    zone.addEventListener("pointermove", function (e) {
      var r = plate.getBoundingClientRect();
      tx = e.clientX - r.left;
      ty = e.clientY - r.top;
      var inside = tx > -40 && ty > -40 && tx < r.width + 40 && ty < r.height + 40;
      if (inside && !plate.classList.contains("lit")) { cx = tx; cy = ty; place(); }
      plate.classList.toggle("lit", inside);
      if (!raf) raf = requestAnimationFrame(tick);
    });
    zone.addEventListener("pointerleave", function () { plate.classList.remove("lit"); });
  }

  // Email: the address is not in the page source. Where it is shown it reads "info [at] domain
  // [dot] com". Links carry it reversed and base64-encoded in data-m, and it is decoded only when
  // someone clicks, so robots reading the page find nothing. data-off (concept preview) keeps the
  // link from opening mail.
  document.querySelectorAll("a[data-m]").forEach(function (a) {
    if (a.hasAttribute("data-off")) return;
    a.addEventListener("click", function (e) {
      var addr;
      try { addr = atob(a.getAttribute("data-m")).split("").reverse().join(""); } catch (err) { return; }
      e.preventDefault();
      var s = a.getAttribute("data-s");
      window.location.href = "mailto:" + addr + (s ? "?subject=" + encodeURIComponent(s) : "");
    });
  });

  // Ledger: a gold rule draws down the years as you scroll
  var ledger = document.getElementById("ledger");
  if (ledger && !calm) {
    var rows = ledger.querySelectorAll("li");
    var update = function () {
      var r = ledger.getBoundingClientRect();
      var p = Math.min(1, Math.max(0, (window.innerHeight * 0.62 - r.top) / r.height));
      ledger.style.setProperty("--p", p.toFixed(4));
      var reach = p * r.height;
      rows.forEach(function (li) { li.classList.toggle("on", li.offsetTop + 26 <= reach); });
    };
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  } else if (ledger) {
    ledger.querySelectorAll("li").forEach(function (li) { li.classList.add("on"); });
  }
})();
