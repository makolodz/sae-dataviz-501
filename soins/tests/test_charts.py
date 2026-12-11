import pytest

from brfss.store import Estimate
from brfss.variables import DIMENSIONS_BY_NAME, INDICATORS_BY_NAME
from soins import charts

IND = INDICATORS_BY_NAME["sans_couverture_18_64"]
TX = Estimate(48, "Texas", 8082, 19.05)
HI = Estimate(15, "Hawaii", 3533, 3.27)
PR = Estimate(72, "Puerto Rico", 2000, 5.0)
NATIONAL = Estimate(None, "Ensemble", 250_000, 11.0)


def test_french_number_formatting() -> None:
    assert charts.fmt_pct(19.054) == "19,1\u202f%"
    assert charts.fmt_int(8082) == "8\u202f082"


def test_state_map_excludes_territories() -> None:
    trace = charts.state_map([TX, HI, PR], IND).data[0]
    assert list(trace.locations) == ["TX", "HI"]
    assert list(trace.z) == [19.05, 3.27]
    assert trace.customdata[0][1] == "19,1\u202f%"


def test_state_ranking_sorted_with_selective_labels() -> None:
    others = [Estimate(i, f"État {i}", 100, 10.0 + i / 10) for i in range(7)]
    fig = charts.state_ranking([TX, PR, HI, *others], NATIONAL)
    bar = fig.data[0]
    assert list(bar.y)[:2] == ["Hawaii", "Puerto Rico"] and list(bar.y)[-1] == "Texas"
    assert [t for t in bar.text if t] == ["3,3\u202f%", "19,1\u202f%"]  # extrêmes seulement
    assert fig.layout.shapes[0].x0 == pytest.approx(11.0)  # repère national
    assert fig.layout.annotations[0].text == "États-Unis : 11,0\u202f%"


def test_short_ranking_labels_every_bar() -> None:
    fig = charts.state_ranking([TX, PR, HI], NATIONAL, "Ensemble")
    assert list(fig.data[0].text) == ["3,3\u202f%", "5,0\u202f%", "19,1\u202f%"]
    assert fig.layout.annotations[0].text == "Ensemble : 11,0\u202f%"


def test_ordered_line_keeps_category_order() -> None:
    est = [Estimate(1, "18-24 ans", 50, 20.0), Estimate(2, "25-34 ans", 60, 15.0)]
    fig = charts.ordered_line(est, NATIONAL)
    assert list(fig.data[0].x) == ["18-24 ans", "25-34 ans"]
    assert fig.layout.shapes[0].y0 == pytest.approx(11.0)


def test_gradient_one_panel_per_indicator() -> None:
    dim = DIMENSIONS_BY_NAME["sexe"]
    est = [Estimate(1, "Homme", 10, 12.0), Estimate(2, "Femme", 10, 10.0)]
    panels = [(IND, est, NATIONAL), (INDICATORS_BY_NAME["renoncement_cout"], est, NATIONAL)]
    fig = charts.gradient(panels, dim)
    assert len(fig.data) == 2
    assert list(fig.data[0].x) == ["Homme", "Femme"]
    assert [a.text for a in fig.layout.annotations] == [
        IND.label,
        "A renoncé à voir un médecin à cause du coût",
    ]


def test_composition_keeps_dimension_order_and_two_series() -> None:
    dim = DIMENSIONS_BY_NAME["milieu"]
    concerned = [Estimate(2, "Rural", 5, 30.0), Estimate(1, "Urbain", 5, 70.0)]
    others = [Estimate(1, "Urbain", 5, 90.0), Estimate(2, "Rural", 5, 10.0)]
    fig = charts.composition(concerned, others, dim, "Sans", "Avec")
    assert [t.name for t in fig.data] == ["Sans", "Avec"]
    assert list(fig.data[0].y) == ["Urbain", "Rural"]
    assert list(fig.data[0].x) == [70.0, 30.0]
    assert fig.data[0].marker.color != fig.data[1].marker.color


def test_to_json_is_serializable_without_template() -> None:
    data = charts.to_json(charts.state_map([TX], IND))
    assert "template" not in data["layout"]
    assert data["data"][0]["type"] == "choropleth"
