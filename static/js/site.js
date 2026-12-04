(function () {
  "use strict";
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Copiar e-mail
  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      navigator.clipboard.writeText(btn.dataset.copy).then(function () {
        btn.textContent = "copiado";
        setTimeout(function () { btn.textContent = "copiar"; }, 1600);
      });
    });
  });

  // Mapa dos projetos: cada projeto anda numa órbita elíptica, bem devagar
  var orbits = document.querySelector(".orbits");
  if (!orbits) return;
  var VB = { w: 560, h: 420, cx: 280, cy: 210 }; // mesmas medidas do SVG
  var RINGS = [
    { rx: 104, ry: 64, period: 90000 },
    { rx: 170, ry: 108, period: 140000 },
    { rx: 236, ry: 152, period: 210000 },
  ];
  var planets = Array.prototype.map.call(orbits.querySelectorAll(".planet"), function (el) {
    return { el: el, ring: RINGS[+el.dataset.orbit] || RINGS[2], base: parseFloat(el.dataset.angle) * Math.PI / 180 };
  });

  var paused = false, clock = 0, last = null;
  orbits.addEventListener("mouseover", function (e) { if (e.target.closest(".planet")) paused = true; });
  orbits.addEventListener("mouseout", function (e) { if (e.target.closest(".planet")) paused = false; });
  orbits.addEventListener("focusin", function () { paused = true; });
  orbits.addEventListener("focusout", function () { paused = false; });

  function place(t) {
    planets.forEach(function (p) {
      var a = p.base + 2 * Math.PI * t / p.ring.period;
      var x = VB.cx + p.ring.rx * Math.cos(a), y = VB.cy + p.ring.ry * Math.sin(a);
      p.el.style.left = (x / VB.w * 100) + "%";
      p.el.style.top = (y / VB.h * 100) + "%";
      p.el.style.zIndex = Math.sin(a) > 0 ? 5 : 3;    // na frente ou atrás do centro
      p.el.classList.toggle("is-up", y < VB.cy);       // atrás do centro: nome acima do ponto
    });
  }

  place(0);
  if (reduceMotion) return;
  requestAnimationFrame(function tick(now) {
    if (last !== null && !paused) clock += Math.min(now - last, 50);
    last = now;
    place(clock);
    requestAnimationFrame(tick);
  });
})();
