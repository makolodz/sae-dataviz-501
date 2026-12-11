"""Graphiques Plotly de l'application.

Fonctions pures : elles reçoivent des estimations (`brfss.store.Estimate`) et
renvoient une figure Plotly sérialisable. La mise en forme suit une palette
validée (contraste, daltonisme) : une seule teinte pour les grandeurs, deux
couleurs de catégorie au maximum, traits fins, étiquettes sélectives.

Les couleurs sont celles du mode clair ; `static/soins/charts.js` les remplace
par leurs équivalents sombres quand le mode sombre est actif.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from brfss.store import Estimate
from brfss.variables import STATES, TERRITORIES, Dimension, Indicator

FONT = '"Instrument Sans", system-ui, sans-serif'
INK = "#10213f"  # encre marine
INK_2 = "#4f5b70"
GRID = "#e4dccd"
AXIS = "#b3a993"
SURFACE = "#fbf8f1"  # fond des cartes de graphique
SERIES_1 = "#1f4f94"  # bleu : série principale
SERIES_2 = "#b8860b"  # ocre : série de comparaison (jamais le corail de l'interface)
# Dégradé séquentiel à une teinte (bleu, du clair au foncé)
SEQUENTIAL = ["#dde7f3", "#a8c2e4", "#6b95cd", "#3866ab", "#163d78"]

BAR_ROW_PX = 22  # hauteur d'une ligne de barre horizontale (barre <= 24 px)


def fmt_pct(value: float) -> str:
    """19.054 -> '19,1 %' (typographie française)."""
    return f"{value:.1f}".replace(".", ",") + "\u202f%"


def fmt_int(value: int) -> str:
    """8082 -> '8 082' (espace fine insécable)."""
    return f"{value:,}".replace(",", "\u202f")


def _axis(**overrides: Any) -> dict[str, Any]:
    axis: dict[str, Any] = {
        "gridcolor": GRID,
        "linecolor": AXIS,
        "zerolinecolor": AXIS,
        "tickfont": {"color": INK_2},
        "title": {"font": {"color": INK_2}},
        "automargin": True,
    }
    axis.update(overrides)
    return axis


def _layout(**overrides: Any) -> dict[str, Any]:
    layout: dict[str, Any] = {
        "font": {"family": FONT, "size": 13, "color": INK},
        "paper_bgcolor": SURFACE,
        "plot_bgcolor": SURFACE,
        "separators": ", ",  # virgule décimale, espace pour les milliers
        "margin": {"l": 8, "r": 24, "t": 16, "b": 8},
        "hoverlabel": {"font": {"family": FONT}},
        "showlegend": False,
    }
    layout.update(overrides)
    return layout


def _hover(e: Estimate, name: str | None = None) -> list[str]:
    return [name or e.label, fmt_pct(e.pct), fmt_int(e.n)]


HOVER_TEMPLATE = (
    "<b>%{customdata[0]}</b><br>%{customdata[1]}<br>n = %{customdata[2]}<extra></extra>"
)


def state_map(estimates: Sequence[Estimate], indicator: Indicator) -> go.Figure:
    """Carte choroplèthe des 49 États et de DC (les territoires n'y figurent pas)."""
    rows = [e for e in estimates if e.code in STATES and e.code not in TERRITORIES]
    return go.Figure(
        go.Choropleth(
            locations=[STATES[e.code][0] for e in rows if e.code is not None],
            z=[e.pct for e in rows],
            locationmode="USA-states",
            colorscale=[[i / (len(SEQUENTIAL) - 1), c] for i, c in enumerate(SEQUENTIAL)],
            marker={"line": {"color": SURFACE, "width": 1}},
            colorbar={
                "title": {"text": "%", "font": {"color": INK_2}},
                "ticksuffix": " %",
                "tickfont": {"color": INK_2},
                "thickness": 12,
                "outlinewidth": 0,
            },
            customdata=[_hover(e) for e in rows],
            hovertemplate=HOVER_TEMPLATE,
        ),
        layout=_layout(
            height=440,
            geo={
                "scope": "usa",
                "bgcolor": SURFACE,
                "showlakes": True,
                "lakecolor": SURFACE,
                "subunitcolor": SURFACE,
                # État sans données (Tennessee) : gris neutre, lu comme « non collecté ».
                "showland": True,
                "landcolor": GRID,
            },
            dragmode=False,
        ),
    )


def state_ranking(
    estimates: Sequence[Estimate],
    national: Estimate,
    reference_label: str = "États-Unis",
) -> go.Figure:
    """Classement des groupes (États, catégories), avec la valeur d'ensemble en repère.

    Au-delà de 8 barres, seules les deux extrêmes sont étiquetées.
    """
    rows = sorted(estimates, key=lambda e: e.pct)
    top, bottom = rows[-1], rows[0]
    label_all = len(rows) <= 8
    fig = go.Figure(
        go.Bar(
            x=[e.pct for e in rows],
            y=[e.label for e in rows],
            orientation="h",
            marker={"color": SERIES_1, "cornerradius": 4},
            width=0.62,
            # Étiquettes sélectives : seulement les deux extrêmes.
            text=[fmt_pct(e.pct) if label_all or e in (top, bottom) else "" for e in rows],
            textposition="outside",
            textfont={"color": INK},
            cliponaxis=False,
            customdata=[_hover(e) for e in rows],
            hovertemplate=HOVER_TEMPLATE,
        ),
        layout=_layout(
            height=max(200, BAR_ROW_PX * len(rows) + 80),
            margin={"l": 8, "r": 24, "t": 16, "b": 32},
            bargap=0.3,
            xaxis=_axis(ticksuffix=" %", rangemode="tozero", side="top"),
            yaxis=_axis(gridcolor=SURFACE, tickfont={"color": INK, "size": 12}),
        ),
    )
    fig.add_vline(x=national.pct, line={"color": INK_2, "width": 1})
    fig.add_annotation(
        x=national.pct,
        y=0,
        yref="paper",
        yanchor="top",
        yshift=-6,
        text=f"{reference_label} : {fmt_pct(national.pct)}",
        showarrow=False,
        font={"color": INK_2, "size": 12},
        xanchor="left",
        xshift=4,
    )
    return fig


def gradient(
    panels: Sequence[tuple[Indicator, Sequence[Estimate], Estimate]],
    dimension: Dimension,
) -> go.Figure:
    """Petits multiples : un panneau par indicateur, en fonction d'une dimension ordonnée.

    Chaque panneau a sa propre échelle (partant de 0) et la valeur nationale
    en repère ; seules la première et la dernière valeur sont étiquetées.
    """
    cols = 2
    rows_count = (len(panels) + cols - 1) // cols
    fig = make_subplots(
        rows=rows_count,
        cols=cols,
        subplot_titles=[ind.label for ind, _, _ in panels],
        vertical_spacing=0.22 if rows_count > 1 else 0.1,
        horizontal_spacing=0.1,
    )
    for i, (_ind, estimates, national) in enumerate(panels):
        row, col = i // cols + 1, i % cols + 1
        labels = [e.label for e in estimates]
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=[e.pct for e in estimates],
                mode="lines+markers+text",
                line={"color": SERIES_1, "width": 2},
                marker={"color": SERIES_1, "size": 9, "line": {"color": SURFACE, "width": 2}},
                text=[
                    fmt_pct(e.pct) if j in (0, len(estimates) - 1) else ""
                    for j, e in enumerate(estimates)
                ],
                textposition="top center",
                textfont={"color": INK, "size": 12},
                cliponaxis=False,
                customdata=[_hover(e) for e in estimates],
                hovertemplate=HOVER_TEMPLATE,
            ),
            row=row,
            col=col,
        )
        fig.add_hline(y=national.pct, line={"color": AXIS, "width": 1}, row=row, col=col)
    fig.update_xaxes(_axis(gridcolor=SURFACE, tickangle=-35, tickfont={"color": INK_2, "size": 11}))
    fig.update_yaxes(_axis(ticksuffix=" %", rangemode="tozero"))
    fig.update_annotations(font={"color": INK, "size": 14})
    fig.update_layout(_layout(height=360 * rows_count, margin={"l": 8, "r": 24, "t": 40, "b": 8}))
    return fig


