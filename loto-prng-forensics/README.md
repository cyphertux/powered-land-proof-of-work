# lotoforensics : peut-on identifier le générateur du Loto FDJ ?

Enquête statistique reproductible sur l'historique officiel du Loto (1976-2026). La question est de savoir si
les résultats publiés contiennent des caractéristiques assez discriminantes pour remonter à la famille, voire à
l'implémentation, du générateur des tirages : TRNG, PRNG classique, CSPRNG ou implémentation connue.

Ce dossier est indépendant du reste du dépôt.

- **Rapport complet** : [`reports/rapport.md`](reports/rapport.md), lisible directement sur GitHub.
  - `reports/rapport.html` est une version HTML autonome, figures incluses. Il faut la télécharger puis l'ouvrir
    dans un navigateur : GitHub n'en affiche que le code source.
  - `python -m lotoforensics web` produit une version à héberger : `reports/web/index.html` et les figures en
    fichiers séparés.
- **Historique sourcé** des machines, règles, contrôles et prestataires : [`docs/historique.md`](docs/historique.md).
- **Phase 2, stratégies et grilles** : [`reports/strategie/strategie.md`](reports/strategie/strategie.md). Cinq
  stratégies de sélection testées hors échantillon, protocole prospectif et grilles pré-enregistrées pour les
  tirages du 14 au 23/12/2026 ([`grilles_preenregistrees.json`](reports/strategie/grilles_preenregistrees.json),
  empreinte dans `grilles_preenregistrees.sha256`).

## Réponse courte

**Non.** Les résultats publiés ne permettent d'identifier ni la famille ni l'implémentation d'un générateur.

- **Tirages principaux (1976-2026).** Ils sortent de machines à boules : c'est documenté, et le rapport le
  détaille au §3. Aucun test ne les distingue d'un tirage idéal.
  - Batterie : 708 tests calibrés par Monte-Carlo, sur 15 flux de tirages.
  - Flux de référence (5/49, 2008-2026) : aucune des 55 statistiques n'a p ≤ 0,05, alors que 2,75 sont
    attendues sous le hasard.
  - Meilleure p ajustée d'un flux principal, corrigée pour 6 flux : 0,15.
- **Un seul signal robuste (niveau Observation, non expliqué).** De 2017 à 2019, deux tirages consécutifs
  partagent au moins 2 numéros 47 fois, contre 23,0 attendues.
  - Le signal résiste à la correction sur l'ensemble des tests (p ≈ 0,0010).
  - Il est absent de toutes les autres périodes.
  - Trois hypothèses restent ouvertes : un artefact d'archive, la procédure ou le matériel, ou le hasard.
  - Ce n'est pas une signature de PRNG : ces tirages sont physiques, et l'effet ne correspond à aucune famille
    de générateur simulée.
  - Une comparaison des 310 tirages de cette période avec une source indépendante (procès-verbaux, vidéos)
    trancherait.
- **Ce que les données permettent : exclure.**
  - Les générateurs grossièrement défectueux auraient été détectés dans 100 % de nos simulations à volume de
    données égal : LCG à bits faibles, RANDU, LCG 16 bits, graine de 16 bits, xorshift32 sans rejet.
  - Un biais physique de ±10 % sur les probabilités des boules aurait été vu ; un biais de ±2 % resterait
    invisible.
- **Flux électroniques** (codes gagnants depuis 2017, Joker+). Aucune anomalie après correction : ils sont
  compatibles avec un générateur de bonne qualité.
- **Limites de la méthode.** À ce volume de données, aucun test ne distingue du hasard un PRNG moderne
  (Mersenne Twister, PCG, xoshiro, Philox), et un CSPRNG est indiscernable par construction.
- **Recherche de graines.** Aucune reproduction des tirages n'a été obtenue :
  - 126 combinaisons de conventions de graine (date, identifiant, heure) et de bibliothèques standard ;
  - 41 millions de graines horaires par bibliothèque autour de 20 h 30 (MSVC, Java).
- **Pour aller plus loin**, il faut des données détenues par la FDJ ou l'ANJ (§13 du rapport) :
  - la spécification et les sorties brutes du générateur électronique ;
  - les procès-verbaux des tirages 2017-2019.

