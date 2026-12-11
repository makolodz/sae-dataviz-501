"""Accès en lecture seule aux microdonnées BRFSS (Parquet) via DuckDB.

Le Parquet est chargé une fois en mémoire par processus (environ 450 000
lignes), puis interrogé en SQL. Les noms de colonnes ne peuvent pas être
passés en paramètres SQL : ils sont donc validés contre le référentiel
(`variables.py`) avant d'être insérés dans la requête. Toutes les valeurs
passent par des paramètres liés.
"""

from __future__ import annotations

import tempfile
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import duckdb
from django.conf import settings

from .variables import DIMENSIONS_BY_NAME, INDICATORS_BY_NAME, WEIGHT

TABLE = "brfss"


class UnknownVariableError(ValueError):
    """Nom d'indicateur, de dimension ou de code absent du référentiel."""


@dataclass(frozen=True)
class Estimate:
    """Prévalence pondérée d'un indicateur, pour un groupe donné."""

    code: int | None  # code de la dimension de découpage (None : ensemble)
    label: str
    n: int  # nombre de répondants (non pondéré) ayant une réponse valide
    pct: float  # prévalence pondérée, en %


def _indicator(name: str) -> str:
    if name not in INDICATORS_BY_NAME:
        raise UnknownVariableError(f"Indicateur inconnu : {name!r}")
    return name


def _dimension(name: str) -> str:
    if name not in DIMENSIONS_BY_NAME:
        raise UnknownVariableError(f"Dimension inconnue : {name!r}")
    return name


def _codes(dimension: str, codes: Sequence[int]) -> list[int]:
    valid = DIMENSIONS_BY_NAME[dimension].categories
    unknown = [c for c in codes if c not in valid]
    if unknown or not codes:
        raise UnknownVariableError(f"Codes invalides pour {dimension!r} : {unknown or codes}")
    return [int(c) for c in codes]


class BrfssStore:
    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise FileNotFoundError(f"Fichier de données introuvable : {path}")
        self.path = path
        self._lock = threading.Lock()
        self._con = duckdb.connect(
            ":memory:",
            config={
                # Conteneur en lecture seule : aucun téléchargement d'extension,
                # fichiers temporaires dans le répertoire temporaire du système.
                "autoinstall_known_extensions": False,
                "autoload_known_extensions": False,
                "temp_directory": tempfile.gettempdir(),
            },
        )
        self._con.execute(
            f"CREATE TABLE {TABLE} AS SELECT * FROM read_parquet(?)",  # noqa: S608 (constante)
            [str(path)],
        )

    def _query(self, sql: str, params: Sequence[object]) -> list[tuple[Any, ...]]:
        # Un curseur par requête : la connexion peut être partagée entre threads.
        with self._lock:
            cursor = self._con.cursor()
        try:
            return cursor.execute(sql, list(params)).fetchall()
        finally:
            cursor.close()

    def row_count(self) -> int:
        (count,) = self._query(f"SELECT count(*) FROM {TABLE}", [])[0]  # noqa: S608
        return int(count)

    @staticmethod
    def _filters(filters: Mapping[str, Sequence[int]] | None) -> tuple[list[str], list[object]]:
        where: list[str] = []
        params: list[object] = []
        for dim_name, codes in (filters or {}).items():
            dim = _dimension(dim_name)
            values = _codes(dim, codes)
            where.append(f"{dim} IN ({', '.join('?' for _ in values)})")
            params.extend(values)
        return where, params

    def _estimates(self, sql: str, params: Sequence[object], by: str | None) -> list[Estimate]:
        labels = DIMENSIONS_BY_NAME[by].categories if by else {}
        return [
            Estimate(
                code=None if code is None else int(code),
                label=labels.get(int(code), str(code)) if code is not None else "Ensemble",
                n=int(n),
                pct=float(pct),
            )
            for code, n, pct in self._query(sql, params)
        ]

    def prevalence(
        self,
        indicator: str,
        by: str | None = None,
        filters: Mapping[str, Sequence[int]] | None = None,
    ) -> list[Estimate]:
        """Prévalence pondérée de `indicator`, éventuellement découpée par la dimension `by`.

        Les répondants sans réponse valide à l'indicateur (ou à la dimension de
        découpage) sont exclus du dénominateur.
        """
        ind = _indicator(indicator)
        where, params = self._filters(filters)
        where.insert(0, f"{ind} IS NOT NULL")
        group = "NULL"
        if by is not None:
            group = _dimension(by)
            where.append(f"{group} IS NOT NULL")

        # Identifiants validés par _indicator/_dimension, valeurs en paramètres liés.
        sql = (
            f"SELECT {group} AS code, count(*) AS n, "  # noqa: S608
            f"100.0 * sum({WEIGHT} * {ind}) / sum({WEIGHT}) AS pct "
            f"FROM {TABLE} WHERE {' AND '.join(where)} "
            # Sans découpage, l'agrégat renverrait une ligne vide (n = 0) : on l'écarte.
            f"GROUP BY ALL HAVING count(*) > 0 ORDER BY code"
        )
        return self._estimates(sql, params, by)

    def composition(
        self,
        by: str,
        indicator: str,
        value: int,
        filters: Mapping[str, Sequence[int]] | None = None,
    ) -> list[Estimate]:
        """Répartition pondérée (en %) des catégories de `by` parmi les répondants
        dont l'indicateur vaut `value` (1 : concernés, 0 : non concernés).

        Exemple : la répartition par âge des adultes sans couverture santé.
        """
        if value not in (0, 1):
            raise UnknownVariableError(f"Valeur d'indicateur invalide : {value!r}")
        ind = _indicator(indicator)
        group = _dimension(by)
        where, params = self._filters(filters)
        where = [f"{ind} = ?", f"{group} IS NOT NULL", *where]
        params = [value, *params]
        sql = (
            f"SELECT {group} AS code, count(*) AS n, "  # noqa: S608
            f"100.0 * sum({WEIGHT}) / sum(sum({WEIGHT})) OVER () AS pct "
            f"FROM {TABLE} WHERE {' AND '.join(where)} "
            f"GROUP BY {group} ORDER BY code"
        )
        return self._estimates(sql, params, by)


@lru_cache(maxsize=1)
def get_store() -> BrfssStore:
    """Instance partagée par processus, créée au premier appel."""
    return BrfssStore(Path(settings.BRFSS_PARQUET_PATH))
