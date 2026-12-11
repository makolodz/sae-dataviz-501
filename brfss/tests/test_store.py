from pathlib import Path

import duckdb
import pytest

from brfss.store import BrfssStore, UnknownVariableError


@pytest.fixture
def store(tmp_path: Path) -> BrfssStore:
    """Petit jeu de données dont les prévalences se calculent à la main."""
    path = tmp_path / "mini.parquet"
    rows = [
        # poids, etat, sexe, renoncement_cout
        (1.0, 48, 1, 1),
        (3.0, 48, 2, 0),
        (2.0, 15, 1, 0),
        (2.0, 15, 2, None),  # non-réponse : exclue du dénominateur
        (4.0, 15, None, 1),  # sexe inconnu : exclu des découpages par sexe
    ]
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE t (poids DOUBLE, etat TINYINT, sexe TINYINT, renoncement_cout TINYINT)"
    )
    con.executemany("INSERT INTO t VALUES (?, ?, ?, ?)", rows)
    con.execute(f"COPY t TO '{path.as_posix()}' (FORMAT parquet)")
    con.close()
    return BrfssStore(path)


def test_overall_weighted_prevalence(store: BrfssStore) -> None:
    [overall] = store.prevalence("renoncement_cout")
    # oui : 1 + 4 = 5 ; dénominateur : 1 + 3 + 2 + 4 = 10
    assert overall.code is None and overall.label == "Ensemble"
    assert overall.n == 4
    assert overall.pct == pytest.approx(50.0)


def test_prevalence_by_dimension(store: BrfssStore) -> None:
    result = {e.code: e for e in store.prevalence("renoncement_cout", by="etat")}
    assert result[48].label == "Texas"
    assert result[48].pct == pytest.approx(25.0)  # 1 / (1 + 3)
    assert result[15].pct == pytest.approx(200 / 3)  # 4 / (2 + 4)
    assert result[15].n == 2


def test_missing_group_is_excluded(store: BrfssStore) -> None:
    result = store.prevalence("renoncement_cout", by="sexe")
    assert [e.code for e in result] == [1, 2]
    assert sum(e.n for e in result) == 3


def test_filters(store: BrfssStore) -> None:
    [texas] = store.prevalence("renoncement_cout", filters={"etat": [48]})
    assert texas.pct == pytest.approx(25.0)
    both = store.prevalence("renoncement_cout", by="etat", filters={"etat": [48, 15], "sexe": [1]})
    assert {e.code: e.pct for e in both} == {15: pytest.approx(0.0), 48: pytest.approx(100.0)}


def test_no_matching_respondent_gives_no_estimate(store: BrfssStore) -> None:
    assert store.prevalence("renoncement_cout", filters={"etat": [6]}) == []
    assert store.prevalence("renoncement_cout", by="sexe", filters={"etat": [6]}) == []


def test_composition(store: BrfssStore) -> None:
    # Concernés (renoncement_cout = 1) : Texas poids 1, Hawaï poids 4 -> 20 % / 80 %
    result = {e.code: e for e in store.composition("etat", "renoncement_cout", 1)}
    assert result[48].pct == pytest.approx(20.0)
    assert result[15].pct == pytest.approx(80.0)
    assert sum(e.pct for e in result.values()) == pytest.approx(100.0)
    # Non concernés, femmes uniquement : un seul répondant (Texas)
    [only] = store.composition("etat", "renoncement_cout", 0, filters={"sexe": [2]})
    assert (only.code, only.pct, only.n) == (48, pytest.approx(100.0), 1)


def test_composition_rejects_invalid_value(store: BrfssStore) -> None:
    with pytest.raises(UnknownVariableError, match="Valeur"):
        store.composition("etat", "renoncement_cout", 2)


def test_row_count(store: BrfssStore) -> None:
    assert store.row_count() == 5


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"indicator": "inconnu"}, "Indicateur"),
        ({"indicator": "renoncement_cout; DROP TABLE brfss"}, "Indicateur"),
        ({"indicator": "renoncement_cout", "by": "poids"}, "Dimension"),
        ({"indicator": "renoncement_cout", "filters": {"etat": [47]}}, "Codes"),
        ({"indicator": "renoncement_cout", "filters": {"etat": []}}, "Codes"),
    ],
)
def test_rejects_unknown_names_and_codes(store: BrfssStore, kwargs, message) -> None:
    with pytest.raises(UnknownVariableError, match=message):
        store.prevalence(**kwargs)


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        BrfssStore(tmp_path / "absent.parquet")
