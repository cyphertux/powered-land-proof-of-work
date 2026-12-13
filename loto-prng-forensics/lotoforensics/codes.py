"""Séries produites par ordinateur : codes gagnants (depuis 2017) et Joker / Joker+.

Ce sont, d'après les règlements, les seules séries publiées où un générateur
informatique intervient (attribution et tirage électronique des codes ; Joker+
tiré « par un moyen électronique », vraisemblablement depuis 2020). Le Joker de
1999-2006 était tiré avec 7 appareils de 10 boules (un chiffre par appareil).

Codes (règlement 2017, à vérifier à la source) :
  * attribution AU HASARD pour les prises de jeu <= 10 codes : plage
    A 0000 0000 - V 8214 7230 ;
  * attribution SÉQUENTIELLE au-delà : plage V 8214 7231 - Z 9999 9999 ;
  * tirage électronique de 10 codes parmi les codes attribués pour le tirage.
Sous ces règles, un code tiré dans la plage aléatoire est uniforme sur cette
plage si l'attribution l'est (le tirage ne fait que choisir parmi les codes
attribués). Les tests portent donc sur la composition « attribution + tirage ».
"""
from __future__ import annotations

from math import comb, factorial

import numpy as np
import pandas as pd
from scipy import stats

from . import bitstream as bs
from .battery import chi2_indep
from .montecarlo import holm

RANDOM_MAX = 21 * 10 ** 8 + 82147230      # V 8214 7230
RANDOM_SIZE = RANDOM_MAX + 1
SEQ_START = RANDOM_MAX + 1                # V 8214 7231
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def code_index(letter: str, digits: str) -> int:
    return LETTERS.index(letter) * 10 ** 8 + int(digits)


def _chi2_uniform(counts: np.ndarray, probs: np.ndarray | None = None) -> tuple[float, int, float]:
    counts = np.asarray(counts, float)
    n = counts.sum()
    probs = np.full(len(counts), 1 / len(counts)) if probs is None else np.asarray(probs, float) / np.sum(probs)
    e = n * probs
    chi = float(((counts - e) ** 2 / e).sum())
    df = len(counts) - 1
    return chi, df, float(stats.chi2.sf(chi, df))


def _luhn_digit(d7: str) -> int:
    tot = 0
    for i, ch in enumerate(reversed(d7)):
        x = int(ch)
        if i % 2 == 0:
            x *= 2
            if x > 9:
                x -= 9
        tot += x
    return (10 - tot % 10) % 10


CHECK_DIGIT_RULES = {
    "luhn": _luhn_digit,
    "somme_mod10": lambda d: sum(map(int, d)) % 10,
    "complement_somme_mod10": lambda d: (10 - sum(map(int, d)) % 10) % 10,
    "ponderee_2a8_mod11_mod10": lambda d: (sum(int(c) * w for c, w in zip(d, range(8, 1, -1))) % 11) % 10,
    "ponderee_1a7_mod10": lambda d: sum(int(c) * w for c, w in zip(d, range(1, 8))) % 10,
}


# ====================================================================== codes
def prepare_codes(codes: pd.DataFrame) -> pd.DataFrame:
    c = codes.copy()
    c["digits"] = c["digits"].astype(str).str.zfill(8)
    c["idx"] = [code_index(lt, dg) for lt, dg in zip(c.letter, c.digits)]
    c["plage"] = np.where(c.idx <= RANDOM_MAX, "aleatoire", "sequentielle")
    return c.sort_values(["date", "code_index"]).reset_index(drop=True)


