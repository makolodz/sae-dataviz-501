"""Expose aux fichiers statiques le plotly.min.js livré avec le paquet Python `plotly`.

Évite de copier un fichier JavaScript tiers dans le dépôt : sa version est celle
du paquet `plotly` verrouillée par uv.lock, donc toujours cohérente avec les
figures générées côté Python.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Any, Literal, overload

import plotly
from django.contrib.staticfiles.finders import BaseFinder
from django.core.checks import CheckMessage, Error
from django.core.files.storage import FileSystemStorage

PREFIX = "vendor"
FILENAME = "plotly.min.js"
STATIC_PATH = f"{PREFIX}/{FILENAME}"


class PlotlyJsFinder(BaseFinder):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.location = Path(plotly.__file__).parent / "package_data"
        self.storage = FileSystemStorage(location=self.location)
        self.storage.prefix = PREFIX  # type: ignore[attr-defined]

    def check(self, **kwargs: Any) -> list[CheckMessage]:
        if not (self.location / FILENAME).is_file():
            return [Error(f"{FILENAME} introuvable dans {self.location}", id="soins.E001")]
        return []

    @overload
    def find(self, path: str, find_all: Literal[False] = ...) -> str | None: ...
    @overload
    def find(self, path: str, find_all: Literal[True]) -> list[str]: ...

    def find(self, path: str, find_all: bool = False) -> str | list[str] | None:
        # Sous Windows, le serveur de développement transmet le chemin avec des « \ ».
        if path.replace("\\", "/") == STATIC_PATH:
            match = str(self.location / FILENAME)
            return [match] if find_all else match
        # Comme les finders de Django : une liste vide quand rien n'est trouvé
        # (un None serait agrégé tel quel par django.contrib.staticfiles.finders.find).
        return []

    def list(self, ignore_patterns: Any) -> Iterator[tuple[str, FileSystemStorage]]:
        yield FILENAME, self.storage
