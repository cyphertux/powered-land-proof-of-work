"""Batterie générique sur suites binaires : sous-ensemble de NIST SP 800-22 rév. 1a
et complexité linéaire (Berlekamp-Massey).

Conversion tirages -> bits (sans biais sous H0) : chaque tirage est codé par un
entier U uniforme sur [0, M) (rang colexicographique de la combinaison, combiné à
l'ordre de sortie et au numéro Chance ou au complémentaire), puis échantillonnage
par rejet : si U < 2^b, on émet les b bits de U. Sous H0 ces bits sont i.i.d.
uniformes. Toute dépendance des tirages se transmet aux bits.

Les implémentations suivent les formules de la publication NIST SP 800-22 rév. 1a
et sont vérifiées sur les exemples numériques de la publication (tests/).
"""
from __future__ import annotations

from math import comb, erfc, exp, factorial, floor, log, sqrt

import numpy as np
from scipy import special, stats

from . import combinatorics as cb


def igamc(a: float, x: float) -> float:
    return float(special.gammaincc(a, x))


# ---------------------------------------------------------------- tests NIST
def monobit(e: np.ndarray) -> float:
    n = len(e)
    s = abs(int(2 * e.sum()) - n) / sqrt(n)
    return erfc(s / sqrt(2))


def block_frequency(e: np.ndarray, M: int = 128) -> float:
    N = len(e) // M
    pi = e[:N * M].reshape(N, M).mean(1)
    chi = 4 * M * ((pi - 0.5) ** 2).sum()
    return igamc(N / 2, chi / 2)


def runs(e: np.ndarray) -> float:
    n = len(e)
    pi = e.mean()
    if abs(pi - 0.5) >= 2 / sqrt(n):
        return 0.0
    v = 1 + int((e[1:] != e[:-1]).sum())
    return erfc(abs(v - 2 * n * pi * (1 - pi)) / (2 * sqrt(2 * n) * pi * (1 - pi)))


def longest_run(e: np.ndarray) -> float:
    n = len(e)
    if n < 128:
        raise ValueError("n >= 128 requis")
    if n < 6272:
        M, cats = 8, [1, 2, 3, 4]
        pi = [0.21484375, 0.3671875, 0.23046875, 0.1875]
    elif n < 750000:
        M, cats = 128, [4, 5, 6, 7, 8, 9]
        pi = [0.1174035788, 0.242955959, 0.249363483, 0.17517706, 0.102701071, 0.112398847]
    else:
        M, cats = 10000, [10, 11, 12, 13, 14, 15, 16]
        pi = [0.0882, 0.2092, 0.2483, 0.1933, 0.1208, 0.0675, 0.0727]
    N = n // M
    blocks = e[:N * M].reshape(N, M)
    v = np.zeros(len(cats))
    for blk in blocks:
        best = cur = 0
        for bit in blk:
            cur = cur + 1 if bit else 0
            best = max(best, cur)
        idx = min(max(best, cats[0]), cats[-1]) - cats[0]
        v[idx] += 1
    pi = np.array(pi)
    chi = ((v - N * pi) ** 2 / (N * pi)).sum()
    return igamc((len(cats) - 1) / 2, chi / 2)


