"""Référentiel des variables BRFSS 2024 retenues pour l'accès aux soins.

Source unique de vérité, partagée par le pipeline (XPT -> Parquet) et par
l'application. Chaque code a été vérifié dans le codebook officiel 2024
(USCODE24_LLCP_082125.HTML).

Principe : chaque variable déclare la liste blanche de ses codes valides.
Tout autre code (refus, « ne sait pas », valeur absente…) devient une valeur
manquante. On n'exclut jamais « 7 » ou « 9 » en bloc : pour certaines
variables ce sont des réponses valides (ex. _INCOMG1=7 : 200 000 $ ou plus,
EMPLOY1=7 : retraité).
"""

from __future__ import annotations

from dataclasses import dataclass, field

SOURCE = {
    "name": "Behavioral Risk Factor Surveillance System (BRFSS) 2024",
    "producer": "Centers for Disease Control and Prevention (CDC)",
    "url": "https://www.cdc.gov/brfss/annual_data/annual_2024.html",
    "license": "Domaine public (données du gouvernement fédéral américain)",
}

# Colonnes du plan de sondage
WEIGHT = "poids"  # _LLCPWT : poids final (raking)
STRATUM = "strate"  # _STSTR : strate du plan de sondage
PSU = "psu"  # _PSU : unité primaire d'échantillonnage

DESIGN_SOURCES = {WEIGHT: "_LLCPWT", STRATUM: "_STSTR", PSU: "_PSU"}


@dataclass(frozen=True)
class Dimension:
    """Variable catégorielle servant à découper ou filtrer les estimations."""

    name: str
    source: str
    label: str
    categories: dict[int, str]
    # Regroupement optionnel : code source -> code de `categories`.
    # Sans regroupement, les codes source sont ceux de `categories`.
    recode: dict[int, int] | None = None

    def mapping(self) -> dict[int, int]:
        if self.recode is not None:
            return dict(self.recode)
        return {code: code for code in self.categories}


@dataclass(frozen=True)
class Indicator:
    """Indicateur binaire : part de la population concernée par une difficulté d'accès.

    Tous les indicateurs sont orientés dans le même sens : plus la valeur est
    élevée, plus l'accès aux soins est mauvais.
    """

    name: str
    source: str
    label: str
    population: str
    yes: frozenset[int]
    no: frozenset[int]
    note: str = ""
    theme: str = field(default="acces")

    def mapping(self) -> dict[int, int]:
        return {**{code: 1 for code in self.yes}, **{code: 0 for code in self.no}}


# FIPS -> (abréviation, nom). Le Tennessee (47) est absent du BRFSS 2024.
STATES: dict[int, tuple[str, str]] = {
    1: ("AL", "Alabama"),
    2: ("AK", "Alaska"),
    4: ("AZ", "Arizona"),
    5: ("AR", "Arkansas"),
    6: ("CA", "California"),
    8: ("CO", "Colorado"),
    9: ("CT", "Connecticut"),
    10: ("DE", "Delaware"),
    11: ("DC", "District of Columbia"),
    12: ("FL", "Florida"),
    13: ("GA", "Georgia"),
    15: ("HI", "Hawaii"),
    16: ("ID", "Idaho"),
    17: ("IL", "Illinois"),
    18: ("IN", "Indiana"),
    19: ("IA", "Iowa"),
    20: ("KS", "Kansas"),
    21: ("KY", "Kentucky"),
    22: ("LA", "Louisiana"),
    23: ("ME", "Maine"),
    24: ("MD", "Maryland"),
    25: ("MA", "Massachusetts"),
    26: ("MI", "Michigan"),
    27: ("MN", "Minnesota"),
    28: ("MS", "Mississippi"),
    29: ("MO", "Missouri"),
    30: ("MT", "Montana"),
    31: ("NE", "Nebraska"),
    32: ("NV", "Nevada"),
    33: ("NH", "New Hampshire"),
    34: ("NJ", "New Jersey"),
    35: ("NM", "New Mexico"),
    36: ("NY", "New York"),
    37: ("NC", "North Carolina"),
    38: ("ND", "North Dakota"),
    39: ("OH", "Ohio"),
    40: ("OK", "Oklahoma"),
    41: ("OR", "Oregon"),
    42: ("PA", "Pennsylvania"),
    44: ("RI", "Rhode Island"),
    45: ("SC", "South Carolina"),
    46: ("SD", "South Dakota"),
    48: ("TX", "Texas"),
    49: ("UT", "Utah"),
    50: ("VT", "Vermont"),
    51: ("VA", "Virginia"),
    53: ("WA", "Washington"),
    54: ("WV", "West Virginia"),
    55: ("WI", "Wisconsin"),
    56: ("WY", "Wyoming"),
    66: ("GU", "Guam"),
    72: ("PR", "Puerto Rico"),
    78: ("VI", "U.S. Virgin Islands"),
}
TERRITORIES = frozenset({66, 72, 78})
# Périmètre « États-Unis » des estimations nationales :
# 49 États (Tennessee absent en 2024) et DC.
US_STATES: tuple[int, ...] = tuple(sorted(set(STATES) - TERRITORIES))

