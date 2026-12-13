"""Recherche de graines : test direct d'hypothèses d'implémentation « naïves ».

Une IDENTIFICATION exigerait un générateur entièrement spécifié (algorithme,
graine, algorithme de tirage) qui reproduit les tirages observés bien au-delà du
hasard ET prédit des tirages non utilisés pour le trouver. Ce module teste deux
familles d'hypothèses falsifiables :

1. Graine déterministe par tirage (date AAAAMMJJ, JJMMAAAA, horodatage Unix,
   identifiant FDJ, rang du tirage) pour plusieurs bibliothèques courantes
   (Python random, numpy RandomState / Generator, rand() MSVC, rand() glibc,
   java.util.Random). Statistique : recouvrement moyen entre tirage prédit et
   observé, comparé à la loi hypergéométrique (espérance k^2/49).

2. Graine = horodatage à la seconde dans une fenêtre de +/- 2 h autour de 20 h 30
   (heure de Paris), pour les générateurs vectorisables (MSVC, Java). On compte
   les reproductions exactes des 5 numéros : sous H0 leur nombre suit une loi de
   Poisson de moyenne (nb de graines testées) / C(49,5). Des « coïncidences »
   exactes sont donc ATTENDUES : on vérifie qu'elles sont en nombre normal, que
   leurs décalages horaires sont dispersés et qu'elles ne prédisent pas le
   numéro Chance mieux que 1 fois sur 10 (effet « look-elsewhere »).
"""
from __future__ import annotations

import datetime as dt
import random
from math import comb
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy import stats

PARIS = ZoneInfo("Europe/Paris")
M32 = 0xFFFFFFFF
JAVA_MULT = 0x5DEECE66D
MASK48 = (1 << 48) - 1


# ------------------------------------------------------------------ bibliothèques
def glibc_stream(seed: int):
    """rand() de la glibc (random_r TYPE_3, additive feedback) : générateur de sorties."""
    r = [0] * 34
    r[0] = seed if seed != 0 else 1
    for i in range(1, 31):
        hi, lo = divmod(r[i - 1], 127773)
        word = 16807 * lo - 2836 * hi
        if word < 0:
            word += 2147483647
        r[i] = word
    for i in range(31, 34):
        r[i] = r[i - 31]
    buf = r[:]
    i = 34
    while True:
        v = (buf[i - 31] + buf[i - 3]) & M32
        buf.append(v)
        if i >= 344:
            yield v >> 1
        i += 1
        if len(buf) > 4096:
            buf = buf[-64:]
            i = 64


def _draw_from_stream(next_val, k=5):
    balls = []
    while len(balls) < k:
        v = next_val() % 49 + 1
        if v not in balls:
            balls.append(v)
    return balls, next_val() % 10 + 1


def lib_python(seed, k=5):
    r = random.Random(seed)
    return r.sample(range(1, 50), k), r.randint(1, 10)


def lib_numpy_legacy(seed, k=5):
    rs = np.random.RandomState(seed % 2 ** 32)
    return list(rs.choice(np.arange(1, 50), k, replace=False)), int(rs.randint(1, 11))


def lib_numpy_gen(seed, k=5):
    g = np.random.default_rng(seed)
    return list(g.choice(np.arange(1, 50), k, replace=False)), int(g.integers(1, 11))


def lib_msvc(seed, k=5):
    st = {"x": seed & M32}

    def nxt():
        st["x"] = (214013 * st["x"] + 2531011) & M32
        return (st["x"] >> 16) & 0x7FFF
    return _draw_from_stream(nxt, k)


def lib_glibc(seed, k=5):
    g = glibc_stream(seed)
    return _draw_from_stream(lambda: next(g), k)


def java_next_int(seed: int, n_vals: int, bound: int = 49):
    s = (seed ^ JAVA_MULT) & MASK48
    out = []
    while len(out) < n_vals:
        s = (s * JAVA_MULT + 0xB) & MASK48
        bits = s >> 17
        val = bits % bound
        if bits - val + (bound - 1) < 2 ** 31:   # rejet de java.util.Random.nextInt(bound)
            out.append(val)
    return out, s


def lib_java(seed, k=5):
    s = (seed ^ JAVA_MULT) & MASK48
    balls = []

    def nxt(bound):
        nonlocal s
        while True:
            s = (s * JAVA_MULT + 0xB) & MASK48
            bits = s >> 17
            val = bits % bound
            if bits - val + (bound - 1) < 2 ** 31:
                return val
    while len(balls) < k:
        v = nxt(49) + 1
        if v not in balls:
            balls.append(v)
    return balls, nxt(10) + 1


LIBS = {"python_random": lib_python, "numpy_RandomState": lib_numpy_legacy,
        "numpy_Generator": lib_numpy_gen, "msvc_rand": lib_msvc, "glibc_rand": lib_glibc,
        "java_util_Random": lib_java}


# ------------------------------------------------------------------ conventions de graine
def _unix(date_iso: str, hh: int, mm: int, tz=PARIS) -> int:
    y, m, d = map(int, date_iso.split("-"))
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=tz).timestamp())


