"""Phase 2 : analyse prédictive hors échantillon, stratégies de sélection de grilles et backtest chronologique.

Règle absolue : tout ce qui sert à choisir une grille pour le tirage t est calculé à partir des tirages d'indice < t.
Les tableaux de caractéristiques ont n + 1 lignes : la ligne t décrit l'information disponible juste avant le
tirage t ; la ligne n sert à préparer les prochains tirages.

Seuls les tirages principaux 5/49 + Chance (régimes R4 à R7, depuis le 06/10/2008) sont utilisés : les règles du
tirage principal y sont identiques, alors que l'ancien Loto 6/49 relève d'une autre loi.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import rankdata

from . import popularity as pop
from .config import PROCESSED

N, K = 49, 5
MU0 = K * K / N                                          # bons numéros attendus par grille sous H0 (25/49)
VAR0 = K * (K / N) * (1 - K / N) * (N - K) / (N - 1)     # variance hypergéométrique (≈ 0,420)
P_OVERLAP2 = float(stats.hypergeom(N, K, K).sf(1))       # P(au moins 2 numéros communs entre deux tirages)
SEED = 20261212
BURN_IN = 500        # tirages réservés à l'historique initial (fenêtre de 500 tirages)
BLOCK = 5            # les grilles sont émises par blocs de 5 tirages, comme dans le protocole prospectif
DETECT_WINDOW = 312  # fenêtre du détecteur de dépendance sérielle (2 ans)
DETECT_ALPHA = 0.01

PAIRS5 = np.array(list(combinations(range(5), 2)))
_COMB_CACHE: dict[int, np.ndarray] = {}


def _combs(m: int) -> np.ndarray:
    if m not in _COMB_CACHE:
        _COMB_CACHE[m] = np.array(list(combinations(range(m), 5)), dtype=np.int16)
    return _COMB_CACHE[m]


# ====================================================================== données
@dataclass
class History:
    meta: pd.DataFrame          # draw_uid, date, weekday, regime
    balls: np.ndarray           # (n, 5) numéros triés
    chance: np.ndarray          # (n,)
    X: np.ndarray               # (n, 49) indicatrices des numéros
    X2: np.ndarray              # (n, 49) indicatrices du 2nd tirage du même jour (R7), zéros sinon

    @property
    def n(self) -> int:
        return len(self.balls)

    def index_of(self, regime: str) -> int:
        return int(np.flatnonzero(self.meta.regime.to_numpy() == regime)[0])


def load_history() -> History:
    d = pd.read_csv(PROCESSED / "draws.csv")
    m = (d[(d.formula == "5/49+N") & (d.draw_kind == "principal")]
         .sort_values(["date", "seq"]).reset_index(drop=True))
    cols = [f"b{i}" for i in range(1, 6)]
    balls = np.sort(m[cols].to_numpy(int), axis=1)
    n = len(m)
    X = np.zeros((n, N), bool)
    X[np.arange(n)[:, None], balls - 1] = True
    sec = d[d.draw_kind == "second_2019"].drop_duplicates("date").set_index("date")
    X2 = np.zeros((n, N), bool)
    for t, dt in enumerate(m.date):
        if dt in sec.index:
            X2[t, sec.loc[dt, cols].to_numpy(int) - 1] = True
    return History(m[["draw_uid", "date", "weekday", "regime"]].copy(), balls, m.chance.to_numpy(int), X, X2)


# ====================================================================== caractéristiques (information < t)
class Features:
    def __init__(self, h: History):
        self.h = h
        n = h.n
        Xi = h.X.astype(np.int32)
        self.cum = np.zeros((n + 1, N), np.int32)
        self.cum[1:] = np.cumsum(Xi, 0)
        self.C1 = np.zeros((n, 10), np.int32)
        self.C1[np.arange(n), h.chance - 1] = 1
        self.ccum = np.zeros((n + 1, 10), np.int32)
        self.ccum[1:] = np.cumsum(self.C1, 0)
        self.gap = self._gaps(h.X)
        self.cgap = self._gaps(self.C1.astype(bool))
        self.pcum = np.zeros((n + 1, N, N), np.int32)      # co-occurrences dans un même tirage
        self.tcum = np.zeros((n + 1, N, N), np.int32)      # transitions j (tirage s-1) -> i (tirage s)
        self.qcum = np.zeros((n + 1, N, 10), np.int32)     # numéro i et Chance c dans un même tirage
        self.ctcum = np.zeros((n + 1, 10, 10), np.int32)   # transitions de la Chance
        for t in range(n):
            self.pcum[t + 1] = self.pcum[t] + np.outer(Xi[t], Xi[t])
            self.qcum[t + 1] = self.qcum[t] + np.outer(Xi[t], self.C1[t])
            if t >= 1:
                self.tcum[t + 1] = self.tcum[t] + np.outer(Xi[t - 1], Xi[t])
                self.ctcum[t + 1] = self.ctcum[t] + np.outer(self.C1[t - 1], self.C1[t])
            else:
                self.tcum[t + 1] = self.tcum[t]
                self.ctcum[t + 1] = self.ctcum[t]
        # numéros communs avec le tirage précédent (pour R5 et le détecteur)
        self.overlap = np.zeros(n, np.int32)
        self.overlap[1:] = (h.X[1:] & h.X[:-1]).sum(1)
        self._ew: dict[tuple, np.ndarray] = {}

    @staticmethod
    def _gaps(B: np.ndarray) -> np.ndarray:
        n, m = B.shape
        g = np.zeros((n + 1, m), np.int32)
        last = np.full(m, -1)
        for t in range(n + 1):
            g[t] = t - last
            if t < n:
                last[B[t]] = t
        return g

    def count(self, W: int | None = None, chance: bool = False) -> np.ndarray:
        c = self.ccum if chance else self.cum
        if W is None:
            return c.astype(float)
        idx = np.maximum(np.arange(self.h.n + 1) - W, 0)
        return (c - c[idx]).astype(float)

    def ewma(self, hl: float, chance: bool = False) -> np.ndarray:
        key = (hl, chance)
        if key not in self._ew:
            B = self.C1 if chance else self.h.X
            lam = 0.5 ** (1.0 / hl)
            e = np.zeros((self.h.n + 1, B.shape[1]))
            for t in range(self.h.n):
                e[t + 1] = lam * e[t] + B[t]
            self._ew[key] = e
        return self._ew[key]

    def pair_resid(self, t: int, W: int | None = None) -> np.ndarray:
        lo = 0 if W is None else max(t - W, 0)
        O = (self.pcum[t] - self.pcum[lo]).astype(float)
        E = max((t - lo) * K * (K - 1) / (N * (N - 1)), 1e-9)
        R = (O - E) / np.sqrt(E)
        np.fill_diagonal(R, 0.0)
        return R

    def trans_resid(self, t: int, W: int | None = None) -> np.ndarray:
        lo = 0 if W is None else max(t - W, 0)
        O = (self.tcum[t] - self.tcum[lo]).astype(float)
        E = max((t - max(lo, 1)) * (K / N) ** 2, 1e-9)
        return (O - E) / np.sqrt(E)

    def cross_resid(self, t: int, W: int | None = None) -> np.ndarray:
        lo = 0 if W is None else max(t - W, 0)
        O = (self.qcum[t] - self.qcum[lo]).astype(float)
        E = max((t - lo) * (K / N) * 0.1, 1e-9)
        return (O - E) / np.sqrt(E)

    def serial_detector(self, t: int) -> tuple[bool, float, int, int]:
        """Test binomial unilatéral de l'excès de paires de tirages consécutifs partageant >= 2 numéros."""
        lo = max(1, t - DETECT_WINDOW)
        m = t - lo
        if m < 52:
            return False, 1.0, 0, m
        x = int((self.overlap[lo:t] >= 2).sum())
        p = float(stats.binom.sf(x - 1, m, P_OVERLAP2))
        return p < DETECT_ALPHA, p, x, m