DIMENSIONS: tuple[Dimension, ...] = (
    Dimension("etat", "_STATE", "État", {k: v[1] for k, v in STATES.items()}),
    Dimension("sexe", "_SEX", "Sexe", {1: "Homme", 2: "Femme"}),
    Dimension(
        "age",
        "_AGE_G",
        "Âge",
        {
            1: "18-24 ans",
            2: "25-34 ans",
            3: "35-44 ans",
            4: "45-54 ans",
            5: "55-64 ans",
            6: "65 ans et plus",
        },
    ),
    Dimension(
        "age_5ans",
        "_AGEG5YR",
        "Âge (tranches de 5 ans)",
        {
            1: "18-24",
            2: "25-29",
            3: "30-34",
            4: "35-39",
            5: "40-44",
            6: "45-49",
            7: "50-54",
            8: "55-59",
            9: "60-64",
            10: "65-69",
            11: "70-74",
            12: "75-79",
            13: "80+",
        },
    ),
    Dimension(
        "revenu",
        "_INCOMG1",
        "Revenu annuel du foyer",
        {
            1: "< 15 000 $",
            2: "15 000 – 25 000 $",
            3: "25 000 – 35 000 $",
            4: "35 000 – 50 000 $",
            5: "50 000 – 100 000 $",
            6: "100 000 – 200 000 $",
            7: "200 000 $ et plus",
        },
    ),
    Dimension(
        "diplome",
        "_EDUCAG",
        "Niveau d'études",
        {
            1: "Sans diplôme du secondaire",
            2: "Diplôme du secondaire",
            3: "Études supérieures non terminées",
            4: "Diplôme du supérieur",
        },
    ),
    Dimension(
        "origine",
        "_RACEGR3",
        "Origine",
        {
            1: "Blanc non hispanique",
            2: "Noir non hispanique",
            3: "Autre, non hispanique",
            4: "Multiracial, non hispanique",
            5: "Hispanique",
        },
    ),
    Dimension(
        "emploi",
        "EMPLOY1",
        "Situation d'emploi",
        {
            1: "Salarié",
            2: "Indépendant",
            3: "Sans emploi depuis 1 an ou plus",
            4: "Sans emploi depuis moins d'1 an",
            5: "Au foyer",
            6: "Étudiant",
            7: "Retraité",
            8: "Dans l'incapacité de travailler",
        },
    ),
    Dimension("milieu", "_URBSTAT", "Milieu", {1: "Urbain", 2: "Rural"}),
    Dimension(
        "statut_marital",
        "MARITAL",
        "Statut marital",
        {
            1: "Marié",
            2: "Divorcé",
            3: "Veuf",
            4: "Séparé",
            5: "Jamais marié",
            6: "En couple non marié",
        },
    ),
    Dimension("veteran", "VETERAN3", "Ancien militaire", {1: "Oui", 2: "Non"}),
    Dimension("logement", "RENTHOM1", "Logement", {1: "Propriétaire", 2: "Locataire", 3: "Autre"}),
    Dimension(
        "couverture",
        "PRIMINS2",
        "Principale couverture santé",
        {
            1: "Employeur",
            2: "Assurance privée individuelle",
            3: "Medicare",
            4: "Medicaid ou CHIP",
            5: "Couverture militaire",
            6: "Autre programme public",
            7: "Aucune couverture",
        },
        # 1 employeur ; 2 privé individuel ; 3 Medicare, 4 Medigap ; 5 Medicaid,
        # 6 CHIP ; 7 TRICARE/VA ; 8 Indian Health Service, 9 plan d'État,
        # 10 autre programme public ; 88 aucune. 77/99 : non-réponse.
        recode={1: 1, 2: 2, 3: 3, 4: 3, 5: 4, 6: 4, 7: 5, 8: 6, 9: 6, 10: 6, 88: 7},
    ),
    Dimension(
        "sante_percue",
        "_RFHLTH",
        "Santé perçue",
        {1: "Bonne à excellente", 2: "Passable ou mauvaise"},
    ),
)

