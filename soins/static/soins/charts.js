/* Affiche les figures Plotly générées côté serveur.
   Chaque conteneur [data-plotly] référence un <script type="application/json">
   produit par le filtre Django json_script. Aucun script en ligne. */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  // Couleurs du mode clair -> équivalents choisis pour le mode sombre.
  var DARK = {
    "#ffffff": "#191919", // surface
    "#191919": "#efefef", // encre principale
    "#666666": "#9c9c9c", // encre secondaire
    "#e7e7e7": "#303030", // grille
    "#c2c2c2": "#474747", // axes
    "#257de0": "#338ced", // série 1 (bleu)
    "#f47230": "#e76624", // série 2 (orange)
  };
  // Dégradé séquentiel inversé en mode sombre : les faibles valeurs se fondent
  // dans le fond sombre, les fortes ressortent en clair.
  var SEQUENTIAL = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
  SEQUENTIAL.forEach(function (hex, i) {
    if (i !== 3) DARK[hex] = SEQUENTIAL[SEQUENTIAL.length - 1 - i];
  });
  var media = window.matchMedia("(prefers-color-scheme: dark)");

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

  render();
  media.addEventListener("change", render);
})();
