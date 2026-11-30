"""Repository layout, shared by every script in src/."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'data' / 'raw'              # downloaded inputs (not committed)
OBSERVED = ROOT / 'data' / 'observed'    # hand-collected facts, each row with its source
GENERATED = ROOT / 'data' / 'generated'  # model outputs exported as CSV
RESULTS = ROOT / 'results'               # machine-readable outputs of every script
PAPER = ROOT / 'paper'
TABLES = PAPER / 'tables'                # LaTeX tables and number macros, generated
FIGURES = PAPER / 'figures'              # vector figures, generated
WORKBOOK = ROOT / 'workbook'
REPORT_FR = ROOT / 'report-fr'

for _d in (RAW, GENERATED, RESULTS, TABLES, FIGURES, WORKBOOK):
    _d.mkdir(parents=True, exist_ok=True)
