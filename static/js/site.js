(function () {
  "use strict";

  // Copiar e-mail
  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      navigator.clipboard.writeText(btn.dataset.copy).then(function () {
        btn.textContent = "copiado";
        setTimeout(function () { btn.textContent = "copiar"; }, 1600);
      });
    });
  });

  // Índice de projetos: a linha sob o mouse (ou com foco) mostra a prévia ao lado
  var index = document.querySelector(".index");
  if (!index) return;
  var rows = index.querySelectorAll("tbody tr[data-preview]");
  var cards = index.querySelectorAll(".preview-card");

  function show(n) {
    rows.forEach(function (r) { r.classList.toggle("is-active", r.dataset.preview === n); });
    cards.forEach(function (c) { c.classList.toggle("is-active", c.dataset.preview === n); });
  }
  rows.forEach(function (r) {
    r.addEventListener("mouseenter", function () { show(r.dataset.preview); });
    r.addEventListener("focusin", function () { show(r.dataset.preview); });
  });
})();