SEEDS = {
    "AAAAMMJJ": lambda r: int(r.date.replace("-", "")),
    "JJMMAAAA": lambda r: int(r.date[8:10] + r.date[5:7] + r.date[0:4]),
    "unix_minuit_UTC": lambda r: _unix(r.date, 0, 0, dt.timezone.utc),
    "unix_20h30_Paris": lambda r: _unix(r.date, 20, 30),
    "unix_20h15_Paris": lambda r: _unix(r.date, 20, 15),
    "identifiant_FDJ": lambda r: int(f"{r.fdj_year}{r.fdj_number:03d}"),
    "rang_du_tirage": lambda r: int(r.seq),
}


def deterministic_seed_tests(frame: pd.DataFrame, k: int) -> pd.DataFrame:
    """Recouvrement moyen prédiction/observation pour chaque (bibliothèque, convention)."""
    actual = frame[[f"b{i}" for i in range(1, k + 1)]].to_numpy(dtype=int)
    chance = frame["chance"].to_numpy() if "chance" in frame and frame["chance"].notna().all() else None
    mu = k * k / 49
    var = k * k * (49 - k) ** 2 / (49 * 49 * 48)
    rows = []
    for lib_name, lib in LIBS.items():
        for conv, fn in SEEDS.items():
            ov = np.empty(len(frame), dtype=int)
            ch_ok = 0
            for i, r in enumerate(frame.itertuples(index=False)):
                pred, pch = lib(fn(r), k)
                ov[i] = len(set(pred) & set(actual[i]))
                if chance is not None:
                    ch_ok += int(pch == chance[i])
            z = (ov.mean() - mu) / np.sqrt(var / len(ov))
            p = float(2 * stats.norm.sf(abs(z)))
            rows.append(dict(bibliotheque=lib_name, convention=conv, n=len(ov), recouvrement_moyen=ov.mean(),
                             attendu=mu, z=z, p=p, n_ge3=int((ov >= 3).sum()),
                             attendu_ge3=len(ov) * sum(comb(k, j) * comb(49 - k, k - j) for j in range(3, k + 1)) / comb(49, k),
                             n_exact=int((ov == k).sum()),
                             chance_ok=ch_ok if chance is not None else np.nan))
    df = pd.DataFrame(rows)
    df["p_bonferroni"] = np.minimum(1.0, df.p * len(df))
    return df


# ------------------------------------------------------------------ fenêtre horaire (vectorisé)
def _msvc_values(seeds: np.ndarray, steps: int) -> np.ndarray:
    x = seeds.astype(np.uint64) & np.uint64(M32)
    out = np.empty((len(seeds), steps), dtype=np.int64)
    for j in range(steps):
        x = (np.uint64(214013) * x + np.uint64(2531011)) & np.uint64(M32)
        out[:, j] = ((x >> np.uint64(16)) & np.uint64(0x7FFF)).astype(np.int64)
    return out


def _java_values(seeds: np.ndarray, steps: int) -> np.ndarray:
    s = (seeds.astype(np.uint64) ^ np.uint64(JAVA_MULT)) & np.uint64(MASK48)
    out = np.empty((len(seeds), steps), dtype=np.int64)
    for j in range(steps):
        s = (s * np.uint64(JAVA_MULT) + np.uint64(0xB)) & np.uint64(MASK48)
        out[:, j] = (s >> np.uint64(17)).astype(np.int64)
    return out


def _first_distinct(vals: np.ndarray, k: int):
    """5 premières valeurs distinctes de (vals % 49 + 1) puis Chance = valeur suivante % 10 + 1."""
    n, steps = vals.shape
    balls = np.zeros((n, k), dtype=np.int64)
    cnt = np.zeros(n, dtype=np.int64)
    seen = np.zeros(n, dtype=np.uint64)
    chance = np.zeros(n, dtype=np.int64)
    done = np.zeros(n, dtype=bool)
    rows = np.arange(n)
    for j in range(steps):
        v = vals[:, j] % 49 + 1
        need_chance = (cnt == k) & ~done
        chance[need_chance] = vals[need_chance, j] % 10 + 1
        done |= need_chance
        bit = np.uint64(1) << (v - 1).astype(np.uint64)
        new = (cnt < k) & ((seen & bit) == 0)
        balls[rows[new], cnt[new]] = v[new]
        seen[new] |= bit[new]
        cnt[new] += 1
    return balls, seen, chance, done


