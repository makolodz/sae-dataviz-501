from pathlib import Path

from django.contrib.staticfiles import finders

from soins.finders import STATIC_PATH, PlotlyJsFinder


def test_plotly_js_is_found_by_staticfiles() -> None:
    path = finders.find(STATIC_PATH)
    assert isinstance(path, str)
    assert Path(path).name == "plotly.min.js"
    assert Path(path).stat().st_size > 1_000_000


def test_finder_lists_only_plotly_js() -> None:
    finder = PlotlyJsFinder()
    listed = list(finder.list([]))
    assert [name for name, _ in listed] == ["plotly.min.js"]
    assert listed[0][1].prefix == "vendor"  # type: ignore[attr-defined]
    assert finder.find("vendor/autre.js") == []
    assert finder.find("vendor\\plotly.min.js") == finder.find(STATIC_PATH)  # chemin Windows
    assert finder.find(STATIC_PATH, find_all=True) == [finder.find(STATIC_PATH)]
    assert finder.check() == []


def test_global_find_returns_none_for_unknown_windows_path() -> None:
    assert finders.find("vendor\\inconnu.js") is None
