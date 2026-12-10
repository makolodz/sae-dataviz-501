import re

import pytest

from brfss.variables import (
    DIMENSIONS,
    DIMENSIONS_BY_NAME,
    INDICATORS,
    INDICATORS_BY_NAME,
    STATES,
    source_columns,
)

IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]*$")


def test_names_are_unique_sql_identifiers() -> None:
    names = [d.name for d in DIMENSIONS] + [i.name for i in INDICATORS]
    assert len(names) == len(set(names))
    assert all(IDENTIFIER.match(n) for n in names)


@pytest.mark.parametrize("indicator", INDICATORS, ids=lambda i: i.name)
def test_indicator_codes_are_disjoint(indicator) -> None:
    assert indicator.yes and indicator.no
    assert not indicator.yes & indicator.no


@pytest.mark.parametrize("dimension", DIMENSIONS, ids=lambda d: d.name)
def test_dimension_mapping_targets_known_categories(dimension) -> None:
    assert set(dimension.mapping().values()) <= set(dimension.categories)


def test_valid_codes_that_look_like_non_response_are_kept() -> None:
    # Pièges du codebook : 7 est une vraie réponse pour ces variables.
    assert 7 in DIMENSIONS_BY_NAME["revenu"].mapping()  # 200 000 $ et plus
    assert 7 in DIMENSIONS_BY_NAME["emploi"].mapping()  # Retraité


def test_insurance_non_response_is_excluded_and_no_coverage_kept() -> None:
    mapping = DIMENSIONS_BY_NAME["couverture"].mapping()
    assert 77 not in mapping and 99 not in mapping
    assert DIMENSIONS_BY_NAME["couverture"].categories[mapping[88]] == "Aucune couverture"


def test_never_visited_counts_as_no_visit() -> None:
    assert 8 in INDICATORS_BY_NAME["sans_dentiste_1an"].yes
    assert 8 in INDICATORS_BY_NAME["sans_checkup_1an"].yes


def test_tennessee_absent_from_2024() -> None:
    assert 47 not in STATES
    assert len(STATES) == 53


def test_source_columns_have_no_duplicates() -> None:
    cols = source_columns()
    assert len(cols) == len(set(cols))
    assert {"_LLCPWT", "_STSTR", "_PSU"} <= set(cols)
