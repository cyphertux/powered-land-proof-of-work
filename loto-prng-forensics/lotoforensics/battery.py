"""Batterie de statistiques de test pour un flux de tirages.

Chaque statistique est un nombre réel calculé sur un flux (DrawSet). Sa loi sous
H0 est obtenue par Monte-Carlo (montecarlo.py) en recalculant exactement la même
statistique sur des flux simulés de même forme ; quand une loi asymptotique
classique existe, la p-valeur analytique est aussi fournie à titre de contrôle.

Familles :
  u. uniformité marginale          s. structure combinatoire intra-tirage
  o. ordre de sortie / positions   c. numéro Chance
  i. indépendance entre tirages    b. collisions (« anniversaires »)
  p. paires et triplets            l. réseau / test spectral discret (DFT)
  e. entropie                      t. stationnarité / ruptures
"""
from __future__ import annotations

from itertools import combinations
from math import comb, factorial

import numpy as np
from scipy import stats

from . import combinatorics as cb
from .nullmodel import DrawSet, Shape

N = 49

LABELS = {
    "u.chi2_balls": "χ² d'uniformité des 49 numéros (corrigé tirage sans remise)",
    "u.maxz_balls": "écart standardisé maximal d'un numéro",
    "u.chi2_pos_sum": "somme des χ² d'uniformité par position de sortie",
    "u.chi2_comp": "χ² d'uniformité du numéro complémentaire",
    "c.chi2_chance": "χ² d'uniformité du numéro Chance",
    "s.chi2_sum": "loi de la somme des numéros",
    "s.chi2_odd": "loi du nombre de numéros impairs",
    "s.chi2_low": "loi du nombre de numéros ≤ 24",
    "s.chi2_consec": "loi du nombre de paires consécutives",
    "s.chi2_range": "loi de l'étendue (max - min)",
    "s.chi2_min": "loi du plus petit numéro",
    "s.chi2_decades": "loi du nombre de dizaines distinctes",
    "s.chi2_units": "loi du nombre de chiffres des unités distincts",
    "o.chi2_pos_hom": "homogénéité de la loi des valeurs entre positions de sortie",
    "o.chi2_pattern": "motifs d'ordre relatif (k! permutations)",
    "o.chi2_ascents": "nombre de montées dans l'ordre de sortie (loi eulérienne)",
    "o.corr_pos_value": "|corrélation| rang de sortie / valeur",
    "o.chi2_comp_rank": "rang du complémentaire parmi les 7 boules",
    "o.mi_consec": "information mutuelle entre positions consécutives",
    "c.chi2_transition": "transitions Chance(t) -> Chance(t+1) (table 10x10)",
    "c.ljungbox10": "Ljung-Box (10 retards) sur la série Chance",
    "c.runs_parity": "test des runs sur la parité du numéro Chance",
    "c.repeat_rate": "taux de répétition du numéro Chance d'un tirage au suivant",
    "c.chi2_vs_balls": "indépendance Chance / numéros principaux (table 10x49)",
    "i.overlap_absz_lag1": "nombre moyen de numéros communs avec le tirage précédent",
    "i.overlap_chi2_lag1": "loi du nombre de numéros communs avec le tirage précédent",
    "i.overlap_sumz2": "portemanteau des recouvrements, retards 1 à 20",
    "i.chi2_transition": "transitions numéro(t) -> numéro(t+1) (table 49x49)",
    "i.lb_numbers_sum": "somme des Ljung-Box (10 retards) des 49 séries de présence",
    "i.lb_numbers_max": "Ljung-Box maximal parmi les 49 séries de présence",
    "i.runs_numbers_sumz2": "test des runs agrégé sur les 49 séries de présence",
    "i.chi2_gaps": "loi des écarts entre apparitions (géométrique)",
    "i.gap_max": "plus long écart observé entre deux apparitions",
    "i.ljungbox_sum20": "Ljung-Box (20 retards) sur la série des sommes",
    "i.runs_sum_median": "test des runs de la somme autour de sa médiane",
    "b.repeat_sets": "nombre de paires de tirages identiques (combinaison)",
    "b.repeat_sets_chance": "nombre de paires de tirages identiques (combinaison + Chance)",
    "b.coll4": "collisions de quadruplets (entropie de collision)",
    "b.coll3": "collisions de triplets",
    "p.chi2_pairs": "χ² des 1176 paires co-tirées",
    "p.maxz_pairs": "écart standardisé maximal d'une paire",
    "l.dft2_within": "test spectral discret 2D (paires consécutives d'un tirage)",
    "l.dft3_within": "test spectral discret 3D (triplets consécutifs d'un tirage)",
    "l.dft2_cross": "test spectral 2D dernière boule(t) / première boule(t+1)",
    "l.dft2_chance": "test spectral 2D sur Chance(t), Chance(t+1)",
    "e.shannon_balls": "entropie de Shannon de la loi marginale des numéros",
    "e.block2_chance": "entropie de blocs de 2 numéros Chance",
    "e.block3_chance": "entropie de blocs de 3 numéros Chance",
    "t.cusum_max": "CUSUM maximal (pont brownien) parmi les 49 numéros",
    "t.cusum_chance_max": "CUSUM maximal parmi les 10 numéros Chance",
    "t.pettitt_sum": "test de rupture de Pettitt sur la série des sommes",
    "t.rolling_chi2_max": "χ² maximal sur fenêtre glissante (balayage)",
}


