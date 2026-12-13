"""Orchestration de l'analyse complète, de l'archive brute au rapport.

Chaque étape écrit ses résultats dans reports/results/ ; le rapport est ensuite
généré uniquement à partir de ces fichiers (python -m lotoforensics report).
Toutes les graines aléatoires dérivent de RunConfig.seed : deux exécutions avec
les mêmes paramètres produisent les mêmes nombres, quel que soit --jobs.
"""
from __future__ import annotations

import json
import platform
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from . import __version__
from . import bitstream as bs
from . import codes as cd
from . import followup as fu
from . import periods as pr
from . import power as pw
from . import seedsearch as ss
from .config import DEFAULT_SEED, RESULTS
from .database import write_database
from .datasets import build_streams
from .ingest import load_all
from .montecarlo import bh, holm, run_battery
from .nullmodel import simulate
from .validate import run_checks

CACHE = RESULTS / "cache"
REF_STREAM = "B_5x49_T1"


@dataclass
class RunConfig:
    seed: int = DEFAULT_SEED
    jobs: int = 4
    sims_ref: int = 20000      # flux de référence B_5x49_T1 (aussi utilisé par l'étude de puissance)
    sims_main: int = 10000     # autres flux principaux
    sims_sub: int = 2000       # sous-périodes
    sims_periods: int = 2000   # comparaisons de périodes
    nist_sims: int = 100       # calibration empirique des tests NIST sur chaque flux
    power_reps: int = 20
    power_nist_reps: int = 4
    joker_perm: int = 2000
    window_half_width: int = 7200
    followup_perm: int = 20000       # permutations du suivi « recouvrement R5 »
    followup_scan_sims: int = 500    # simulations du balayage de fenêtres
    window_calib_perm: int = 4       # permutations de calibration du KS des décalages (≈ 14 s chacune)
    skip_power: bool = False
    skip_seeds: bool = False
    quick: bool = False

    @classmethod
    def quick_mode(cls, **kw) -> "RunConfig":
        base = dict(sims_ref=1000, sims_main=400, sims_sub=200, sims_periods=200, nist_sims=10, power_reps=3,
                    power_nist_reps=1, joker_perm=100, window_half_width=600, followup_perm=1000,
                    followup_scan_sims=50, window_calib_perm=1, quick=True)
        base.update(kw)
        return cls(**base)


def _log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _json(obj, path) -> None:
    def conv(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return None if np.isnan(o) else float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (pd.Timestamp,)):
            return str(o)
        if isinstance(o, float) and np.isnan(o):
            return None
        raise TypeError(type(o))
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=conv), encoding="utf-8")


# ------------------------------------------------------------------ 1. données
def step_data():
    res = load_all()
    checks, issues, facts = run_checks(res.draws, res.issues)
    info = write_database(res, checks, issues, facts)
    checks.to_csv(RESULTS / "data_quality_checks.csv", index=False)
    issues.to_csv(RESULTS / "data_quality_issues.csv", index=False)
    summary = dict(
        tirages=len(res.draws),
        par_type=res.draws.groupby("draw_kind").size().to_dict(),
        par_regime=res.draws.groupby(["regime", "tirage"]).size().rename("n").reset_index().to_dict("records"),
        codes_gagnants=len(res.winning_codes), joker=len(res.joker), lignes_gains=len(res.prizes),
        premiere_date=res.draws.date.min(), derniere_date=res.draws.date.max(),
        sources=res.sources.to_dict("records"), faits=facts, base=info)
    _json(summary, RESULTS / "data_summary.json")
    return res, checks, issues, facts


