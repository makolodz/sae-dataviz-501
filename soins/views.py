from __future__ import annotations

import math
import time
from datetime import date
from typing import Any

from django.core.exceptions import BadRequest
from django.forms import ValidationError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET

from brfss.store import Estimate, UnknownVariableError, get_store
from brfss.variables import (
    DIMENSIONS,
    DIMENSIONS_BY_NAME,
    INDICATORS,
    INDICATORS_BY_NAME,
    SOURCE,
    US_STATES,
)

from . import atlas, charts, explorer
from .forms import (
    DEFAULT_INDICATOR,
    KEY_INDICATORS,
    AtlasForm,
    ExplorerForm,
    GradientForm,
    IndicatorForm,
    ProfileForm,
    cleaned_or_initial,
)

US = {"etat": list(US_STATES)}
PROFILE_INDICATOR = "sans_couverture_18_64"


def _national(indicator: str) -> Estimate:
    [estimate] = get_store().prevalence(indicator, filters=US)
    return estimate


def _value(form: Any, field: str) -> str:
    try:
        return cleaned_or_initial(form, field)
    except ValidationError as exc:
        raise BadRequest(f"Paramètre invalide : {field}") from exc


def _bars(estimates: list[Estimate]) -> list[dict[str, Any]]:
    """Barres horizontales en HTML : libellé, valeur et largeur relative au maximum."""
    top = math.ceil(max(e.pct for e in estimates) / 5) * 5
    return [
        {"label": e.label, "pct": e.pct, "text": charts.fmt_pct(e.pct), "width": 100 * e.pct / top}
        for e in estimates
    ]


@require_GET
def accueil(request: HttpRequest) -> HttpResponse:
    form = AtlasForm(request.GET or None)
    shown = _value(form, "indicateur")
    abbr = _value(form, "etat")
    store = get_store()
    values = {n: atlas.by_abbr(store.prevalence(n, by="etat")) for n in atlas.MAP_INDICATORS}
    national = {n: _national(n).pct for n in atlas.MAP_INDICATORS}
    top = atlas.scale_max(*values.values())
    measures = [
        {
            "indicator": INDICATORS_BY_NAME[n],
            "pct": values[n][abbr],
            "width": 100 * values[n][abbr] / top,
            "national_pos": 100 * national[n] / top,
            "national_text": charts.fmt_pct(national[n]),
            "comparison": atlas.comparison(values[n][abbr], national[n]),
        }
        for n in atlas.MAP_INDICATORS
    ]
    revenu = store.prevalence(PROFILE_INDICATOR, by="revenu", filters=US)
    origine = store.prevalence(PROFILE_INDICATOR, by="origine", filters=US)
    hispanic, white = (next(e for e in origine if e.code == c) for c in (5, 1))
    labels = {n: INDICATORS_BY_NAME[n] for n in atlas.MAP_INDICATORS}
    # Données pour le script de la page (mise à jour sur place, sans rechargement).
    data = {
        "names": atlas.NAMES,
        "values": values,
        "national": national,
        "thresholds": atlas.MAP_INDICATORS,
        "legend": {n: atlas.legend(t) for n, t in atlas.MAP_INDICATORS.items()},
        "labels": {n: {"label": i.label, "population": i.population} for n, i in labels.items()},
        "max": top,
        "indicator": shown,
        "state": abbr,
    }
    context = {
        "form": form,
        "shown": labels[shown],
        "indicators": labels,
        "abbr": abbr,
        "name": atlas.NAMES[abbr],
        "rank": atlas.rank(values[shown], abbr),
        "count": len(values[shown]),
        "measures": measures,
        "tiles": atlas.tiles(values[shown], atlas.MAP_INDICATORS[shown]),
        "legend": atlas.legend(atlas.MAP_INDICATORS[shown]),
        "grid": (atlas.GRID_WIDTH, atlas.GRID_HEIGHT),
        "revenu": _bars(revenu),
        "revenu_low": revenu[0],
        "revenu_high": revenu[-1],
        "origine": _bars(origine),
        "hispanic": hispanic,
        "white": white,
        "data": data,
    }
    return render(request, "soins/accueil.html", context)


@require_GET
def carte(request: HttpRequest) -> HttpResponse:
    form = IndicatorForm(request.GET or None)
    name = _value(form, "indicateur")
    indicator = INDICATORS_BY_NAME[name]
    estimates = get_store().prevalence(name, by="etat")
    national = _national(name)
    context = {
        "form": form,
        "indicator": indicator,
        "national": national,
        "map": charts.to_json(charts.state_map(estimates, indicator)),
        "ranking": charts.to_json(charts.state_ranking(estimates, national)),
        "rows": sorted(estimates, key=lambda e: e.pct, reverse=True),
    }
    return render(request, "soins/carte.html", context)


@require_GET
def gradient(request: HttpRequest) -> HttpResponse:
    form = GradientForm(request.GET or None)
    by = _value(form, "par")
    dimension = DIMENSIONS_BY_NAME[by]
    store = get_store()
    panels = [
        (
            INDICATORS_BY_NAME[name],
            store.prevalence(name, by=by, filters=US),
            _national(name),
        )
        for name in KEY_INDICATORS
    ]
    # Tableau : une ligne par catégorie, une colonne par indicateur.
    table = [
        (label, [next((e for e in est if e.label == label), None) for _, est, _ in panels])
        for label in dimension.categories.values()
    ]
    context = {
        "form": form,
        "dimension": dimension,
        "panels": panels,
        "figure": charts.to_json(charts.gradient(panels, dimension)),
        "chart_title": f"Indicateurs d'accès aux soins selon {dimension.label.lower()} (%)",
        "table": table,
    }
    return render(request, "soins/gradient.html", context)


