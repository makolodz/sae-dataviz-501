/* Affiche les figures Plotly générées côté serveur.
   Chaque conteneur [data-plotly] référence un <script type="application/json">
   produit par le filtre Django json_script. Aucun script en ligne. */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  // Couleurs du mode clair -> équivalents choisis pour le mode sombre
  // (palette validée : contraste et daltonisme, sur chaque fond).
  var DARK = {
    "#fbf8f1": "#111e35", // surface
    "#10213f": "#ece6d8", // encre principale
    "#4f5b70": "#9aa5b8", // encre secondaire
    "#e4dccd": "#24324b", // grille
    "#b3a993": "#3a4a66", // axes
    "#1f4f94": "#6699e0", // série 1 (bleu)
    "#b8860b": "#c48a22", // série 2 (ocre)
  };
  // Dégradé séquentiel sombre : les faibles valeurs se fondent dans le fond,
  // les fortes ressortent en clair.
  var LIGHT_RAMP = ["#dde7f3", "#a8c2e4", "#6b95cd", "#3866ab", "#163d78"];
  var DARK_RAMP = ["#18305a", "#24498a", "#3d6fba", "#78a3e0", "#bcd3f4"];
  LIGHT_RAMP.forEach(function (hex, i) { DARK[hex] = DARK_RAMP[i]; });
  var media = window.matchMedia("(prefers-color-scheme: dark)");
  var narrow = window.matchMedia("(max-width: 600px)");

  function figureFor(el) {
    var source = document.getElementById(el.dataset.plotly);
    var json = source.textContent;
    if (media.matches) {
      json = json.replace(/"#[0-9a-f]{6}"/gi, function (match) {
        var key = match.slice(1, -1).toLowerCase();
        return DARK[key] ? '"' + DARK[key] + '"' : match;
      });
    }
    return JSON.parse(json);
  }

  function render() {
    if (!window.Plotly) return;
    document.querySelectorAll("[data-plotly]").forEach(function (el) {
      var fig = figureFor(el);
      window.Plotly.react(el, fig.data, fig.layout, {
        responsive: true,
        displaylogo: false,
        // Sur petit écran, la barre d'outils masquerait titres et légendes.
        displayModeBar: narrow.matches ? false : "hover",
        // Aucun envoi de graphique vers un service externe.
        showSendToCloud: false,
        plotlyServerURL: "",
        modeBarButtonsToRemove: ["sendChartToCloud", "select2d", "lasso2d", "autoScale2d"],
      });
    });
  }

  // Envoi automatique des filtres au changement.
  document.querySelectorAll(".filters select").forEach(function (select) {
    select.addEventListener("change", function () { select.form.submit(); });
  });

  // Plotly mesure le texte pour placer ses marges : on attend les polices du site.
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(render); else render();
  media.addEventListener("change", render);
  narrow.addEventListener("change", render);
})();
