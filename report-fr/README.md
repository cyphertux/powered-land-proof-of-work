# French companion report

`report-fr.md` and `report-fr.pdf` are the original French-language report of this study,
*Bitcoin face à l’IA : migration des mineurs et sécurité du réseau (2027–2035)*.
It is written for a general audience; the English paper in `paper/` is the technical reference.

- `report-fr.md` is the maintained source (paths point to this repository).
- `report-fr.pdf` is the typeset version (31 pages). It was exported before the files were
  reorganised into this repository, so it calls the workbook "le fichier joint" and names the
  script that produced the sensitivity chart by its former name.
- `figures/` holds the four charts used in the report.

Every figure quoted in the report is checked against the model by
`src/verify_report_fr.py` (each check confirms that the French excerpt appears word for word
and that its value matches the model output, rounded as in the text):

```bash
python src/verify_report_fr.py
```