def family_of(name: str) -> str:
    return {"u": "uniformité", "s": "structure", "o": "ordre/positions", "c": "Chance",
            "i": "indépendance sérielle", "b": "collisions", "p": "paires",
            "l": "réseau/spectral", "e": "entropie", "t": "ruptures"}[name.split(".")[0]]


def entropy_bits(counts: np.ndarray) -> float:
    c = counts[counts > 0].astype(float)
    p = c / c.sum()
    return float(-(p * np.log2(p)).sum())


def mutual_info_bits(tab: np.ndarray) -> float:
    tot = tab.sum()
    p = tab / tot
    pr = p.sum(1, keepdims=True)
    pc = p.sum(0, keepdims=True)
    nz = p > 0
    return float((p[nz] * np.log2(p[nz] / (pr @ pc)[nz])).sum())


def chi2_indep(T: np.ndarray) -> float:
    T = T.astype(float)
    r = T.sum(1, keepdims=True)
    c = T.sum(0, keepdims=True)
    E = r @ c / T.sum()
    m = E > 0
    return float((((T - E) ** 2)[m] / E[m]).sum())


def ljung_box(x: np.ndarray, lags: int) -> float:
    x = np.asarray(x, dtype=float)
    n = len(x)
    xc = x - x.mean()
    den = (xc ** 2).sum()
    q = 0.0
    for lag in range(1, lags + 1):
        rho = (xc[:-lag] * xc[lag:]).sum() / den
        q += rho * rho / (n - lag)
    return float(n * (n + 2) * q)


def runs_z(bits: np.ndarray) -> float:
    bits = np.asarray(bits).astype(np.int8)
    n = len(bits)
    n1 = bits.sum()
    n0 = n - n1
    if n1 == 0 or n0 == 0:
        return 0.0
    r = 1 + (bits[1:] != bits[:-1]).sum()
    mu = 2.0 * n1 * n0 / n + 1
    var = 2.0 * n1 * n0 * (2.0 * n1 * n0 - n) / (n * n * (n - 1))
    return float((r - mu) / np.sqrt(var))


