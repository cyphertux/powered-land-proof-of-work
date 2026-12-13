PYTHON ?= python

.PHONY: check-data data run quick report suivi strategie test

check-data:  ## vérifie les empreintes des cinq archives FDJ placées dans data/raw/
	cd data/raw && sha256sum -c SHA256SUMS

data:        ## base consolidée (data/processed/) et contrôles qualité
	$(PYTHON) -m lotoforensics ingest

run:         ## analyse complète (environ 12 min sur 4 cœurs), puis figures et rapport
	$(PYTHON) -m lotoforensics run

quick:       ## vérification rapide de bout en bout, résultats dans reports_quick/
	LOTOFORENSICS_REPORTS=reports_quick $(PYTHON) -m lotoforensics run --quick

report:      ## régénère figures et rapport depuis reports/results/
	$(PYTHON) -m lotoforensics report

suivi:       ## rejoue les analyses de suivi (après une exécution complète)
	$(PYTHON) -m lotoforensics suivi

strategie:   ## phase 2 : stratégies, backtest, protocole et grilles du prochain bloc (environ 1 min)
	$(PYTHON) -m lotoforensics strategie --web

test:
	$(PYTHON) -m pytest -q