Chaque résultat du rapport précise sa méthode, son niveau de preuve et ses limites.

## Phase 2 : peut-on choisir de meilleures grilles ?

- **Prédire les numéros : non.** 23 caractéristiques du passé et quatre stratégies (fréquences récentes, retards,
  associations, diversification) ont été testées dans un backtest chronologique sur 1 529 tirages (2017-2026),
  avec des réglages choisis sur 2012-2017 : aucune ne fait mieux qu'une grille uniforme (p de Holm = 1).
- **Le signal 2017-2019 n'est pas exploitable.** Suivi en temps réel, il aurait été détecté trop tard et la
  sentinelle serait restée allumée longtemps après sa disparition.
- **Une structure exploitable existe chez les joueurs.** Les numéros de 32 à 48 sont nettement moins joués. Les
  nombres de gagnants publiés permettent d'estimer cette popularité, qui prédit hors échantillon les gagnants des
  tirages suivants (corrélation 0,89). Une grille peu jouée ne gagne pas plus souvent, mais ses gains sont plus
  élevés : +19 % en moyenne sur les rangs à rapport variable dans le backtest.
- **Protocole.** Métrique principale fixée à l'avance, correction de Holm, horizon de 312 tirages, règles
  d'abandon ; grilles publiées avec leur empreinte SHA-256 avant chaque bloc de 5 tirages.

Les niveaux de preuve :

- **Observation** : écart mesuré, corrigé des tests multiples ;
- **Hypothèse** : mécanisme proposé et testable ;
- **Identification** : reproduction exacte de tirages non utilisés pour l'ajustement.

## Livrables

| Livrable | Emplacement |
|---|---|
| Base historique consolidée (tirages, Joker, codes gagnants, rapports de gains, régimes, sources) | `data/processed/` : SQLite et CSV, générés par `make data` |
| Contrôles d'intégrité (doublons, tirages manquants, changements de format) | `data/processed/data_quality_*.csv`, rapport §2 |
| Script Python complet (import, normalisation, tests, comparaison, figures, rapport) | `lotoforensics/`, interface `python -m lotoforensics` |
| Rapport statistique détaillé | `reports/rapport.md`, `reports/rapport.html`, résultats bruts dans `reports/results/` |
| Comparaison des périodes | rapport §6, `reports/results/periods.json` |
| Classement des hypothèses par plausibilité | rapport §10 |
| Données complémentaires nécessaires | rapport §13 |
| Historique des mécanismes, contrôles et règles | `docs/historique.md` |

## Données

Les archives de la FDJ ne sont pas redistribuées dans ce dépôt public : ce sont des données tierces, comme le
prévoit déjà le `.gitignore` racine du dépôt. Pour reproduire l'analyse :

1. Téléchargez les archives de l'historique des résultats du Loto sur fdj.fr. Il y a cinq fichiers CSV, séparés
   par des points-virgules.
2. Placez-les dans `data/raw/`.
3. Vérifiez-les avec `make check-data`.

| Fichier | Période | Formule |
|---|---|---|
| `loto.csv` | mai 1976 - octobre 2008 | 6 numéros sur 49 + complémentaire, un puis deux tirages |
| `nouveau_loto.csv` | octobre 2008 - mars 2017 | 5 numéros sur 49 + numéro Chance (1-10) |
| `loto2017.csv` | mars 2017 - février 2019 | idem, nouveaux rangs, codes gagnants |
| `loto_201902.csv` | février 2019 - novembre 2019 | idem |
| `loto_201911.csv` | depuis novembre 2019 | tirage principal + 2nd tirage (5/49 sans Chance) |

Le rapport a été produit avec les versions dont les empreintes SHA-256 figurent dans `data/raw/SHA256SUMS`,
arrêtées au tirage du 12/12/2026. La FDJ complète le dernier fichier après chaque tirage. Une version plus
récente a donc une autre empreinte et allonge la dernière période : l'analyse reste valable, mais les chiffres
changent légèrement.

Les règles de tirage ont changé sept fois depuis 1976 (régimes R1 à R7, rapport §2). Aucune statistique ne
mélange deux régimes sans normalisation préalable.

## Installation et utilisation

Testé avec Python 3.13.

```bash
pip install -r requirements.txt
```

```bash
make check-data
```

```bash
make run
```