# ====================================================================== pouvoir prédictif des caractéristiques
def feature_matrices(F: Features) -> dict[str, np.ndarray]:
    """Caractéristiques par numéro, ligne t = information disponible avant le tirage t."""
    h = F.h
    n = h.n
    out: dict[str, np.ndarray] = {}
    for W in (50, 100, 250, 500):
        out[f"freq_{W}"] = F.count(W)
    out["freq_tout"] = F.count(None)
    for hl in (10, 50, 200):
        out[f"ewma_{hl}"] = F.ewma(hl)
    out["retard"] = F.gap.astype(float)
    lag1 = np.zeros((n + 1, N))
    lag1[1:] = h.X
    lag2 = np.zeros((n + 1, N))
    lag2[2:] = h.X[:-1]
    out["repetition_t-1"] = lag1
    out["repetition_t-2"] = lag2
    vois = np.zeros((n + 1, N))
    vois[1:, 1:] += h.X[:, :-1]
    vois[1:, :-1] += h.X[:, 1:]
    out["voisins_t-1"] = vois
    assoc = np.zeros((n + 1, N))
    trans = np.zeros((n + 1, N))
    for t in range(1, n + 1):
        last = h.X[t - 1]
        assoc[t] = F.pair_resid(t)[:, last].sum(1)
        trans[t] = F.trans_resid(t)[last].sum(0)
    out["association_t-1"] = assoc
    out["transition_t-1"] = trans
    # fréquence sur les 100 derniers tirages du même jour de la semaine que le tirage t
    wd = h.meta.weekday.to_numpy()
    same = np.zeros((n + 1, N))
    for t in range(1, n):
        idx = np.flatnonzero(wd[:t] == wd[t])[-100:]
        same[t] = h.X[idx].sum(0)
    out["meme_jour_100"] = same
    sec = np.zeros((n + 1, N))
    sec[1:] = h.X2
    out["second_tirage_t-1"] = sec
    return out


