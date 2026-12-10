"""Transformation du fichier BRFSS brut (SAS XPORT) en Parquet réduit.

Dépendances : pandas et pyarrow, du groupe uv « data ». Elles ne sont pas
installées dans l'image Docker : ce module n'est jamais importé à l'exécution
de l'application.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from .variables import DESIGN_SOURCES, DIMENSIONS, INDICATORS, PSU, STRATUM, source_columns

if TYPE_CHECKING:
    import pandas as pd

CHUNK_SIZE = 50_000


@dataclass(frozen=True)
class BuildReport:
    rows: int
    columns: int
    size_bytes: int


def transform(raw: pd.DataFrame) -> pd.DataFrame:
    """Sélectionne, renomme et recode les colonnes utiles d'un morceau de données brutes.

    - plan de sondage : poids en float64, strate et PSU en entiers ;
    - dimensions : codes valides conservés (ou regroupés), tout le reste -> manquant ;
    - indicateurs : 1 (difficulté d'accès), 0 (pas de difficulté), manquant sinon.
    """
    import pandas as pd

    missing = [c for c in source_columns() if c not in raw.columns]
    if missing:
        raise ValueError(f"Colonnes absentes du fichier source : {', '.join(missing)}")

    out = pd.DataFrame(index=raw.index)
    for name, src in DESIGN_SOURCES.items():
        out[name] = raw[src].astype("float64")
    for name in (STRATUM, PSU):
        out[name] = out[name].round().astype("Int64")

    for dim in DIMENSIONS:
        out[dim.name] = raw[dim.source].map(dim.mapping()).astype("Int8")
    for ind in INDICATORS:
        out[ind.name] = raw[ind.source].map(ind.mapping()).astype("Int8")

    if out["poids"].isna().any() or (out["poids"] <= 0).any():
        raise ValueError("Poids manquant ou négatif dans le fichier source.")
    return out.reset_index(drop=True)


def read_xpt(path: Path, chunk_size: int = CHUNK_SIZE) -> Iterator[pd.DataFrame]:
    """Lit un fichier SAS XPORT par morceaux, en ne gardant que les colonnes utiles."""
    import pandas as pd

    wanted = source_columns()
    reader = pd.read_sas(path, format="xport", chunksize=chunk_size, encoding="latin-1")
    with reader:
        for chunk in reader:
            yield chunk[[c for c in wanted if c in chunk.columns]]


def build_parquet(src: Path, dst: Path, chunk_size: int = CHUNK_SIZE) -> BuildReport:
    """Convertit le fichier XPT `src` en Parquet `dst` (compression zstd)."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".parquet.tmp")
    writer: pq.ParquetWriter | None = None
    rows = 0
    try:
        for chunk in read_xpt(src, chunk_size):
            table = pa.Table.from_pandas(transform(chunk), preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(tmp, table.schema, compression="zstd")
            writer.write_table(table)
            rows += table.num_rows
    finally:
        if writer is not None:
            writer.close()
    if rows == 0:
        tmp.unlink(missing_ok=True)
        raise ValueError(f"Aucune ligne lue dans {src}.")
    tmp.replace(dst)
    return BuildReport(rows=rows, columns=len(pq.read_schema(dst)), size_bytes=dst.stat().st_size)