def sequential_epochs(seq: pd.DataFrame, drop: int = 30_000_000) -> list[dict]:
    """Découpe la plage séquentielle en époques (remise à zéro du compteur)."""
    s = seq.sort_values(["date", "code_index"]).reset_index(drop=True)
    run_max, starts = -1, [0]
    for i, v in enumerate(s.idx):
        if run_max >= 0 and v < run_max - drop:
            starts.append(i)
            run_max = v
        run_max = max(run_max, v)
    starts.append(len(s))
    epochs = []
    for a, b in zip(starts[:-1], starts[1:]):
        e = s.iloc[a:b]
        days = (pd.to_datetime(e.date) - pd.to_datetime(e.date.iloc[0])).dt.days.to_numpy()
        rel = (e.idx - SEQ_START).to_numpy(float)
        fit = stats.linregress(days, rel) if len(e) > 2 else None
        epochs.append(dict(
            debut=e.date.iloc[0], fin=e.date.iloc[-1], n=len(e),
            premier_code=e.code.iloc[0], dernier_code=e.code.iloc[-1],
            codes_par_jour=float(fit.slope) if fit else np.nan,
            ordonnee_origine=float(fit.intercept) if fit else np.nan,
            r2=float(fit.rvalue ** 2) if fit else np.nan,
            spearman=float(stats.spearmanr(days, rel).statistic) if len(e) > 2 else np.nan,
            dernier_avant=s.iloc[a - 1].date if a > 0 else None,
            code_dernier_avant=s.iloc[a - 1].code if a > 0 else None))
    return epochs


