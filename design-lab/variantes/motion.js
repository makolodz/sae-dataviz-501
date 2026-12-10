/* Étape 4 : mouvements de la variante B3. Chaque mouvement sert la lecture :
   - entrée : la photo se pose, puis le titre, puis la carte balaie d'ouest en est ;
   - changement d'État : la fiche glisse, les barres et les valeurs passent à la nouvelle valeur ;
   - changement d'indicateur : les tuiles changent de teinte sans être redessinées ;
   - défilement : les sections apparaissent, les barres poussent depuis leur base.
   Tout est coupé si l'utilisateur demande moins d'animations (prefers-reduced-motion).
   L'intensité se règle par la variable CSS --motion (0 à 1.5), reprise par le panneau de l'étape 5. */
(function () {
  "use strict";
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  function off() {
    return reduced.matches || parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--motion")) === 0;
  }
  function scale() {
    var m = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--motion"));
    return isNaN(m) ? 1 : m;
  }
  document.documentElement.classList.add("motion");

  // Balayage d'ouest en est des tuiles, une seule fois au chargement.
  function sweepTiles(svg) {
    if (off()) return;
    svg.querySelectorAll(".tile").forEach(function (g) {
      var r = g.querySelector("rect");
      var col = +r.getAttribute("x") / 44, row = +r.getAttribute("y") / 44;
      g.style.setProperty("--d", Math.round((350 + col * 45 + row * 12) * scale()) + "ms");
      g.classList.add("tile-in");
    });
  }

  // Valeur qui passe de l'ancienne à la nouvelle (chiffres à chasse fixe : pas de saut).
  function countUp(el, from, to, format) {
    if (off() || from == null || from === to) { el.textContent = format(to); return; }
    var dur = 420 * scale(), t0 = performance.now();
    function step(now) {
      var k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      el.textContent = format(from + (to - from) * e);
      if (k < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  // Relance une animation CSS d'entrée sur un élément (changement d'État).
  function replay(el, cls) {
    if (off()) return;
    el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls);
  }

  // Apparition au défilement ; les barres d'un graphique poussent depuis leur base.
  function revealOnScroll(selector) {
    var items = document.querySelectorAll(selector);
    if (off() || !("IntersectionObserver" in window)) { items.forEach(function (s) { s.classList.add("is-in"); }); return; }
    items.forEach(function (s) { s.classList.add("reveal"); });
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add("is-in");
        obs.unobserve(e.target);
      });
    }, { threshold: 0.18 });
    items.forEach(function (s) { obs.observe(s); });
  }
  function prepareBars(host) {
    host.querySelectorAll("svg rect").forEach(function (r, i) {
      r.classList.add("grow"); r.style.setProperty("--i", i);
    });
    host.querySelectorAll("svg text").forEach(function (t) { t.classList.add("late"); });
  }

  window.Motion = { sweepTiles: sweepTiles, countUp: countUp, replay: replay, revealOnScroll: revealOnScroll, prepareBars: prepareBars, off: off };
})();
