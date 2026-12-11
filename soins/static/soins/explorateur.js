/* Explorateur : amélioration progressive. Sans JavaScript, le formulaire
   fonctionne avec son bouton « Appliquer ». */
(function () {
  "use strict";
  var form = document.querySelector(".explorer-form");
  if (!form) return;

  // Indicateur et découpage : une seule valeur, on applique tout de suite.
  // Les cases à cocher attendent « Appliquer » (on en coche souvent plusieurs).
  form.querySelectorAll("select").forEach(function (select) {
    select.addEventListener("change", function () { form.submit(); });
  });

  var share = document.querySelector("[data-share]");
  var status = document.querySelector(".copy-status");
  if (share && status && navigator.clipboard) {
    share.addEventListener("click", function (event) {
      event.preventDefault();
      navigator.clipboard.writeText(share.href).then(function () {
        status.textContent = "Lien copié.";
      }, function () {
        window.location.href = share.href;
      });
    });
  }
})();