@require_GET
def profil(request: HttpRequest) -> HttpResponse:
    form = ProfileForm(request.GET or None)
    by = _value(form, "par")
    dimension = DIMENSIONS_BY_NAME[by]
    store = get_store()
    uninsured = store.composition(by, PROFILE_INDICATOR, 1, filters=US)
    insured = store.composition(by, PROFILE_INDICATOR, 0, filters=US)
    insured_by_code = {e.code: e for e in insured}
    context = {
        "form": form,
        "dimension": dimension,
        "figure": charts.to_json(
            charts.composition(uninsured, insured, dimension, "Sans couverture", "Avec couverture")
        ),
        "chart_title": (
            f"Répartition par {dimension.label.lower()}, selon la couverture santé (18-64 ans, %)"
        ),
        "table": [(e, insured_by_code.get(e.code)) for e in uninsured],
        "n_uninsured": sum(e.n for e in uninsured),
        "n_insured": sum(e.n for e in insured),
    }
    return render(request, "soins/profil.html", context)


def _explorer_query(request: HttpRequest) -> tuple[ExplorerForm, explorer.Query]:
    """Formulaire de l'explorateur et analyse demandée ; paramètres absents : valeurs par défaut."""
    data = request.GET.copy()
    data.setdefault("indicateur", DEFAULT_INDICATOR)
    data.setdefault("par", explorer.DEFAULT_BY)
    form = ExplorerForm(data)
    if not form.is_valid():
        raise BadRequest(f"Paramètres invalides : {', '.join(form.errors)}")
    cleaned = form.cleaned_data
    query = explorer.make_query(
        cleaned["indicateur"],
        cleaned["par"],
        {name: cleaned[name] for name in explorer.DIMENSIONS},
    )
    return form, query


def _explore(query: explorer.Query) -> tuple[explorer.Result, float, bool]:
    """Résultat, durée du calcul en ms, et s'il vient du cache."""
    hits = explorer.cached.cache_info().hits
    start = time.perf_counter()
    result = explorer.cached(query)
    elapsed = (time.perf_counter() - start) * 1000
    return result, elapsed, explorer.cached.cache_info().hits > hits


@require_GET
def explorateur(request: HttpRequest) -> HttpResponse:
    form, query = _explorer_query(request)
    result, elapsed, from_cache = _explore(query)
    indicator = INDICATORS_BY_NAME[query.indicator]
    dimension = DIMENSIONS_BY_NAME[query.by] if query.by else None
    figure = None
    if dimension and result.groups and result.overall:
        if query.by in explorer.ORDERED:
            fig = charts.ordered_line(result.groups, result.overall)
        else:
            fig = charts.state_ranking(result.groups, result.overall, "Ensemble")
        figure = charts.to_json(fig)
    estimates = [*result.groups, *([result.overall] if result.overall else [])]
    context = {
        "form": form,
        "query": query,
        "result": result,
        "indicator": indicator,
        "dimension": dimension,
        "figure": figure,
        "chart_title": f"{indicator.label} selon {dimension.label.lower()} (%)"
        if dimension
        else "",
        "filters_text": explorer.describe(query),
        "querystring": explorer.querystring(query),
        "low_n": explorer.LOW_N,
        "has_low_n": any(e.n < explorer.LOW_N for e in estimates),
        "elapsed": elapsed,
        "from_cache": from_cache,
    }
    response = render(request, "soins/explorateur.html", context)
    source = "cache" if from_cache else "DuckDB"
    response["Server-Timing"] = f'explorer;dur={elapsed:.1f};desc="{source}"'
    return response


@require_GET
def explorateur_csv(request: HttpRequest) -> HttpResponse:
    _, query = _explorer_query(request)
    result, _, _ = _explore(query)
    # BOM : les tableurs reconnaissent l'UTF-8 (accents) à l'ouverture.
    response = HttpResponse(
        "\ufeff" + explorer.to_csv(result, date.today()), content_type="text/csv; charset=utf-8"
    )
    name = query.indicator + (f"_par-{query.by}" if query.by else "")
    response["Content-Disposition"] = f'attachment; filename="sans-assurance_{name}.csv"'
    return response


@require_GET
def methodologie(request: HttpRequest) -> HttpResponse:
    context = {"indicators": INDICATORS, "dimensions": DIMENSIONS, "source": SOURCE}
    return render(request, "soins/methodologie.html", context)


@require_GET
@cache_control(public=True, max_age=3600)
def api_prevalence(request: HttpRequest) -> JsonResponse:
    """GET /api/prevalence/?indicateur=…[&par=…][&<dimension>=<code>…]

    Les filtres sont des paramètres répétables nommés d'après une dimension,
    ex. `etat=48&etat=6&sexe=2`.
    """
    indicator = request.GET.get("indicateur", "")
    by = request.GET.get("par") or None
    filters: dict[str, list[int]] = {}
    for key in request.GET:
        if key in ("indicateur", "par"):
            continue
        if key not in DIMENSIONS_BY_NAME:
            return JsonResponse({"erreur": f"Paramètre inconnu : {key}"}, status=400)
        try:
            filters[key] = [int(v) for v in request.GET.getlist(key)]
        except ValueError:
            return JsonResponse({"erreur": f"Code non entier pour {key}"}, status=400)
    try:
        estimates = get_store().prevalence(indicator, by=by, filters=filters)
    except UnknownVariableError as exc:
        return JsonResponse({"erreur": str(exc)}, status=400)
    return JsonResponse(
        {
            "indicateur": indicator,
            "par": by,
            "filtres": filters,
            "source": SOURCE["name"],
            "resultats": [
                {"code": e.code, "libelle": e.label, "n": e.n, "pct": round(e.pct, 2)}
                for e in estimates
            ],
        },
        json_dumps_params={"ensure_ascii": False},
    )
