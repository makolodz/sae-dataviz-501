"""Page d'accueil « Atlas » : carte en tuiles des États et fiche d'un État.

La carte est construite côté serveur (SVG dans le gabarit) : elle se lit et se
parcourt sans JavaScript. Le script `static/soins/accueil.js` ne fait que
l'enrichir (mise à jour de la fiche sur place, transitions).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from brfss.store import Estimate
from brfss.variables import STATES, TERRITORIES

from .charts import fmt_pct

# Position (ligne, colonne) de chaque État dans la grille 11 x 8.
TILES: dict[str, tuple[int, int]] = {
    "AK": (0, 0), "ME": (0, 10), "VT": (1, 9), "NH": (1, 10),
    "WA": (2, 0), "ID": (2, 1), "MT": (2, 2), "ND": (2, 3), "MN": (2, 4), "IL": (2, 5),
    "WI": (2, 6), "MI": (2, 7), "NY": (2, 8), "RI": (2, 9), "MA": (2, 10),
    "OR": (3, 0), "NV": (3, 1), "WY": (3, 2), "SD": (3, 3), "IA": (3, 4), "IN": (3, 5),
    "OH": (3, 6), "PA": (3, 7), "NJ": (3, 8), "CT": (3, 9),
    "CA": (4, 0), "UT": (4, 1), "CO": (4, 2), "NE": (4, 3), "MO": (4, 4), "KY": (4, 5),
    "WV": (4, 6), "VA": (4, 7), "MD": (4, 8), "DE": (4, 9),
    "AZ": (5, 1), "NM": (5, 2), "KS": (5, 3), "AR": (5, 4), "TN": (5, 5), "NC": (5, 6),
    "SC": (5, 7), "DC": (5, 8),
    "OK": (6, 3), "LA": (6, 4), "MS": (6, 5), "AL": (6, 6), "GA": (6, 7),
    "HI": (7, 0), "TX": (7, 3), "FL": (7, 8),
}  # fmt: skip
TILE_SIZE = 40
TILE_STEP = 44  # taille + espacement
GRID_WIDTH = 11 * TILE_STEP - (TILE_STEP - TILE_SIZE)
GRID_HEIGHT = 8 * TILE_STEP - (TILE_STEP - TILE_SIZE)

# Indicateurs proposés sur la carte, avec leurs seuils de classes (5 classes).
# Seuils ronds, choisis pour répartir les États de façon lisible ; un test
# vérifie qu'aucune classe n'est vide.
MAP_INDICATORS: dict[str, tuple[float, ...]] = {
    "sans_couverture_18_64": (6, 8, 10, 13),
    "renoncement_cout": (9, 11, 12, 14),
}
DEFAULT_STATE = "TX"
ABBR_TO_CODE = {abbr: code for code, (abbr, _) in STATES.items() if code not in TERRITORIES}
NAMES = {abbr: name for code, (abbr, name) in STATES.items() if code not in TERRITORIES}
NAMES["TN"] = "Tennessee"


@dataclass(frozen=True)
class Tile:
    abbr: str
    name: str
    x: int
    y: int
    pct: float | None  # None : État absent de l'enquête (Tennessee en 2024)
    bin: int | None

    @property
    def label(self) -> str:
        value = "non enquêté en 2024" if self.pct is None else fmt_pct(self.pct)
        return f"{self.name} : {value}"


def by_abbr(estimates: Sequence[Estimate]) -> dict[str, float]:
    """Estimations par État -> {abréviation: %}, sans les territoires."""
    return {
        STATES[e.code][0]: e.pct
        for e in estimates
        if e.code is not None and e.code in STATES and e.code not in TERRITORIES
    }


def bin_of(value: float, thresholds: Sequence[float]) -> int:
    """Classe (0 à len(thresholds)) d'une valeur : 5.9 avec (6, 8) -> 0, 6 -> 1."""
    return sum(value >= t for t in thresholds)


def tiles(values: Mapping[str, float], thresholds: Sequence[float]) -> list[Tile]:
    return [
        Tile(
            abbr=abbr,
            name=NAMES[abbr],
            x=col * TILE_STEP,
            y=row * TILE_STEP,
            pct=values.get(abbr),
            bin=None if abbr not in values else bin_of(values[abbr], thresholds),
        )
        for abbr, (row, col) in TILES.items()
    ]


def legend(thresholds: Sequence[float]) -> list[str]:
    """Libellés des classes : ['< 6', '6–8', …, '≥ 13 %']."""
    t = [f"{v:g}" for v in thresholds]
    labels = [f"< {t[0]}"]
    labels += [f"{a}–{b}" for a, b in zip(t, t[1:], strict=False)]
    labels.append(f"≥ {t[-1]} %")
    return labels


def rank(values: Mapping[str, float], abbr: str) -> int:
    """Rang de l'État, 1 = valeur la plus élevée (accès le plus difficile)."""
    return 1 + sum(v > values[abbr] for v in values.values())


def scale_max(*series: Mapping[str, float]) -> int:
    """Borne commune des barres de la fiche : maximum arrondi aux 5 points supérieurs."""
    return int(math.ceil(max(max(s.values()) for s in series) / 5) * 5)


def comparison(value: float, national: float) -> str:
    if abs(value - national) < 0.5:
        return "Proche de la moyenne nationale"
    side = "Au-dessus" if value > national else "En dessous"
    return f"{side} de la moyenne nationale ({fmt_pct(national)})"