# ------------------------------------------------------------------ 2. batterie Monte-Carlo
def step_battery(streams, cfg: RunConfig):
    CACHE.mkdir(parents=True, exist_ok=True)
    frames, ref = [], None
    for st in streams:
        M = cfg.sims_ref if st.tag == REF_STREAM else (cfg.sims_main if st.main else cfg.sims_sub)
        t0 = time.time()
        df, sims, names = run_battery(st.ds, st.tag, M, cfg.seed, cfg.jobs, return_sims=True)
        if st.tag == REF_STREAM:
            ref = (sims, names)
            np.save(CACHE / f"null_{st.tag}_M{M}.npy", sims)
        df.insert(1, "title", st.title)
        df["main"] = st.main
        frames.append(df)
        _log(f"batterie {st.tag:<24} n={st.ds.shape.n:<5} M={M:<6} {len(names)} stats "
             f"min p_mc={df.p_mc.min():.4f} min p_wy={df.p_wy.min():.3f} ({time.time() - t0:.0f} s)")
    allb = pd.concat(frames, ignore_index=True)
    allb["q_bh"] = np.nan
    for grp in (True, False):
        m = allb.main == grp
        allb.loc[m, "q_bh"] = bh(allb.loc[m, "p_mc"].to_numpy())
    allb.to_csv(RESULTS / "battery_all.csv", index=False)
    rows = []
    for tag, g in allb.groupby("dataset", sort=False):
        S = len(g)
        i = g.p_mc.idxmin()
        rows.append(dict(dataset=tag, title=g.title.iloc[0], main=bool(g.main.iloc[0]), n=int(g.n.iloc[0]),
                         k=int(g.k.iloc[0]), M=int(g.M.iloc[0]), S=S,
                         n_p05=int((g.p_mc <= 0.05).sum()), attendu_p05=0.05 * S,
                         n_p01=int((g.p_mc <= 0.01).sum()), attendu_p01=0.01 * S,
                         min_p_mc=float(g.p_mc.min()), stat_min=g.loc[i, "stat"], label_min=g.loc[i, "label"],
                         z_min=float(g.loc[i, "z_mc"]), min_p_wy=float(g.p_wy.min()),
                         min_q_bh=float(g.q_bh.min())))
    summ = pd.DataFrame(rows)
    n_main = int(summ.main.sum())
    summ["p_wy_bonf_flux"] = np.where(summ.main, np.minimum(1.0, summ.min_p_wy * n_main), np.nan)
    summ.to_csv(RESULTS / "battery_summary.csv", index=False)
    return allb, summ, ref


# ------------------------------------------------------------------ 3. NIST + complexité linéaire
def _stream_bits(ds):
    U, M = bs.draw_integers(ds.balls, ds.comp, ds.chance, ds.ordered)
    return bs.to_bits(U, M)


def _nist_job(args):
    tag, ds, n_sims, seed = args
    bits, b, acc = _stream_bits(ds)
    obs = bs.nist_battery(bits)
    lc = bs.derived_linear_sequences(ds.balls, ds.comp, ds.chance)
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, zlib.crc32(("nist" + tag).encode())])))
    sim_n = {k: [] for k in obs}
    sim_l = {k: [] for k in lc}
    for _ in range(n_sims):
        sd = simulate(rng, ds.shape)
        bb, _, _ = _stream_bits(sd)
        for k, v in bs.nist_battery(bb).items():
            sim_n[k].append(v)
        for k, v in bs.derived_linear_sequences(sd.balls, sd.comp, sd.chance).items():
            sim_l[k].append(v["p"])
    rows = []
    for k, v in obs.items():
        s = np.array(sim_n[k])
        rows.append(dict(dataset=tag, volet="NIST SP 800-22", test=k, p=v, n_bits=len(bits), bits_par_tirage=b,
                         acceptation=acc, p_empirique=float((1 + (s <= v).sum()) / (len(s) + 1)),
                         frac_sim_p01=float((s <= 0.01).mean()) if len(s) else np.nan))
    for k, v in lc.items():
        s = np.array(sim_l[k])
        rows.append(dict(dataset=tag, volet="complexité linéaire (Berlekamp-Massey)", test=k, p=v["p"],
                         n_bits=v["n"], L=v["L"], L_attendu=v["expected"],
                         p_empirique=float((1 + (s <= v["p"]).sum()) / (len(s) + 1)),
                         frac_sim_p01=float((s <= 0.01).mean()) if len(s) else np.nan))
    return rows


