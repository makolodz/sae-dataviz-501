import pytest
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("name", "marker"),
    [
        ("soins:accueil", "Se soigner aux États-Unis"),
        ("soins:carte", 'data-plotly="carte-data"'),
        ("soins:gradient", 'data-plotly="gradient-data"'),
        ("soins:profil", 'data-plotly="profil-data"'),
        ("soins:methodologie", "Méthodologie et limites"),
    ],
)
def test_pages_render(client: Client, name: str, marker: str) -> None:
    response = client.get(reverse(name))
    assert response.status_code == 200
    assert marker in response.content.decode()


def test_chart_pages_embed_figure_json_and_plotly(client: Client) -> None:
    html = client.get(reverse("soins:carte")).content.decode()
    assert '<script id="carte-data" type="application/json">' in html
    assert "vendor/plotly.min.js" in html
    assert "<table>" in html  # vue tableau, alternative accessible


def test_home_shows_national_uninsured_rate(client: Client) -> None:
    html = client.get(reverse("soins:accueil")).content.decode()
    assert "Sans aucune couverture santé (18-64 ans)".lower() in html.lower()


def test_map_indicator_selection(client: Client) -> None:
    response = client.get(reverse("soins:carte"), {"indicateur": "renoncement_cout"})
    assert response.status_code == 200
    assert response.context["indicator"].name == "renoncement_cout"
    assert len(response.context["rows"]) == 53


@pytest.mark.parametrize(
    ("name", "params"),
    [
        ("soins:carte", {"indicateur": "inconnu"}),
        ("soins:gradient", {"par": "poids"}),
        ("soins:profil", {"par": "etat; DROP TABLE brfss"}),
    ],
)
def test_invalid_parameters_return_400(client: Client, name: str, params: dict[str, str]) -> None:
    assert client.get(reverse(name), params).status_code == 400


def test_profile_compositions_sum_to_100(client: Client) -> None:
    response = client.get(reverse("soins:profil"), {"par": "milieu"})
    table = response.context["table"]
    assert sum(u.pct for u, _ in table) == pytest.approx(100.0)
    assert sum(i.pct for _, i in table) == pytest.approx(100.0)


def test_pages_reject_post(client: Client) -> None:
    assert client.post(reverse("soins:carte")).status_code == 405


def test_navigation_marks_current_page(client: Client) -> None:
    html = client.get(reverse("soins:gradient")).content.decode()
    assert f'href="{reverse("soins:gradient")}" aria-current="page"' in html


class TestApi:
    url = reverse("soins:api_prevalence")

    def test_prevalence_by_state(self, client: Client) -> None:
        data = client.get(self.url, {"indicateur": "sans_couverture_18_64", "par": "etat"}).json()
        texas = next(r for r in data["resultats"] if r["code"] == 48)
        assert texas == {"code": 48, "libelle": "Texas", "n": 8082, "pct": 19.05}

    def test_filters(self, client: Client) -> None:
        data = client.get(self.url, {"indicateur": "renoncement_cout", "etat": ["15", "25"]}).json()
        assert data["filtres"] == {"etat": [15, 25]}
        assert len(data["resultats"]) == 1

    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"indicateur": "inconnu"},
            {"indicateur": "renoncement_cout", "par": "poids"},
            {"indicateur": "renoncement_cout", "pays": "1"},
            {"indicateur": "renoncement_cout", "etat": "texas"},
            {"indicateur": "renoncement_cout", "etat": "47"},
        ],
    )
    def test_errors(self, client: Client, params: dict[str, str]) -> None:
        response = client.get(self.url, params)
        assert response.status_code == 400
        assert "erreur" in response.json()