def window_search(frame: pd.DataFrame, k: int = 5, half_width_s: int = 7200,
                  center=(20, 30), libs=("msvc_rand", "java_util_Random")) -> dict:
    actual = frame[[f"b{i}" for i in range(1, k + 1)]].to_numpy(dtype=np.int64)
    amask = (np.uint64(1) << (actual - 1).astype(np.uint64)).sum(axis=1).astype(np.uint64)
    achance = frame["chance"].to_numpy(dtype=np.int64)
    offsets = np.arange(-half_width_s, half_width_s + 1)
    results = {}
    for lib in libs:
        fn = _msvc_values if lib == "msvc_rand" else _java_values
        matches = []
        total = 0
        for i, r in enumerate(frame.itertuples(index=False)):
            t0 = _unix(r.date, *center)
            seeds = t0 + offsets
            vals = fn(seeds, 14)
            balls, mask, ch, done = _first_distinct(vals, k)
            ok = (mask == amask[i]) & done
            total += len(seeds)
            for j in np.nonzero(ok)[0]:
                matches.append(dict(date=r.date, offset_s=int(offsets[j]), chance_predite=int(ch[j]),
                                    chance_observee=int(achance[i])))
        lam = total / comb(49, k)
        m = pd.DataFrame(matches, columns=["date", "offset_s", "chance_predite", "chance_observee"])
        n_match = len(m)
        n_ch = int((m.chance_predite == m.chance_observee).sum()) if n_match else 0
        results[lib] = dict(
            graines_testees=total, attendu_poisson=lam, reproductions_exactes=n_match,
            p_poisson_bilaterale=float(min(1.0, 2 * min(stats.poisson.cdf(n_match, lam),
                                                        stats.poisson.sf(n_match - 1, lam)))),
            chance_correcte=n_ch,
            p_chance=float(stats.binom.sf(n_ch - 1, n_match, 0.1)) if n_match else 1.0,
            ks_offsets_uniformes=float(stats.kstest((m.offset_s + half_width_s) / (2 * half_width_s + 1),
                                                    "uniform").pvalue) if n_match > 1 else 1.0,
            matches=m)
    return results


# ------------------------------------------------------------------ Joker+ (tirage électronique)
def _joker_lib_digits(lib_name: str, seed: int) -> list[int]:
    """7 chiffres « naïfs » : un appel par chiffre (randint(0,9), nextInt(10), rand() % 10...)."""
    if lib_name == "python_random":
        r = random.Random(seed)
        return [r.randint(0, 9) for _ in range(7)]
    if lib_name == "numpy_RandomState":
        return np.random.RandomState(seed % 2 ** 32).randint(0, 10, 7).tolist()
    if lib_name == "numpy_Generator":
        return np.random.default_rng(seed).integers(0, 10, 7).tolist()
    if lib_name == "msvc_rand":
        x = seed & M32
        out = []
        for _ in range(7):
            x = (214013 * x + 2531011) & M32
            out.append(((x >> 16) & 0x7FFF) % 10)
        return out
    if lib_name == "glibc_rand":
        g = glibc_stream(seed)
        return [next(g) % 10 for _ in range(7)]
    if lib_name == "java_util_Random":
        vals, _ = java_next_int(seed, 7, 10)
        return vals
    raise KeyError(lib_name)


def _joker_lib_number(lib_name: str, seed: int) -> int | None:
    """Nombre « naïf » sur [0, 10^7) en un seul appel (None si la bibliothèque ne le permet pas)."""
    if lib_name == "python_random":
        return random.Random(seed).randrange(10 ** 7)
    if lib_name == "numpy_RandomState":
        return int(np.random.RandomState(seed % 2 ** 32).randint(0, 10 ** 7))
    if lib_name == "numpy_Generator":
        return int(np.random.default_rng(seed).integers(0, 10 ** 7))
    if lib_name == "glibc_rand":
        return next(glibc_stream(seed)) % 10 ** 7
    if lib_name == "java_util_Random":
        vals, _ = java_next_int(seed, 1, 10 ** 7)
        return vals[0]
    return None   # rand() MSVC : 15 bits seulement


def joker_seed_tests(frame: pd.DataFrame) -> pd.DataFrame:
    """Joker+ : chiffres en position identique entre prédiction naïve et numéro publié.

    Sous H0, le nombre de positions identiques suit une loi binomiale (7 ; 0,1) :
    espérance 0,7, variance 0,63 par tirage. Les reproductions exactes du numéro
    entier ont une probabilité 10^-7 par tirage.
    """
    actual = np.array([[int(ch) for ch in s] for s in frame.joker.astype(str).str.zfill(7)])
    actual_num = frame.joker.astype(int).to_numpy()
    rows = []
    for lib_name in LIBS:
        for conv, fn in SEEDS.items():
            same = np.empty(len(frame))
            exact_d = exact_n = 0
            has_num = True
            for i, r in enumerate(frame.itertuples(index=False)):
                s = fn(r)
                pred = np.array(_joker_lib_digits(lib_name, s))
                same[i] = (pred == actual[i]).sum()
                exact_d += int(same[i] == 7)
                num = _joker_lib_number(lib_name, s)
                if num is None:
                    has_num = False
                else:
                    exact_n += int(num == actual_num[i])
            z = (same.mean() - 0.7) / np.sqrt(0.63 / len(same))
            rows.append(dict(bibliotheque=lib_name, convention=conv, n=len(same),
                             positions_identiques_moy=same.mean(), attendu=0.7, z=z,
                             p=float(2 * stats.norm.sf(abs(z))), exact_chiffres=exact_d,
                             exact_nombre=exact_n if has_num else np.nan))
    df = pd.DataFrame(rows)
    df["p_bonferroni"] = np.minimum(1.0, df.p * len(df))
    return df