def step_nist(streams, cfg: RunConfig) -> pd.DataFrame:
    tasks = [(st.tag, st.ds, cfg.nist_sims, cfg.seed) for st in streams if st.main]
    if cfg.jobs > 1:
        with ProcessPoolExecutor(max_workers=cfg.jobs) as ex:
            parts = list(ex.map(_nist_job, tasks))
    else:
        parts = [_nist_job(t) for t in tasks]
    df = pd.DataFrame([r for p in parts for r in p])
    df["p_holm_flux"] = df.groupby("dataset").p.transform(lambda s: holm(s.to_numpy()))
    df.to_csv(RESULTS / "nist_linear_complexity.csv", index=False)
    return df


# ------------------------------------------------------------------ 4. périodes
def step_periods(draws: pd.DataFrame, cfg: RunConfig) -> dict:
    d = draws.sort_values("seq")
    old = d[d.formula == "6/49+C"]
    o1, o2 = old[old.tirage == 1], old[old.tirage == 2]
    n1 = d[d.formula == "5/49+N"]
    n2 = d[d.draw_kind == "second_2019"]
    M, s = cfg.sims_periods, cfg.seed
    out = {}
    eras = {
        "R1 1976-1984 (6/49)": (o1[o1.regime == "R1"], 6),
        "R2 1984-1990 (6/49)": (o1[o1.regime == "R2"], 6),
        "R3 1990-2008 1er tirage": (o1[o1.regime == "R3"], 6),
        "R3 1990-2008 2e tirage": (o2, 6),
        "R4 2008-2017 (5/49)": (n1[n1.regime == "R4"], 5),
        "R5-R6 2017-2019 (5/49)": (n1[n1.regime.isin(["R5", "R6"])], 5),
        "R7 2019-2026 principal": (n1[n1.regime == "R7"], 5),
        "R7 2019-2026 2nd tirage": (n2, 5),
    }
    pairs = [("R3 1990-2008 1er tirage", "R3 1990-2008 2e tirage"),
             ("R4 2008-2017 (5/49)", "R7 2019-2026 principal"),
             ("R7 2019-2026 principal", "R7 2019-2026 2nd tirage"),
             ("R2 1984-1990 (6/49)", "R3 1990-2008 1er tirage")]
    out["regimes"] = pr.compare_groups(eras, M, s + 1, pairs)
    norm = pd.concat([o1, o2, n1]).sort_values("seq")
    machines = {
        "1976-1990 (Lantana puis Tulipe, 5 premières boules)": (norm[norm.date < "1990-09-12"], 5),
        "1990-2008 (Stresa, 5 premières boules)": (norm[(norm.date >= "1990-09-12") & (norm.date < "2008-10-06")], 5),
        "2008-2026 (Ipomée, tirage principal)": (norm[norm.date >= "2008-10-06"], 5),
    }
    out["machines"] = pr.compare_groups(machines, M, s + 2)
    out["jours_R2"] = pr.compare_groups(pr.weekday_groups(o1[o1.regime == "R2"], 6), M, s + 3)
    out["jours_R3"] = pr.compare_groups(pr.weekday_groups(o1[o1.regime == "R3"], 6), M, s + 4)
    out["jours_2008_2026"] = pr.compare_groups(pr.weekday_groups(n1, 5), M, s + 5)
    out["chance"] = pr.chance_homogeneity({"R4": n1[n1.regime == "R4"], "R5": n1[n1.regime == "R5"],
                                           "R6": n1[n1.regime == "R6"], "R7": n1[n1.regime == "R7"]}, M, s + 6)
    out["meme_jour_R3"] = pr.same_day_overlap(d, "R3", 6, 6)
    out["meme_jour_R7"] = pr.same_day_overlap(d, "R7", 5, 5)
    yearly = pd.concat([pr.yearly_chi2(o1, 6).assign(flux="ancien Loto, 1er tirage"),
                        pr.yearly_chi2(o2, 6).assign(flux="ancien Loto, 2e tirage"),
                        pr.yearly_chi2(n1, 5).assign(flux="Loto 5/49, tirage principal"),
                        pr.yearly_chi2(n2, 5).assign(flux="Loto, 2nd tirage")])
    yearly.to_csv(RESULTS / "periods_yearly_chi2.csv", index=False)
    slim = {}
    for key, v in out.items():
        if isinstance(v, dict) and "Z" in v:
            np.save(CACHE / f"periods_Z_{key}.npy", v["Z"])
            slim[key] = {kk: vv for kk, vv in v.items() if kk not in ("Z",)}
        else:
            slim[key] = v
    _json(slim, RESULTS / "periods.json")
    return out