def analyse_codes(codes: pd.DataFrame) -> dict:
    c = prepare_codes(codes)
    rnd = c[c.plage == "aleatoire"]
    seq = c[c.plage == "sequentielle"]
    out: dict = dict(n_codes=len(c), n_tirages=int(c.draw_uid.nunique()),
                     codes_par_tirage=c.groupby("draw_uid").size().value_counts().to_dict(),
                     n_aleatoire=len(rnd), n_sequentielle=len(seq),
                     part_sequentielle_par_annee=c.groupby(c.date.str[:4]).plage.apply(
                         lambda s: float((s == "sequentielle").mean())).to_dict(),
                     lettres=c.letter.value_counts().sort_index().to_dict())
    tests = []

    def add(name, label, stat, df, p, note=""):
        tests.append(dict(test=name, description=label, statistique=stat, ddl=df, p=p, note=note))

    # --- lettres de la plage aléatoire (V partielle : 82 147 231 codes)
    letters = list(LETTERS[:22])
    cnt = rnd.letter.value_counts().reindex(letters, fill_value=0).to_numpy()
    w = np.ones(22)
    w[21] = 82147231 / 10 ** 8
    chi, df, p = _chi2_uniform(cnt, w)
    add("lettres", "χ² d'uniformité des lettres A–V (V pondérée par sa part de plage)", chi, df, p)
    out["lettres_attendu"] = dict(zip(letters, np.round(len(rnd) * w / w.sum(), 1).tolist()))

    # --- uniformité globale de l'index sur la plage aléatoire
    u = rnd.idx.to_numpy(float) / RANDOM_SIZE
    ks = stats.kstest(u, "uniform")
    add("ks_index", "Kolmogorov-Smirnov de l'index du code sur la plage aléatoire", float(ks.statistic), None,
        float(ks.pvalue))

    # --- chiffres par position (lettres A–U : les 10^8 valeurs sont permises)
    au = rnd[rnd.letter != "V"]
    D = np.array([[int(ch) for ch in d] for d in au.digits])
    chis = []
    for pos in range(8):
        chi, df, p = _chi2_uniform(np.bincount(D[:, pos], minlength=10))
        chis.append(chi)
        add(f"chiffre_pos{pos + 1}", f"χ² d'uniformité du chiffre en position {pos + 1} (codes A–U)", chi, df, p)
    add("chiffres_somme", "somme des 8 χ² de position (codes A–U)", float(sum(chis)), 72,
        float(stats.chi2.sf(sum(chis), 72)))
    pair_chi = 0.0
    for pos in range(7):
        T = np.zeros((10, 10))
        np.add.at(T, (D[:, pos], D[:, pos + 1]), 1)
        pair_chi += chi2_indep(T)
    add("chiffres_paires", "indépendance des chiffres adjacents (7 tables 10x10)", pair_chi, 7 * 81,
        float(stats.chi2.sf(pair_chi, 7 * 81)))

    # --- chiffre de contrôle ?
    rates = {}
    for name, fn in CHECK_DIGIT_RULES.items():
        hit = int(sum(fn(d[:7]) == int(d[7]) for d in au.digits))
        rates[name] = hit / len(au)
        add(f"controle_{name}", f"dernier chiffre = clé « {name} » des 7 premiers (attendu 10 %)", hit / len(au),
            None, float(min(1.0, 2 * min(stats.binom.cdf(hit, len(au), 0.1), stats.binom.sf(hit - 1, len(au), 0.1)))))
    out["taux_chiffre_controle"] = rates

    # --- résidus modulo m (faiblesses de bits de poids faible d'un LCG)
    for m in (2, 3, 4, 5, 7, 8, 16, 32, 64, 128, 256, 1000):
        chi, df, p = _chi2_uniform(np.bincount(rnd.idx.to_numpy() % m, minlength=m))
        add(f"modulo_{m}", f"χ² d'uniformité de l'index modulo {m}", chi, df, p)

    # --- ordre de publication à l'intérieur d'un tirage
    taus = []
    for _, g in c.groupby("draw_uid"):
        if len(g) >= 3:
            taus.append(stats.kendalltau(g.code_index, g.idx).statistic)
    taus = np.array(taus)
    var_tau = 2 * (2 * 10 + 5) / (9 * 10 * 9)
    z = taus.mean() / np.sqrt(var_tau / len(taus))
    add("ordre_publication", "tau de Kendall moyen entre rang de publication et valeur du code", float(taus.mean()),
        None, float(2 * stats.norm.sf(abs(z))), f"z = {z:.2f}")
    sorted_draws = int(sum((np.diff(g.idx.to_numpy()) > 0).all() for _, g in c.groupby("draw_uid")))
    out["tirages_publies_tries"] = sorted_draws

    # --- corrélation sérielle des codes successifs (plage aléatoire, ordre publié)
    r = stats.pearsonr(u[:-1], u[1:])
    add("serie_lag1", "corrélation entre codes successifs (plage aléatoire)", float(r.statistic), None,
        float(r.pvalue))

    # --- collisions
    dup_all = int(c.duplicated("code").sum())
    within = int(c.duplicated(["draw_uid", "code"]).sum())
    lam = comb(len(rnd), 2) / RANDOM_SIZE
    dup_rnd = int(rnd.duplicated("code").sum())
    add("collisions", "codes identiques tirés à deux dates (plage aléatoire)", dup_rnd, None,
        float(stats.poisson.sf(dup_rnd - 1, lam)) if dup_rnd else 1.0, f"attendu Poisson {lam:.3f}")
    out["doublons_tous"] = dup_all
    out["doublons_meme_tirage"] = within

    # --- flux binaire NIST sur les codes de la plage aléatoire
    bits, b, acc = bs.to_bits(rnd.idx.to_numpy(dtype=object), RANDOM_SIZE)
    nist = bs.nist_battery(bits)
    for k, v in nist.items():
        add(f"nist_{k}", f"NIST SP 800-22 : {k}", None, None, v, f"{len(bits)} bits")
    out["bits"] = dict(n_bits=len(bits), bits_par_code=b, acceptation=acc)

    t = pd.DataFrame(tests)
    t["p_holm"] = holm(t.p.to_numpy())
    out["tests"] = t
    out["epoques_sequentielles"] = sequential_epochs(seq)
    out["codes"] = c
    return out


# ====================================================================== Joker
JOKER_PERIODS = [
    ("J1_Joker_1999_2006", "Joker, 7 appareils à 10 boules (1999-2006)", "1999-01-01", "2006-03-27"),
    ("J2_JokerPlus_2006_2020", "Joker+, avant le passage présumé à l'électronique (2006-2020)", "2006-03-28",
     "2020-04-19"),
    ("J3_JokerPlus_2020_2026", "Joker+ / Numéro 7, électronique présumé (2020-2026)", "2020-04-20", "2099-12-31"),
]
JOKER_SPLIT = "2020-04-20"   # passage du Keno à l'électronique ; date Joker+ inconnue (hypothèse)


