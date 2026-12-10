/* Accueil : enrichit la carte en tuiles et la fiche rendues par le serveur.
   Sans ce script, chaque clic recharge la page avec ?etat=… et tout reste lisible.
   Avec lui : la fiche se met à jour sur place, la carte change de teinte sans
   être redessinée, et quelques mouvements guident la lecture (coupés si
   l'utilisateur demande moins d'animations). Aucun script en ligne. */
(function () {
  "use strict";
  var root = document.documentElement;
  root.classList.add("js");
  var source = document.getElementById("atlas-data");
  if (!source) return;
  var data = JSON.parse(source.textContent);
  var state = { indicator: data.indicator, abbr: data.state };
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var motion = !reduced && "IntersectionObserver" in window;
  if (motion) root.classList.add("motion");

  var map = document.getElementById("map");
  var nf = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  function pct(v) { return nf.format(v) + " %"; }
  function binOf(v, t) { var i = 0; while (i < t.length && v >= t[i]) i++; return i; }
  function rank(values, abbr) {
    return 1 + Object.keys(values).filter(function (k) { return values[k] > values[abbr]; }).length;
  }
  function comparison(v, n) {
    if (Math.abs(v - n) < 0.5) return "Proche de la moyenne nationale";
    return (v > n ? "Au-dessus" : "En dessous") + " de la moyenne nationale (" + pct(n) + ")";
  }
  function url() {
    return "?indicateur=" + state.indicator + "&etat=" + state.abbr;
  }

  // Valeur qui passe de l'ancienne à la nouvelle (chiffres à chasse fixe).
  function countUp(el, from, to) {
    if (!motion || from === to) { el.textContent = pct(to); return; }
    var t0 = performance.now();
    function step(now) {
      var k = Math.min(1, (now - t0) / 420), e = 1 - Math.pow(1 - k, 3);
      el.textContent = pct(from + (to - from) * e);
      if (k < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  function replay(el) {
    if (!motion) return;
    el.classList.remove("swap"); void el.offsetWidth; el.classList.add("swap");
  }

  function updateFiche(animate) {
    var a = state.abbr, values = data.values[state.indicator];
    var nameEl = document.getElementById("f-name"), rankEl = document.getElementById("f-rank");
    nameEl.textContent = data.names[a];
    rankEl.textContent = "Rang " + rank(values, a) + " sur " + Object.keys(values).length + " · " + data.labels[state.indicator].label.toLowerCase();
    if (animate) { replay(nameEl); replay(rankEl); }
    document.querySelectorAll(".measure").forEach(function (m) {
      var k = m.dataset.indicator, v = data.values[k][a], n = data.national[k];
      var valueEl = m.querySelector(".value");
      countUp(valueEl, parseFloat(valueEl.dataset.v), v);
      valueEl.dataset.v = v;
      m.querySelector(".bullet i").style.width = (100 * v / data.max) + "%";
      m.querySelector(".bullet").setAttribute("aria-label", pct(v) + " contre " + pct(n) + " pour l'ensemble du pays");
      m.querySelector(".cmp").textContent = comparison(v, n) + ". Trait vertical : États-Unis.";
    });
    document.getElementById("id_etat").value = a;
    document.querySelectorAll('.state-picker input[name="indicateur"], .controls input[name="etat"]').forEach(function (i) {
      i.value = i.name === "etat" ? a : state.indicator;
    });
    map.querySelectorAll("a[data-abbr]").forEach(function (link) {
      var on = link.dataset.abbr === a;
      link.querySelector(".tile").classList.toggle("is-active", on);
      if (on) link.setAttribute("aria-current", "true"); else link.removeAttribute("aria-current");
    });
  }

  // Changement d'indicateur : les tuiles changent de classe, la couleur glisse (CSS).
  function recolor() {
    var values = data.values[state.indicator], t = data.thresholds[state.indicator];
    var label = data.labels[state.indicator].label;
    map.querySelectorAll("a[data-abbr]").forEach(function (link) {
      var a = link.dataset.abbr, v = values[a], g = link.querySelector(".tile");
      g.className.baseVal = g.className.baseVal.replace(/\bbin-\d\b/, "bin-" + binOf(v, t));
      var text = data.names[a] + " : " + pct(v);
      link.setAttribute("aria-label", text);
      link.querySelector("title").textContent = text;
      link.setAttribute("href", "?indicateur=" + state.indicator + "&etat=" + a + "#fiche");
    });
    map.setAttribute("aria-label", "Carte en tuiles des États : " + label.toLowerCase());
    document.getElementById("map-unit").textContent = label + ", en %";
    var items = document.querySelectorAll("#legend li");
    data.legend[state.indicator].forEach(function (text, i) {
      items[i].lastChild.textContent = text;
    });
    updateFiche(false);
  }

  function select(abbr) {
    if (!data.values[state.indicator][abbr] || abbr === state.abbr) return;
    state.abbr = abbr;
    history.replaceState(null, "", url());
    updateFiche(true);
    // En une colonne, la fiche est sous la carte : on l'amène à l'écran.
    var fiche = document.getElementById("fiche"), box = fiche.getBoundingClientRect();
    if (box.top > window.innerHeight * 0.6 || box.bottom < 0) {
      fiche.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
    }
  }

  // Valeurs affichées par le serveur : point de départ des transitions.
  document.querySelectorAll(".measure").forEach(function (m) {
    m.querySelector(".value").dataset.v = data.values[m.dataset.indicator][state.abbr];
  });

  map.addEventListener("click", function (e) {
    var link = e.target.closest("a[data-abbr]");
    if (!link) return;
    e.preventDefault();
    select(link.dataset.abbr);
  });
  document.getElementById("id_etat").addEventListener("change", function (e) { select(e.target.value); });
  document.querySelectorAll('.controls input[name="indicateur"]').forEach(function (radio) {
    radio.addEventListener("change", function () {
      state.indicator = radio.value;
      history.replaceState(null, "", url());
      recolor();
    });
  });

  if (!motion) return;
  // Entrée : les tuiles apparaissent d'ouest en est.
  map.querySelectorAll(".tile").forEach(function (g) {
    var r = g.querySelector("rect");
    var col = +r.getAttribute("x") / 44, row = +r.getAttribute("y") / 44;
    g.style.setProperty("--d", Math.round(350 + col * 45 + row * 12) + "ms");
    g.classList.add("tile-in");
  });
  // Défilement : les sections du récit apparaissent, leurs barres poussent.
  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-in");
      observer.unobserve(entry.target);
    });
  }, { threshold: 0.15 });
  document.querySelectorAll(".reveal-me").forEach(function (s) { observer.observe(s); });
})();