# ------------------------------------------------------------------ 5. codes et Joker
def step_codes_joker(res, cfg: RunConfig) -> tuple[dict, dict]:
    c = cd.analyse_codes(res.winning_codes)
    c["tests"].to_csv(RESULTS / "codes_tests.csv", index=False)
    pd.DataFrame(c["epoques_sequentielles"]).to_csv(RESULTS / "codes_sequential_epochs.csv", index=False)
    c["codes"].to_csv(RESULTS / "codes_indexed.csv", index=False)
    _json({k: v for k, v in c.items() if k not in ("tests", "codes")}, RESULTS / "codes_summary.json")
    j = cd.analyse_joker(res.joker, n_perm=cfg.joker_perm, seed=cfg.seed)
    j["tests"].to_csv(RESULTS / "joker_tests.csv", index=False)
    np.save(CACHE / "joker_digits.npy", j["digits"])
    _json({k: v for k, v in j.items() if k not in ("tests", "digits", "dates", "kinds")},
          RESULTS / "joker_summary.json")
    return c, j


# ------------------------------------------------------------------ 6. puissance
def step_power(ref, streams, cfg: RunConfig) -> pd.DataFrame:
    sims, names = ref
    st = next(s for s in streams if s.tag == REF_STREAM)
    dates = st.frame.date.str.replace("-", "").astype(int).to_numpy()
    det, stat_rows = pw.run_power(sims, names, st.ds.shape.n, R=cfg.power_reps, seed=cfg.seed, dates=dates,
                                  nist_reps=cfg.power_nist_reps,
                                  progress=lambda key: _log(f"puissance : {key}"))
    det.to_csv(RESULTS / "power_detail.csv", index=False)
    stat_rows.to_csv(RESULTS / "power_stat_pvalues.csv.gz", index=False)
    summ = pw.summarize(det)
    summ.to_csv(RESULTS / "power_summary.csv", index=False)
    bounds = []
    for tag in ("B_5x49_T1", "A_6x49_tous", "N_5premiers_1976_2026", "P_R7_T1"):
        s2 = next(s for s in streams if s.tag == tag)
        for power in (0.5, 0.8):
            r, lam = pw.bias_detection_bound(s2.ds.shape.n, s2.ds.shape.k, alpha=0.05, power=power)
            bounds.append(dict(dataset=tag, n=s2.ds.shape.n, k=s2.ds.shape.k, puissance=power, alpha=0.05,
                               ecart_relatif_rms=r, non_centralite=lam))
    pd.DataFrame(bounds).to_csv(RESULTS / "bias_detection_bound.csv", index=False)
    return summ


