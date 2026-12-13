"""Constantes, chemins et définition des régimes de tirage du Loto FDJ.

Toutes les bornes de régimes ci-dessous sont établies à partir des données
elles-mêmes (voir validate.py) puis recoupées avec la documentation
(docs/historique.md). Elles ne doivent jamais être modifiées sans relancer la
validation : les analyses ne mélangent jamais deux régimes sans normalisation.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
# LOTOFORENSICS_REPORTS permet d'écrire résultats, figures et rapport ailleurs (essais, mode --quick)
REPORTS = Path(os.environ.get("LOTOFORENSICS_REPORTS", ROOT / "reports"))
FIGURES = REPORTS / "figures"
RESULTS = REPORTS / "results"
DOCS = ROOT / "docs"

N_BALLS = 49          # boules numérotées 1..49 dans tous les régimes
N_CHANCE = 10         # numéro Chance 1..10 (depuis le 6 octobre 2008)
DEFAULT_SEED = 20261212


@dataclass(frozen=True)
class SourceFile:
    name: str            # nom du fichier CSV dans l'archive FDJ
    archive: str         # nom présumé de l'archive zip publiée par la FDJ
    date_format: str
    formula: str         # "6/49+C" ou "5/49+N"
    description: str


SOURCES: dict[str, SourceFile] = {
    "loto.csv": SourceFile(
        "loto.csv", "loto_197605", "%Y%m%d", "6/49+C",
        "Ancien Loto : 6 numéros sur 49 + numéro complémentaire, mai 1976 - octobre 2008"),
    "nouveau_loto.csv": SourceFile(
        "nouveau_loto.csv", "loto_200810", "%d/%m/%Y", "5/49+N",
        "Nouveau Loto : 5 numéros sur 49 + numéro Chance (1-10), octobre 2008 - mars 2017"),
    "loto2017.csv": SourceFile(
        "loto2017.csv", "loto_201703", "%d/%m/%Y", "5/49+N",
        "Loto 2017 : même tirage, nouveaux rangs, codes gagnants, mars 2017 - février 2019"),
    "loto_201902.csv": SourceFile(
        "loto_201902.csv", "loto_201902", "%d/%m/%Y", "5/49+N",
        "Loto février 2019 : même tirage, février 2019 - novembre 2019"),
    "loto_201911.csv": SourceFile(
        "loto_201911.csv", "loto_201911", "%d/%m/%Y", "5/49+N",
        "Loto depuis novembre 2019 : tirage principal + 2nd tirage (5/49 sans Chance)"),
}


@dataclass(frozen=True)
class Regime:
    code: str
    label: str
    start: str           # date ISO incluse
    end: str             # date ISO incluse
    k_main: int
    has_comp: bool
    has_chance: bool
    schedule: tuple[str, ...]   # jours de tirage attendus (codes ISO lundi=0)
    note: str


# Bornes établies empiriquement (premier / dernier tirage observé de chaque régime).
REGIMES: list[Regime] = [
    Regime("R1", "6/49+C hebdomadaire", "1976-05-19", "1984-03-07", 6, True, False, ("WED",),
           "Un tirage par semaine, le mercredi (parfois jeudi, une fois vendredi)."),
    Regime("R2", "6/49+C bihebdomadaire", "1984-03-10", "1990-09-08", 6, True, False, ("WED", "SAT"),
           "Ajout du tirage du samedi (premier samedi observé : 10/03/1984)."),
    Regime("R3", "6/49+C double tirage", "1990-09-12", "2008-10-04", 6, True, False, ("WED", "SAT"),
           "Deux tirages successifs (1er et 2e) le même jour, mercredi et samedi."),
    Regime("R4", "5/49+Chance", "2008-10-06", "2017-03-04", 5, False, True, ("MON", "WED", "SAT"),
           "Nouveau Loto : 5 numéros sur 49 + numéro Chance sur 10."),
    Regime("R5", "5/49+Chance (2017)", "2017-03-06", "2019-02-25", 5, False, True, ("MON", "WED", "SAT"),
           "Même tirage ; nouvelle grille de gains, codes gagnants."),
    Regime("R6", "5/49+Chance (2019)", "2019-02-27", "2019-11-02", 5, False, True, ("MON", "WED", "SAT"),
           "Même tirage ; archive FDJ distincte."),
    Regime("R7", "5/49+Chance + 2nd tirage", "2019-11-06", "2099-12-31", 5, False, True, ("MON", "WED", "SAT"),
           "Tirage principal + 2nd tirage 5/49 sans numéro Chance (publié trié)."),
]

WEEKDAYS = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "FRI": 4, "SAT": 5, "SUN": 6}
FR_DAY_LABELS = {
    "LU": 0, "LUNDI": 0, "MA": 1, "MARDI": 1, "ME": 2, "MERCREDI": 2, "JE": 3, "JEUDI": 3,
    "VE": 4, "VENDREDI": 4, "SA": 5, "SAMEDI": 5, "DI": 6, "DIMANCHE": 6,
}


def regime_of(date_iso: str) -> Regime:
    for r in REGIMES:
        if r.start <= date_iso <= r.end:
            return r
    raise ValueError(f"Date hors régimes connus : {date_iso}")