INDICATORS: tuple[Indicator, ...] = (
    Indicator(
        "sans_couverture",
        "_HLTHPL2",
        "Sans aucune couverture santé",
        "Adultes",
        yes=frozenset({2}),
        no=frozenset({1}),
    ),
    Indicator(
        "sans_couverture_18_64",
        "_HCVU654",
        "Sans aucune couverture santé (18-64 ans)",
        "Adultes de 18 à 64 ans",
        yes=frozenset({2}),
        no=frozenset({1}),
        note="Indicateur de référence du CDC : les 65 ans et plus ont presque tous Medicare.",
    ),
    Indicator(
        "renoncement_cout",
        "MEDCOST1",
        "A renoncé à voir un médecin à cause du coût",
        "Adultes, 12 derniers mois",
        yes=frozenset({1}),
        no=frozenset({2}),
    ),
    Indicator(
        "sans_medecin_traitant",
        "PERSDOC3",
        "Sans médecin ou équipe de soins attitrée",
        "Adultes",
        yes=frozenset({3}),
        no=frozenset({1, 2}),
    ),
    Indicator(
        "sans_checkup_1an",
        "CHECKUP1",
        "Pas de bilan de santé depuis plus d'un an",
        "Adultes",
        yes=frozenset({2, 3, 4, 8}),
        no=frozenset({1}),
        note="« Jamais » est compté comme absence de bilan.",
    ),
    Indicator(
        "sans_dentiste_1an",
        "LASTDEN4",
        "Pas de visite chez le dentiste depuis plus d'un an",
        "Adultes",
        yes=frozenset({2, 3, 4, 8}),
        no=frozenset({1}),
        note="Construit depuis LASTDEN4 : contrairement à _DENVST3, « jamais » est compté "
        "comme absence de visite.",
    ),
    Indicator(
        "sans_vaccin_grippe",
        "FLUSHOT7",
        "Pas de vaccin contre la grippe dans l'année",
        "Adultes",
        yes=frozenset({2}),
        no=frozenset({1}),
    ),
    Indicator(
        "mammographie_non_a_jour",
        "_MAM402Y",
        "Pas de mammographie depuis plus de 2 ans",
        "Femmes de 40 à 74 ans",
        yes=frozenset({2}),
        no=frozenset({1}),
    ),
    Indicator(
        "colorectal_non_a_jour",
        "_CRCREC3",
        "Dépistage colorectal non à jour",
        "Adultes de 45 à 75 ans",
        yes=frozenset({2, 3}),
        no=frozenset({1}),
        note="Selon les recommandations de l'USPSTF ; inclut les personnes jamais dépistées.",
    ),
    Indicator(
        "frottis_non_a_jour",
        "_RFPAP37",
        "Pas de frottis depuis plus de 3 ans",
        "Femmes de 21 à 65 ans ayant un col de l'utérus",
        yes=frozenset({2}),
        no=frozenset({1}),
    ),
)

DIMENSIONS_BY_NAME = {d.name: d for d in DIMENSIONS}
INDICATORS_BY_NAME = {i.name: i for i in INDICATORS}


def source_columns() -> list[str]:
    """Colonnes à lire dans le fichier XPT."""
    cols = list(DESIGN_SOURCES.values())
    cols += [d.source for d in DIMENSIONS]
    cols += [i.source for i in INDICATORS]
    return list(dict.fromkeys(cols))
