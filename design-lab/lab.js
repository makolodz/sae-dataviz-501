/* Petits graphiques SVG partagés par les directions du design-lab.
   Les couleurs viennent des variables CSS de chaque page (--ramp-0..4, --data,
   --ink, --ink-2, --grid, --surface) : chaque direction a ses propres valeurs,
   en mode clair et en mode sombre. Prototype uniquement (le site final garde Plotly). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  // Carte en tuiles : 49 États (Tennessee absent en 2024, tuile vide) et DC.
  var TILES = {
    AK: [0, 0], ME: [0, 10], VT: [1, 9], NH: [1, 10],
    WA: [2, 0], ID: [2, 1], MT: [2, 2], ND: [2, 3], MN: [2, 4], IL: [2, 5], WI: [2, 6], MI: [2, 7], NY: [2, 8], RI: [2, 9], MA: [2, 10],
    OR: [3, 0], NV: [3, 1], WY: [3, 2], SD: [3, 3], IA: [3, 4], IN: [3, 5], OH: [3, 6], PA: [3, 7], NJ: [3, 8], CT: [3, 9],
    CA: [4, 0], UT: [4, 1], CO: [4, 2], NE: [4, 3], MO: [4, 4], KY: [4, 5], WV: [4, 6], VA: [4, 7], MD: [4, 8], DE: [4, 9],
    AZ: [5, 1], NM: [5, 2], KS: [5, 3], AR: [5, 4], TN: [5, 5], NC: [5, 6], SC: [5, 7], DC: [5, 8],
    OK: [6, 3], LA: [6, 4], MS: [6, 5], AL: [6, 6], GA: [6, 7],
    HI: [7, 0], TX: [7, 3], FL: [7, 8],
  };

  var scope = document.documentElement;
  function css(name) {
    return getComputedStyle(scope).getPropertyValue(name).trim();
  }
  function el(tag, attrs, parent) {
    var node = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(node);
    return node;
  }
  function pct(v) { return v.toLocaleString("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " %"; }

  function binOf(v, thresholds) {
    var i = 0;
    while (i < thresholds.length && v >= thresholds[i]) i++;
    return i;
  }

  /* opts : values {AB: pct}, names, thresholds (4 seuils -> 5 classes), gap, radius,
     labels (bool), href(abbr) optionnel, font. */
  function tileMap(host, opts) {
    scope = host;
    host.innerHTML = "";
    var size = 40, gap = opts.gap == null ? 3 : opts.gap;
    var svg = el("svg", { viewBox: "0 0 " + (11 * (size + gap)) + " " + (8 * (size + gap)), role: "img", "aria-label": opts.label || "Carte en tuiles des États" }, host);
    var ramp = [0, 1, 2, 3, 4].map(function (i) { return css("--ramp-" + i); });
    Object.keys(TILES).forEach(function (abbr) {
      var pos = TILES[abbr], v = opts.values[abbr];
      var x = pos[1] * (size + gap), y = pos[0] * (size + gap);
      var parent = svg;
      if (opts.href && v != null) {
        parent = el("a", { href: opts.href(abbr), "aria-label": (opts.names[abbr] || abbr) + " : " + pct(v) }, svg);
      }
      var g = el("g", { class: "tile" }, parent);
      var bin = v == null ? -1 : binOf(v, opts.thresholds);
      el("rect", {
        x: x, y: y, width: size, height: size, rx: opts.radius == null ? 3 : opts.radius,
        fill: bin < 0 ? "none" : ramp[bin],
        stroke: bin < 0 ? css("--grid") : "none", "stroke-dasharray": bin < 0 ? "3 3" : "",
      }, g);
      var title = el("title", {}, g);
      title.textContent = (opts.names[abbr] || abbr) + (v == null ? " : non enquêté en 2024" : " : " + pct(v));
      if (opts.labels !== false) {
        var t = el("text", {
          x: x + size / 2, y: y + size / 2 + 4, "text-anchor": "middle",
          "font-size": 11, "font-family": opts.font || "inherit", "font-weight": 600,
          fill: bin >= 3 ? css("--on-dark") || "#fff" : css("--ink"),
        }, g);
        t.textContent = abbr;
      }
    });
    return svg;
  }

  function legend(host, thresholds, unit) {
    host.innerHTML = "";
    var labels = ["< " + thresholds[0]];
    for (var i = 1; i < thresholds.length; i++) labels.push(thresholds[i - 1] + "–" + thresholds[i]);
    labels.push("≥ " + thresholds[thresholds.length - 1]);
    labels.forEach(function (lab, i) {
      var item = document.createElement("span");
      item.className = "legend-item";
      item.innerHTML = '<i style="background:var(--ramp-' + i + ')"></i>' + lab + (i === labels.length - 1 ? " " + (unit || "%") : "");
      host.appendChild(item);
    });
  }

  /* Gradient de revenu : une seule série, valeurs aux extrémités seulement.
     opts.kind : "line" | "bars" | "dots" ; opts.height ; opts.short (libellés courts). */
  function gradient(host, rows, opts) {
    opts = opts || {};
    scope = host;
    host.innerHTML = "";
    var W = 640, H = opts.height || 280, m = { t: 28, r: 24, b: opts.kind === "bars" ? 28 : 56, l: 40 };
    var ink = css("--ink"), ink2 = css("--ink-2"), grid = css("--grid"), data = css("--data"), surface = css("--surface");
    var svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": opts.label || "Gradient selon le revenu" }, host);
    var max = Math.ceil(Math.max.apply(null, rows.map(function (r) { return r[1]; })) / 5) * 5;
    var iw = W - m.l - m.r, ih = H - m.t - m.b;
    var font = opts.font || "inherit";
    if (opts.kind === "bars") {
      // Barres horizontales, une par tranche de revenu.
      var row = ih / rows.length, bh = Math.min(22, row * 0.62);
      var lw = 150;
      rows.forEach(function (r, i) {
        var y = m.t + i * row + (row - bh) / 2;
        var w = (iw - lw - 50) * r[1] / max;
        var lab = el("text", { x: m.l + lw - 10, y: y + bh / 2 + 4, "text-anchor": "end", "font-size": 12, fill: ink2, "font-family": font }, svg);
        lab.textContent = opts.short ? opts.short[i] : r[0];
        el("rect", { x: m.l + lw, y: y, width: Math.max(w, 2), height: bh, rx: 4, fill: data }, svg);
        var v = el("text", { x: m.l + lw + w + 8, y: y + bh / 2 + 4, "font-size": 13, "font-weight": 600, fill: ink, "font-family": font }, svg);
        v.textContent = pct(r[1]);
      });
      return svg;
    }
    // Axe Y et grille.
    for (var g = 0; g <= max; g += 5) {
      var gy = m.t + ih - ih * g / max;
      el("line", { x1: m.l, x2: W - m.r, y1: gy, y2: gy, stroke: grid, "stroke-width": 1 }, svg);
      var gl = el("text", { x: m.l - 8, y: gy + 4, "text-anchor": "end", "font-size": 11, fill: ink2, "font-family": font }, svg);
      gl.textContent = g + " %";
    }
    var step = iw / (rows.length - 1);
    var pts = rows.map(function (r, i) { return [m.l + i * step, m.t + ih - ih * r[1] / max]; });
    if (opts.kind !== "dots") {
      el("polyline", { points: pts.map(function (p) { return p.join(","); }).join(" "), fill: "none", stroke: data, "stroke-width": 2, "stroke-linejoin": "round" }, svg);
    }
    pts.forEach(function (p, i) {
      var dot = el("circle", { cx: p[0], cy: p[1], r: opts.kind === "dots" ? 7 : 5, fill: data, stroke: surface, "stroke-width": 2 }, svg);
      var tt = el("title", {}, dot); tt.textContent = rows[i][0] + " : " + pct(rows[i][1]);
      var xl = el("text", { x: p[0], y: H - m.b + 20, "text-anchor": "middle", "font-size": 11, fill: ink2, "font-family": font }, svg);
      xl.textContent = opts.short ? opts.short[i] : rows[i][0];
      if (i === 0 || i === rows.length - 1) {
        var vl = el("text", { x: p[0] + (i === 0 ? 0 : 0), y: p[1] - 12, "text-anchor": i === 0 ? "start" : "end", "font-size": 13, "font-weight": 700, fill: ink, "font-family": font }, svg);
        vl.textContent = pct(rows[i][1]);
      }
    });
    return svg;
  }

  window.Lab = { tileMap: tileMap, legend: legend, gradient: gradient, pct: pct, TILES: TILES };

  // Revenus abrégés, pour les axes étroits.
  window.Lab.SHORT_INCOME = ["< 15 k$", "15–25 k$", "25–35 k$", "35–50 k$", "50–100 k$", "100–200 k$", "≥ 200 k$"];

  // Re-dessine quand le thème change (chaque page fournit window.draw).
  var media = window.matchMedia("(prefers-color-scheme: dark)");
  media.addEventListener("change", function () { if (window.draw) window.draw(); });
  document.addEventListener("DOMContentLoaded", function () { if (window.draw) window.draw(); });
})();