def chance_matrices(F: Features) -> dict[str, np.ndarray]:
    n = F.h.n
    out = {"chance_freq_50": F.count(50, chance=True), "chance_freq_250": F.count(250, chance=True),
           "chance_freq_tout": F.count(None, chance=True), "chance_ewma_50": F.ewma(50, chance=True),
           "chance_retard": F.cgap.astype(float)}
    lag = np.zeros((n + 1, 10))
    lag[1:] = F.C1
    out["chance_repetition"] = lag
    tr = np.zeros((n + 1, 10))
    for t in range(2, n + 1):
        lo = 0
        O = (F.ctcum[t] - F.ctcum[lo]).astype(float)
        E = max((t - 1) * 0.01, 1e-9)
        tr[t] = ((O - E) / np.sqrt(E))[F.h.chance[t - 1] - 1]
    out["chance_transition"] = tr
    return out


def ic_test(Fm: np.ndarray, B: np.ndarray, rows: np.ndarray, k: int) -> dict:
    """Coefficient d'information : rang centile moyen des numéros tirés dans le classement prédit.

    Sous H0 (tirage indépendant du passé), la somme des centiles des k numéros tirés est la somme d'un
    échantillon sans remise des 49 (ou 10) centiles de la ligne : moyenne et variance exactes.
    """
    m = Fm.shape[1]
    U = (rankdata(Fm[rows], axis=1) - 0.5) / m
    S = (U * B[rows]).sum(1)
    mu = k * U.mean(1)
    var = k * U.var(1) * (m - k) / (m - 1)
    ok = var > 0
    z = float((S[ok] - mu[ok]).sum() / np.sqrt(var[ok].sum())) if ok.any() else np.nan
    return dict(n_tirages=int(ok.sum()), centile_moyen=float((S[ok] / k).mean()) if ok.any() else np.nan,
                z=z, p=float(2 * stats.norm.sf(abs(z))) if np.isfinite(z) else np.nan)


