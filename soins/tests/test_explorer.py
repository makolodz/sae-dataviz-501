import csv
import io
from datetime import date
from pathlib import Path

import duckdb
import pytest
from django.test import Client
from django.urls import reverse

from brfss.store import BrfssStore
from soins import explorer

# --- Calcul, sur un petit jeu de données dont les résultats se font à la main ---


@pytest.fixture
def store(tmp_path: Path) -> BrfssStore:
    path = tmp_path / "mini.parquet"
    rows = [
        # poids, etat, sexe, revenu, renoncement_cout
        (1.0, 48, 1, 1, 1),
        (3.0, 48, 2, 7, 0),
        (2.0, 15, 1, 1, 0),
        (4.0, 15, 2, 1, 1),
        (5.0, 72, 2, 1, 1),  # Porto Rico : hors périmètre par défaut
    ]
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE t (poids DOUBLE, etat TINYINT, sexe TINYINT, revenu TINYINT,"
        " renoncement_cout TINYINT)"
    )
    con.executemany("INSERT INTO t VALUES (?, ?, ?, ?, ?)", rows)
    con.execute(f"COPY t TO '{path.as_posix()}' (FORMAT parquet)")
    con.close()
    return BrfssStore(path)


def test_default_scope_excludes_territories(store: BrfssStore) -> None:
    result = explorer.compute(store, explorer.make_query("renoncement_cout", None, {}))
    assert result.overall is not None
    assert result.overall.n == 4
    assert result.overall.pct == pytest.approx(50.0)  # (1 + 4) / (1 + 3 + 2 + 4)
    assert result.groups == ()


def test_breakdown_with_combined_filters(store: BrfssStore) -> None:
    query = explorer.make_query("renoncement_cout", "etat", {"sexe": [2], "revenu": [1]})
    result = explorer.compute(store, query)
    # Femmes au revenu le plus bas : Hawaï seulement (Porto Rico hors périmètre).
    assert [(e.label, e.n, e.pct) for e in result.groups] == [("Hawaii", 1, 100.0)]


def test_explicit_state_filter_can_include_a_territory(store: BrfssStore) -> None:
    query = explorer.make_query("renoncement_cout", "etat", {"etat": [72, 48]})
    result = explorer.compute(store, query)
    pct = {e.code: e.pct for e in result.groups}
    assert pct == {48: pytest.approx(25.0), 72: pytest.approx(100.0)}
    assert result.overall is not None
    assert result.overall.pct == pytest.approx(6 / 9 * 100)


def test_no_matching_respondent(store: BrfssStore) -> None:
    query = explorer.make_query("renoncement_cout", "sexe", {"etat": [48], "revenu": [3]})
    result = explorer.compute(store, query)
    assert result.overall is None
    assert result.groups == ()


def test_equivalent_queries_share_one_cache_key() -> None:
    a = explorer.make_query("renoncement_cout", "age", {"sexe": [2], "etat": [6, 48, 6]})
    b = explorer.make_query("renoncement_cout", "age", {"etat": [48, 6], "sexe": [2], "revenu": []})
    assert a == b and hash(a) == hash(b)
    assert a.filters == (("etat", (6, 48)), ("sexe", (2,)))


def test_querystring_round_trip() -> None:
    query = explorer.make_query("renoncement_cout", None, {"sexe": [2], "etat": [48, 6]})
    assert explorer.querystring(query) == ("indicateur=renoncement_cout&par=&etat=6&etat=48&sexe=2")


def test_describe() -> None:
    query = explorer.make_query("renoncement_cout", None, {"sexe": [2]})
    assert explorer.describe(query) == [
        "Périmètre : 49 États et le District de Columbia",
        "Sexe : Femme",
    ]
    many = explorer.make_query("renoncement_cout", None, {"etat": [1, 2, 4, 5, 6]})
    assert explorer.describe(many) == ["État : Alabama, Alaska, Arizona et 2 autres"]


