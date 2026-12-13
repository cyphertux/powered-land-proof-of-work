"""Interface en ligne de commande.

  python -m lotoforensics run [--quick] [--jobs 4] [--seed 20261212] [...]
  python -m lotoforensics suivi [--quick]  # rejoue seulement le suivi des points d'attention
  python -m lotoforensics report          # régénère figures et rapport depuis reports/results/
  python -m lotoforensics web             # version web du rapport (reports/web/, figures séparées)
  python -m lotoforensics ingest          # base consolidée et contrôles qualité seulement
  python -m lotoforensics strategie [--web]  # phase 2 : stratégies, backtest, protocole, grilles pré-enregistrées
"""
from __future__ import annotations

import argparse
import sys


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="lotoforensics", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="analyse complète puis rapport")
    r.add_argument("--quick", action="store_true", help="petits nombres de simulations (vérification rapide)")
    r.add_argument("--jobs", type=int, default=4)
    r.add_argument("--seed", type=int, default=None)
    r.add_argument("--sims-ref", type=int, default=None, help="simulations nulles du flux de référence 5/49")
    r.add_argument("--sims-main", type=int, default=None, help="simulations nulles des autres flux principaux")
    r.add_argument("--sims-sub", type=int, default=None, help="simulations nulles des sous-périodes")
    r.add_argument("--power-reps", type=int, default=None, help="historiques synthétiques par générateur")
    r.add_argument("--skip-power", action="store_true")
    r.add_argument("--skip-seeds", action="store_true")
    r.add_argument("--no-report", action="store_true")
    f = sub.add_parser("suivi", help="suivi des points d'attention (après une exécution complète)")
    f.add_argument("--quick", action="store_true")
    f.add_argument("--seed", type=int, default=None)
    sub.add_parser("report", help="figures et rapport à partir des résultats enregistrés")
    sub.add_parser("ingest", help="import, normalisation, contrôles et base SQLite")
    w = sub.add_parser("web", help="version web du rapport : index.html et figures séparées")
    w.add_argument("--out", default=None, help="dossier de sortie (défaut : reports/web)")
    s2 = sub.add_parser("strategie", help="phase 2 : stratégies, backtest, protocole et grilles du prochain bloc")
    s2.add_argument("--portefeuilles", type=int, default=10_000, help="portefeuilles aléatoires de référence")
    s2.add_argument("--web", action="store_true", help="écrit aussi la version web (reports/strategie/web)")
    a = ap.parse_args(argv)

    if a.cmd == "strategie":
        from .phase2 import run as run_phase2
        run_phase2(n_port=a.portefeuilles)
        if a.web:
            from .phase2_report import write_web as write_web2
            write_web2()
        return 0

    if a.cmd == "ingest":
        from .pipeline import step_data
        from .config import RESULTS
        RESULTS.mkdir(parents=True, exist_ok=True)
        res, checks, issues, facts = step_data()
        print(checks.to_string())
        return 0
    if a.cmd == "suivi":
        from .pipeline import RunConfig, run_followups
        kw = {} if a.seed is None else {"seed": a.seed}
        run_followups(RunConfig.quick_mode(**kw) if a.quick else RunConfig(**kw))
        return 0
    if a.cmd == "web":
        from .report import write_web
        write_web(a.out)
        return 0
    if a.cmd == "run":
        from .pipeline import RunConfig, run
        kw = {}
        for name in ("seed", "sims_ref", "sims_main", "sims_sub", "power_reps"):
            v = getattr(a, name)
            if v is not None:
                kw[name] = v
        kw.update(jobs=a.jobs, skip_power=a.skip_power, skip_seeds=a.skip_seeds)
        cfg = RunConfig.quick_mode(**kw) if a.quick else RunConfig(**kw)
        run(cfg)
        if a.no_report:
            return 0
    from .figures import make_all
    from .report import write_report
    make_all()
    write_report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