def holm(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for r, i in enumerate(order):
        running = max(running, (len(p) - r) * p[i])
        adj[i] = min(1.0, running)
    return adj


def periods(h: History) -> dict[str, np.ndarray]:
    r5 = h.index_of("R5")
    reg = h.meta.regime.to_numpy()
    return {"apprentissage R4 (2012-2017)": np.arange(BURN_IN, r5),
            "test R5-R7 (2017-2026)": np.arange(r5, h.n),
            "R5 (2017-2019)": np.flatnonzero(reg == "R5"),
            "R6 (2019)": np.flatnonzero(reg == "R6"),
            "R7 (2019-2026)": np.flatnonzero(reg == "R7")}


def predictive_scan(F: Features) -> pd.DataFrame:
    h = F.h
    rows = []
    per = periods(h)
    C1 = F.C1.astype(bool)
    for name, Fm in feature_matrices(F).items():
        for pname, idx in per.items():
            if name == "second_tirage_t-1" and not pname.startswith(("R7", "test")):
                continue
            r = ic_test(Fm, h.X, idx, K)
            rows.append(dict(cible="numéros", caracteristique=name, periode=pname, **r))
    for name, Fm in chance_matrices(F).items():
        for pname, idx in per.items():
            r = ic_test(Fm, C1, idx, 1)
            rows.append(dict(cible="Chance", caracteristique=name, periode=pname, **r))
    df = pd.DataFrame(rows)
    df["p_holm"] = np.nan
    for (cible, pname), g in df.groupby(["cible", "periode"]):
        df.loc[g.index, "p_holm"] = holm(g.p.fillna(1).to_numpy())
    return df


def pair_scan(F: Features, n_null: int = 200, seed: int = SEED) -> pd.DataFrame:
    """Les associations historiques entre numéros prédisent-elles les paires du tirage suivant ?"""
    h = F.h
    rng = np.random.default_rng([seed, 7])
    rows = []
    for pname, idx in periods(h).items():
        num, var = 0.0, 0.0
        for t in idx:
            R = F.pair_resid(int(t))
            b = h.balls[t] - 1
            s = R[b[PAIRS5[:, 0]], b[PAIRS5[:, 1]]].sum()
            sims = np.argsort(rng.random((n_null, N)), axis=1)[:, :5]
            ss = R[sims[:, PAIRS5[:, 0]], sims[:, PAIRS5[:, 1]]].sum(1)
            num += s - ss.mean()
            var += ss.var()
        z = num / np.sqrt(var)
        rows.append(dict(periode=pname, n_tirages=len(idx), z=z, p=2 * stats.norm.sf(abs(z))))
    return pd.DataFrame(rows)


def structure_serial(h: History) -> pd.DataFrame:
    """Dépendance entre tirages successifs des structures de combinaison (somme, étendue, parité, ...)."""
    b = h.balls
    feats = {"somme": b.sum(1), "etendue": b[:, -1] - b[:, 0], "impairs": (b % 2).sum(1),
             "petits_1_24": (b <= 24).sum(1), "consecutifs": (np.diff(b, axis=1) == 1).sum(1),
             "dizaines_distinctes": np.array([len(set(r // 10)) for r in b]), "chance": h.chance}
    rows = []
    for pname, idx in periods(h).items():
        idx = idx[idx >= 1]
        for name, v in feats.items():
            x, y = v[idx - 1].astype(float), v[idx].astype(float)
            r = np.corrcoef(x, y)[0, 1]
            z = np.arctanh(r) * np.sqrt(len(idx) - 3)
            rows.append(dict(periode=pname, structure=name, n=len(idx), r_lag1=r, p=2 * stats.norm.sf(abs(z))))
    df = pd.DataFrame(rows)
    df["p_holm"] = np.nan
    for pname, g in df.groupby("periode"):
        df.loc[g.index, "p_holm"] = holm(g.p.to_numpy())
    return df


# ====================================================================== stratégies
@dataclass(frozen=True)
class Spec:
    code: str
    params: tuple = ()

    @property
    def label(self) -> str:
        if self.code == "A":
            return f"A demi-vie {self.params[0]} tirages"
        if self.code == "B":
            W, wg = self.params
            return f"B {'retard seul' if W == 0 else f'déficit sur {W} tirages'}{' + retard' if (wg and W) else ''}"
        if self.code == "C":
            W, ser = self.params
            return f"C associations {'depuis 2008' if W is None else f'sur {W} tirages'}{' + sentinelle' if ser else ''}"
        return self.code


GRID_A = [Spec("A", (hl,)) for hl in (25, 50, 100, 250)]
GRID_B = [Spec("B", p) for p in ((100, 0), (250, 0), (500, 0), (100, 1), (250, 1), (500, 1), (0, 1))]
GRID_C = [Spec("C", p) for p in ((500, True), (None, True))]   # la sentinelle sérielle fait partie de C


def _z(v: np.ndarray) -> np.ndarray:
    s = v.std()
    return (v - v.mean()) / s if s > 0 else np.zeros_like(v, dtype=float)


def _kbest_additive(score: np.ndarray, k: int, rng, m: int = 14, allowed: np.ndarray | None = None,
                    constraint=None) -> np.ndarray:
    s = score + 1e-9 * rng.standard_normal(len(score))
    if allowed is not None:
        s = np.where(allowed, s, -np.inf)
    top = np.argsort(-s)[:m]
    cmb = top[_combs(m)]
    if constraint is not None:
        cmb = cmb[constraint(np.sort(cmb + 1, axis=1))]
    tot = s[cmb].sum(1)
    best = cmb[np.argsort(-tot)[:k]]
    return np.sort(best + 1, axis=1)


def _kbest_pairs(R: np.ndarray, bonus: np.ndarray, k: int, rng, m: int = 20) -> np.ndarray:
    marg = R.sum(1) / (N - 1) + bonus + 1e-9 * rng.standard_normal(N)
    top = np.argsort(-marg)[:m]
    cmb = top[_combs(m)]
    obj = R[cmb[:, PAIRS5[:, 0]], cmb[:, PAIRS5[:, 1]]].sum(1) + bonus[cmb].sum(1)
    obj = obj + 1e-9 * rng.standard_normal(len(obj))
    best = cmb[np.argsort(-obj)[:k]]
    return np.sort(best + 1, axis=1)


def _kbest_unpopular(sc, k: int, rng, m: int = 22) -> np.ndarray:
    """E : les k combinaisons les moins jouées selon le score de popularité.

    Garde-fous : pas plus de 2 numéros de même finale (motif populaire mesuré dans les données) ; pas de suite
    de 3 numéros consécutifs ni de grille entière dans une même dizaine du bulletin (1-10, 11-20, ...) :
    précautions pour le partage du gros lot, ces motifs étant joués comme combinaisons complètes.
    """
    if sc is None:
        return np.sort(np.argsort(rng.random((k, N)), axis=1)[:, :5] + 1, axis=1)
    top = np.argsort(sc.per_number + 1e-12 * rng.standard_normal(N))[:m]
    cmb = np.sort(top[_combs(m)] + 1, axis=1)
    row = np.zeros((len(cmb), 5), int)
    np.add.at(row, (np.repeat(np.arange(len(cmb)), 5), ((cmb - 1) // 10).ravel()), 1)
    cmb = cmb[~pop.run3(cmb) & (pop.same_digit_max(cmb) <= 2) & (row.max(1) <= 4)]
    s = sc.score(cmb) + 1e-12 * rng.standard_normal(len(cmb))
    return cmb[np.argsort(s)[:k]]


def strategy_grids(spec: Spec, F: Features, t: int, rng, ctx: dict) -> tuple[np.ndarray, np.ndarray, dict]:
    """5 grilles (une par tirage du bloc) et les numéros Chance, à partir de l'information < t."""
    h = F.h
    info: dict = {}
    if spec.code == "A":
        hl = spec.params[0]
        s, c = F.ewma(hl)[t], F.ewma(hl, chance=True)[t]
        grids = _kbest_additive(s, BLOCK, rng)
        ch = int(np.argmax(c + 1e-9 * rng.standard_normal(10))) + 1
        info = dict(score=s, chance_score=c)
    elif spec.code == "B":
        W, wg = spec.params
        g, cg = F.gap[t].astype(float), F.cgap[t].astype(float)
        if W == 0:
            s, c = _z(g), _z(cg)
        else:
            s = -_z(F.count(W)[t]) + wg * _z(g)
            c = -_z(F.count(W, chance=True)[t]) + wg * _z(cg)
        grids = _kbest_additive(s, BLOCK, rng)
        ch = int(np.argmax(c + 1e-9 * rng.standard_normal(10))) + 1
        info = dict(score=s, chance_score=c)
    elif spec.code == "C":
        W, ser = spec.params
        R = F.pair_resid(t, W)
        grids = _kbest_pairs(R, np.zeros(N), BLOCK, rng)
        on, p, x, m = F.serial_detector(t)
        if ser and on and t >= 1:
            # dépendance de retard 1 seulement (R5) : la 1re grille du bloc reprend le dernier tirage connu
            grids[0] = h.balls[t - 1]
        Q = F.cross_resid(t, W)
        ch = int(np.argmax(Q[grids[0] - 1].sum(0) + 1e-9 * rng.standard_normal(10))) + 1
        info = dict(detecteur=(on, p, x, m), R=R)
    elif spec.code == "E":
        sc = ctx.get("pop")
        grids = _kbest_unpopular(sc, BLOCK, rng)
        if sc is not None and sc.chance_share is not None:
            ch = int(np.argmin(sc.chance_share + 1e-12 * rng.standard_normal(10))) + 1
        else:
            ch = int(rng.integers(1, 11))
        info = dict(scorer=sc)
    else:
        raise ValueError(spec.code)
    return grids, np.full(BLOCK, ch), info


def diversified_grids(others: list[np.ndarray], other_ch: list[np.ndarray], rng) -> tuple[np.ndarray, np.ndarray]:
    """D : pour chaque tirage du bloc, 5 numéros absents des autres grilles et des grilles D précédentes du bloc."""
    grids, chs = [], []
    used_d = np.zeros(N)
    used_dc = np.zeros(10)
    for k in range(BLOCK):
        cover = np.zeros(N)
        for g in others:
            cover[g[k] - 1] += 1
        key = cover * 100 + used_d + rng.random(N) * 0.01
        pick = np.sort(np.argsort(key)[:5]) + 1
        used_d[pick - 1] += 1
        grids.append(pick)
        cc = np.zeros(10)
        for c in other_ch:
            cc[c[k] - 1] += 1
        ck = int(np.argmin(cc * 100 + used_dc + rng.random(10) * 0.01)) + 1
        used_dc[ck - 1] += 1
        chs.append(ck)
    return np.array(grids), np.array(chs)


def control_grid(date_iso: str) -> tuple[np.ndarray, int]:
    """Grille témoin uniforme, reproductible : graine = SHA-256 de la date du tirage."""
    seed = int.from_bytes(hashlib.sha256(f"lotoforensics-temoin-{date_iso}".encode()).digest()[:8], "big")
    rng = np.random.default_rng(seed)
    return np.sort(rng.choice(np.arange(1, N + 1), 5, replace=False)), int(rng.integers(1, 11))


# ====================================================================== backtest
def rank_of(k: np.ndarray, chit: np.ndarray, regime: str) -> np.ndarray:
    k = np.asarray(k)
    chit = np.asarray(chit, bool)
    r = np.zeros(k.shape, int)
    if regime == "R4":
        r[(k == 5) & chit] = 1
        r[(k == 5) & ~chit] = 2
        r[k == 4] = 3
        r[k == 3] = 4
        r[k == 2] = 5
        r[(k <= 1) & chit] = 6
        return r
    for kk, base in ((5, 1), (4, 3), (3, 5), (2, 7)):
        r[(k == kk) & chit] = base
        r[(k == kk) & ~chit] = base + 1
    r[(k <= 1) & chit] = 9
    return r


def payout_lookup(h: History, pay: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Rapports officiels (n, 10) par rang (colonne 0 inutilisée) et mise par tirage."""
    P = np.full((h.n, 10), np.nan)
    for j in range(1, 10):
        col = f"rang{j}"
        if col in pay.columns:
            P[:, j] = pay[col].reindex(h.meta.draw_uid).to_numpy()
    stake = np.where(h.meta.regime.to_numpy() == "R4", 2.0, 2.2)
    return P, stake


def score_grid(g: np.ndarray, ch: int, h: History, t: int) -> tuple[int, bool]:
    return int(h.X[t, g - 1].sum()), bool(ch == h.chance[t])


@dataclass
class Backtest:
    results: pd.DataFrame       # une ligne par (stratégie, tirage)
    chosen: dict                # paramètres retenus sur la période d'apprentissage
    training: pd.DataFrame      # performance de chaque jeu de paramètres en apprentissage et en test


def _block_ctx(h: History, pdat, t0: int) -> dict:
    return dict(pop=pop.fit_scorer(h, pdat, t0))


def evaluate_specs(F: Features, specs: list[Spec], origins: range, seed: int = SEED) -> pd.DataFrame:
    h = F.h
    rows = []
    for t0 in origins:
        for sp in specs:
            rng = np.random.default_rng([seed, t0, ord(sp.code)])
            grids, chs, _ = strategy_grids(sp, F, t0, rng, {})
            for k in range(BLOCK):
                t = t0 + k
                if t >= h.n:
                    break
                m, c = score_grid(grids[k], chs[k], h, t)
                rows.append(dict(spec=sp.label, code=sp.code, t=t, matches=m, chance_hit=c))
    return pd.DataFrame(rows)


def run_backtest(F: Features, pdat, seed: int = SEED) -> Backtest:
    h = F.h
    r5 = h.index_of("R5")
    train_orig = range(BURN_IN, r5 - BLOCK + 1, BLOCK)
    test_orig = range(r5, h.n, BLOCK)
    allspecs = GRID_A + GRID_B + GRID_C
    tr = evaluate_specs(F, allspecs, train_orig, seed)
    te = evaluate_specs(F, allspecs, test_orig, seed)
    summ = []
    for lab, g in tr.groupby("spec"):
        gt = te[te.spec == lab]
        summ.append(dict(spec=lab, code=g.code.iat[0], M_apprentissage=g.matches.mean(), n_apprentissage=len(g),
                         M_test=gt.matches.mean(), n_test=len(gt)))
    training = pd.DataFrame(summ)
    chosen = {}
    for code in ("A", "B", "C"):
        q = training[training.code == code]
        lab = q.sort_values(["M_apprentissage", "spec"], ascending=[False, True]).spec.iat[0]
        chosen[code] = next(s for s in allspecs if s.label == lab)

    P, stake = payout_lookup(h, pdat.pay)
    reg = h.meta.regime.to_numpy()
    rows = []
    for t0 in list(train_orig) + list(test_orig):
        ctx = _block_ctx(h, pdat, t0)
        out = {}
        for code in ("A", "B", "C"):
            rng = np.random.default_rng([seed, t0, ord(code)])
            out[code] = strategy_grids(chosen[code], F, t0, rng, ctx)[:2]
        rng = np.random.default_rng([seed, t0, ord("E")])
        out["E"] = strategy_grids(Spec("E"), F, t0, rng, ctx)[:2]
        rng = np.random.default_rng([seed, t0, ord("D")])
        out["D"] = diversified_grids([out[c][0] for c in "ABCE"], [out[c][1] for c in "ABCE"], rng)
        for k in range(BLOCK):
            t = t0 + k
            if t >= h.n:
                break
            g_t, c_t = control_grid(h.meta.date.iat[t])
            out_t = {c: (out[c][0][k], int(out[c][1][k])) for c in "ABCDE"}
            out_t["T"] = (g_t, c_t)
            for code, (g, c) in out_t.items():
                m, chit = score_grid(g, c, h, t)
                rk = int(rank_of(np.array([m]), np.array([chit]), reg[t])[0])
                gain = P[t, rk] if rk > 0 else 0.0
                rows.append(dict(code=code, t=t, regime=reg[t], periode="test" if t0 >= r5 else "apprentissage",
                                 grid="-".join(map(str, g)), chance=c, matches=m, chance_hit=chit, rang=rk,
                                 gain=float(gain) if np.isfinite(gain) else np.nan, mise=stake[t]))
    return Backtest(pd.DataFrame(rows), chosen, training)


def random_portfolios(h: History, pay: pd.DataFrame, rows: np.ndarray, n_port: int = 10000, seed: int = SEED,
                      exclude_top: bool = True) -> dict:
    """Portefeuilles aléatoires simulés (une grille uniforme par tirage) évalués sur les vrais tirages et rapports."""
    rng = np.random.default_rng([seed, 99])
    P, stake = payout_lookup(h, pay)
    reg = h.meta.regime.to_numpy()
    tot_m = np.zeros(n_port)
    tot_g = np.zeros(n_port)
    for t in rows:
        m = rng.hypergeometric(K, N - K, K, size=n_port)
        c = rng.random(n_port) < 0.1
        rk = rank_of(m, c, reg[t])
        pay_t = np.nan_to_num(P[t].copy())
        if exclude_top:
            pay_t[1] = pay_t[2] = 0.0
        pay_t[0] = 0.0
        tot_m += m
        tot_g += pay_t[rk]
    return dict(M=tot_m / len(rows), gain=tot_g / len(rows))


def summarize(bt: Backtest, h: History, pay: pd.DataFrame, periode: str = "test", n_port: int = 10000,
              seed: int = SEED) -> pd.DataFrame:
    r = bt.results[bt.results.periode == periode]
    rows_t = np.sort(r.t.unique())
    rp = random_portfolios(h, pay, rows_t, n_port, seed)
    out = []
    for code, g in r.groupby("code"):
        n = len(g)
        M = g.matches.mean()
        z = (g.matches.sum() - n * MU0) / np.sqrt(n * VAR0)
        ch = g.chance_hit.mean()
        zc = (g.chance_hit.sum() - 0.1 * n) / np.sqrt(n * 0.09)
        gain = g.gain.where(~g.rang.isin([1, 2]), 0.0).mean()
        out.append(dict(code=code, n_grilles=n, M=M, ecart_relatif=M / MU0 - 1, z=z, p_unilateral=stats.norm.sf(z),
                        centile_aleatoire=float((rp["M"] < M).mean() + 0.5 * (rp["M"] == M).mean()),
                        chance=ch, z_chance=zc, ge2=(g.matches >= 2).mean(), ge3=(g.matches >= 3).mean(),
                        gain_par_grille=gain, rendement=gain / g.mise.mean(),
                        centile_gain=float((rp["gain"] < gain).mean()),
                        rangs_1_2=int(g.rang.isin([1, 2]).sum())))
    df = pd.DataFrame(out)
    main = df.code.isin(list("ABCDE"))
    df["p_holm"] = np.nan
    df.loc[main, "p_holm"] = holm(df.loc[main, "p_unilateral"].to_numpy())
    df.attrs["random"] = rp
    return df


VARIABLE_RANKS = {"R4": (3, 4, 5), "R7": (3, 4, 5, 6, 7, 8)}


def payout_ratio_test(bt: Backtest, h: History, pay: pd.DataFrame, periode: str) -> pd.DataFrame:
    """Rapport obtenu quand la grille gagne, comparé au rapport moyen du même rang (échelle log).

    Pour une grille uniforme, le tirage gagnant est quelconque : l'écart log moyen vaut 0. Une grille peu jouée
    gagne les tirages où les gagnants sont moins nombreux : écart positif attendu. Seuls les rangs à rapport
    variable (pari mutuel) comptent : R4 rangs 3 à 5, R7 rangs 3 à 8.
    """
    P, _ = payout_lookup(h, pay)
    reg = h.meta.regime.to_numpy()
    r = bt.results[bt.results.periode == periode]
    ref = {}
    for rg, ranks in VARIABLE_RANKS.items():
        idx = np.flatnonzero(reg == rg)
        for k in ranks:
            lp = np.log(P[idx, k][np.isfinite(P[idx, k]) & (P[idx, k] > 0)])
            ref[(rg, k)] = (lp.mean(), lp.var())
    out = []
    for code, g in r.groupby("code"):
        num, var, n = 0.0, 0.0, 0
        for row in g.itertuples():
            key = (row.regime, row.rang)
            if key in ref and row.gain > 0:
                m, v = ref[key]
                num += np.log(row.gain) - m
                var += v
                n += 1
        z = num / np.sqrt(var) if var > 0 else np.nan
        out.append(dict(code=code, gains_rapport_variable=n, ecart_log_moyen=num / n if n else np.nan,
                        multiplicateur_moyen=float(np.exp(num / n)) if n else np.nan, z=z,
                        p_unilateral=float(stats.norm.sf(z)) if np.isfinite(z) else np.nan))
    return pd.DataFrame(out)


# ====================================================================== R5 : dépendance sérielle
def r5_analysis(F: Features) -> tuple[pd.DataFrame, pd.DataFrame]:
    h = F.h
    reg = h.meta.regime.to_numpy()
    rows = []
    for name in ("R4", "R5", "R6", "R7"):
        idx = np.flatnonzero(reg == name)
        idx = idx[idx >= 1]
        ov = F.overlap[idx]
        z = (ov.sum() - len(idx) * MU0) / np.sqrt(len(idx) * VAR0)
        x2 = int((ov >= 2).sum())
        rows.append(dict(regime=name, n=len(idx), recouvrement_moyen=ov.mean(), attendu=MU0,
                         ecart_relatif=ov.mean() / MU0 - 1, z=z, p=2 * stats.norm.sf(abs(z)),
                         paires_ge2=x2, attendu_ge2=len(idx) * P_OVERLAP2,
                         p_ge2=float(stats.binom.sf(x2 - 1, len(idx), P_OVERLAP2))))
    det = []
    for t in range(BURN_IN, h.n + 1):
        on, p, x, m = F.serial_detector(t)
        det.append(dict(t=t, date=h.meta.date.iat[min(t, h.n - 1)], actif=on, p=p, x=x, m=m,
                        recouvrement=F.overlap[t] if t < h.n else np.nan,
                        regime=reg[min(t, h.n - 1)]))
    return pd.DataFrame(rows), pd.DataFrame(det)


# ====================================================================== puissance et e-processus
def mde(n_draws: np.ndarray, grids_per_draw: int = 1, n_strat: int = 5, alpha: float = 0.05,
        power: float = 0.8) -> np.ndarray:
    """Écart minimal détectable sur le nombre moyen de bons numéros par grille (test unilatéral, Bonferroni)."""
    za = stats.norm.isf(alpha / n_strat)
    zb = stats.norm.isf(1 - power)
    return (za + zb) * np.sqrt(VAR0 / (np.asarray(n_draws) * grids_per_draw))


def draws_needed(rel_edge: float, grids_per_draw: int = 1, n_strat: int = 5, alpha: float = 0.05,
                 power: float = 0.8) -> float:
    za = stats.norm.isf(alpha / n_strat)
    zb = stats.norm.isf(1 - power)
    return float(((za + zb) ** 2) * VAR0 / ((rel_edge * MU0) ** 2 * grids_per_draw))


E_LAMBDA = 0.1   # mise du e-processus (optimale pour un avantage d'environ +10 %)


def e_process(matches: np.ndarray, lam: float = E_LAMBDA) -> np.ndarray:
    """E-processus de pari E_t = prod(1 + lam (X - 25/49)) : valide à tout instant (inégalité de Ville)."""
    return np.cumprod(1 + lam * (np.asarray(matches, float) - MU0))


def e_growth(rel_edge: float, lam: float = E_LAMBDA) -> float:
    d = rel_edge * MU0
    return lam * d - lam ** 2 * (VAR0 + d * d) / 2


# ====================================================================== probabilités des rangs (règles R7)
def rank_probabilities() -> pd.DataFrame:
    hg = stats.hypergeom(N, K, K)
    rows = []
    for k in range(6):
        pk = hg.pmf(k)
        rows.append(dict(bons=k, avec_chance=pk * 0.1, sans_chance=pk * 0.9))
    return pd.DataFrame(rows)