def ordered_line(estimates: Sequence[Estimate], overall: Estimate) -> go.Figure:
    """Une série le long d'une dimension ordonnée (âge, revenu, diplôme),
    avec la valeur d'ensemble en repère ; extrêmes étiquetés."""
    last = len(estimates) - 1
    fig = go.Figure(
        go.Scatter(
            x=[e.label for e in estimates],
            y=[e.pct for e in estimates],
            mode="lines+markers+text",
            line={"color": SERIES_1, "width": 2},
            marker={"color": SERIES_1, "size": 9, "line": {"color": SURFACE, "width": 2}},
            text=[fmt_pct(e.pct) if i in (0, last) else "" for i, e in enumerate(estimates)],
            textposition="top center",
            textfont={"color": INK, "size": 12},
            cliponaxis=False,
            customdata=[_hover(e) for e in estimates],
            hovertemplate=HOVER_TEMPLATE,
        ),
        layout=_layout(
            height=380,
            margin={"l": 8, "r": 24, "t": 24, "b": 8},
            xaxis=_axis(gridcolor=SURFACE, tickangle=-30, tickfont={"color": INK_2, "size": 12}),
            yaxis=_axis(ticksuffix=" %", rangemode="tozero"),
        ),
    )
    fig.add_hline(
        y=overall.pct,
        line={"color": AXIS, "width": 1},
        annotation={
            "text": f"Ensemble : {fmt_pct(overall.pct)}",
            "font": {"color": INK_2, "size": 12},
            "xanchor": "right",
            "yanchor": "bottom",
        },
        annotation_position="top right",
    )
    return fig