# ------------------------------------------------------------------ 7. graines
def step_seeds(res, streams, cfg: RunConfig) -> dict:
    out = {}
    stB = next(s for s in streams if s.tag == REF_STREAM)
    stA = next(s for s in streams if s.tag == "A_6x49_T1")
    t0 = time.time()
    dB = ss.deterministic_seed_tests(stB.frame, 5)
    dB.insert(0, "flux", REF_STREAM)
    dA = ss.deterministic_seed_tests(stA.frame, 6)
    dA.insert(0, "flux", "A_6x49_T1")
    det = pd.concat([dB, dA], ignore_index=True)
    det.to_csv(RESULTS / "seeds_deterministic.csv", index=False)
    _log(f"graines déterministes : {len(det)} hypothèses ({time.time() - t0:.0f} s)")
    jk = res.joker.merge(res.draws[res.draws.tirage == 1][["date", "fdj_year", "fdj_number", "seq"]], on="date")
    jk_e = jk[jk.date >= cd.JOKER_SPLIT]
    js = ss.joker_seed_tests(jk_e)
    js.insert(0, "flux", "Joker+ 2020-2026")
    js.to_csv(RESULTS / "seeds_joker.csv", index=False)
    t0 = time.time()
    win = ss.window_search(stB.frame, 5, cfg.window_half_width)
    rows, matches = [], []
    for lib, r in win.items():
        rows.append({"bibliotheque": lib, **{k: v for k, v in r.items() if k != "matches"}})
        if len(r["matches"]):
            matches.append(r["matches"].assign(bibliotheque=lib))
    pd.DataFrame(rows).to_csv(RESULTS / "seeds_window.csv", index=False)
    (pd.concat(matches) if matches else pd.DataFrame()).to_csv(RESULTS / "seeds_window_matches.csv", index=False)
    _log(f"fenêtre horaire ±{cfg.window_half_width} s : {time.time() - t0:.0f} s")
    out.update(deterministic=det, joker=js, window=pd.DataFrame(rows))
    return out


# ------------------------------------------------------------------ 8. suivi des points d'attention
def step_followups(res, streams, cfg: RunConfig) -> dict:
    """Approfondit les signaux de la batterie (voir followup.py) ; écrit followups.json."""
    allb = pd.read_csv(RESULTS / "battery_all.csv")
    out = dict(
        recouvrement=fu.overlap_followup(res.draws, "R5", n_perm=cfg.followup_perm,
                                         n_scan_sims=cfg.followup_scan_sims, seed=cfg.seed + 101, battery=allb),
        motifs=fu.order_pattern_followup(res.draws))
    if not cfg.skip_seeds:
        stB = next(s for s in streams if s.tag == REF_STREAM)
        out["fenetre"] = fu.window_ks_calibration(stB.frame, n_perm=cfg.window_calib_perm,
                                                  half_width_s=cfg.window_half_width, seed=cfg.seed + 202)
    _json(out, RESULTS / "followups.json")
    return out


def run_followups(cfg: RunConfig) -> dict:
    """Rejoue seulement l'étape de suivi (la batterie doit avoir été exécutée)."""
    res = load_all()
    return step_followups(res, build_streams(res.draws), cfg)


# ------------------------------------------------------------------ exécution complète
def run(cfg: RunConfig) -> dict:
    RESULTS.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    timings, t_all = {}, time.time()

    def timed(name, fn, *a):
        t0 = time.time()
        r = fn(*a)
        timings[name] = round(time.time() - t0, 1)
        _log(f"étape « {name} » terminée en {timings[name]} s")
        return r

    res, checks, issues, facts = timed("donnees", step_data)
    streams = build_streams(res.draws)
    allb, summ, ref = timed("batterie", step_battery, streams, cfg)
    timed("nist", step_nist, streams, cfg)
    timed("periodes", step_periods, res.draws, cfg)
    timed("codes_joker", step_codes_joker, res, cfg)
    if not cfg.skip_power:
        timed("puissance", step_power, ref, streams, cfg)
    if not cfg.skip_seeds:
        timed("graines", step_seeds, res, streams, cfg)
    timed("suivi", step_followups, res, streams, cfg)
    manifest = dict(version=__version__, config=asdict(cfg), durees_s=timings,
                    duree_totale_s=round(time.time() - t_all, 1), python=platform.python_version(),
                    numpy=np.__version__, pandas=pd.__version__, plateforme=platform.platform(),
                    date_execution=time.strftime("%Y-%m-%d %H:%M:%S"),
                    sources=res.sources[["source_file", "rows", "sha256"]].to_dict("records"))
    try:
        import scipy
        manifest["scipy"] = scipy.__version__
    except ImportError:
        pass
    _json(manifest, RESULTS / "run_manifest.json")
    return manifest