def pairs_equal(keys: np.ndarray) -> int:
    _, c = np.unique(keys, return_counts=True)
    return int((c * (c - 1) // 2).sum())


class Battery:
    """Statistiques pour une forme de flux donnée (n, k, complémentaire, Chance, ordre)."""

    def __init__(self, shape: Shape, overlap_lags: int = 20, lb_lags: int = 10):
        self.shape = shape
        n, k = shape.n, shape.k
        self.n, self.k = n, k
        self.p = k / N
        self.overlap_lags = min(overlap_lags, max(1, n // 10))
        self.lb_lags = lb_lags
        self.window = max(40, n // 8)
        self.analytic: dict[str, tuple] = {}
        self.binmaps: dict[str, tuple[np.ndarray, np.ndarray]] = {}

        def add_bins(name, pmf, n_obs=n, offset=0):
            exp = n_obs * pmf
            groups = cb.merge_bins(exp)
            bmap = np.zeros(len(pmf), dtype=np.int64)
            gexp = np.zeros(len(groups))
            for g, idx in enumerate(groups):
                bmap[idx] = g
                gexp[g] = exp[idx].sum()
            self.binmaps[name] = (bmap, gexp / n_obs)   # probabilités des classes
            self.analytic[f"s.chi2_{name}" if name in STRUCT else name] = ("chi2", len(groups) - 1)

        add_bins("sum", cb.sum_pmf(N, k))
        add_bins("odd", cb.hypergeom_pmf(N, 25, k))
        add_bins("low", cb.hypergeom_pmf(N, 24, k))
        add_bins("consec", cb.consec_pmf(N, k))
        add_bins("range", cb.range_pmf(N, k))
        add_bins("min", cb.min_pmf(N, k))
        add_bins("decades", cb.groups_distinct_pmf(cb.decade_sizes(N), k))
        add_bins("units", cb.groups_distinct_pmf(cb.unit_sizes(N), k))
        add_bins("overlap", cb.overlap_pmf(N, k), n_obs=n - 1)
        self.analytic["i.overlap_chi2_lag1"] = self.analytic.pop("overlap")
        if shape.ordered:
            add_bins("ascents", cb.eulerian_pmf(k))
            self.analytic["o.chi2_ascents"] = self.analytic.pop("ascents")
        # écarts : loi géométrique de paramètre p = k/N
        p = self.p
        g = np.arange(1, 400)
        geo = p * (1 - p) ** (g - 1)
        exp_gaps = n * k - N          # ordre de grandeur du nombre d'écarts
        cut = int(np.searchsorted(-(exp_gaps * geo), -5.0))  # premières classes avec attendu >= 5
        cut = max(cut, 5)
        self.gap_cut = cut
        self.gap_probs = np.append(geo[:cut - 1], (1 - p) ** (cut - 1))   # 1..cut-1, puis >= cut
        self.analytic["i.chi2_gaps"] = ("chi2", cut - 1)

        sp = cb.sum_pmf(N, k)
        cdf = np.cumsum(sp)
        self.sum_median = int(np.searchsorted(cdf, 0.5))

        self.analytic.update({
            "u.chi2_balls": ("chi2", N - 1), "u.chi2_comp": ("chi2", N - 1),
            "c.chi2_chance": ("chi2", 9), "o.chi2_comp_rank": ("chi2", k),
            "c.chi2_transition": ("chi2", 81), "c.ljungbox10": ("chi2", 10),
            "c.runs_parity": ("absz",), "i.runs_sum_median": ("absz",),
            "i.overlap_absz_lag1": ("absz",), "i.ljungbox_sum20": ("chi2", 20),
            "i.overlap_sumz2": ("chi2", self.overlap_lags),
        })
        if shape.ordered:
            self.analytic["o.chi2_pattern"] = ("chi2", factorial(k) - 1)
            for j in range(k):
                self.analytic[f"u.chi2_pos{j + 1}"] = ("chi2", N - 1)
            self.analytic["u.chi2_pos_sum"] = ("chi2", k * (N - 1))
        # combinaisons d'indices pour les sous-ensembles
        self.sub4 = list(combinations(range(k), 4))
        self.sub3 = list(combinations(range(k), 3))
        # corrections d'espérance des DFT (contrainte « pas de répétition » dans un tirage)
        h = np.arange(N)
        H1, H2 = np.meshgrid(h, h, indexing="ij")
        e2 = np.where(((H1 + H2) % N == 0) & ~((H1 == 0) & (H2 == 0)), -1.0 / (N - 1), 0.0)
        self.e2 = e2
        A, Bh, C = np.meshgrid(h, h, h, indexing="ij")
        d = lambda x: (x % N == 0)
        e3 = (-N * (d(A + Bh) & d(C)) - N * (d(A + C) & d(Bh)) - N * (d(Bh + C) & d(A))
              + 2 * d(A + Bh + C)).astype(float) / ((N - 1) * (N - 2))
        e3[0, 0, 0] = 0.0
        self.e3 = e3

    # ------------------------------------------------------------------
    def _chi2_binned(self, name: str, values: np.ndarray) -> float:
        bmap, probs = self.binmaps[name]
        obs = np.bincount(bmap[values], minlength=len(probs)).astype(float)
        exp = probs * len(values)
        return float(((obs - exp) ** 2 / exp).sum())

    def compute(self, ds: DrawSet) -> dict[str, float]:
        B = np.asarray(ds.balls, dtype=np.int64)
        n, k = B.shape
        out: dict[str, float] = {}
        rows = np.arange(n)
        X = np.zeros((n, N), dtype=np.int8)
        X[rows[:, None], B - 1] = 1
        Xf = X.astype(np.float32)
        counts = X.sum(0).astype(float)
        S = np.sort(B, axis=1) if ds.ordered else B
        E = n * k / N

        # ---------------- uniformité
        out["u.chi2_balls"] = (N - 1) / (N - k) * float(((counts - E) ** 2).sum() / E)
        out["u.maxz_balls"] = float(np.abs(counts - E).max() / np.sqrt(n * self.p * (1 - self.p)))
        out["e.shannon_balls"] = entropy_bits(counts)
        if ds.ordered:
            T = np.zeros((k, N))
            tot = 0.0
            for j in range(k):
                cj = np.bincount(B[:, j] - 1, minlength=N).astype(float)
                T[j] = cj
                chi = float(((cj - n / N) ** 2).sum() / (n / N))
                out[f"u.chi2_pos{j + 1}"] = chi
                tot += chi
            out["u.chi2_pos_sum"] = tot
            Ev = counts / k
            m = Ev > 0
            out["o.chi2_pos_hom"] = float((((T - Ev) ** 2)[:, m] / Ev[m]).sum())
        if ds.comp is not None:
            cc = np.bincount(ds.comp - 1, minlength=N).astype(float)
            out["u.chi2_comp"] = float(((cc - n / N) ** 2).sum() / (n / N))

        # ---------------- structure combinatoire
        out["s.chi2_sum"] = self._chi2_binned("sum", S.sum(1))
        out["s.chi2_odd"] = self._chi2_binned("odd", (S % 2).sum(1))
        out["s.chi2_low"] = self._chi2_binned("low", (S <= 24).sum(1))
        out["s.chi2_consec"] = self._chi2_binned("consec", (np.diff(S, axis=1) == 1).sum(1))
        out["s.chi2_range"] = self._chi2_binned("range", S[:, -1] - S[:, 0])
        out["s.chi2_min"] = self._chi2_binned("min", S[:, 0])
        dec = np.zeros((n, N // 10 + 1), dtype=bool)
        dec[rows[:, None], S // 10] = True
        out["s.chi2_decades"] = self._chi2_binned("decades", dec.sum(1))
        un = np.zeros((n, 10), dtype=bool)
        un[rows[:, None], S % 10] = True
        out["s.chi2_units"] = self._chi2_binned("units", un.sum(1))

        # ---------------- ordre de sortie
        if ds.ordered:
            pat = cb.lehmer_index(B)
            kf = factorial(k)
            pc = np.bincount(pat, minlength=kf).astype(float)
            out["o.chi2_pattern"] = float(((pc - n / kf) ** 2).sum() / (n / kf))
            out["o.chi2_ascents"] = self._chi2_binned("ascents", (np.diff(B, axis=1) > 0).sum(1))
            pos = np.tile(np.arange(k), n)
            out["o.corr_pos_value"] = float(abs(np.corrcoef(pos, B.ravel())[0, 1]))
            a = B[:, :-1].ravel() - 1
            b = B[:, 1:].ravel() - 1
            tab = np.bincount(a * N + b, minlength=N * N).reshape(N, N)
            out["o.mi_consec"] = mutual_info_bits(tab)
        if ds.comp is not None:
            rank = (B < ds.comp[:, None]).sum(1)
            rc = np.bincount(rank, minlength=k + 1).astype(float)
            out["o.chi2_comp_rank"] = float(((rc - n / (k + 1)) ** 2).sum() / (n / (k + 1)))

        # ---------------- numéro Chance
        if ds.chance is not None:
            Hc = np.asarray(ds.chance, dtype=np.int64)
            ch = np.bincount(Hc - 1, minlength=10).astype(float)
            out["c.chi2_chance"] = float(((ch - n / 10) ** 2).sum() / (n / 10))
            T10 = np.bincount((Hc[:-1] - 1) * 10 + (Hc[1:] - 1), minlength=100).reshape(10, 10)
            out["c.chi2_transition"] = chi2_indep(T10)
            out["c.ljungbox10"] = ljung_box(Hc, 10)
            out["c.runs_parity"] = abs(runs_z(Hc % 2))
            out["c.repeat_rate"] = float((Hc[1:] == Hc[:-1]).mean())
            OH = np.zeros((n, 10), dtype=np.float32)
            OH[rows, Hc - 1] = 1
            out["c.chi2_vs_balls"] = chi2_indep(OH.T @ Xf)
            F = np.fft.fft2(T10.astype(float))
            P = np.abs(F) ** 2 / (n - 1)
            P[0, 0] = 0
            out["l.dft2_chance"] = float(P.max())
            out["e.block2_chance"] = entropy_bits(T10.ravel())
            t3 = np.bincount(((Hc[:-2] - 1) * 10 + (Hc[1:-1] - 1)) * 10 + (Hc[2:] - 1), minlength=1000)
            out["e.block3_chance"] = entropy_bits(t3)
            cs = np.cumsum(OH - OH.mean(0), axis=0)
            pb = OH.mean(0)
            den = np.sqrt(n * pb * (1 - pb))
            # une valeur jamais (ou toujours) sortie a un CUSUM nul : elle est captée par c.chi2_chance
            out["t.cusum_chance_max"] = float(np.where(den > 0, np.abs(cs).max(0) / np.where(den > 0, den, 1), 0).max())

        # ---------------- indépendance entre tirages
        mu = k * k / N
        var = k * k * (N - k) ** 2 / (N * N * (N - 1))
        zs = []
        for lag in range(1, self.overlap_lags + 1):
            ov = (X[:-lag] & X[lag:]).sum(1)
            zs.append((ov.mean() - mu) / np.sqrt(var / (n - lag)))
            if lag == 1:
                out["i.overlap_chi2_lag1"] = self._chi2_binned("overlap", ov)
        out["i.overlap_absz_lag1"] = float(abs(zs[0]))
        out["i.overlap_sumz2"] = float(np.sum(np.square(zs)))
        Tt = Xf[:-1].T @ Xf[1:]
        out["i.chi2_transition"] = chi2_indep(Tt)
        Xc = X - X.mean(0)
        den = (Xc ** 2).sum(0)
        den[den == 0] = 1.0
        Q = np.zeros(N)
        for lag in range(1, self.lb_lags + 1):
            rho = (Xc[:-lag] * Xc[lag:]).sum(0) / den
            Q += rho * rho / (n - lag)
        Q *= n * (n + 2)
        out["i.lb_numbers_sum"] = float(Q.sum())
        out["i.lb_numbers_max"] = float(Q.max())
        n1 = counts
        n0 = n - n1
        R = 1 + (X[1:] != X[:-1]).sum(0)
        mu_r = 2 * n1 * n0 / n + 1
        var_r = 2 * n1 * n0 * (2 * n1 * n0 - n) / (n * n * (n - 1))
        var_r[var_r <= 0] = np.inf
        out["i.runs_numbers_sumz2"] = float((((R - mu_r) ** 2) / var_r).sum())
        nums, ts = np.nonzero(X.T)
        gaps = np.diff(ts)[np.diff(nums) == 0]
        gb = np.minimum(gaps, self.gap_cut) - 1
        go = np.bincount(gb, minlength=self.gap_cut).astype(float)
        ge = self.gap_probs * len(gaps)
        out["i.chi2_gaps"] = float(((go - ge) ** 2 / ge).sum())
        out["i.gap_max"] = float(gaps.max()) if len(gaps) else 0.0
        sums = S.sum(1)
        out["i.ljungbox_sum20"] = ljung_box(sums, 20)
        keep = sums != self.sum_median
        out["i.runs_sum_median"] = abs(runs_z((sums[keep] > self.sum_median).astype(int)))

        # ---------------- collisions
        masks = ((np.int64(1) << (S - 1).astype(np.int64))).sum(1)
        out["b.repeat_sets"] = float(pairs_equal(masks))
        if ds.chance is not None:
            out["b.repeat_sets_chance"] = float(pairs_equal(masks * 16 + np.asarray(ds.chance)))
        S0 = S - 1
        r4 = np.concatenate([cb.colex_rank(S0[:, list(c)]) for c in self.sub4])
        c4 = np.bincount(r4, minlength=comb(N, 4))
        out["b.coll4"] = float((c4 * (c4 - 1) // 2).sum())
        r3 = np.concatenate([cb.colex_rank(S0[:, list(c)]) for c in self.sub3])
        c3 = np.bincount(r3, minlength=comb(N, 3))
        out["b.coll3"] = float((c3 * (c3 - 1) // 2).sum())

        # ---------------- paires
        P2 = Xf.T @ Xf
        iu = np.triu_indices(N, 1)
        pcount = P2[iu].astype(float)
        q = k * (k - 1) / (N * (N - 1))
        Ep = n * q
        out["p.chi2_pairs"] = float(((pcount - Ep) ** 2 / Ep).sum())
        out["p.maxz_pairs"] = float(np.abs(pcount - Ep).max() / np.sqrt(n * q * (1 - q)))

        # ---------------- réseau / test spectral discret
        if ds.ordered:
            a = B[:, :-1].ravel() - 1
            b = B[:, 1:].ravel() - 1
            m2 = len(a)
            G2 = np.bincount(a * N + b, minlength=N * N).reshape(N, N).astype(float)
            F2 = np.fft.fft2(G2) - m2 * self.e2
            P2s = np.abs(F2) ** 2 / m2
            P2s[0, 0] = 0
            out["l.dft2_within"] = float(P2s.max())
            if k >= 3:
                x = B[:, :-2].ravel() - 1
                y = B[:, 1:-1].ravel() - 1
                z = B[:, 2:].ravel() - 1
                m3 = len(x)
                G3 = np.bincount((x * N + y) * N + z, minlength=N ** 3).reshape(N, N, N).astype(float)
                F3 = np.fft.fftn(G3) - m3 * self.e3
                P3 = np.abs(F3) ** 2 / m3
                P3[0, 0, 0] = 0
                out["l.dft3_within"] = float(P3.max())
            a = B[:-1, -1] - 1
            b = B[1:, 0] - 1
            Gc = np.bincount(a * N + b, minlength=N * N).reshape(N, N).astype(float)
            Fc = np.abs(np.fft.fft2(Gc)) ** 2 / len(a)
            Fc[0, 0] = 0
            out["l.dft2_cross"] = float(Fc.max())

        # ---------------- ruptures / stationnarité
        pb = counts / n
        cs = np.cumsum(X - pb, axis=0)
        den = np.sqrt(n * pb * (1 - pb))
        out["t.cusum_max"] = float(np.where(den > 0, np.abs(cs).max(0) / np.where(den > 0, den, 1), 0).max())
        rk = stats.rankdata(sums)
        U = 2 * np.cumsum(rk) - np.arange(1, n + 1) * (n + 1)
        out["t.pettitt_sum"] = float(np.abs(U[:-1]).max() / n ** 1.5)
        W = min(self.window, n)
        C = np.vstack([np.zeros((1, N)), np.cumsum(X, axis=0, dtype=np.int32)])
        cw = C[W:] - C[:-W]
        Ew = W * k / N
        chi_w = (N - 1) / (N - k) * ((cw - Ew) ** 2).sum(1) / Ew
        out["t.rolling_chi2_max"] = float(chi_w.max())
        return out

    # ------------------------------------------------------------------
    def analytic_p(self, name: str, value: float) -> float | None:
        spec = self.analytic.get(name)
        if spec is None:
            return None
        if spec[0] == "chi2":
            return float(stats.chi2.sf(value, spec[1]))
        if spec[0] == "absz":
            return float(2 * stats.norm.sf(abs(value)))
        return None


STRUCT = {"sum", "odd", "low", "consec", "range", "min", "decades", "units"}
