import math

import pandas as pd
import pytest

from brfss.pipeline import transform
from brfss.variables import source_columns


def raw_frame(**overrides: list[float]) -> pd.DataFrame:
    """Deux répondants fictifs : le premier répond à tout, le second refuse tout."""
    base = {col: [1.0, 9.0] for col in source_columns()}
    base.update(
        {
            "_LLCPWT": [100.5, 200.0],
            "_STSTR": [11011.0, 11012.0],
            "_PSU": [2024000001.0, 2024000002.0],
        }
    )
    base.update(overrides)
    return pd.DataFrame(base)


def test_design_columns() -> None:
    out = transform(raw_frame())
    assert out["poids"].tolist() == [100.5, 200.0]
    assert out["strate"].tolist() == [11011, 11012]
    assert out["psu"].tolist() == [2024000001, 2024000002]


def test_non_response_becomes_missing() -> None:
    out = transform(raw_frame(MEDCOST1=[7.0, 9.0], _INCOMG1=[9.0, math.nan]))
    assert out["renoncement_cout"].isna().all()
    assert out["revenu"].isna().all()


def test_indicator_yes_no() -> None:
    out = transform(raw_frame(MEDCOST1=[1.0, 2.0], CHECKUP1=[8.0, 1.0]))
    assert out["renoncement_cout"].tolist() == [1, 0]
    assert out["sans_checkup_1an"].tolist() == [1, 0]


def test_insurance_regrouping() -> None:
    out = transform(raw_frame(PRIMINS2=[4.0, 88.0]))  # Medigap -> Medicare ; 88 -> aucune
    assert out["couverture"].tolist() == [3, 7]


def test_unknown_state_is_dropped_to_missing() -> None:
    out = transform(raw_frame(_STATE=[47.0, 48.0]))  # Tennessee absent en 2024
    assert pd.isna(out["etat"].iloc[0])
    assert out["etat"].iloc[1] == 48


def test_missing_source_column_is_reported() -> None:
    with pytest.raises(ValueError, match="MEDCOST1"):
        transform(raw_frame().drop(columns=["MEDCOST1"]))


@pytest.mark.parametrize("weight", [0.0, -1.0, math.nan])
def test_invalid_weight_is_rejected(weight: float) -> None:
    with pytest.raises(ValueError, match="Poids"):
        transform(raw_frame(_LLCPWT=[weight, 1.0]))
