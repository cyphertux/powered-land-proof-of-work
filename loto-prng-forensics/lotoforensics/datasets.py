"""Construction des flux d'analyse à partir de la base consolidée.

Règle : un flux ne mélange jamais des tirages de formules différentes, sauf le
flux normalisé N_5premiers, où chaque tirage est réduit à ses 5 premières boules
dans l'ordre de sortie. Sous H0, les 5 premières boules d'un tirage 6/49 forment
un 5-uplet ordonné uniforme : la loi nulle est alors identique à celle du Loto
5/49, ce qui rend la comparaison et le cumul légitimes.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .nullmodel import DrawSet


@dataclass
class Stream:
    tag: str
    title: str
    description: str
    frame: pd.DataFrame
    ds: DrawSet
    main: bool = True


def _ds(frame: pd.DataFrame, k: int, comp: bool, chance: bool, ordered: bool) -> DrawSet:
    B = frame[[f"b{i}" for i in range(1, k + 1)]].to_numpy(dtype=np.int64)
    C = frame["comp"].to_numpy(dtype=np.int64) if comp else None
    H = frame["chance"].to_numpy(dtype=np.int64) if chance else None
    if not ordered:
        B = np.sort(B, axis=1)
    return DrawSet(B, C, H, ordered)


def build_streams(draws: pd.DataFrame, include_subperiods: bool = True) -> list[Stream]:
    d = draws.sort_values("seq")
    old = d[d.formula == "6/49+C"]
    old_t1 = old[old.tirage == 1]
    old_t2 = old[old.tirage == 2]
    new_t1 = d[(d.formula == "5/49+N")]
    new_t2 = d[d.draw_kind == "second_2019"]
    streams = [
        Stream("A_6x49_tous", "Ancien Loto 6/49+C, tous tirages (1976-2008)",
               "4858 tirages : 1er et 2e tirages, ordre chronologique (1er avant 2e le même jour)",
               old, _ds(old, 6, True, False, True)),
        Stream("A_6x49_T1", "Ancien Loto, 1er tirage (1976-2008)", "tirage principal uniquement",
               old_t1, _ds(old_t1, 6, True, False, True)),
        Stream("A_6x49_T2", "Ancien Loto, 2e tirage (1990-2008)", "second tirage du double tirage",
               old_t2, _ds(old_t2, 6, True, False, True)),
        Stream("B_5x49_T1", "Loto 5/49 + Chance, tirage principal (2008-2026)",
               "régimes R4 à R7 : même procédure de tirage des numéros",
               new_t1, _ds(new_t1, 5, False, True, True)),
        Stream("B_5x49_T2", "Loto, 2nd tirage (2019-2026)",
               "5/49 sans Chance ; publié trié : tests d'ordre impossibles",
               new_t2, _ds(new_t2, 5, False, False, False)),
    ]
    # flux normalisé : 5 premières boules dans l'ordre de sortie, 1976-2026
    norm = pd.concat([old, new_t1]).sort_values("seq")
    streams.append(Stream("N_5premiers_1976_2026", "Flux normalisé 5 premières boules (1976-2026)",
                          "tous les tirages ordonnés réduits aux 5 premières boules sorties",
                          norm, _ds(norm, 5, False, False, True)))
    if include_subperiods:
        sub = [
            ("R1", old_t1[old_t1.regime == "R1"], 6, True, False, True, "1976-1984, hebdomadaire"),
            ("R2", old_t1[old_t1.regime == "R2"], 6, True, False, True, "1984-1990, bihebdomadaire"),
            ("R3_T1", old_t1[old_t1.regime == "R3"], 6, True, False, True, "1990-2008, 1er tirage"),
            ("R3_T2", old_t2, 6, True, False, True, "1990-2008, 2e tirage"),
            ("R4", new_t1[new_t1.regime == "R4"], 5, False, True, True, "2008-2017"),
            ("R5", new_t1[new_t1.regime == "R5"], 5, False, True, True, "2017-2019"),
            ("R6", new_t1[new_t1.regime == "R6"], 5, False, True, True, "2019 (fév.-nov.)"),
            ("R7_T1", new_t1[new_t1.regime == "R7"], 5, False, True, True, "2019-2026, tirage principal"),
            ("R7_T2", new_t2, 5, False, False, False, "2019-2026, 2nd tirage"),
        ]
        for tag, fr, k, c, h, o, desc in sub:
            streams.append(Stream(f"P_{tag}", f"Période {tag} ({desc})", desc, fr, _ds(fr, k, c, h, o), main=False))
    return streams
