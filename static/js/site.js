(function () {
  "use strict";
  var root = document.documentElement;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Tema claro/escuro (respeita o sistema até o usuário escolher)
  var toggle = document.querySelector(".theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var dark = root.dataset.theme
        ? root.dataset.theme === "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches;
      root.dataset.theme = dark ? "light" : "dark";
      localStorage.setItem("theme", root.dataset.theme);
    });
  }

  // Filtro de projetos por categoria
  var grid = document.querySelector("[data-filter-target]");
  if (grid) {
    var empty = document.querySelector(".empty");
    document.querySelectorAll(".filter").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var f = btn.dataset.filter, shown = 0;
        document.querySelectorAll(".filter").forEach(function (b) { b.classList.toggle("is-on", b === btn); });
        grid.querySelectorAll(".card").forEach(function (card) {
          var on = f === "*" || card.dataset.category === f;
          card.hidden = !on;
          if (on) shown++;
        });
        if (empty) empty.hidden = shown > 0;
      });
    });
  }

  // Copiar e-mail
  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      navigator.clipboard.writeText(btn.dataset.copy).then(function () {
        var label = btn.textContent;
        btn.textContent = "Copiado ✓";
        setTimeout(function () { btn.textContent = label; }, 1800);
      });
    });
  });

  // Céu estrelado do hero
  var sky = document.querySelector(".stars");
  if (sky) {
    var sctx = sky.getContext("2d"), stars = [];
    var sizeSky = function () {
      var r = Math.min(window.devicePixelRatio || 1, 2);
      sky.width = sky.offsetWidth * r; sky.height = sky.offsetHeight * r;
      sctx.setTransform(r, 0, 0, r, 0, 0);
      var n = Math.round(sky.offsetWidth * sky.offsetHeight / 2600);
      stars = [];
      for (var i = 0; i < n; i++) {
        stars.push({ x: Math.random() * sky.offsetWidth, y: Math.random() * sky.offsetHeight,
                     r: Math.random() < .08 ? 1.4 : Math.random() * .9 + .3,
                     a: Math.random() * .6 + .2, tw: Math.random() * 6.3, sp: Math.random() * .0015 + .0004 });
      }
    };
    var drawSky = function (t) {
      sctx.clearRect(0, 0, sky.offsetWidth, sky.offsetHeight);
      stars.forEach(function (s) {
        var a = reduceMotion ? s.a : s.a * (.55 + .45 * Math.sin(t * s.sp + s.tw));
        sctx.globalAlpha = a; sctx.fillStyle = "#fff";
        sctx.beginPath(); sctx.arc(s.x, s.y, s.r, 0, 6.3); sctx.fill();
      });
      sctx.globalAlpha = 1;
    };
    sizeSky();
    window.addEventListener("resize", function () { sizeSky(); drawSky(performance.now()); });
    if (reduceMotion) drawSky(0);
    else (function loop(t) { drawSky(t); requestAnimationFrame(loop); })(0);
  }

  // Sistema planetário: cada projeto é um planeta numa órbita elíptica
  var orbits = document.querySelector(".orbits");
  if (!orbits) return;
  // mesmas medidas das elipses do SVG (viewBox 560 × 420)
  var VB = { w: 560, h: 420, cx: 280, cy: 210 };
  var RINGS = [
    { rx: 128, ry: 50, period: 46000 },
    { rx: 198, ry: 82, period: 70000 },
    { rx: 270, ry: 116, period: 104000 },
  ];
  var planets = Array.prototype.map.call(orbits.querySelectorAll(".planet"), function (el) {
    return { el: el, ring: RINGS[+el.dataset.orbit] || RINGS[2],
             base: parseFloat(el.dataset.angle) * Math.PI / 180, offset: 0 };
  });
  var paused = false, last = 0, clock = 0;
  orbits.addEventListener("mouseover", function (e) { if (e.target.closest(".planet")) paused = true; });
  orbits.addEventListener("mouseout", function (e) { if (e.target.closest(".planet")) paused = false; });
  orbits.addEventListener("focusin", function () { paused = true; });
  orbits.addEventListener("focusout", function () { paused = false; });

  function place(t) {
    planets.forEach(function (p) {
      var a = p.base + 2 * Math.PI * t / p.ring.period;
      var x = VB.cx + p.ring.rx * Math.cos(a), y = VB.cy + p.ring.ry * Math.sin(a);
      var depth = Math.sin(a);            // -1 = atrás do sol, +1 = na frente
      p.el.style.left = (x / VB.w * 100) + "%";
      p.el.style.top = (y / VB.h * 100) + "%";
      p.el.style.zIndex = depth > 0 ? 6 : 3;
      p.el.style.setProperty("--s", (0.82 + 0.18 * (depth + 1) / 2).toFixed(3));
      p.el.style.opacity = (0.7 + 0.3 * (depth + 1) / 2).toFixed(3);
    });
  }

  function tick(now) {
    if (!paused) clock += Math.min(now - last, 50);
    last = now;
    place(clock);
    requestAnimationFrame(tick);
  }
  place(0);
  if (!reduceMotion) requestAnimationFrame(function (now) { last = now; tick(now); });
})();
