/* Étape 5 du design-lab : panneau de réglages à l'œil (prototype uniquement, jamais en production).
   Règle polices, tailles, accent (avec contrôle AA), intensité des animations et visuel.
   Les réglages sont gardés dans localStorage et exportés en variables CSS à reporter dans le code. */
(function () {
  "use strict";
  var KEY = "atlas-tweaks";
  var DISPLAY = {
    "Big Shoulders Display": { w: 900, q: "Big+Shoulders+Display:wght@700;900", fb: '"Arial Narrow", sans-serif' },
    "Anton": { w: 400, q: "Anton", fb: "sans-serif" },
    "Bebas Neue": { w: 400, q: "Bebas+Neue", fb: "sans-serif" },
    "Oswald": { w: 700, q: "Oswald:wght@500;700", fb: "sans-serif" },
    "Fraunces": { w: 900, q: "Fraunces:opsz,wght@9..144,900", fb: "serif" },
  };
  var TEXT = {
    "Instrument Sans": { q: "Instrument+Sans:wght@400;500;700", fb: "system-ui, sans-serif" },
    "Public Sans": { q: "Public+Sans:wght@400;500;700", fb: "system-ui, sans-serif" },
    "Schibsted Grotesk": { q: "Schibsted+Grotesk:wght@400;500;700", fb: "system-ui, sans-serif" },
    "IBM Plex Sans": { q: "IBM+Plex+Sans:wght@400;500;700", fb: "system-ui, sans-serif" },
    "Source Serif 4": { q: "Source+Serif+4:opsz,wght@8..60,400;8..60,600;8..60,700", fb: "Georgia, serif" },
  };
  var PAPER = { clair: "#f3eee3", sombre: "#0c1628" };
  var DEFAULTS = { display: "Big Shoulders Display", text: "Instrument Sans", giant: 1, base: 17, accentClair: "#b23c24", accentSombre: "#ff7a5c", motion: 1 };

  var state = Object.assign({}, DEFAULTS);
  try { Object.assign(state, JSON.parse(localStorage.getItem(KEY) || "{}")); } catch (e) {}

  var loaded = {};
  function loadFont(q) {
    if (loaded[q]) return;
    loaded[q] = true;
    var l = document.createElement("link");
    l.rel = "stylesheet";
    l.href = "https://fonts.googleapis.com/css2?family=" + q + "&display=swap";
    document.head.appendChild(l);
  }

  // Contraste WCAG entre deux couleurs hexadécimales.
  function lum(hex) {
    var c = [1, 3, 5].map(function (i) { var x = parseInt(hex.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function ratio(a, b) { var la = lum(a), lb = lum(b); return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05); }

  function css() {
    var d = DISPLAY[state.display], t = TEXT[state.text];
    return ":root {\n" +
      '  --display: "' + state.display + '", ' + d.fb + ";\n" +
      "  --display-weight: " + d.w + ";\n" +
      '  --text: "' + state.text + '", ' + t.fb + ";\n" +
      "  --giant-scale: " + state.giant + ";\n" +
      "  --base: " + state.base + "px;\n" +
      "  --motion: " + state.motion + ";\n" +
      "  --accent: " + state.accentClair + ";\n" +
      "}\n@media (prefers-color-scheme: dark) {\n  :root { --accent: " + state.accentSombre + "; }\n}\n";
  }

  var styleEl = document.createElement("style");
  styleEl.id = "tweaks-css";
  document.body.appendChild(styleEl);

  function apply() {
    loadFont(DISPLAY[state.display].q);
    loadFont(TEXT[state.text].q);
    styleEl.textContent = css();
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {}
    panel.querySelector("#tw-export").value = css();
    panel.querySelectorAll("output[data-for]").forEach(function (o) {
      var k = o.dataset.for;
      o.textContent = k === "base" ? state.base + " px" : k === "giant" ? "× " + Number(state.giant).toFixed(2) : "× " + Number(state.motion).toFixed(1);
    });
    [["accentClair", "clair"], ["accentSombre", "sombre"]].forEach(function (p) {
      var r = ratio(state[p[0]], PAPER[p[1]]), out = panel.querySelector('[data-contrast="' + p[0] + '"]');
      out.textContent = r.toFixed(2).replace(".", ",") + ":1 " + (r >= 4.5 ? "AA ✓" : r >= 3 ? "grands textes seulement" : "insuffisant");
      out.dataset.ok = r >= 4.5 ? "oui" : "non";
    });
  }

  function select(id, label, options, value) {
    return '<label class="tw-row" for="' + id + '"><span>' + label + '</span><select id="' + id + '">' +
      Object.keys(options).map(function (o) { return "<option" + (o === value ? " selected" : "") + ">" + o + "</option>"; }).join("") + "</select></label>";
  }
  function range(id, label, min, max, step, value, key) {
    return '<label class="tw-row" for="' + id + '"><span>' + label + ' <output data-for="' + key + '"></output></span>' +
      '<input type="range" id="' + id + '" min="' + min + '" max="' + max + '" step="' + step + '" value="' + value + '"></label>';
  }
  function color(id, label, value, key) {
    return '<label class="tw-row tw-color" for="' + id + '"><span>' + label + '</span><input type="color" id="' + id + '" value="' + value + '">' +
      '<small data-contrast="' + key + '"></small></label>';
  }

  var panel = document.createElement("aside");
  panel.className = "tweaks";
  panel.setAttribute("aria-label", "Réglages du prototype");
  panel.innerHTML =
    '<button type="button" class="tw-toggle" aria-expanded="false" aria-controls="tw-body">Réglages</button>' +
    '<div class="tw-body" id="tw-body" hidden>' +
    "<h2>Réglages · prototype</h2>" +
    '<fieldset><legend>Typographie</legend>' +
    select("tw-display", "Titrage", DISPLAY, state.display) +
    select("tw-text", "Texte", TEXT, state.text) +
    range("tw-giant", "Taille du titre", 0.6, 1.4, 0.05, state.giant, "giant") +
    range("tw-base", "Taille du texte", 15, 20, 1, state.base, "base") +
    "</fieldset>" +
    '<fieldset><legend>Accent d\'interface</legend>' +
    color("tw-accent-clair", "Mode clair", state.accentClair, "accentClair") +
    color("tw-accent-sombre", "Mode sombre", state.accentSombre, "accentSombre") +
    '<p class="tw-note">Contraste mesuré sur le fond de page. L\'accent ne sert jamais aux données.</p>' +
    "</fieldset>" +
    '<fieldset><legend>Mouvement et visuel</legend>' +
    range("tw-motion", "Animations", 0, 1.5, 0.1, state.motion, "motion") +
    '<button type="button" id="tw-replay">Rejouer l\'entrée</button>' +
    '<label class="tw-row" for="tw-visuel"><span>Visuel</span><select id="tw-visuel">' +
    '<option value="0">Aucun</option><option value="1">Courbes de niveau</option><option value="2">Vagues gravées</option><option value="3">Photo documentaire</option></select></label>' +
    "</fieldset>" +
    '<fieldset><legend>Export</legend><textarea id="tw-export" rows="11" readonly aria-label="Variables CSS à reporter dans le code"></textarea>' +
    '<div class="tw-actions"><button type="button" id="tw-copy">Copier</button><button type="button" id="tw-reset">Réinitialiser</button></div>' +
    '<p class="tw-note" id="tw-status" aria-live="polite"></p></fieldset>' +
    "</div>";
  document.body.appendChild(panel);
  document.documentElement.classList.add("has-tweaks");

  var body = panel.querySelector(".tw-body"), toggle = panel.querySelector(".tw-toggle");
  function open(v) { body.hidden = !v; toggle.setAttribute("aria-expanded", v); }
  toggle.addEventListener("click", function () { open(body.hidden); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !body.hidden) { open(false); toggle.focus(); } });

  function bind(id, key, num) {
    panel.querySelector("#" + id).addEventListener("input", function (e) { state[key] = num ? Number(e.target.value) : e.target.value; apply(); });
  }
  bind("tw-display", "display"); bind("tw-text", "text"); bind("tw-giant", "giant", true); bind("tw-base", "base", true);
  bind("tw-accent-clair", "accentClair"); bind("tw-accent-sombre", "accentSombre"); bind("tw-motion", "motion", true);

  // Le visuel reprend les boutons de l'étape 3 (masqués quand le panneau est présent).
  var visuel = panel.querySelector("#tw-visuel");
  var stage = document.querySelector(".stage");
  visuel.value = (stage && stage.dataset.visuel) || "3";
  visuel.addEventListener("change", function () {
    var b = document.querySelector('.lab-switch button[value="' + visuel.value + '"]');
    if (b) b.click();
  });

  panel.querySelector("#tw-replay").addEventListener("click", function () {
    try { sessionStorage.setItem("tw-open", "1"); } catch (e) {}
    location.reload();
  });
  panel.querySelector("#tw-copy").addEventListener("click", function () {
    var status = panel.querySelector("#tw-status");
    navigator.clipboard.writeText(css()).then(function () { status.textContent = "Variables copiées."; },
      function () { panel.querySelector("#tw-export").select(); status.textContent = "Copie impossible ici : texte sélectionné, Ctrl+C."; });
  });
  panel.querySelector("#tw-reset").addEventListener("click", function () {
    state = Object.assign({}, DEFAULTS);
    panel.querySelector("#tw-display").value = state.display;
    panel.querySelector("#tw-text").value = state.text;
    panel.querySelector("#tw-giant").value = state.giant;
    panel.querySelector("#tw-base").value = state.base;
    panel.querySelector("#tw-accent-clair").value = state.accentClair;
    panel.querySelector("#tw-accent-sombre").value = state.accentSombre;
    panel.querySelector("#tw-motion").value = state.motion;
    apply();
    panel.querySelector("#tw-status").textContent = "Valeurs d'origine rétablies.";
  });

  try { if (sessionStorage.getItem("tw-open")) { sessionStorage.removeItem("tw-open"); open(true); } } catch (e) {}
  apply();
})();