| Commande | Effet |
|---|---|
| `make run` (`python -m lotoforensics run`) | Analyse complète, puis figures et rapport : environ 12 min sur 4 cœurs |
| `make quick` | Vérification de bout en bout avec peu de simulations, résultats dans `reports_quick/` |
| `make data` (`python -m lotoforensics ingest`) | Base consolidée et contrôles qualité seulement |
| `make report` (`python -m lotoforensics report`) | Régénère figures et rapport depuis `reports/results/` |
| `python -m lotoforensics web` | Version web du rapport dans `reports/web/` (index.html et figures séparées) |
| `make strategie` (`python -m lotoforensics strategie --web`) | Phase 2 : analyses, backtest, figures, rapport et grilles du prochain bloc, environ 1 min |
| `make suivi` (`python -m lotoforensics suivi`) | Rejoue les analyses de suivi des points d'attention |
| `make test` | Tests unitaires |

Le rapport fourni a été produit avec la graine principale par défaut, 20261212. Toutes les graines aléatoires en
dérivent : deux exécutions avec les mêmes paramètres donnent les mêmes nombres, quel que soit le nombre de
processus.

Les tests unitaires vérifient les générateurs de référence par rapport à leurs valeurs publiées et aux
implémentations réelles (JDK `java.util.Random`, `rand()` de la glibc). Ils couvrent aussi les conversions
entre suites binaires et tirages, et, pour la phase 2, l'absence de fuite d'information : modifier les tirages
futurs ne change aucune grille passée.

## Structure

| Module | Rôle |
|---|---|
| `config.py` | Chemins, archives sources, définition des régimes de tirage R1 à R7 |
| `ingest.py`, `validate.py`, `database.py` | Import et normalisation des archives, contrôles d'intégrité, base SQLite et CSV |
| `datasets.py` | Flux d'analyse par régime et par tirage (jamais de mélange de règles différentes) |
| `nullmodel.py`, `combinatorics.py` | Modèle nul (tirage idéal) et lois exactes |
| `battery.py`, `montecarlo.py` | 55 statistiques de test, calibration Monte-Carlo, Westfall-Young, BH, Holm |
| `bitstream.py` | Sous-ensemble de NIST SP 800-22 et complexité linéaire (Berlekamp-Massey) |
| `periods.py` | Comparaison des périodes, des machines, des jours de tirage et des tirages d'un même jour |
| `codes.py` | Codes gagnants (depuis 2017) et Joker / Joker+ |
| `prng_zoo.py`, `power.py` | Zoo de générateurs (LCG, MT19937, xorshift, PCG, xoshiro, Philox, ChaCha20...) et étude de puissance |
| `seedsearch.py` | Recherche de graines : conventions naïves et fenêtre horaire autour du tirage |
| `followup.py` | Analyses de suivi des signaux (permutations, balayage, correction globale) |
| `figures.py`, `report.py`, `docmodel.py` | Figures et rapport Markdown/HTML, générés uniquement depuis `reports/results/` |
| `strategies.py` | Phase 2 : caractéristiques sans fuite, tests hors échantillon, stratégies A à E, backtest par blocs |
| `popularity.py` | Phase 2 : popularité des numéros mesurée par les nombres de gagnants, modèle et validation |
| `phase2.py`, `phase2_figures.py`, `phase2_report.py` | Phase 2 : orchestration, pré-enregistrement des grilles, figures et rapport |
| `pipeline.py`, `__main__.py` | Orchestration et interface en ligne de commande |

## Limites principales

- **Une seule source de données.** Toutes les valeurs viennent des archives FDJ. Une erreur de transcription
  dans l'archive ne peut pas être détectée sans source indépendante.
- **Historique documentaire incomplet.** Les sites fdj.fr et fdjunited.com étaient inaccessibles depuis
  l'environnement d'analyse. Les faits documentaires de `docs/historique.md` viennent d'extraits de moteurs de
  recherche, de documents réglementaires et de sources secondaires. Chacun est étiqueté selon son niveau de
  source.
- **Puissance finie.** 2 846 tirages 5/49 ne révèlent ni un biais de 2 % ni un générateur moderne. L'absence de
  signal ne prouve pas l'absence de défaut.

La liste complète des limites se trouve au §12 du rapport.
