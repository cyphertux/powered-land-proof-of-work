"""Lois exactes sous l'hypothèse nulle d'un tirage idéal (k boules sans remise parmi N).

Toutes les distributions sont calculées exactement (formules fermées ou
programmation dynamique) : aucune n'est estimée par simulation.
"""
from __future__ import annotations

from functools import lru_cache
from math import comb, factorial

import numpy as np


def binom_table(nmax: int = 64, kmax: int = 8) -> np.ndarray:
    t = np.zeros((nmax + 1, kmax + 1), dtype=np.int64)
    for n in range(nmax + 1):
        for k in range(min(n, kmax) + 1):
            t[n, k] = comb(n, k)
    return t


BINOM = binom_table()


@lru_cache(maxsize=None)
def sum_pmf(N: int, k: int) -> np.ndarray:
    """P(somme = s) pour un k-sous-ensemble uniforme de {1..N} (indice = s)."""
    smax = sum(range(N - k + 1, N + 1))
    ways = np.zeros((k + 1, smax + 1), dtype=np.float64)   # valeurs exactes (< 2^53)
    ways[0, 0] = 1.0
    for v in range(1, N + 1):
        for c in range(min(k, v), 0, -1):
            ways[c, v:] += ways[c - 1, :smax + 1 - v]
    return ways[k] / comb(N, k)


def hypergeom_pmf(N: int, K: int, k: int) -> np.ndarray:
    """P(X = x), x = 0..k : nombre de « succès » parmi k tirés sans remise (K succès sur N)."""
    return np.array([comb(K, x) * comb(N - K, k - x) for x in range(k + 1)], dtype=float) / comb(N, k)


def consec_pmf(N: int, k: int) -> np.ndarray:
    """P(j paires de numéros consécutifs) = C(k-1, j) C(N-k+1, k-j) / C(N, k)."""
    return np.array([comb(k - 1, j) * comb(N - k + 1, k - j) for j in range(k)], dtype=float) / comb(N, k)


def range_pmf(N: int, k: int) -> np.ndarray:
    """P(max - min = r) = (N - r) C(r-1, k-2) / C(N, k), indice = r."""
    p = np.zeros(N, dtype=float)
    for r in range(k - 1, N):
        p[r] = (N - r) * comb(r - 1, k - 2)
    return p / comb(N, k)


def min_pmf(N: int, k: int) -> np.ndarray:
    """P(min = m) = C(N - m, k - 1) / C(N, k), indice = m (1..N-k+1)."""
    p = np.zeros(N + 1, dtype=float)
    for m in range(1, N - k + 2):
        p[m] = comb(N - m, k - 1)
    return p / comb(N, k)


def groups_distinct_pmf(sizes: list[int], k: int) -> np.ndarray:
    """Loi du nombre de groupes distincts touchés (ex. dizaines, chiffres des unités)."""
    G = len(sizes)
    ways = np.zeros((k + 1, G + 1), dtype=float)
    ways[0, 0] = 1.0
    for s in sizes:
        new = np.zeros_like(ways)
        for c in range(k + 1):
            for g in range(G + 1):
                w = ways[c, g]
                if w == 0:
                    continue
                for j in range(0, min(s, k - c) + 1):
                    new[c + j, g + (j > 0)] += w * comb(s, j)
        ways = new
    return ways[k] / comb(sum(sizes), k)


def decade_sizes(N: int = 49) -> list[int]:
    return [sum(1 for v in range(1, N + 1) if v // 10 == d) for d in range(N // 10 + 1)]


def unit_sizes(N: int = 49) -> list[int]:
    return [sum(1 for v in range(1, N + 1) if v % 10 == d) for d in range(10)]


def overlap_pmf(N: int, k: int) -> np.ndarray:
    """Nombre de numéros communs entre deux tirages indépendants (hypergéométrique)."""
    return hypergeom_pmf(N, k, k)


def eulerian_pmf(k: int) -> np.ndarray:
    """Loi du nombre de montées d'une permutation uniforme de k éléments."""
    A = np.zeros(k, dtype=float)
    for a in range(k):
        A[a] = sum((-1) ** j * comb(k + 1, j) * (a + 1 - j) ** k for j in range(a + 2))
    return A / factorial(k)


def colex_rank(sorted0: np.ndarray) -> np.ndarray:
    """Rang colexicographique d'un sous-ensemble trié (valeurs 0-indexées)."""
    r = np.zeros(sorted0.shape[0], dtype=np.int64)
    for i in range(sorted0.shape[1]):
        r += BINOM[sorted0[:, i], i + 1]
    return r


def lehmer_index(B: np.ndarray) -> np.ndarray:
    """Indice (0..k!-1) du motif d'ordre relatif des k valeurs d'une ligne."""
    n, k = B.shape
    idx = np.zeros(n, dtype=np.int64)
    for i in range(k):
        smaller_after = (B[:, i + 1:] < B[:, i:i + 1]).sum(axis=1)
        idx += smaller_after * factorial(k - 1 - i)
    return idx


def merge_bins(expected: np.ndarray, min_expected: float = 5.0) -> list[np.ndarray]:
    """Regroupe des classes contiguës pour que chaque classe ait un effectif attendu >= seuil.

    Renvoie une liste d'indices (une entrée par classe fusionnée).
    """
    groups: list[list[int]] = []
    cur: list[int] = []
    acc = 0.0
    for i, e in enumerate(expected):
        cur.append(i)
        acc += e
        if acc >= min_expected:
            groups.append(cur)
            cur, acc = [], 0.0
    if cur:
        if groups:
            groups[-1].extend(cur)
        else:
            groups.append(cur)
    return [np.array(g) for g in groups]
