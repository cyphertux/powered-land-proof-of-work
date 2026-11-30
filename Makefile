# Reproduce the study end to end.
#   make all      download data, run every script, rebuild the paper and run both verifiers
#   make results  Python pipeline: estimates, scenarios, tables, figures, CSV files (no LaTeX)
#   make workbook rebuild the Excel workbook (formulas; Excel recalculates it on opening)
#   make paper    compile the paper (needs a TeX distribution with latexmk)
#   make verify   independent checks of the paper (123) and of the French report (181)
#   make arxiv    source archive for arXiv submission in dist/

PY  ?= python3
SRC := src

# Fixed timestamps so that rebuilt PDFs are byte-identical to the committed ones
export SOURCE_DATE_EPOCH := 1795996800
export FORCE_SOURCE_DATE := 1

.PHONY: all data results workbook paper verify arxiv clean

all: results paper verify

data: data/raw/btc.csv

data/raw/btc.csv:
	$(PY) $(SRC)/download_data.py

results: data
	$(PY) $(SRC)/empirics.py
	$(PY) $(SRC)/robustness.py
	$(PY) $(SRC)/simulate.py
	$(PY) $(SRC)/extensions.py
	$(PY) $(SRC)/figures.py
	$(PY) $(SRC)/model.py
	$(PY) $(SRC)/scenario_summary.py
	$(PY) $(SRC)/export_csv.py

workbook:
	$(PY) $(SRC)/build_workbook.py

paper:
	cd paper && latexmk -g -pdf -interaction=nonstopmode -halt-on-error main.tex
	cp paper/main.pdf paper/powered-land-proof-of-work.pdf

verify:
	$(PY) $(SRC)/verify_paper.py
	$(PY) $(SRC)/verify_report_fr.py

arxiv: paper
	mkdir -p dist
	tar -czf dist/arxiv-source.tar.gz -C paper main.tex main.bbl references.bib tables figures

clean:
	cd paper && latexmk -c
	rm -rf dist src/__pycache__