def test_csv_has_metadata_then_rows(store: BrfssStore) -> None:
    query = explorer.make_query("renoncement_cout", "sexe", {"etat": [48]})
    text = explorer.to_csv(explorer.compute(store, query), date(2026, 12, 11))
    meta = [line for line in text.splitlines() if line.startswith("#")]
    assert "# Indicateur : A renoncé à voir un médecin à cause du coût (renoncement_cout)" in meta
    assert "# Filtre : État : Texas" in meta
    assert "# Extrait le : 2026-12-11" in meta
    rows = list(csv.reader(io.StringIO("\n".join(text.splitlines()[len(meta) :]))))
    assert rows == [
        ["code", "groupe", "n", "pct", "effectif_faible"],
        ["1", "Homme", "1", "100.00", "oui"],
        ["2", "Femme", "1", "0.00", "oui"],
        ["", "Ensemble", "2", "25.00", "oui"],
    ]


# --- Pages, sur les vraies données ---

URL = "soins:explorateur"


@pytest.mark.django_db
def test_default_page(client: Client) -> None:
    response = client.get(reverse(URL))
    assert response.status_code == 200
    query = response.context["query"]
    assert (query.indicator, query.by, query.filters) == ("sans_couverture_18_64", "revenu", ())
    html = response.content.decode()
    assert 'data-plotly="explorateur-data"' in html
    assert 'aria-current="page">Explorateur' in html
    assert response["Server-Timing"].startswith("explorer;dur=")


@pytest.mark.django_db
def test_breakdown_and_filters_from_the_url(client: Client) -> None:
    params = {
        "indicateur": "frottis_non_a_jour",
        "par": "origine",
        "milieu": "2",
        "revenu": ["1", "2"],
    }
    response = client.get(reverse(URL), params)
    assert response.status_code == 200
    result = response.context["result"]
    assert result.query.filters == (("milieu", (2,)), ("revenu", (1, 2)))
    assert len(result.groups) == 5
    html = response.content.decode()
    assert "Milieu : Rural" in html
    assert 'value="2" id="id_milieu_1" checked' in html


@pytest.mark.django_db
def test_no_breakdown_shows_a_single_figure(client: Client) -> None:
    response = client.get(reverse(URL), {"indicateur": "renoncement_cout", "par": ""})
    assert response.status_code == 200
    assert response.context["figure"] is None
    assert response.context["result"].overall.n > 400_000


@pytest.mark.django_db
def test_empty_selection(client: Client) -> None:
    # Le dépistage colorectal ne concerne que les 45-75 ans.
    response = client.get(reverse(URL), {"indicateur": "colorectal_non_a_jour", "age": "1"})
    assert response.status_code == 200
    assert "Aucun répondant ne correspond" in response.content.decode()


@pytest.mark.django_db
def test_small_groups_are_flagged(client: Client) -> None:
    # Quelques hommes ont une réponse à la question sur la mammographie.
    params = {"indicateur": "mammographie_non_a_jour", "par": "sexe"}
    response = client.get(reverse(URL), params)
    men = next(e for e in response.context["result"].groups if e.code == 1)
    assert men.n < explorer.LOW_N
    assert response.context["has_low_n"]
    assert "effectif faible" in response.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "params",
    [
        {"indicateur": "inconnu"},
        {"indicateur": ""},
        {"par": "poids"},
        {"sexe": "9"},
        {"etat": "TX"},
    ],
)
def test_invalid_parameters(client: Client, params: dict[str, str]) -> None:
    assert client.get(reverse(URL), params).status_code == 400
    assert client.get(reverse("soins:explorateur_csv"), params).status_code == 400


@pytest.mark.django_db
def test_repeated_query_is_served_from_cache(client: Client) -> None:
    explorer.cached.cache_clear()
    params = {"indicateur": "sans_dentiste_1an", "par": "age", "etat": ["48", "6"]}
    first = client.get(reverse(URL), params)
    second = client.get(reverse(URL), {**params, "etat": ["6", "48"]})
    assert not first.context["from_cache"]
    assert second.context["from_cache"]
    assert 'desc="cache"' in second["Server-Timing"]


@pytest.mark.django_db
def test_csv_export(client: Client) -> None:
    response = client.get(reverse("soins:explorateur_csv"), {"par": "sexe", "origine": "5"})
    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv; charset=utf-8"
    assert (
        'filename="sans-assurance_sans_couverture_18_64_par-sexe.csv"'
        in (response["Content-Disposition"])
    )
    text = response.content.decode("utf-8")
    assert text.startswith("﻿# Sans assurance : explorateur")
    assert "# Filtre : Origine : Hispanique" in text
    assert "\n1,Homme," in text and "\n2,Femme," in text and "\n,Ensemble," in text