def stirling2(n: int, k: int) -> int:
    return sum((-1) ** i * comb(k, i) * (k - i) ** n for i in range(k + 1)) // factorial(k)


def distinct_digits_pmf(n_digits: int = 7, base: int = 10) -> np.ndarray:
    return np.array([stirling2(n_digits, d) * factorial(base) // factorial(base - d) / base ** n_digits
                     if d >= 1 else 0.0 for d in range(n_digits + 1)])


def _digits(series: pd.Series) -> np.ndarray:
    return np.array([[int(ch) for ch in s] for s in series.astype(str).str.zfill(7)])


def joker_tests(D: np.ndarray, values: np.ndarray) -> list[dict]:
    n = len(D)
    rows = []

    def add(name, label, stat, df, p, note=""):
        rows.append(dict(test=name, description=label, statistique=stat, ddl=df, p=p, note=note))

    chis = []
    for pos in range(7):
        chi, df, p = _chi2_uniform(np.bincount(D[:, pos], minlength=10))
        chis.append(chi)
        add(f"pos{pos + 1}", f"χ² du chiffre en position {pos + 1}", chi, df, p)
    add("positions_somme", "somme des 7 χ² de position", float(sum(chis)), 63, float(stats.chi2.sf(sum(chis), 63)))
    # chiffres distincts : 7 urnes indépendantes => loi de Stirling ; une urne unique sans remise => 7 distincts
    pmf = distinct_digits_pmf()
    nd = np.array([len(set(r)) for r in D])
    obs = np.bincount(nd, minlength=8)
    e = pmf * n
    keep = e >= 5
    o2 = np.append(obs[keep], obs[~keep].sum())
    e2 = np.append(e[keep], e[~keep].sum())
    chi = float(((o2 - e2) ** 2 / e2).sum())
    add("chiffres_distincts", "loi du nombre de chiffres distincts (7 chiffres indépendants)", chi, len(o2) - 1,
        float(stats.chi2.sf(chi, len(o2) - 1)), f"moyenne {nd.mean():.3f} vs {np.dot(np.arange(8), pmf):.3f}")
    pc = 0.0
    for pos in range(6):
        T = np.zeros((10, 10))
        np.add.at(T, (D[:, pos], D[:, pos + 1]), 1)
        pc += chi2_indep(T)
    add("paires_adjacentes", "indépendance des positions adjacentes (6 tables 10x10)", pc, 6 * 81,
        float(stats.chi2.sf(pc, 6 * 81)))
    tc = 0.0
    for pos in range(7):
        T = np.zeros((10, 10))
        np.add.at(T, (D[:-1, pos], D[1:, pos]), 1)
        tc += chi2_indep(T)
    add("transitions", "transitions chiffre(t) -> chiffre(t+1) par position (7 tables)", tc, 7 * 81,
        float(stats.chi2.sf(tc, 7 * 81)))
    same = (D[1:] == D[:-1]).sum(1)
    z = (same.mean() - 0.7) / np.sqrt(7 * 0.1 * 0.9 / len(same))
    add("recouvrement_lag1", "positions identiques avec le tirage précédent (attendu 0,7)", float(same.mean()), None,
        float(2 * stats.norm.sf(abs(z))), f"z = {z:.2f}")
    ks = stats.kstest((values + 0.5) / 10 ** 7, "uniform")
    add("ks_valeur", "Kolmogorov-Smirnov du nombre Joker sur [0, 10^7)", float(ks.statistic), None, float(ks.pvalue))
    dup = int(pd.Series(values).duplicated().sum())
    lam = comb(n, 2) / 10 ** 7
    add("collisions", "numéros Joker identiques à deux dates", dup, None,
        float(stats.poisson.sf(dup - 1, lam)) if dup else 1.0, f"attendu Poisson {lam:.2f}")
    bits, b, acc = bs.to_bits(values.astype(object), 10 ** 7)
    nist = bs.nist_battery(bits)
    for k, v in nist.items():
        add(f"nist_{k}", f"NIST SP 800-22 : {k}", None, None, v, f"{len(bits)} bits")
    return rows


