"""Contrôles sur le Parquet versionné (data/brfss2024_acces.parquet).

Valeurs de référence publiées par le CDC (BRFSS Prevalence Data, 2024) :
https://data.cdc.gov/resource/dttw-5yxu.json (questionid _HCVU654 et MEDCOST1,
break_out=Overall). Ces tests garantissent que la pondération et le filtrage
des non-réponses reproduisent exactement les estimations officielles.
"""

import pytest

from brfss.store import get_store
from brfss.variables import DIMENSIONS, INDICATORS

TEXAS, HAWAII, MASSACHUSETTS = 48, 15, 25

OFFICIAL = [
    # (indicateur, état, % publié, effectif publié)
    ("sans_couverture_18_64", TEXAS, 19.05, 1297 + 6785),
    ("sans_couverture_18_64", HAWAII, 3.27, 141 + 3392),
    ("sans_couverture_18_64", MASSACHUSETTS, 4.31, 259 + 5588),
    ("renoncement_cout", TEXAS, 17.44, 1848 + 10404),
    ("renoncement_cout", HAWAII, 6.36, 419 + 6198),
    ("renoncement_cout", MASSACHUSETTS, 8.15, 728 + 8723),
]


def test_row_count() -> None:
    assert get_store().row_count() == 457_670


def test_schema_matches_reference() -> None:
    store = get_store()
    cols = {row[0] for row in store._query("DESCRIBE brfss", [])}
    expected = (
        {"poids", "strate", "psu"} | {d.name for d in DIMENSIONS} | {i.name for i in INDICATORS}
    )
    assert cols == expected


@pytest.mark.parametrize(("indicator", "state", "pct", "n"), OFFICIAL)
def test_matches_cdc_published_estimates(indicator: str, state: int, pct: float, n: int) -> None:
    [estimate] = get_store().prevalence(indicator, filters={"etat": [state]})
    assert estimate.pct == pytest.approx(pct, abs=0.005)
    assert estimate.n == n
