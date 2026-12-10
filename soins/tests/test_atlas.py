import pytest
from django.test import Client
from django.urls import reverse

from brfss.store import Estimate, get_store
from soins import atlas

pytestmark = pytest.mark.django_db


def test_bin_of_uses_lower_bound_inclusive() -> None:
    assert atlas.bin_of(5.9, (6, 8)) == 0
    assert atlas.bin_of(6, (6, 8)) == 1
    assert atlas.bin_of(30, (6, 8)) == 2


def test_legend_labels() -> None:
    assert atlas.legend((6, 8, 10, 13)) == ["< 6", "6–8", "8–10", "10–13", "≥ 13 %"]


def test_rank_highest_first() -> None:
    values = {"TX": 19.0, "HI": 3.3, "MA": 4.3}
    assert [atlas.rank(values, a) for a in ("TX", "MA", "HI")] == [1, 2, 3]


def test_comparison_text() -> None:
    assert atlas.comparison(11.3, 11.1) == "Proche de la moyenne nationale"
    assert atlas.comparison(19.0, 11.1).startswith("Au-dessus de la moyenne nationale (11,1")
    assert atlas.comparison(3.3, 11.1).startswith("En dessous")


def test_by_abbr_drops_territories() -> None:
    est = [Estimate(48, "Texas", 1, 19.0), Estimate(72, "Puerto Rico", 1, 5.0)]
    assert atlas.by_abbr(est) == {"TX": 19.0}


@pytest.mark.parametrize("name", list(atlas.MAP_INDICATORS))
def test_map_classes_all_used(name: str) -> None:
    """Les seuils choisis à la main répartissent les États dans les 5 classes."""
    values = atlas.by_abbr(get_store().prevalence(name, by="etat"))
    tiles = atlas.tiles(values, atlas.MAP_INDICATORS[name])
    assert len(tiles) == 51  # 49 États, DC et la tuile vide du Tennessee
    assert {t.bin for t in tiles if t.bin is not None} == {0, 1, 2, 3, 4}
    [tn] = [t for t in tiles if t.pct is None]
    assert tn.abbr == "TN"
    assert tn.label == "Tennessee : non enquêté en 2024"
    assert atlas.scale_max(values) >= max(values.values())


class TestAccueil:
    url = reverse("soins:accueil")

    def test_default_state_is_texas(self, client: Client) -> None:
        response = client.get(self.url)
        assert response.context["name"] == "Texas"
        assert response.context["rank"] == 1
        html = response.content.decode()
        assert 'id="f-name">Texas</h2>' in html
        assert 'data-abbr="TX" aria-label="Texas : 19,0 %" aria-current="true"' in html

    def test_state_and_indicator_from_query(self, client: Client) -> None:
        response = client.get(self.url, {"etat": "HI", "indicateur": "renoncement_cout"})
        assert response.context["name"] == "Hawaii"
        assert response.context["rank"] == response.context["count"] == 50
        assert response.context["data"]["indicator"] == "renoncement_cout"

    @pytest.mark.parametrize(
        ("params", "name"),
        [
            ({"etat": "GA"}, "Georgia"),
            ({"indicateur": "renoncement_cout"}, "Texas"),
            ({"etat": ""}, "Texas"),
        ],
    )
    def test_each_parameter_is_optional(
        self, client: Client, params: dict[str, str], name: str
    ) -> None:
        response = client.get(self.url, params)
        assert response.status_code == 200
        assert response.context["name"] == name

    def test_inline_styles_use_dot_decimals(self, client: Client) -> None:
        html = client.get(self.url).content.decode()
        assert "width: 95.24%" in html  # 19,05 % sur une échelle commune de 20 %
        assert "width: 95,24%" not in html

    def test_story_figures(self, client: Client) -> None:
        html = client.get(self.url).content.decode()
        assert "26,0&#8239;% des adultes hispaniques" in html
        assert "21,9&#8239;% sous 15 000 $" in html

    @pytest.mark.parametrize(
        "params", [{"etat": "TN"}, {"etat": "PR"}, {"indicateur": "sans_medecin_traitant"}]
    )
    def test_invalid_parameters_return_400(self, client: Client, params: dict[str, str]) -> None:
        assert client.get(self.url, params).status_code == 400
