"""Explorateur (niveau 2) : une analyse composée par l'utilisateur, calculée à la demande.

L'utilisateur choisit un indicateur, un découpage facultatif et des filtres
combinables. Les prévalences pondérées sont calculées en SQL par DuckDB sur
les microdonnées (`brfss.store`), avec des requêtes paramétrées.

Une requête est normalisée (`make_query`) avant d'être calculée : deux URL qui
décrivent la même analyse, dans un ordre différent, partagent ainsi la même
entrée du cache.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from urllib.parse import urlencode

from brfss.store import BrfssStore, Estimate, get_store
from brfss.variables import DIMENSIONS_BY_NAME, INDICATORS_BY_NAME, SOURCE, US_STATES

# Découpages et filtres proposés.
DIMENSIONS = ("etat", "age", "sexe", "revenu", "diplome", "origine", "milieu", "couverture")
# Découpages ordonnés : affichés en ligne, dans l'ordre des catégories.
ORDERED = frozenset({"age", "revenu", "diplome"})
DEFAULT_BY = "revenu"
# En dessous de ce nombre de répondants, l'estimation est signalée comme fragile
# (seuil de suppression utilisé par le CDC pour le BRFSS).
LOW_N = 50

Filters = tuple[tuple[str, tuple[int, ...]], ...]


@dataclass(frozen=True)
class Query:
    """Analyse demandée, sous forme normalisée et hachable (clé du cache)."""

    indicator: str
    by: str | None
    filters: Filters  # dimensions triées, codes triés et uniques, sans filtre vide

    def scoped_filters(self) -> dict[str, list[int]]:
        """Filtres appliqués. Sans filtre d'État, le périmètre est celui des
        États-Unis : 49 États et DC, sans les territoires."""
        filters = {dim: list(codes) for dim, codes in self.filters}
        filters.setdefault("etat", list(US_STATES))
        return filters


def make_query(indicator: str, by: str | None, filters: Mapping[str, Iterable[int]]) -> Query:
    normalized = tuple(
        sorted((dim, tuple(sorted(set(codes)))) for dim, codes in filters.items() if codes)
    )
    return Query(indicator, by or None, normalized)


@dataclass(frozen=True)
class Result:
    query: Query
    overall: Estimate | None  # None : aucun répondant ne correspond aux filtres
    groups: tuple[Estimate, ...]


def compute(store: BrfssStore, query: Query) -> Result:
    filters = query.scoped_filters()
    overall = store.prevalence(query.indicator, filters=filters)
    groups = store.prevalence(query.indicator, by=query.by, filters=filters) if query.by else []
    return Result(query, overall[0] if overall else None, tuple(groups))


@lru_cache(maxsize=256)
def cached(query: Query) -> Result:
    """Résultat mis en cache par processus (les données ne changent pas en cours de route)."""
    return compute(get_store(), query)


def querystring(query: Query) -> str:
    """Paramètres GET qui reproduisent l'analyse (URL partageable)."""
    params: list[tuple[str, str | int]] = [("indicateur", query.indicator), ("par", query.by or "")]
    params += [(dim, code) for dim, codes in query.filters for code in codes]
    return urlencode(params)


def describe(query: Query) -> list[str]:
    """Filtres en clair, ex. « Sexe : Femme »."""
    lines = []
    selected = dict(query.filters)
    if "etat" not in selected:
        lines.append("Périmètre : 49 États et le District de Columbia")
    for dim, codes in query.filters:
        dimension = DIMENSIONS_BY_NAME[dim]
        labels = [dimension.categories[code] for code in codes]
        text = ", ".join(labels)
        if len(labels) > 4:
            text = f"{', '.join(labels[:3])} et {len(labels) - 3} autres"
        lines.append(f"{dimension.label} : {text}")
    return lines


def to_csv(result: Result, extracted: date) -> str:
    """Résultat en CSV, précédé de ses métadonnées en lignes de commentaire (#)."""
    query = result.query
    indicator = INDICATORS_BY_NAME[query.indicator]
    by = DIMENSIONS_BY_NAME[query.by].label if query.by else "aucun"
    out = io.StringIO()
    meta = [
        "Sans assurance : explorateur",
        f"Source : {SOURCE['name']}, {SOURCE['producer']} ({SOURCE['url']})",
        f"Indicateur : {indicator.label} ({indicator.name})",
        f"Population : {indicator.population}",
        f"Découpage : {by}",
        *[f"Filtre : {line}" for line in describe(query)],
        "Valeurs : prévalence pondérée en % (poids _LLCPWT) ; n = répondants, non pondéré",
        f"Effectif faible : n < {LOW_N}, estimation fragile",
        "Données : enquête 2024",
        f"Extrait le : {extracted.isoformat()}",
    ]
    out.writelines(f"# {line}\n" for line in meta)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["code", "groupe", "n", "pct", "effectif_faible"])
    rows = [*result.groups, *([result.overall] if result.overall else [])]
    for e in rows:
        code = "" if e.code is None else e.code
        writer.writerow([code, e.label, e.n, f"{e.pct:.2f}", "oui" if e.n < LOW_N else "non"])
    return out.getvalue()
