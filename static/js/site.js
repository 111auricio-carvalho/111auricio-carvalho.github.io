(function () {
  "use strict";
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  // Copiar e-mail
  $all("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      navigator.clipboard.writeText(btn.dataset.copy).then(function () {
        btn.textContent = "copiado";
        setTimeout(function () { btn.textContent = "copiar"; }, 1600);
      });
    });
  });

  // Tela cheia: recebe uma lista de {src, caption} e a posição inicial
  var lb = null, lbItems = [], lbPos = 0, lbReturn = null;
  function buildLightbox() {
    lb = document.createElement("div");
    lb.className = "lightbox";
    lb.hidden = true;
    lb.setAttribute("role", "dialog");
    lb.setAttribute("aria-modal", "true");
    lb.setAttribute("aria-label", "Foto em tela cheia");
    lb.innerHTML = '<img alt=""><p></p>' +
      '<button type="button" class="lb-close" aria-label="Fechar">×</button>' +
      '<button type="button" class="lb-prev" aria-label="Foto anterior">‹</button>' +
      '<button type="button" class="lb-next" aria-label="Próxima foto">›</button>';
    document.body.appendChild(lb);
    lb.addEventListener("click", function (e) {
      if (e.target === lb || e.target.closest(".lb-close")) closeLightbox();
      else if (e.target.closest(".lb-prev")) showLightbox(lbPos - 1);
      else if (e.target.closest(".lb-next")) showLightbox(lbPos + 1);
    });
    document.addEventListener("keydown", function (e) {
      if (lb.hidden) return;
      if (e.key === "Escape") closeLightbox();
      if (e.key === "ArrowLeft") showLightbox(lbPos - 1);
      if (e.key === "ArrowRight") showLightbox(lbPos + 1);
    });
  }
  function showLightbox(i) {
    lbPos = (i + lbItems.length) % lbItems.length;
    var it = lbItems[lbPos];
    lb.querySelector("img").src = it.src;
    lb.querySelector("img").alt = it.caption || "";
    lb.querySelector("p").textContent = (it.caption ? it.caption + " · " : "") + (lbPos + 1) + "/" + lbItems.length;
    var many = lbItems.length > 1;
    lb.querySelector(".lb-prev").hidden = !many;
    lb.querySelector(".lb-next").hidden = !many;
  }
  function openLightbox(items, i) {
    if (!lb) buildLightbox();
    lbItems = items;
    lbReturn = document.activeElement;
    lb.hidden = false;
    document.body.style.overflow = "hidden";
    showLightbox(i);
    lb.querySelector(".lb-close").focus();
  }
  function closeLightbox() {
    lb.hidden = true;
    document.body.style.overflow = "";
    if (lbReturn) lbReturn.focus();
  }

  // Carrossel dos cartões
  $all(".viewer").forEach(function (viewer) {
    var slides = $all(".viewer-slide", viewer);
    var caption = viewer.querySelector(".viewer-caption");
    var count = viewer.querySelector(".viewer-count b");
    var pos = 0;
    var items = slides.map(function (s) {
      var img = s.querySelector("img"), cap = s.querySelector("figcaption");
      return img ? { src: img.currentSrc || img.src, caption: cap ? cap.textContent : "" } : null;
    }).filter(Boolean);

    function go(i) {
      pos = (i + slides.length) % slides.length;
      slides.forEach(function (s, k) { s.classList.toggle("is-active", k === pos); });
      if (items[pos]) caption.textContent = items[pos].caption;
      if (count) count.textContent = pos + 1;
    }
    $all("[data-step]", viewer).forEach(function (b) {
      b.addEventListener("click", function () { go(pos + parseInt(b.dataset.step, 10)); });
    });
    var zoom = viewer.querySelector("[data-zoom]");
    if (zoom) zoom.addEventListener("click", function () { openLightbox(items, pos); });
    slides.forEach(function (s) {
      var img = s.querySelector("img");
      if (img) img.addEventListener("click", function () { openLightbox(items, pos); });
    });

    // arrastar com o dedo
    var x0 = null;
    viewer.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    viewer.addEventListener("touchend", function (e) {
      if (x0 === null || slides.length < 2) return;
      var dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) go(pos + (dx < 0 ? 1 : -1));
      x0 = null;
    });
  });

  // Galeria da página do projeto abre em tela cheia
  var gallery = $all(".gallery a");
  if (gallery.length) {
    var gItems = gallery.map(function (a) {
      var cap = a.parentNode.querySelector("figcaption");
      return { src: a.href, caption: cap ? cap.textContent : "" };
    });
    gallery.forEach(function (a, i) {
      a.addEventListener("click", function (e) { e.preventDefault(); openLightbox(gItems, i); });
    });
  }

  // Índice: prévia ao lado e filtro por área
  var index = document.querySelector(".index");
  if (index) {
    var rows = $all("tbody tr[data-preview]", index);
    var cards = $all(".preview-card", index);
    var show = function (n) {
      rows.forEach(function (r) { r.classList.toggle("is-active", r.dataset.preview === n); });
      cards.forEach(function (c) { c.classList.toggle("is-active", c.dataset.preview === n); });
    };
    rows.forEach(function (r) {
      r.addEventListener("mouseenter", function () { show(r.dataset.preview); });
      r.addEventListener("focusin", function () { show(r.dataset.preview); });
    });

    var filters = $all(".filter");
    filters.forEach(function (f) {
      f.addEventListener("click", function () {
        var area = f.dataset.filter;
        filters.forEach(function (o) {
          o.classList.toggle("is-on", o === f);
          o.setAttribute("aria-pressed", o === f ? "true" : "false");
        });
        var first = null;
        rows.forEach(function (r) {
          var hide = area && r.dataset.area !== area;
          r.classList.toggle("is-hidden", !!hide);
          if (!hide && first === null) first = r.dataset.preview;
        });
        if (first !== null) show(first);
      });
    });
  }

  // Entrada suave ao rolar
  var reveals = $all(".reveal");
  if (reduceMotion || !("IntersectionObserver" in window)) {
    reveals.forEach(function (el) { el.classList.add("is-in"); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    reveals.forEach(function (el) { io.observe(el); });
  }
})();
