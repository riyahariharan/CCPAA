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

  // Directory search: filter by area of practice, sort by distance from a ZIP code.
  // The ZIP table (assets/data/ca-zips.js) loads only when someone first types a ZIP.
  var dirForm = document.getElementById("dir-search"), list = document.getElementById("listings");
  if (dirForm && list) {
    var items = [].slice.call(list.children), byName = items.slice();
    var zipIn = dirForm.querySelector('[name="zip"]'), areaIn = dirForm.querySelector('[name="area"]');
    var status = document.getElementById("dir-status"), zipLoad = null;
    var areaLabel = function (v) { var o = areaIn.querySelector('option[value="' + v + '"]'); return o ? o.textContent.toLowerCase() : ""; };
    var loadZips = function () {
      if (window.CA_ZIPS) return Promise.resolve(window.CA_ZIPS);
      if (!zipLoad) zipLoad = new Promise(function (ok, fail) {
        var s = document.createElement("script");
        s.src = dirForm.getAttribute("data-zips");
        s.onload = function () { ok(window.CA_ZIPS); };
        s.onerror = fail;
        document.head.appendChild(s);
      });
      return zipLoad;
    };
    var miles = function (a, b) {
      var r = Math.PI / 180, dLat = (b[0] - a[0]) * r, dLon = (b[1] - a[1]) * r;
      var h = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
      return 3958.8 * 2 * Math.asin(Math.sqrt(h));
    };
    var show = function (origin, zip, note) {
      var area = areaIn.value, shown = 0;
      var order = byName.slice();
      if (origin) {
        order.forEach(function (li) { li._d = miles(origin, [+li.getAttribute("data-lat"), +li.getAttribute("data-lon")]); });
        order.sort(function (x, y) { return x._d - y._d; });
      }
      order.forEach(function (li) {
        var ok = !area || (" " + li.getAttribute("data-areas") + " ").indexOf(" " + area + " ") > -1;
        li.hidden = !ok;
        if (ok) shown++;
        var d = li.querySelector(".lst-dist");
        d.textContent = origin ? (li._d < 1 ? "under 1 mile away" : Math.round(li._d) + (Math.round(li._d) === 1 ? " mile away" : " miles away")) : "";
        list.appendChild(li);
      });
      var who = shown === 1 ? "1 attorney" : shown + " attorneys";
      var what = area ? " handle " + areaLabel(area) : "";
      var msg = note ? note + " " : "";
      if (!shown) msg += "No attorneys in the directory list " + areaLabel(area) + " yet. Try all areas.";
      else msg += who + what + (origin ? ", nearest to " + zip + " first." : (area || note ? ", listed by last name." : ", listed by last name. Enter a ZIP code to see the nearest first."));
      status.textContent = msg;
    };
    var run = function () {
      var zip = zipIn.value.replace(/\D/g, "").slice(0, 5);
      if (zipIn.value !== zip) zipIn.value = zip;
      var params = new URLSearchParams();
      if (zip) params.set("zip", zip);
      if (areaIn.value) params.set("area", areaIn.value);
      try { history.replaceState(null, "", location.pathname + (params.toString() ? "?" + params : "") + location.hash); } catch (e) {}
      if (!zip) return show(null);
      if (zip.length < 5) return show(null, null, "Enter all 5 digits of your ZIP code.");
      loadZips().then(function (z) {
        var o = z && z[zip];
        show(o || null, zip, o ? "" : "We couldn't find " + zip + " among California ZIP codes.");
      }, function () { show(null, null, "Distance search didn't load. Showing everyone by last name."); });
    };
    dirForm.addEventListener("submit", function (e) { e.preventDefault(); run(); });
    areaIn.addEventListener("change", run);
    zipIn.addEventListener("input", function () { var v = zipIn.value.replace(/\D/g, ""); if (v.length === 5 || v.length === 0) run(); });
    var q = new URLSearchParams(location.search);
    if (q.get("zip")) zipIn.value = q.get("zip");
    if (q.get("area") && areaIn.querySelector('option[value="' + q.get("area") + '"]')) areaIn.value = q.get("area");
    if (q.get("zip") || q.get("area")) run();
  }

  // Journal search: words match titles, summaries, topics and the text inside each PDF.
  // The full-text index loads the first time someone searches.
  var jForm = document.getElementById("j-search"), jList = document.getElementById("j-list");
  if (jForm && jList) {
    var jItems = [].slice.call(jList.children), jIn = document.getElementById("j-q"), jStatus = document.getElementById("j-status");
    var chips = [].slice.call(jForm.querySelectorAll(".topic")), jLoad = null;
    var loadIndex = function () {
      if (window.JOURNAL_INDEX) return Promise.resolve(window.JOURNAL_INDEX);
      if (!jLoad) jLoad = new Promise(function (ok) {
        var s = document.createElement("script");
        s.src = jForm.getAttribute("data-index");
        s.onload = function () { ok(window.JOURNAL_INDEX || {}); };
        s.onerror = function () { ok({}); };
        document.head.appendChild(s);
      });
      return jLoad;
    };
    var picked = function () { var c = chips.filter(function (b) { return b.getAttribute("aria-pressed") === "true"; })[0]; return c ? c.getAttribute("data-topic") : ""; };
    var snippet = function (text, word) {
      var i = text.toLowerCase().indexOf(word);
      if (i < 0) return "";
      var a = Math.max(0, text.lastIndexOf(" ", Math.max(0, i - 70))), b = text.indexOf(" ", Math.min(text.length, i + word.length + 90));
      return (a > 0 ? "…" : "") + text.slice(a, b < 0 ? text.length : b).trim() + (b > 0 && b < text.length ? "…" : "");
    };
    var jRun = function () {
      var q = jIn.value.trim().toLowerCase(), topic = picked();
      var words = q.split(/\s+/).filter(Boolean);
      var params = new URLSearchParams();
      if (q) params.set("q", jIn.value.trim());
      if (topic) params.set("topic", topic);
      try { history.replaceState(null, "", location.pathname + (params.toString() ? "?" + params : "") + location.hash); } catch (e) {}
      (words.length ? loadIndex() : Promise.resolve(window.JOURNAL_INDEX || {})).then(function (idx) {
        var shown = 0;
        jItems.forEach(function (li) {
          var hay = (idx[li.getAttribute("data-slug")] || li.textContent).toLowerCase();
          var tps = ("|" + li.getAttribute("data-topics") + "|");
          var ok = (!topic || tps.indexOf("|" + topic + "|") > -1) && words.every(function (w) { return hay.indexOf(w) > -1; });
          li.hidden = !ok;
          var hit = li.querySelector(".j-hit");
          var vis = li.querySelector("h3").textContent + " " + li.querySelector("p").textContent;
          var inline = words.length && words.every(function (w) { return vis.toLowerCase().indexOf(w) > -1; });
          if (ok && words.length && !inline) { hit.textContent = snippet(idx[li.getAttribute("data-slug")] || "", words[0]); hit.hidden = !hit.textContent; }
          else { hit.hidden = true; hit.textContent = ""; }
          if (ok) shown++;
        });
        var label = topic ? chips.filter(function (b) { return b.getAttribute("data-topic") === topic; })[0].firstChild.textContent : "";
        var n = shown === 1 ? "1 entry" : shown + " entries";
        if (!shown) jStatus.textContent = "Nothing matches" + (q ? " “" + jIn.value.trim() + "”" : "") + (label ? " in " + label : "") + ". Try fewer words or another topic.";
        else jStatus.textContent = n + (q ? (shown === 1 ? " matches" : " match") + " “" + jIn.value.trim() + "”" : "") + (label ? " in " + label : "") + ", newest first.";
      });
    };
    chips.forEach(function (b) {
      b.addEventListener("click", function () {
        var on = b.getAttribute("aria-pressed") !== "true";
        chips.forEach(function (c) { c.setAttribute("aria-pressed", "false"); });
        b.setAttribute("aria-pressed", on ? "true" : "false");
        jRun();
      });
    });
    jForm.addEventListener("submit", function (e) { e.preventDefault(); jRun(); });
    var jt = null;
    jIn.addEventListener("input", function () { clearTimeout(jt); jt = setTimeout(jRun, 200); });
    var jq = new URLSearchParams(location.search);
    if (jq.get("q")) jIn.value = jq.get("q");
    if (jq.get("topic")) chips.forEach(function (c) { if (c.getAttribute("data-topic") === jq.get("topic")) c.setAttribute("aria-pressed", "true"); });
    if (jq.get("q") || jq.get("topic")) jRun();
  }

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