def change_point_scan(D: np.ndarray, n_perm: int, seed: int, margin: int = 100, step: int = 5) -> dict:
    """Rupture de la loi (position, chiffre) : max sur t du χ² d'homogénéité avant/après t.

    Loi nulle par permutation de l'ordre des tirages (échangeables sous H0).
    """
    n = len(D)
    X = np.zeros((n, 70))
    X[np.arange(n)[:, None], np.arange(7) * 10 + D] = 1
    ts = np.arange(margin, n - margin, step)

    def scan(Xp):
        C = np.vstack([np.zeros(70), np.cumsum(Xp, 0)])
        tot = C[-1]
        q = tot / n
        A = C[ts]
        B = tot - A
        tt = ts[:, None].astype(float)
        EA = tt * q
        EB = (n - tt) * q
        with np.errstate(divide="ignore", invalid="ignore"):
            chi = np.where(q > 0, (A - EA) ** 2 / EA + (B - EB) ** 2 / EB, 0).sum(1)
        return chi

    obs = scan(X)
    rng = np.random.default_rng(seed)
    sims = np.array([scan(X[rng.permutation(n)]).max() for _ in range(n_perm)])
    i = int(obs.argmax())
    return dict(max_chi2=float(obs[i]), indice=int(ts[i]), p_permutation=float((1 + (sims >= obs[i]).sum()) / (n_perm + 1)),
                courbe_t=ts.tolist(), courbe_chi2=obs.tolist(), null_q95=float(np.quantile(sims, 0.95)))


def analyse_joker(joker: pd.DataFrame, n_perm: int = 1000, seed: int = 1) -> dict:
    j = joker.sort_values("date").reset_index(drop=True)
    D = _digits(j.joker)
    vals = j.joker.astype(int).to_numpy()
    rows = []
    for tag, label, a, b in [("J0_tous_1999_2026", "Joker puis Joker+ (1999-2026)", "1900-01-01", "2099-12-31")] + JOKER_PERIODS:
        m = ((j.date >= a) & (j.date <= b)).to_numpy()
        for r in joker_tests(D[m], vals[m]):
            rows.append(dict(periode=tag, libelle=label, n=int(m.sum()), debut=j.date[m].min(), fin=j.date[m].max(), **r))
    t = pd.DataFrame(rows)
    t["p_holm_periode"] = t.groupby("periode").p.transform(lambda s: holm(s.to_numpy()))
    # rupture pré-spécifiée (avril 2020) au sein du Joker+
    jp = (j.joker_kind == "joker+").to_numpy()
    Dp, dp = D[jp], j.date[jp].reset_index(drop=True)
    before = (dp < JOKER_SPLIT).to_numpy()
    chi = 0.0
    for pos in range(7):
        T = np.vstack([np.bincount(Dp[before, pos], minlength=10), np.bincount(Dp[~before, pos], minlength=10)])
        chi += chi2_indep(T.astype(float))
    split = dict(date=JOKER_SPLIT, n_avant=int(before.sum()), n_apres=int((~before).sum()), chi2=chi, ddl=63,
                 p=float(stats.chi2.sf(chi, 63)))
    cp_all = change_point_scan(D, n_perm, seed)
    cp_all["date"] = j.date[cp_all["indice"]]
    cp_plus = change_point_scan(Dp, n_perm, seed + 1)
    cp_plus["date"] = dp[cp_plus["indice"]]
    return dict(n=len(j), periodes=[dict(tag=t_, libelle=l_, debut=a_, fin=b_) for t_, l_, a_, b_ in JOKER_PERIODS],
                tests=t, rupture_avril_2020=split, scan_tous=cp_all, scan_jokerplus=cp_plus,
                digits=D, dates=j.date.to_numpy(), kinds=j.joker_kind.to_numpy())