def gf2_rank(rows: list[int], ncols: int) -> int:
    rows = list(rows)
    rank = 0
    for col in reversed(range(ncols)):
        bit = 1 << col
        pivot = next((i for i in range(rank, len(rows)) if rows[i] & bit), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        for i in range(len(rows)):
            if i != rank and rows[i] & bit:
                rows[i] ^= rows[rank]
        rank += 1
    return rank


def matrix_rank_test(e: np.ndarray, Mr: int = 32, Qc: int = 32) -> float:
    N = len(e) // (Mr * Qc)
    if N == 0:
        raise ValueError("suite trop courte")
    weights = 1 << np.arange(Qc - 1, -1, -1, dtype=object)
    full = minus1 = 0
    for i in range(N):
        blk = e[i * Mr * Qc:(i + 1) * Mr * Qc].reshape(Mr, Qc)
        rows = [int(sum(int(b) << (Qc - 1 - j) for j, b in enumerate(r))) for r in blk]
        r = gf2_rank(rows, Qc)
        full += r == Mr
        minus1 += r == Mr - 1
    m = min(Mr, Qc)
    # probabilités exactes de rang pour une matrice binaire aléatoire
    def p_rank(r):
        prod = 1.0
        for i in range(r):
            prod *= (1 - 2.0 ** (i - Qc)) * (1 - 2.0 ** (i - Mr)) / (1 - 2.0 ** (i - r))
        return 2.0 ** (r * (Qc + Mr - r) - Mr * Qc) * prod
    pf, pm = p_rank(m), p_rank(m - 1)
    pr = 1 - pf - pm
    chi = ((full - pf * N) ** 2 / (pf * N) + (minus1 - pm * N) ** 2 / (pm * N)
           + (N - full - minus1 - pr * N) ** 2 / (pr * N))
    return exp(-chi / 2)


def dft_spectral(e: np.ndarray) -> float:
    n = len(e)
    x = 2.0 * e - 1.0
    m = np.abs(np.fft.fft(x))[:n // 2]
    T = sqrt(log(1 / 0.05) * n)
    n0 = 0.95 * n / 2
    n1 = (m < T).sum()
    d = (n1 - n0) / sqrt(n * 0.95 * 0.05 / 4)
    return erfc(abs(d) / sqrt(2))


def _psi2(e: np.ndarray, m: int) -> float:
    if m <= 0:
        return 0.0
    n = len(e)
    ext = np.concatenate([e, e[:m - 1]]).astype(np.int64)
    idx = np.zeros(n, dtype=np.int64)
    for j in range(m):
        idx = (idx << 1) | ext[j:j + n]
    v = np.bincount(idx, minlength=2 ** m).astype(float)
    return (2 ** m / n) * (v ** 2).sum() - n


def serial(e: np.ndarray, m: int = 8) -> tuple[float, float]:
    p0, p1, p2 = _psi2(e, m), _psi2(e, m - 1), _psi2(e, m - 2)
    d1 = p0 - p1
    d2 = p0 - 2 * p1 + p2
    return igamc(2 ** (m - 2), d1 / 2), igamc(2 ** (m - 3), d2 / 2)


def _phi(e: np.ndarray, m: int) -> float:
    n = len(e)
    if m == 0:
        return 0.0
    ext = np.concatenate([e, e[:m - 1]]).astype(np.int64)
    idx = np.zeros(n, dtype=np.int64)
    for j in range(m):
        idx = (idx << 1) | ext[j:j + n]
    c = np.bincount(idx, minlength=2 ** m).astype(float) / n
    c = c[c > 0]
    return float((c * np.log(c)).sum())


def approximate_entropy(e: np.ndarray, m: int = 8) -> float:
    n = len(e)
    apen = _phi(e, m) - _phi(e, m + 1)
    chi = 2 * n * (log(2) - apen)
    return igamc(2 ** (m - 1), chi / 2)


def _cdiv(a: int, b: int) -> int:
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def cumulative_sums(e: np.ndarray, reverse: bool = False) -> float:
    n = len(e)
    x = 2 * e.astype(np.int64) - 1
    if reverse:
        x = x[::-1]
    z = int(np.abs(np.cumsum(x)).max())
    Phi = stats.norm.cdf
    s1 = 0.0
    for k in range(_cdiv(_cdiv(-n, z) + 1, 4), _cdiv(_cdiv(n, z) - 1, 4) + 1):
        s1 += Phi((4 * k + 1) * z / sqrt(n)) - Phi((4 * k - 1) * z / sqrt(n))
    s2 = 0.0
    for k in range(_cdiv(_cdiv(-n, z) - 3, 4), _cdiv(_cdiv(n, z) - 1, 4) + 1):
        s2 += Phi((4 * k + 3) * z / sqrt(n)) - Phi((4 * k + 1) * z / sqrt(n))
    return float(1 - s1 + s2)


def berlekamp_massey(bits) -> int:
    """Complexité linéaire sur GF(2) (entiers Python comme vecteurs de bits)."""
    C, B, L, m, R = 1, 1, 0, -1, 0
    for N, s in enumerate(bits):
        R = (R << 1) | int(s)
        if (C & R).bit_count() & 1:
            T = C
            C ^= B << (N - m)
            if 2 * L <= N:
                L, B, m = N + 1 - L, T, N
    return L


def linear_complexity_block(e: np.ndarray, M: int = 500) -> float:
    N = len(e) // M
    mu = M / 2 + (9 + (-1) ** (M + 1)) / 36 - (M / 3 + 2 / 9) * 2.0 ** (-M)
    v = np.zeros(7)
    for i in range(N):
        L = berlekamp_massey(e[i * M:(i + 1) * M])
        T = (-1) ** M * (L - mu) + 2 / 9
        cls = 0 if T <= -2.5 else 1 if T <= -1.5 else 2 if T <= -0.5 else 3 if T <= 0.5 \
            else 4 if T <= 1.5 else 5 if T <= 2.5 else 6
        v[cls] += 1
    pi = np.array([0.010417, 0.03125, 0.125, 0.5, 0.25, 0.0625, 0.020833])
    chi = ((v - N * pi) ** 2 / (N * pi)).sum()
    return igamc(3, chi / 2)


def linear_complexity_full(bits) -> dict:
    """Complexité linéaire de toute la suite et p-valeur asymptotique (loi de Rueppel).

    T = (-1)^n (L - mu) + 2/9 vaut asymptotiquement j >= 1 avec probabilité 4^-j,
    -j avec probabilité 4^-j / 2, et 0 avec probabilité 1/2. p = P(|T| >= |t|).
    """
    b = np.asarray(bits, dtype=np.int64)
    n = len(b)
    L = berlekamp_massey(b)
    mu = n / 2 + (9 + (-1) ** (n + 1)) / 36
    T = (-1) ** n * (L - mu) + 2 / 9
    j = int(round(abs(T)))
    p = 1.0 if j == 0 else min(1.0, 2.0 * 4.0 ** (-j))
    return dict(n=n, L=L, expected=mu, T=T, p=p)


# ---------------------------------------------------------------- conversion
def draw_integers(balls: np.ndarray, comp=None, chance=None, ordered: bool = True,
                  use_order: bool = True) -> tuple[np.ndarray, int]:
    """Code chaque tirage par un entier uniforme sous H0 ; renvoie (U, M)."""
    B = np.asarray(balls, dtype=np.int64)
    n, k = B.shape
    S = np.sort(B, axis=1)
    U = cb.colex_rank(S - 1).astype(object)
    M = comb(49, k)
    if ordered and use_order:
        U = U * factorial(k) + cb.lehmer_index(B).astype(object)
        M *= factorial(k)
    if comp is not None:
        ci = np.asarray(comp) - 1 - (S < np.asarray(comp)[:, None]).sum(1)
        U = U * (49 - k) + ci.astype(object)
        M *= 49 - k
    if chance is not None:
        U = U * 10 + (np.asarray(chance) - 1).astype(object)
        M *= 10
    return U, M


def to_bits(U: np.ndarray, M: int) -> tuple[np.ndarray, int, float]:
    """Échantillonnage par rejet vers [0, 2^b), b choisi pour maximiser le débit."""
    best_b = max(range(1, M.bit_length() + 1), key=lambda b: b * (2 ** b) / M if 2 ** b <= M else -1)
    lim = 2 ** best_b
    acc = [int(u) for u in U if int(u) < lim]
    bits = np.zeros(len(acc) * best_b, dtype=np.int8)
    for i, u in enumerate(acc):
        for j in range(best_b):
            bits[i * best_b + j] = (u >> (best_b - 1 - j)) & 1
    return bits, best_b, len(acc) / len(U)


def nist_battery(e: np.ndarray) -> dict[str, float]:
    e = np.asarray(e, dtype=np.int8)
    out = {
        "frequence_monobit": monobit(e),
        "frequence_blocs_M128": block_frequency(e, 128),
        "runs": runs(e),
        "plus_long_run": longest_run(e),
        "rang_matrices_32x32": matrix_rank_test(e),
        "spectral_dft": dft_spectral(e),
        "sommes_cumulees_avant": cumulative_sums(e, False),
        "sommes_cumulees_arriere": cumulative_sums(e, True),
        "entropie_approchee_m8": approximate_entropy(e, 8),
        "complexite_lineaire_M500": linear_complexity_block(e, 500),
    }
    p1, p2 = serial(e, 8)
    out["serie_m8_p1"] = p1
    out["serie_m8_p2"] = p2
    lc = linear_complexity_full(e)
    out["complexite_lineaire_totale"] = lc["p"]
    return out


def derived_linear_sequences(balls: np.ndarray, comp=None, chance=None) -> dict[str, dict]:
    """Complexité linéaire de suites de bits dérivées simples (signatures F2-linéaires)."""
    B = np.asarray(balls, dtype=np.int64)
    out = {"parite_boules_ordre_sortie": linear_complexity_full((B.ravel() % 2))}
    out["bit_poids_faible_boule1"] = linear_complexity_full(B[:, 0] % 2)
    out["parite_somme"] = linear_complexity_full(B.sum(1) % 2)
    if chance is not None:
        out["parite_chance"] = linear_complexity_full(np.asarray(chance) % 2)
        out["chance_superieur_5"] = linear_complexity_full((np.asarray(chance) > 5).astype(int))
    if comp is not None:
        out["parite_complementaire"] = linear_complexity_full(np.asarray(comp) % 2)
    return out
