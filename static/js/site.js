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

  // Rede LoRaWAN: caixas d'água → gateway → ChirpStack → dashboard
  var canvas = document.getElementById("scope");
  if (!canvas) return;
  var ctx = canvas.getContext("2d");
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  var W = canvas.width, H = canvas.height;
  canvas.width = W * dpr; canvas.height = H * dpr;
  ctx.scale(dpr, dpr);
  var logEl = document.getElementById("uplink");
  var led = document.querySelector(".scope .led");

  var C = { water: "#4aa3ff", waterTop: "#8cc8ff", node: "#3fd197", pkt: "#f0a92c",
            line: "rgba(255,255,255,.16)", ink: "#d7dde5", dim: "#6c7682", box: "rgba(255,255,255,.04)" };
  var MONO = "JetBrains Mono, Consolas, monospace";
  var GW = { x: 286, y: 96 };
  var SRV = { x: 368, y: 26, w: 136, h: 56 };
  var DASH = { x: 368, y: 108, w: 136, h: 164 };

  var tanks = [0, 1, 2].map(function (i) {
    var x = 22 + i * 76;
    return {
      id: "caixa-0" + (i + 1), x: x, y: 190, w: 54, h: 78,
      ant: { x: x + 41, y: 160 },
      speed: 0.00011 + i * 0.00004, phase: i * 2.1,
      shown: 0.5, target: 0.5,
    };
  });
  function level(t, k) { return 0.52 + 0.36 * Math.sin(t * k.speed + k.phase); }

  var rings = [], packets = [], uplinks = 0, nextTx = 600, lastTank = -1, gwFlash = -1e9, srvFlash = -1e9;

  function rr(x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function text(s, x, y, color, size, align) {
    ctx.fillStyle = color; ctx.font = (size || 10) + "px " + MONO;
    ctx.textAlign = align || "left"; ctx.fillText(s, x, y);
  }
  function bez(a, c, b, u) {
    var v = 1 - u;
    return { x: v * v * a.x + 2 * v * u * c.x + u * u * b.x, y: v * v * a.y + 2 * v * u * c.y + u * u * b.y };
  }
  function lerp(a, b, u) { return { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u }; }
  function ease(u) { return u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2; }

  function drawBackground() {
    ctx.fillStyle = "rgba(255,255,255,.05)";
    for (var x = 10; x < W; x += 20) for (var y = 10; y < H; y += 20) ctx.fillRect(x, y, 1, 1);
    // backhaul: gateway → servidor → dashboard
    ctx.setLineDash([3, 4]); ctx.strokeStyle = C.line; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(GW.x, GW.y); ctx.lineTo(SRV.x, SRV.y + SRV.h / 2); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(SRV.x + SRV.w / 2, SRV.y + SRV.h); ctx.lineTo(DASH.x + DASH.w / 2, DASH.y); ctx.stroke();
    ctx.setLineDash([]);
  }

  function drawTank(k, t) {
    var lv = level(t, k);
    // corpo
    rr(k.x, k.y, k.w, k.h, 6); ctx.fillStyle = C.box; ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,.28)"; ctx.lineWidth = 1.2; ctx.stroke();
    // água com superfície ondulada
    ctx.save(); rr(k.x + 2, k.y + 2, k.w - 4, k.h - 4, 4); ctx.clip();
    var top = k.y + k.h - (k.h - 6) * lv;
    ctx.beginPath(); ctx.moveTo(k.x, k.y + k.h);
    for (var x = 0; x <= k.w; x += 3) {
      ctx.lineTo(k.x + x, top + 1.6 * Math.sin(x / 7 + t / 380 + k.phase));
    }
    ctx.lineTo(k.x + k.w, k.y + k.h); ctx.closePath();
    var g = ctx.createLinearGradient(0, top, 0, k.y + k.h);
    g.addColorStop(0, "rgba(74,163,255,.85)"); g.addColorStop(1, "rgba(33,72,232,.55)");
    ctx.fillStyle = g; ctx.fill();
    ctx.restore();
    // marcas da boia
    ctx.strokeStyle = "rgba(255,255,255,.18)";
    [0.25, 0.5, 0.75].forEach(function (m) {
      var y = k.y + k.h - (k.h - 6) * m; ctx.beginPath(); ctx.moveTo(k.x + 2, y); ctx.lineTo(k.x + 8, y); ctx.stroke();
    });
    // nó sensor + antena
    rr(k.x + 33, k.y - 11, 16, 11, 2); ctx.fillStyle = "#1b232c"; ctx.fill();
    ctx.strokeStyle = C.node; ctx.lineWidth = 1; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(k.ant.x, k.y - 11); ctx.lineTo(k.ant.x, k.ant.y); ctx.stroke();
    ctx.beginPath(); ctx.arc(k.ant.x, k.ant.y, 2, 0, 7); ctx.fillStyle = C.node; ctx.fill();
    text(k.id, k.x + k.w / 2, k.y + k.h + 14, C.dim, 9, "center");
    text(Math.round(lv * 100) + "%", k.x + k.w / 2, k.y + k.h - 8, "rgba(255,255,255,.9)", 10, "center");
  }

  function drawGateway(t) {
    var base = 268, flash = Math.max(0, 1 - (t - gwFlash) / 400);
    ctx.strokeStyle = "rgba(255,255,255,.45)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(GW.x - 18, base); ctx.lineTo(GW.x, GW.y + 8); ctx.lineTo(GW.x + 18, base); ctx.stroke();
    for (var i = 1; i < 6; i++) {
      var y = GW.y + 8 + (base - GW.y - 8) * i / 6, half = 18 * i / 6;
      var yn = GW.y + 8 + (base - GW.y - 8) * (i + 1) / 6, hn = 18 * (i + 1) / 6;
      ctx.beginPath(); ctx.moveTo(GW.x - half, y); ctx.lineTo(GW.x + hn, yn); ctx.moveTo(GW.x + half, y); ctx.lineTo(GW.x - hn, yn); ctx.stroke();
    }
    ctx.beginPath(); ctx.moveTo(GW.x, GW.y + 8); ctx.lineTo(GW.x, GW.y - 6); ctx.stroke();
    ctx.beginPath(); ctx.arc(GW.x, GW.y - 6, 3 + flash * 3, 0, 7);
    ctx.fillStyle = flash ? "rgba(240,169,44," + (0.4 + 0.6 * flash) + ")" : "rgba(255,255,255,.6)"; ctx.fill();
    text("gateway", GW.x, base + 14, C.dim, 9, "center");
  }

  function drawServer(t) {
    var flash = Math.max(0, 1 - (t - srvFlash) / 500);
    rr(SRV.x, SRV.y, SRV.w, SRV.h, 8); ctx.fillStyle = C.box; ctx.fill();
    ctx.strokeStyle = flash ? "rgba(240,169,44," + (0.3 + 0.7 * flash) + ")" : C.line; ctx.lineWidth = 1; ctx.stroke();
    text("ChirpStack", SRV.x + 12, SRV.y + 22, C.ink, 11);
    text("network server · " + uplinks + " rx", SRV.x + 12, SRV.y + 38, C.dim, 9);
    for (var i = 0; i < 3; i++) {
      var on = (Math.floor(t / (300 + i * 170)) + i) % 3 !== 0;
      ctx.fillStyle = on ? C.node : "rgba(63,209,151,.2)";
      ctx.fillRect(SRV.x + SRV.w - 30 + i * 7, SRV.y + 14, 4, 4);
    }
  }

  function drawDashboard() {
    rr(DASH.x, DASH.y, DASH.w, DASH.h, 8); ctx.fillStyle = C.box; ctx.fill();
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.stroke();
    text("ThingsBoard", DASH.x + 12, DASH.y + 20, C.ink, 11);
    var base = DASH.y + DASH.h - 24, maxH = 92;
    tanks.forEach(function (k, i) {
      k.shown += (k.target - k.shown) * 0.08;
      var bx = DASH.x + 20 + i * 38, h = maxH * k.shown;
      rr(bx, base - maxH, 22, maxH, 3); ctx.fillStyle = "rgba(255,255,255,.05)"; ctx.fill();
      rr(bx, base - h, 22, h, 3); ctx.fillStyle = C.water; ctx.fill();
      text(Math.round(k.shown * 100) + "%", bx + 11, base - maxH - 6, C.ink, 9, "center");
      text("C" + (i + 1), bx + 11, base + 14, C.dim, 9, "center");
    });
  }

  function transmit(t) {
    var i;
    do { i = Math.floor(Math.random() * tanks.length); } while (i === lastTank);
    lastTank = i;
    var k = tanks[i];
    rings.push({ x: k.ant.x, y: k.ant.y, start: t });
    packets.push({
      k: k, start: t, value: level(t, k),
      sf: 7 + Math.floor(Math.random() * 4), rssi: -(82 + Math.floor(Math.random() * 34)),
    });
    if (led) { led.classList.add("is-off"); setTimeout(function () { led.classList.remove("is-off"); }, 160); }
  }

  function drawRings(t) {
    rings = rings.filter(function (r) { return t - r.start < 1100; });
    rings.forEach(function (r) {
      for (var j = 0; j < 3; j++) {
        var u = (t - r.start - j * 140) / 900;
        if (u <= 0 || u > 1) continue;
        ctx.beginPath(); ctx.arc(r.x, r.y, 6 + u * 46, -Math.PI * .85, -Math.PI * .15);
        ctx.strokeStyle = "rgba(63,209,151," + (1 - u) * .7 + ")"; ctx.lineWidth = 1.4; ctx.stroke();
      }
    });
  }

  function drawPackets(t) {
    packets = packets.filter(function (p) {
      var e = t - p.start, pos;
      var a = p.k.ant, c = { x: (a.x + GW.x) / 2, y: Math.min(a.y, GW.y) - 50 };
      if (e < 1000) pos = bez(a, c, GW, ease(e / 1000));
      else if (e < 1500) { if (gwFlash < p.start) gwFlash = t; pos = lerp(GW, { x: SRV.x, y: SRV.y + SRV.h / 2 }, ease((e - 1000) / 500)); }
      else if (e < 1900) { if (srvFlash < p.start) srvFlash = t; pos = lerp({ x: SRV.x + SRV.w / 2, y: SRV.y + SRV.h }, { x: DASH.x + DASH.w / 2, y: DASH.y }, ease((e - 1500) / 400)); }
      else {
        p.k.target = p.value; uplinks++;
        if (logEl) logEl.textContent = "▲ " + p.k.id + " · nível " + Math.round(p.value * 100) + "% · SF" + p.sf + " · RSSI " + p.rssi + " dBm";
        return false;
      }
      ctx.beginPath(); ctx.arc(pos.x, pos.y, 3.2, 0, 7);
      ctx.fillStyle = C.pkt; ctx.shadowColor = C.pkt; ctx.shadowBlur = 10; ctx.fill(); ctx.shadowBlur = 0;
      return true;
    });
  }

  function frame(t) {
    ctx.clearRect(0, 0, W, H);
    drawBackground();
    tanks.forEach(function (k) { drawTank(k, t); });
    drawGateway(t); drawServer(t); drawDashboard();
    drawRings(t); drawPackets(t);
    if (t >= nextTx) { transmit(t); nextTx = t + 1100 + Math.random() * 700; }
    if (!reduceMotion) requestAnimationFrame(frame);
  }

  if (reduceMotion) {
    tanks.forEach(function (k) { k.shown = k.target = level(0, k); });
    uplinks = 3;
    frame(0);
    if (logEl) logEl.textContent = "▲ caixa-02 · nível " + Math.round(level(0, tanks[1]) * 100) + "% · SF9 · RSSI -97 dBm";
  } else {
    tanks.forEach(function (k) { k.shown = k.target = level(0, k); });
    requestAnimationFrame(frame);
  }
})();
