from __future__ import annotations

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

from . import charts
from .forms import (
    KEY_INDICATORS,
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


@require_GET
def accueil(request: HttpRequest) -> HttpResponse:
    tiles = [(INDICATORS_BY_NAME[name], _national(name)) for name in KEY_INDICATORS]
    return render(request, "soins/accueil.html", {"hero": tiles[0], "tiles": tiles[1:]})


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