def composition(
    concerned: Sequence[Estimate],
    others: Sequence[Estimate],
    dimension: Dimension,
    concerned_name: str,
    others_name: str,
) -> go.Figure:
    """Barres groupées : répartition d'une dimension dans deux populations."""
    order = list(dimension.categories.values())
    by_label = {
        concerned_name: {e.label: e for e in concerned},
        others_name: {e.label: e for e in others},
    }
    fig = go.Figure()
    for name, color in ((concerned_name, SERIES_1), (others_name, SERIES_2)):
        values = by_label[name]
        cats = [c for c in order if c in values]
        fig.add_trace(
            go.Bar(
                name=name,
                x=[values[c].pct for c in cats],
                y=cats,
                orientation="h",
                marker={"color": color, "cornerradius": 4},
                customdata=[_hover(values[c], f"{name} — {c}") for c in cats],
                hovertemplate=HOVER_TEMPLATE,
            )
        )
    present = [c for c in order if any(c in v for v in by_label.values())]
    fig.update_layout(
        _layout(
            height=max(260, 2 * BAR_ROW_PX * len(present) + 120),
            barmode="group",
            bargap=0.35,
            bargroupgap=0.1,
            showlegend=True,
            legend={
                "orientation": "h",
                "y": 1.02,
                "yanchor": "bottom",
                "x": 0,
                "traceorder": "normal",
            },
            xaxis=_axis(ticksuffix=" %", rangemode="tozero"),
            yaxis=_axis(
                gridcolor=SURFACE,
                categoryorder="array",
                categoryarray=present,
                autorange="reversed",
                tickfont={"color": INK, "size": 12},
            ),
        )
    )
    return fig


def to_json(fig: go.Figure) -> dict[str, Any]:
    """Figure -> dict JSON pur, prêt pour le filtre `json_script`."""
    import json

    data: dict[str, Any] = json.loads(fig.to_json())
    data["layout"].pop("template", None)  # inutile côté navigateur, alourdit la page
    return data
