/* Étape 3 du design-lab : pistes de visuels derrière le titre de la variante B3.
   Piste 1 « Courbes de niveau » et piste 2 « Vagues gravées » sont dessinées par code
   (aucune image) ; piste 3 « Photo documentaire » est un emplacement provisoire.
   Sélecteur flottant réservé au prototype, retiré à l'intégration. */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var stage = document.querySelector(".stage");
  var layer = document.createElement("div");
  layer.className = "visual";
  layer.setAttribute("aria-hidden", "true");
  stage.prepend(layer);

  function svg(w, h) {
    var s = document.createElementNS(NS, "svg");
    s.setAttribute("viewBox", "0 0 " + w + " " + h);
    s.setAttribute("preserveAspectRatio", "xMidYMid slice");
    return s;
  }
  function path(d, parent) {
    var p = document.createElementNS(NS, "path");
    p.setAttribute("d", d);
    parent.appendChild(p);
  }

  // Piste 1 : courbes de niveau, comme sur une carte topographique d'atlas.
  function contours() {
    var W = 1000, H = 700, s = svg(W, H), cx = 760, cy = 260;
    for (var k = 0; k < 22; k++) {
      var r = 40 + k * 32, d = "";
      for (var i = 0; i <= 180; i++) {
        var t = (i / 180) * Math.PI * 2;
        var rr = r * (1 + 0.14 * Math.sin(3 * t + k * 0.35) + 0.07 * Math.sin(5 * t - k * 0.6) + 0.03 * Math.sin(9 * t + k));
        d += (i ? "L" : "M") + (cx + rr * Math.cos(t) * 1.25).toFixed(1) + " " + (cy + rr * Math.sin(t) * 0.8).toFixed(1);
      }
      path(d + "Z", s);
    }
    return s;
  }

  // Piste 2 : vagues gravées, en écho aux ornements de vagues de la référence Red Bulletin.
  function waves() {
    var W = 1000, H = 700, s = svg(W, H);
    for (var k = 0; k < 34; k++) {
      var y0 = 250 + k * 13, d = "";
      for (var x = 0; x <= W; x += 10) {
        var y = y0 + 9 * Math.sin(x * 0.012 + k * 0.45) + 5 * Math.sin(x * 0.031 - k * 0.8) * (k / 34);
        d += (x ? "L" : "M") + x + " " + y.toFixed(1);
      }
      path(d, s);
    }
    return s;
  }

  // Piste 3 : photo documentaire en bichromie (filtres SVG ci-dessous, un par mode).
  // Bornes calculées pour garder le titre lisible (AA) sur les zones les plus claires.
  var defs = document.createElementNS(NS, "svg");
  defs.setAttribute("width", "0"); defs.setAttribute("height", "0"); defs.setAttribute("aria-hidden", "true");
  defs.style.position = "absolute";
  defs.innerHTML =
    '<filter id="duo-clair" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/>' +
    '<feComponentTransfer><feFuncR type="table" tableValues=".043 .325"/><feFuncG type="table" tableValues=".094 .400"/>' +
    '<feFuncB type="table" tableValues=".188 .561"/></feComponentTransfer></filter>' +
    '<filter id="duo-sombre" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/>' +
    '<feComponentTransfer><feFuncR type="table" tableValues=".678 .953"/><feFuncG type="table" tableValues=".718 .933"/>' +
    '<feFuncB type="table" tableValues=".780 .890"/></feComponentTransfer></filter>';
  document.body.appendChild(defs);

  var h1 = stage.querySelector(".giant");
  var hero = document.createElement("section");
  hero.className = "photo-hero";
  hero.hidden = true;
  hero.innerHTML = '<img src="../img/salle-attente.jpg" alt="" decoding="async">' +
    '<span class="credit">Photo : smallbox / Unsplash</span><div class="photo-hero-inner"></div>';
  document.querySelector(".split").before(hero);

  // Piste 3 : le titre quitte la colonne de la carte et se pose sur la photo.
  function photo() {
    hero.hidden = false;
    hero.querySelector(".photo-hero-inner").appendChild(h1);
    return null;
  }
  function resetPhoto() {
    hero.hidden = true;
    layer.after(h1);
  }

  var PISTES = { 0: null, 1: contours, 2: waves, 3: photo };
  var NAMES = { 0: "Aucun", 1: "Courbes de niveau", 2: "Vagues gravées", 3: "Photo documentaire" };

  function apply(n) {
    layer.innerHTML = "";
    stage.dataset.visuel = n;
    document.body.dataset.visuel = n;
    resetPhoto();
    var node = PISTES[n] ? PISTES[n]() : null;
    if (node) layer.appendChild(node);
    try { localStorage.setItem("atlas-visuel", n); } catch (e) {}
    switcher.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", b.value === String(n)); });
  }

  var switcher = document.createElement("div");
  switcher.className = "lab-switch";
  switcher.setAttribute("role", "group");
  switcher.setAttribute("aria-label", "Piste de visuel (prototype)");
  switcher.innerHTML = "<b>Visuel</b>" + Object.keys(NAMES).map(function (n) {
    return '<button type="button" value="' + n + '">' + (n === "0" ? NAMES[n] : n + " · " + NAMES[n]) + "</button>";
  }).join("");
  document.body.appendChild(switcher);
  switcher.addEventListener("click", function (e) { if (e.target.value != null && e.target.tagName === "BUTTON") apply(e.target.value); });

  var fromUrl = new URLSearchParams(location.search).get("visuel");
  var saved = null;
  try { saved = localStorage.getItem("atlas-visuel"); } catch (e) {}
  apply(fromUrl || saved || "1");
})();
