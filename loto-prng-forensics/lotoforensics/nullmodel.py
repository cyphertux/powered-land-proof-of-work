"""Hypothèse nulle H0 : tirage idéal.

H0 (pour un flux de n tirages) :
  * chaque tirage est un k-uplet ordonné tiré uniformément sans remise dans {1..49}
    (l'ordre de sortie est une permutation uniforme) ;
  * le numéro complémentaire (ancien Loto) est uniforme parmi les 49-k restants ;
  * le numéro Chance est uniforme sur {1..10}, indépendant des boules ;
  * les tirages sont mutuellement indépendants.

Le simulateur utilise un mélange de Fisher-Yates partiel vectorisé alimenté par
PCG64 (numpy). Pour l'usage fait ici (calibrer des statistiques sur ~10^4 tirages),
la qualité de PCG64 est très largement suffisante ; l'étude de puissance vérifie
d'ailleurs qu'un CSPRNG (ChaCha20) donne les mêmes distributions.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

N_BALLS = 49


@dataclass(frozen=True)
class Shape:
    n: int
    k: int
    comp: bool = False
    chance: bool = False
    ordered: bool = True


@dataclass
class DrawSet:
    """Un flux de tirages : boules (n, k) dans l'ordre de sortie, complémentaire, Chance."""
    balls: np.ndarray
    comp: np.ndarray | None = None
    chance: np.ndarray | None = None
    ordered: bool = True

    @property
    def shape(self) -> Shape:
        n, k = self.balls.shape
        return Shape(n, k, self.comp is not None, self.chance is not None, self.ordered)


def partial_shuffle(rng: np.random.Generator, n: int, m: int, N: int = N_BALLS) -> np.ndarray:
    """n tirages ordonnés de m boules sans remise parmi 1..N (Fisher-Yates partiel)."""
    arr = np.tile(np.arange(1, N + 1, dtype=np.int64), (n, 1))
    rows = np.arange(n)
    for i in range(m):
        j = rng.integers(i, N, size=n)
        tmp = arr[rows, i].copy()
        arr[rows, i] = arr[rows, j]
        arr[rows, j] = tmp
    return arr[:, :m]


def simulate(rng: np.random.Generator, shape: Shape) -> DrawSet:
    m = shape.k + (1 if shape.comp else 0)
    D = partial_shuffle(rng, shape.n, m)
    balls = D[:, :shape.k]
    if not shape.ordered:
        balls = np.sort(balls, axis=1)
    comp = D[:, shape.k] if shape.comp else None
    chance = rng.integers(1, 11, size=shape.n) if shape.chance else None
    return DrawSet(balls, comp, chance, shape.ordered)
