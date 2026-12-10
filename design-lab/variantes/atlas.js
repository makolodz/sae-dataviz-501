/* Aides communes aux variantes Atlas : vague, tableau de données, rang d'un État. */
window.Atlas = {
  WAVE: '<svg class="wave" viewBox="0 0 1200 24" preserveAspectRatio="none" aria-hidden="true"><path d="M0 12' +
    Array.from({ length: 24 }, function (_, i) { return (i === 0 ? " Q 25 0 50 12" : " T " + (50 * (i + 1)) + " 12"); }).join("") +
    '" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>',
  table: function (rows, head) {
    return '<details class="data"><summary>Voir les données</summary><table><thead><tr><th>' + head[0] + "</th><th>" + head[1] +
      "</th></tr></thead><tbody>" + rows.map(function (r) { return "<tr><td>" + r[0] + "</td><td>" + Lab.pct(r[1]) + "</td></tr>"; }).join("") +
      "</tbody></table></details>";
  },
  rank: function (values, abbr) {
    var sorted = Object.keys(values).sort(function (a, b) { return values[b] - values[a]; });
    return sorted.indexOf(abbr) + 1;
  },
};
document.querySelectorAll("[data-wave]").forEach(function (el) { el.innerHTML = window.Atlas.WAVE; });
