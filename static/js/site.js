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

  // Osciloscópio: três fases defasadas de 120°
  var canvas = document.getElementById("scope");
  if (!canvas) return;
  var ctx = canvas.getContext("2d");
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  var W = canvas.width, H = canvas.height;
  canvas.width = W * dpr; canvas.height = H * dpr;
  ctx.scale(dpr, dpr);
  var phases = [
    { color: "#ff6b61", shift: 0 },
    { color: "#3fd197", shift: -2 * Math.PI / 3 },
    { color: "#6d8bff", shift: 2 * Math.PI / 3 },
  ];

  function grid_() {
    ctx.strokeStyle = "rgba(255,255,255,.07)";
    ctx.lineWidth = 1;
    for (var x = 0; x <= W; x += W / 10) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (var y = 0; y <= H; y += H / 6) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    ctx.strokeStyle = "rgba(255,255,255,.18)";
    ctx.beginPath(); ctx.moveTo(0, H / 2); ctx.lineTo(W, H / 2); ctx.stroke();
  }

  function draw(t) {
    ctx.clearRect(0, 0, W, H);
    grid_();
    var amp = H * 0.36, cycles = 2.2, phase0 = t / 650;
    phases.forEach(function (p) {
      ctx.beginPath();
      ctx.strokeStyle = p.color;
      ctx.lineWidth = 2.2;
      ctx.shadowColor = p.color;
      ctx.shadowBlur = 8;
      for (var x = 0; x <= W; x += 2) {
        var y = H / 2 - amp * Math.sin((x / W) * cycles * 2 * Math.PI - phase0 + p.shift);
        x === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
      }
      ctx.stroke();
    });
    ctx.shadowBlur = 0;
    if (!reduceMotion) requestAnimationFrame(draw);
  }
  draw(0);
})();
