# Peut-on identifier le générateur du Loto FDJ à partir des résultats publiés ?

*Analyse statistique indépendante des tirages 1976-2026, sans lien avec la FDJ ni l'ANJ · rapport généré par lotoforensics 1.0.0 · exécution du 2026-12-13 01:09:01 · graine 20261212 · 12 min de calcul*

> **Résumé**
>
> - **Réponse courte : non.** Les résultats publiés ne permettent d'identifier ni la famille ni l'implémentation d'un générateur. Pour les tirages principaux, c'est attendu : ils sont produits par des machines à boules (documenté, §3), et aucun test ne les distingue d'un tirage idéal.
> - **Ce que les données permettent quand même** : exclure les générateurs grossièrement défectueux. Les LCG à bits faibles, RANDU, un LCG 16 bits, une graine de 16 bits ou xorshift32 sans rejet seraient détectés dans 100 % de nos simulations, à volume de données égal. Les données bornent aussi un biais physique : un écart de ±10 % sur les probabilités des boules aurait été vu à coup sûr, alors qu'un écart de ±2 % resterait invisible (§8).
> - **Données** : 8 816 tirages issus de 5 fichiers officiels FDJ (du 19/05/1976 au 12/12/2026), 15 290 codes gagnants et 3 781 numéros Joker/Joker+. Les archives sont cohérentes. Une semaine (1976) et un tirage (04/11/2019) en sont absents (§2).
> - **Batterie** : 708 tests calibrés par Monte-Carlo sur 15 flux. Sur le flux de référence (5/49, 2008-2026), aucune des 55 statistiques n'a p ≤ 0,05, pour 2,75 attendues sous le hasard. Aucun flux principal n'est significatif après correction (meilleure p ajustée, corrigée pour 6 flux : 0,15).
> - **Un seul signal robuste (niveau Observation)** : de 2017 à 2019, deux tirages consécutifs partagent au moins 2 numéros 47 fois, contre 23,0 attendues. Le signal reste net après correction sur l'ensemble des tests (p ≈ 0,0010) et ne se retrouve dans aucune autre période. Il n'est pas expliqué : artefact d'archive, procédure ou hasard. Ce n'est pas une signature de PRNG (§4.4).
> - **Flux électroniques** (codes gagnants depuis 2017, Joker+) : aucune anomalie après correction. Le compteur séquentiel des codes montre deux époques (≈ 37 800, puis ≈ 47 900 codes par jour), avec une remise à zéro en novembre 2019 (§7).
> - **Recherche de graines** : aucune reproduction des tirages, ni par 126 combinaisons de conventions de graine (date, identifiant, heure) et de bibliothèques standard, ni par 41 millions de graines horaires par bibliothèque autour de 20 h 30 (MSVC, Java) (§9).
> - **Pour aller plus loin**, il faut des données que seules la FDJ ou l'ANJ détiennent : spécification et sorties brutes du générateur électronique, procès-verbaux des tirages 2017-2019 (§13).

## 1. Question, cadre de preuve et méthode

La question est de savoir si les résultats historiques contiennent des caractéristiques assez discriminantes pour remonter à la famille, voire à l'implémentation, du générateur des tirages. Nous la traitons comme un problème de tests d'hypothèses falsifiables, en distinguant trois niveaux de preuve.

| Niveau | Définition | Exigence minimale |
|---|---|---|
| Observation | Écart mesuré par rapport au modèle nul, avec sa p-valeur corrigée des tests multiples | Calcul reproductible ; correction pour le nombre de tests ; robustesse vérifiée |
| Hypothèse | Mécanisme proposé pour expliquer une observation (ex. « LCG à bits faibles ») | Prédiction testable sur d'autres statistiques ou d'autres données |
| Identification | Algorithme et paramètres retrouvés | Reproduction exacte de tirages qui n'ont pas servi à l'ajustement |

*Les trois niveaux de preuve utilisés dans tout le rapport.*

**Une ressemblance statistique n'est jamais une identification.** Un bon PRNG, un CSPRNG et une machine à boules bien réglée produisent des sorties statistiquement indiscernables : aucun test ne peut les départager. Les tests ne peuvent que rejeter des générateurs défectueux. Seule la reproduction exacte de tirages, connaissant l'algorithme et la graine, identifie une implémentation.

### Modèle nul H0

Chaque tirage est un sous-ensemble uniforme de k numéros parmi 49, ordre de sortie compris. Le numéro complémentaire est uniforme parmi les boules restantes et le numéro Chance uniforme sur 1 à 10. Les tirages sont indépendants. Les simulations du modèle nul utilisent PCG64 (numpy) et un mélange de Fisher-Yates partiel. Les lois exactes sont calculées par combinatoire quand elles sont connues : somme, nombre de numéros communs (hypergéométrique), paires consécutives, étendue, plus petit numéro, montées (loi eulérienne).

### Calibration et tests multiples

- Chaque statistique est comparée à sa loi sous H0, estimée par M simulations Monte-Carlo du même flux (M = 20 000 pour le flux de référence, 10 000 pour les autres flux principaux, 2 000 pour les sous-périodes).
- La p-valeur est bilatérale : p = min(1, 2·min(p_haut, p_bas)), avec p_haut = (1 + nombre de simulations ≥ observé)/(M + 1).
- Les tests multiples sont corrigés de trois façons. La p ajustée min-P de Westfall-Young, en une étape, porte sur toutes les statistiques d'un flux et tient compte de leurs corrélations. Benjamini-Hochberg la complète, et Holm s'applique aux familles de tests analytiques.
- La résolution est limitée : la plus petite p-valeur Monte-Carlo vaut 2/(M+1), et la p ajustée de Westfall-Young a un plancher d'environ 2S/(M+1) pour S statistiques. Quand un signal dépasse toutes les simulations, nous donnons aussi la p-valeur analytique exacte, si la loi nulle est connue.
- Seuil de décision : p ajustée ≤ 0,05. Un signal qui passe ce seuil reste une **Observation** tant qu'il n'est pas reproduit ou expliqué.

## 2. Données et normalisation

| Fichier | Archive FDJ | Formule | Contenu | Lignes | SHA-256 (début) |
|---|---|---|---|---|---|
| loto.csv | loto_197605 | 6/49+C | 6 numéros sur 49 + numéro complémentaire, mai 1976 - octobre 2008 | 4 858 | `4444f46a5e3350c9` |
| nouveau_loto.csv | loto_200810 | 5/49+N | 5 numéros sur 49 + numéro Chance (1-10), octobre 2008 - mars 2017 | 1 317 | `0823a148e8d177da` |
| loto2017.csv | loto_201703 | 5/49+N | même tirage, nouveaux rangs, codes gagnants, mars 2017 - février 2019 | 310 | `bb94c49747b0b841` |
| loto_201902.csv | loto_201902 | 5/49+N | même tirage, février 2019 - novembre 2019 | 107 | `3bdfb1024ae42a44` |
| loto_201911.csv | loto_201911 | 5/49+N | tirage principal + 2nd tirage (5/49 sans Chance) | 1 112 | `9f5647e839423cca` |

*Fichiers sources (archives officielles « historique des résultats » de la FDJ). Les empreintes complètes sont dans data/raw/SHA256SUMS et vérifiées à chaque exécution.*

| Régime | Dates | Formule | Tirages | Note |
|---|---|---|---|---|
| R1 | 19/05/1976 → 07/03/1984 | 6/49+C hebdomadaire | 407 | Un tirage par semaine, le mercredi (parfois jeudi, une fois vendredi). |
| R2 | 10/03/1984 → 08/09/1990 | 6/49+C bihebdomadaire | 679 | Ajout du tirage du samedi (premier samedi observé : 10/03/1984). |
| R3 | 12/09/1990 → 04/10/2008 | 6/49+C double tirage | 1 886 + 1 886 | Deux tirages successifs (1er et 2e) le même jour, mercredi et samedi. |
| R4 | 06/10/2008 → 04/03/2017 | 5/49+Chance | 1 317 | Nouveau Loto : 5 numéros sur 49 + numéro Chance sur 10. |
| R5 | 06/03/2017 → 25/02/2019 | 5/49+Chance (2017) | 310 | Même tirage ; nouvelle grille de gains, codes gagnants. |
| R6 | 27/02/2019 → 02/11/2019 | 5/49+Chance (2019) | 107 | Même tirage ; archive FDJ distincte. |
| R7 | 06/11/2019 → 12/12/2026 | 5/49+Chance + 2nd tirage | 1 112 + 1 112 | Tirage principal + 2nd tirage 5/49 sans numéro Chance (publié trié). |

*Régimes de tirage. Les bornes viennent des données et sont recoupées avec les règlements (docs/historique.md). « a + b » : 1er + 2e tirage.*

**Règle de normalisation : aucune analyse ne mélange deux régimes sans normalisation.** Les flux analysés sont les suivants.

| Flux | Description | Tirages | k | M | Statistiques |
|---|---|---|---:|---|---:|
| A_6x49_tous | Ancien Loto 6/49, tous tirages (1976-2008) | 4 858 | 6 | 10 000 | 47 |
| A_6x49_T1 | Ancien Loto, 1er tirage (1976-2008) | 2 972 | 6 | 10 000 | 47 |
| A_6x49_T2 | Ancien Loto, 2e tirage (1990-2008) | 1 886 | 6 | 10 000 | 47 |
| B_5x49_T1 | Loto 5/49 + Chance, tirage principal (2008-2026) | 2 846 | 5 | 20 000 | 55 |
| B_5x49_T2 | Loto, 2nd tirage (2019-2026) | 1 112 | 5 | 10 000 | 30 |
| N_5premiers_1976_2026 | 5 premières boules sorties (1976-2026) | 7 704 | 5 | 10 000 | 44 |
| P_R1 | Période R1 (1976-1984, hebdomadaire) | 407 | 6 | 2 000 | 47 |
| P_R2 | Période R2 (1984-1990, bihebdomadaire) | 679 | 6 | 2 000 | 47 |
| P_R3_T1 | Période R3_T1 (1990-2008, 1er tirage) | 1 886 | 6 | 2 000 | 47 |
| P_R3_T2 | Période R3_T2 (1990-2008, 2e tirage) | 1 886 | 6 | 2 000 | 47 |
| P_R4 | Période R4 (2008-2017) | 1 317 | 5 | 2 000 | 55 |
| P_R5 | Période R5 (2017-2019) | 310 | 5 | 2 000 | 55 |
| P_R6 | Période R6 (février-novembre 2019) | 107 | 5 | 2 000 | 55 |
| P_R7_T1 | Période R7_T1 (2019-2026, tirage principal) | 1 112 | 5 | 2 000 | 55 |
| P_R7_T2 | Période R7_T2 (2019-2026, 2nd tirage) | 1 112 | 5 | 2 000 | 30 |

*Flux analysés. M : simulations du modèle nul ; P_* : sous-périodes.*

Le seul flux qui traverse les régimes est « 5 premières boules 1976-2026 ». Il garde les 5 premières boules sorties de chaque tirage principal. Sous H0, les 5 premières boules d'un tirage uniforme de 6 parmi 49 forment un tirage uniforme de 5 parmi 49. La normalisation est donc exacte, à condition que l'ordre de sortie soit publié, ce qui est vérifié ci-dessous.

### Contrôles d'intégrité

| Contrôle | Statut | Nb | Détail |
|---|---|---:|---|
| unicite_date_tirage | OK | 0 | chaque couple (date, n° de tirage) est unique |
| lignes_identiques | OK | 0 | aucune ligne dupliquée |
| valeurs_et_combinaisons | OK | 0 | bornes, unicité intra-tirage, complémentaire, Chance, cohérence avec la combinaison triée publiée |
| jour_de_tirage | OK | 0 | libellé du jour cohérent avec la date dans tous les fichiers |
| couverture_calendaire | ATTENTION | 1 | dates de tirage attendues absentes : R1:semaine 1976-S22 |
| tirages_hors_calendrier | OK | 0 | tirages à une date hors calendrier habituel : aucun |
| completude_second_1990 | OK | 0 | 1886 jours avec 2e tirage sur 1886 jours de tirage du régime R3 |
| completude_second_2019 | OK | 0 | 1112 jours avec 2e tirage sur 1112 jours de tirage du régime R7 |
| frontieres_fichiers | ATTENTION | 1 | loto_201902.csv (2019-11-02) -> loto_201911.csv (2019-11-06) : date(s) attendue(s) absente(s) ['2019-11-04'] |
| numerotation_fdj | ATTENTION | 5 | 1987-01-03_T1: année d'identifiant 1986 ; 1988-01-02_T1: année d'identifiant 1987 ; 1993-01-02_T1: année d'identifiant 1992 ; 1994-01-01_T1: année d'identifiant 1993 ; 2019: saut de numérotation 131 -> 133 (2019-11-02 -> 2019-11-06) |
| ordre_de_sortie | OK | 0 | principal: 24/2846 tirages publiés triés (attendu 23.72 si ordre de sortie) ; principal: 3/2972 tirages publiés triés (attendu 4.13 si ordre de sortie) ; second_1990: 2/1886 tirages publiés triés (attendu 2.62 si ordre de sortie) ; … |

*Contrôles automatiques (data_quality_checks.csv) ; le détail de chaque anomalie est dans data_quality_issues.csv.*

- Semaine sans tirage : 1976-S22 (régime hebdomadaire). En 1976, 32 tirages, dont 5 un jeudi. Le premier tirage (19/05/1976) est 31-15-33-27-36-48, complémentaire 34.
- Le tirage du lundi 04/11/2019 (premier 2nd tirage) manque dans les deux archives qui l'encadrent. La numérotation officielle saute de 131 à 133. La paire « consécutive » 02/11 → 06/11/2019 est donc séparée par un tirage manquant.
- 21 identifiants de tirage tronqués ou mal formés. Ils sont sans effet, car la clé fiable est (date, n° de tirage).
- Joker+ indisponible pour 1 tirage(s) (02/07/2022).
- Le Joker de 1999-2006 n'est enregistré que sur les lignes du 2e tirage de loto.csv. L'import le récupère sur toute ligne du jour et vérifie la cohérence entre lignes.
- Ordre de sortie : 24 tirages principaux 5/49 sur 2 846 sont publiés triés, contre 23,7 attendus si les colonnes donnent l'ordre de sortie, qui est donc bien publié. Le 2nd tirage de 2019 est au contraire publié trié (1112/1112) : les tests fondés sur l'ordre ne lui sont pas appliqués.

## 3. Ce que l'on sait du mécanisme

La documentation (docs/historique.md, sources étiquetées par niveau de fiabilité) conditionne toute la recherche. **Une signature de PRNG n'est possible que pour les nombres produits par ordinateur.** Or les numéros principaux, le complémentaire, le numéro Chance et le 2nd tirage sortent de machines à boules à brassage gravitaire (Ryo-Catteau). Les sources primaires n'ont été consultées qu'à travers des extraits de moteur de recherche : elles sont à relire.

| Nombre publié | Production | Période |
|---|---|---|
| Numéros principaux 6/49 et complémentaire | Mécanique : Lantana, Tulipe, Stresa | 1976-2008 |
| Numéros principaux 5/49 | Mécanique : sphère Ipomée de 500 mm, 49 boules | depuis 2008 |
| Numéro Chance | Mécanique : petite sphère, 10 boules | depuis 2008 |
| 2nd tirage 5/49 | Mécanique : 3e sphère, 5 boules extraites simultanément | depuis le 04/11/2019 |
| Codes gagnants | Informatique : attribution aléatoire ou séquentielle, tirage parmi les codes attribués | depuis le 06/03/2017 |
| Joker | Mécanique : « 7 appareils à 10 boules » | 1999-2006 |
| Joker+ / Numéro 7 | Non précisé, puis « moyen électronique » ; bascule vers 2020 (date inconnue) | depuis 2006 |

*Origine de chaque nombre publié. Une clause du règlement autorise un tirage « par un moyen informatique ou mécanique » ; aucun usage n'est connu pour le Loto.*

![Chronologie des régimes, des machines et des flux électroniques.](figures/fig01_chronologie.png)

*Chronologie des régimes, des machines et des flux électroniques.*

Trois inconnues limitent l'analyse :

- les dates de renouvellement des sphères après 2008 ;
- la règle de rotation des jeux de boules, utilisés « à tour de rôle » ;
- la date exacte du passage du Joker+ à l'électronique.

Aucune étude académique publiée n'a testé l'aléa des tirages du Loto FDJ. Aucun incident public de tirage n'a été trouvé.

## 4. Batterie de tests sur les tirages

Le flux de référence est testé par 55 statistiques, réparties en 10 familles : Chance, collisions, entropie, indépendance sérielle, ordre/positions, paires, ruptures, réseau/spectral, structure, uniformité. Les tests spectraux (DFT discrète sur Z₄₉² et Z₄₉³) visent les structures en réseau des LCG. Les tests de collisions visent les graines courtes. Le glossaire (annexe A) décrit chaque statistique.

| Flux | Tirages | M | Stat. | p ≤ 0,05 (attendu) | p ≤ 0,01 (attendu) | Plus petite p | Statistique | p ajustée WY | WY × 6 flux |
|---|---|---|---:|---|---|---|---|---|---|
| Ancien Loto 6/49, tous tirages (1976-2008) | 4 858 | 10 000 | 47 | 6 (2,4) | 1 (0,47) | 0,0068 | loi du nombre de numéros ≤ 24 | 0,25 | 1 |
| Ancien Loto, 1er tirage (1976-2008) | 2 972 | 10 000 | 47 | 5 (2,4) | 1 (0,47) | 0,0068 | χ² d'uniformité de la boule sortie en position 3 | 0,24 | 1 |
| Ancien Loto, 2e tirage (1990-2008) | 1 886 | 10 000 | 47 | 4 (2,4) | 1 (0,47) | 6,0·10⁻⁴ | motifs d'ordre relatif (k! permutations) | 0,025 | 0,15 |
| Loto 5/49 + Chance, tirage principal (2008-2026) | 2 846 | 20 000 | 55 | 0 (2,8) | 0 (0,55) | 0,087 | loi du plus petit numéro | 0,99 | 1 |
| Loto, 2nd tirage (2019-2026) | 1 112 | 10 000 | 30 | 4 (1,5) | 0 (0,30) | 0,021 | loi de l'étendue (max - min) | 0,41 | 1 |
| 5 premières boules sorties (1976-2026) | 7 704 | 10 000 | 44 | 5 (2,2) | 0 (0,44) | 0,012 | somme des χ² d'uniformité par position de sortie | 0,39 | 1 |

*Flux principaux. « WY × 6 flux » : p ajustée de Westfall-Young multipliée par le nombre de flux principaux (Bonferroni).*

Sur les 270 tests des flux principaux, 24 ont p ≤ 0,05 (13,5 attendus) et 3 ont p ≤ 0,01 (2,7 attendus). Ces flux se recouvrent : « tous tirages » contient les 1er et 2e tirages, et « 5 premières boules » contient presque tout. Les comptes ne sont donc pas indépendants. Sur les 4 flux disjoints (1er et 2e tirages 6/49, tirages principal et 2nd 5/49), on trouve 13 tests à p ≤ 0,05 pour 8,9 attendus. **Aucun flux principal n'est significatif après correction** : la plus petite p ajustée, corrigée pour 6 flux, vaut 0,15.

| Sous-période | Tirages | p ≤ 0,05 (att.) | p ≤ 0,01 (att.) | Plus petite p | Statistique | p ajustée WY |
|---|---|---|---|---|---|---|
| R1 (1976-1984, hebdomadaire) | 407 | 1 (2,4) | 0 (0,47) | 0,046 | χ² maximal sur fenêtre glissante (balayage) | 0,80 |
| R2 (1984-1990, bihebdomadaire) | 679 | 0 (2,4) | 0 (0,47) | 0,075 | Ljung-Box (20 retards) sur la série des sommes | 0,96 |
| R3_T1 (1990-2008, 1er tirage) | 1 886 | 3 (2,4) | 1 (0,47) | 0,0030 | χ² d'uniformité de la boule sortie en position 3 | 0,12 |
| R3_T2 (1990-2008, 2e tirage) | 1 886 | 4 (2,4) | 2 (0,47) | 0,0010 | motifs d'ordre relatif (k! permutations) | 0,039 |
| R4 (2008-2017) | 1 317 | 2 (2,8) | 0 (0,55) | 0,020 | loi de la somme des numéros | 0,61 |
| R5 (2017-2019) | 310 | 8 (2,8) | 5 (0,55) | 0,0010 | loi du nombre de numéros communs avec le tirage précédent | 0,046 |
| R6 (février-novembre 2019) | 107 | 2 (2,8) | 0 (0,55) | 0,012 | loi du nombre de numéros impairs | 0,40 |
| R7_T1 (2019-2026, tirage principal) | 1 112 | 3 (2,8) | 1 (0,55) | 0,0100 | test des runs de la somme autour de sa médiane | 0,37 |
| R7_T2 (2019-2026, 2nd tirage) | 1 112 | 3 (1,5) | 0 (0,30) | 0,017 | collisions de quadruplets (entropie de collision) | 0,35 |

*Sous-périodes (M = 2 000 ; plancher de la p ajustée ≈ 0,05). Le plancher de résolution limite la p ajustée ; voir §4.4 pour le signal de R5.*

![Écart standardisé de chaque numéro, par flux.](figures/fig02_frequences.png)

*Écart standardisé de chaque numéro, par flux.*

![Carte des p-valeurs (−log₁₀ p) : statistiques × flux.](figures/fig03_carte_pvaleurs.png)

*Carte des p-valeurs (−log₁₀ p) : statistiques × flux.*

![Les p-valeurs de chaque flux principal suivent la loi uniforme attendue sous H0 (bande de confiance simultanée).](figures/fig04_qq_pvaleurs.png)

*Les p-valeurs de chaque flux principal suivent la loi uniforme attendue sous H0 (bande de confiance simultanée).*

χ² d'uniformité année par année : 5 années-flux sur 78 ont p ≤ 0,05, pour 3,9 attendues. La plus petite p-valeur est 0,0023 (1982, ancien Loto, 1er tirage).

![χ² d'uniformité par année et par flux.](figures/fig06_chi2_annuel.png)

*χ² d'uniformité par année et par flux.*

### 4.4 Point d'attention : numéros communs entre tirages consécutifs (2017-2019)

Dans la sous-période R5 (du 06/03/2017 au 25/02/2019, 310 tirages), la statistique « loi du nombre de numéros communs avec le tirage précédent » s'écarte fortement de H0 (p analytique 1,4·10⁻⁶). Deux tirages consécutifs partagent exactement 2 numéros 45 fois, contre 21,5 attendues. Le nombre moyen de numéros communs passe de 0,510 (attendu) à 0,631.

| Régime | Paires | 0 commun | 1 | 2 | 3 ou plus | Moyenne | p (χ², 3 ddl) |
|---|---|---|---|---|---|---|---|
| R4 | 1 316 | 773 (749,5) | 444 (468,4) | 88 (91,4) | 11 (6,7) | 0,496 | 0,18 |
| R5 | 309 | 163 (176,0) | 99 (110,0) | 45 (21,5) | 2 (1,6) | 0,631 | 3,6·10⁻⁶ |
| R6 | 106 | 61 (60,4) | 36 (37,7) | 8 (7,4) | 1 (0,5) | 0,519 | 0,91 |
| R7 | 1 111 | 634 (632,7) | 393 (395,5) | 80 (77,2) | 4 (5,6) | 0,509 | 0,90 |

*Numéros communs entre tirages principaux consécutifs, par régime 5/49 : observé (attendu sous H0, loi hypergéométrique).*

| Retard (tirages) | Paires | ≥ 2 communs | Attendu |
|---:|---|---:|---|
| 1 | 309 | 47 | 23,0 |
| 2 | 308 | 21 | 23,0 |
| 3 | 307 | 26 | 22,9 |
| 4 | 306 | 26 | 22,8 |
| 5 | 305 | 19 | 22,7 |
| 6 | 304 | 26 | 22,7 |

*R5 : l'excès n'existe qu'entre tirages immédiatement consécutifs.*

| Trimestre | Paires | ≥ 2 communs | Attendu |
|---|---:|---:|---|
| 2016T1 | 39 | 4 | 2,9 |
| 2016T2 | 39 | 3 | 2,9 |
| 2016T3 | 39 | 1 | 2,9 |
| 2016T4 | 40 | 2 | 3,0 |
| 2017T1 | 38 | 4 | 2,8 |
| 2017T2 | 39 | 8 | 2,9 |
| 2017T3 | 40 | 6 | 3,0 |
| 2017T4 | 39 | 4 | 2,9 |
| 2018T1 | 39 | 1 | 2,9 |
| 2018T2 | 39 | 5 | 2,9 |
| 2018T3 | 39 | 12 | 2,9 |
| 2018T4 | 40 | 6 | 3,0 |
| 2019T1 | 38 | 3 | 2,8 |
| 2019T2 | 39 | 5 | 2,9 |
| 2019T3 | 40 | 4 | 3,0 |
| 2019T4 | 38 | 1 | 2,8 |

*Répartition dans le temps (2016-2019). L'excès couvre 2017-2018, avec un pic au 3e trimestre 2018.*

Vérifications de robustesse :

- **Permutation** : mélanger l'ordre des 310 tirages de R5 conserve chaque tirage, donc toute particularité de composition, et ne garde que l'effet d'ordre. On obtient p < 1,0·10⁻⁴ (20 000 permutations, moyenne 22,5).
- **Spécificité** : rien de tel en R4, R6 ou R7, ni au retard 2 à 6 dans R5.
- **Calendrier** : l'excès touche aussi bien les paires à 2 jours d'écart (33 contre 15,4) que celles à 3 jours d'écart (14 contre 7,7).
- **Positions de sortie** : 19 % des numéros partagés sortent à la même position que la veille, pour 20 % attendus. Ce n'est pas une copie de colonne d'un tirage à l'autre.
- **Numéros concernés** : ils sont variés ; les plus fréquents sont 15 (7×), 40 (5×), 1 (5×), 2 (4×), 6 (4×). Aucune boule particulière ne domine, et les fréquences marginales de R5 sont normales.
- **Recherche partout ailleurs dans le temps** : un balayage de toutes les fenêtres de plus de 30 paires entre 2008 et 2026 retrouve la fenêtre du 08/02/2017 au 18/02/2019 (taux 15,4 %, contre 7,5 % attendus). p = 0,0060 pour le maximum sur toutes les fenêtres (500 simulations). Les bornes trouvées par le balayage, sans indication, coïncident presque avec celles de l'archive loto2017.csv.
- **Correction globale** : p analytique × 708 tests de la batterie = 0,0010. Le test binomial sur « ≥ 2 communs », corrigé de la même façon, donne 0,0020.

> **Niveau de preuve : Observation (non expliquée)**
>
> - Le signal est robuste dans les données publiées. Il survit à une correction de Bonferroni sur tous les tests de la batterie au seuil de 5 %, mais pas au seuil d'une « découverte » (5σ, p < 3·10⁻⁷). Les analyses de suivi sont postérieures à la détection : leurs p-valeurs sont descriptives.
> - **Hypothèse H-a, artefact d'archive** : des lignes de loto2017.csv seraient erronées (saisie, reconstitution). Arguments pour : l'effet suit les bornes du fichier et disparaît exactement avec l'archive suivante, sans changement de règle connu en février 2019. Arguments contre : le fichier est cohérent en interne (combinaison triée, jours), et les numéros partagés ne sont pas aux mêmes positions. **Test décisif** : comparer ces 310 tirages à une source indépendante (procès-verbaux d'huissier, presse de l'époque, vidéos des tirages).
> - **Hypothèse H-b, effet de procédure ou de matériel en 2017-2019** : rechargement des boules du tirage précédent, brassage plus court, jeu de boules, sphère. Arguments contre : la forme (excès à exactement 2, déficit à 1) ne colle pas à un simple modèle de « boule collante », et l'effet touche aussi les paires séparées de 3 jours. **Test décisif** : journaux de tirage (jeu de boules, durée de brassage, machine) de 2016 à 2019.
> - **Hypothèse H-c, hasard** : p ≈ 10⁻³ après correction. C'est peu probable sans être exclu, compte tenu du caractère exploratoire de l'ensemble. **Test** : aucun avec les données publiques, car la période est close. Une source indépendante (H-a) trancherait aussi H-c.
> - Dans tous les cas, **ce n'est pas une signature de PRNG** : les tirages de 2017-2019 sont physiques, et l'effet ne correspond à aucune famille de générateur du zoo (§8).

### 4.5 Point d'attention secondaire : motifs d'ordre du 2e tirage (1990-2008)

Le χ² des 720 motifs d'ordre relatif des 6 boules du 2e tirage vaut 851, pour 719 ddl (z = 3,49, p analytique 4,7·10⁻⁴). Après la correction de Westfall-Young et pour 6 flux, p = 0,15. L'écart est diffus : la cellule maximale compte 9 tirages, pour 2,62 attendus. Il est réparti dans le temps (1990-1995 : z = 1,66 ; 1996-2001 : z = 0,38 ; 2002-2007 : z = 0,87 ; 2008 : z = −0,18). Il ne se retrouve pas sur le 1er tirage des mêmes jours, avec la même machine (z = −1,00). Le même motif ne sort jamais au 1er et au 2e tirage d'un même jour (0 cas, pour 2,6 attendus). **Niveau : Observation non significative après correction.** L'explication la plus simple est une fluctuation parmi les nombreux tests.

### 4.6 Plus petites p-valeurs nominales des flux principaux

| Flux | Statistique | z | p Monte-Carlo | p analytique | p ajustée WY |
|---|---|---|---|---|---|
| A_6x49_T2 | motifs d'ordre relatif (k! permutations) | 3,51 | 6,0·10⁻⁴ | 4,7·10⁻⁴ | 0,025 |
| A_6x49_T1 | χ² d'uniformité de la boule sortie en position 3 | −2,23 | 0,0068 | 1 | 0,24 |
| A_6x49_tous | loi du nombre de numéros ≤ 24 | 3,85 | 0,0068 | 0,0035 | 0,25 |
| A_6x49_T2 | test spectral discret 2D (paires consécutives d'un tirage) | 3,52 | 0,011 | — | 0,36 |
| N_5premiers_1976_2026 | somme des χ² d'uniformité par position de sortie | −2,40 | 0,012 | 1 | 0,39 |
| N_5premiers_1976_2026 | homogénéité de la loi des valeurs entre positions de sortie | −2,31 | 0,014 | — | 0,44 |

*Aucune ne résiste à la correction pour le nombre de statistiques. La p analytique des χ² ne teste que l'excès (χ² trop grand) : un χ² trop petit (z < 0, tirage « trop régulier ») donne une p analytique proche de 1, mais une p Monte-Carlo bilatérale faible.*

## 5. Tests génériques sur flux binaires (NIST SP 800-22, Berlekamp-Massey)

Les tirages sont convertis en bits sans biais : chaque tirage est transformé en entier, et seules les valeurs inférieures à la plus grande puissance de 2 possible sont gardées (échantillonnage par rejet). On applique ensuite 13 tests NIST SP 800-22, calibrés empiriquement sur 100 flux nuls de même taille. La complexité linéaire (Berlekamp-Massey) est mesurée sur des suites de bits dérivées : parité des boules, bit de poids faible, parité de la somme et du numéro Chance. Une suite issue d'un registre linéaire court (LFSR, bits faibles d'un LCG modulo 2^k) aurait une complexité très inférieure à n/2.

| Flux | Tests | Bits (NIST) | Plus petite p | p empirique min | Holm (dans le flux) |
|---|---:|---|---|---|---|
| Ancien Loto 6/49, tous tirages (1976-2008) | 17 | 116 850 | 0,0021 | 0,0099 | 0,036 |
| Ancien Loto, 1er tirage (1976-2008) | 17 | 71 440 | 0,020 | 0,020 | 0,35 |
| Ancien Loto, 2e tirage (1990-2008) | 17 | 45 410 | 0,031 | 0,030 | 0,53 |
| Loto 5/49 + Chance, tirage principal (2008-2026) | 18 | 82 894 | 0,16 | 0,11 | 1 |
| Loto, 2nd tirage (2019-2026) | 16 | 12 640 | 0,067 | 0,099 | 1 |
| 5 premières boules sorties (1976-2026) | 16 | 121 608 | 0,14 | 0,13 | 1 |

*NIST SP 800-22 et complexité linéaire, par flux.*

Au total, 101 tests sont menés, dont 1 à p ≤ 0,01 (1,0 attendu) et 10 à p ≤ 0,05 (5,1 attendus, flux en partie recouvrants). Toutes les complexités linéaires sont à moins de 3 de n/2, la valeur attendue pour une suite aléatoire. **Aucun registre linéaire court n'engendre ces bits.**

La plus petite p corrigée dans son flux (complexité linéaire NIST, blocs de 500 bits, Ancien Loto 6/49, tous tirages (1976-2008)) vaut 0,036 après Holm, soit 0,22 après correction pour les 6 flux. Elle n'apparaît dans aucun des deux sous-flux qui composent ce flux (1er et 2e tirages) : c'est une fluctuation.

## 6. Comparaison des périodes

| Comparaison | Statistique | p |
|---|---|---|
| Homogénéité des fréquences entre les 8 régimes et tirages | 285,4 | 0,42 |
| Machines (5 premières boules : 1976-1990, 1990-2008, 2008-2026) | 79,4 | 0,51 |
| Jours de tirage, R2 | 59,7 | 0,080 |
| Jours de tirage, R3 | 46,0 | 0,71 |
| Jours de tirage, 2008-2026 | 80,7 | 0,62 |
| Numéro Chance, R4 à R7 | 37,5 | 0,19 |
| Numéros communs 1er / 2e tirage du même jour (R3) | 2,7 | 0,61 |
| Numéros communs tirage principal / 2nd tirage (R7) | 3,6 | 0,46 |

*Comparaisons entre périodes. Les p-valeurs Monte-Carlo simulent chaque groupe avec son propre nombre de tirages et son propre k.*

Les fréquences des numéros sont homogènes entre régimes, entre machines et entre jours de tirage. Les résidus standardisés des régimes ne sont pas corrélés entre eux (corrélation moyenne −0,004, p = 0,89) : aucun numéro n'est systématiquement favorisé d'une période à l'autre, ce qu'aurait produit un biais durable de boule ou de machine. Le 1er et le 2e tirage d'un même jour sont indépendants.

![Corrélations des écarts standardisés des 49 numéros entre périodes.](figures/fig07_periodes.png)

*Corrélations des écarts standardisés des 49 numéros entre périodes.*

## 7. Flux électroniques : codes gagnants et Joker

Ce sont les seuls nombres publiés qui sont produits, au moins en partie, par ordinateur, donc les seuls où une signature de PRNG est a priori possible.

### 7.1 Codes gagnants (depuis mars 2017)

15 290 codes publiés, soit 1 529 tirages × 10. 14 878 sont dans la plage d'attribution aléatoire (A 0000 0000 - V 8214 7230) et 412 dans la plage séquentielle (V 8214 7231 et au-delà). Le règlement précise que les gagnants sont tirés parmi les seuls codes attribués : la loi attendue est donc un mélange, et non l'uniforme sur l'espace théorique.

| Test | p | p Holm |
|---|---|---|
| dernier chiffre = clé « ponderee_1a7_mod10 » des 7 premiers (attendu 10 %) | 0,037 | 1 |
| χ² d'uniformité des lettres A–V (V pondérée par sa part de plage) | 0,043 | 1 |
| NIST SP 800-22 : serie_m8_p1 | 0,044 | 1 |
| χ² d'uniformité de l'index modulo 2 | 0,064 | 1 |
| NIST SP 800-22 : frequence_blocs_M128 | 0,11 | 1 |
| NIST SP 800-22 : serie_m8_p2 | 0,11 | 1 |
| Kolmogorov-Smirnov de l'index du code sur la plage aléatoire | 0,13 | 1 |
| NIST SP 800-22 : entropie_approchee_m8 | 0,14 | 1 |
| χ² d'uniformité du chiffre en position 8 (codes A–U) | 0,15 | 1 |
| χ² d'uniformité de l'index modulo 4 | 0,17 | 1 |

*Les 10 plus petites p-valeurs parmi les 45 tests sur les codes (correction de Holm).*

- Lettres, chiffres par position, somme, paires adjacentes, KS sur l'index et modulos m = 2 à 1 000 : aucune p de Holm sous 0,05 sur 45 tests.
- Pas de chiffre de contrôle : la règle de Luhn est vérifiée par 9,9 % des codes (10 % attendus au hasard), et quatre autres règles courantes ne le sont pas davantage.
- Aucun doublon, aucun tirage publié trié. NIST sur 452 228 bits : aucun rejet après correction.
- Ordre de publication des 10 codes et corrélation d'un tirage au suivant : conformes au hasard.

| Époque | Codes | Premier | Dernier | Codes par jour | R² |
|---|---:|---|---|---|---|
| 20/03/2017 → 02/11/2019 | 103 | V 8306 8097 | W 1975 9673 | 37 776 | 0,9968 |
| 13/11/2019 → 02/12/2026 | 309 | V 8279 1117 | X 0196 2932 | 47 864 | 0,9982 |

*Plage séquentielle : la position du code gagnant croît linéairement avec la date (compteur de prises multiples).*

Les codes de la plage séquentielle suivent un compteur. Leur position progresse de ≈ 37 800 codes par jour de 2017 à 2019. Le compteur est remis à zéro entre le 02/11 et le 13/11/2019, c'est-à-dire à la réforme du 2nd tirage, puis progresse de ≈ 47 900 codes par jour. C'est une information sur le volume de prises multiples, pas sur le générateur.

![Codes gagnants : compteur séquentiel et lettres.](figures/fig08_codes.png)

*Codes gagnants : compteur séquentiel et lettres.*

### 7.2 Joker, Joker+ et Numéro 7

3 781 numéros à 7 chiffres sont analysés sur trois périodes : Joker, « 7 appareils à 10 boules » (1999-2006) ; Joker+ avant 2020 ; Joker+ et Numéro 7 depuis le 20/04/2020, période présumée électronique. Les tests portent sur l'uniformité par position, la somme, le nombre de chiffres distincts, les paires et transitions, les répétitions d'un tirage au suivant, les collisions et NIST. 6 des 108 tests ont p ≤ 0,05 (5,4 attendus), et aucun ne survit à la correction de Holm.

- Rupture testée au 20/04/2020 (χ² avant/après, 63 ddl) : p = 0,87.
- Balayage de toutes les dates de rupture, tous Joker : maximum au 01/07/2023, p de permutation = 0,88.
- Balayage sur le Joker+ seul : maximum au 10/02/2010, p de permutation = 0,062 (non significatif au seuil de 5 %).
- Il n'y a donc pas de trace statistique de la bascule vers l'électronique. C'est attendu si l'ancien et le nouveau mode sont tous deux de bonne qualité. La bascule n'est pas identifiable dans les résultats.

![Joker : balayage des ruptures et nombre de chiffres distincts.](figures/fig09_joker.png)

*Joker : balayage des ruptures et nombre de chiffres distincts.*

## 8. Puissance : qu'aurait-on pu détecter ?

Un résultat négatif n'a de valeur que si l'on sait ce qu'il aurait pu révéler. Pour chaque entrée d'un « zoo » de générateurs et de biais physiques, 20 historiques synthétiques ont été produits, avec la forme exacte du flux de référence (5/49 + Chance, même nombre de tirages). La même chaîne d'analyse leur est appliquée, avec quatre volets au risque familial de 5 % : batterie Monte-Carlo (Westfall-Young), p-valeurs analytiques (Bonferroni), complexité linéaire et NIST. « Global » signifie qu'au moins un volet détecte au seuil 5 %/4. Chaque générateur est associé à un algorithme de tirage précis (Fisher-Yates, modulo, échelle flottante, rejet), car c'est souvent ce couple qui crée ou efface un défaut.

| Générateur et algorithme de tirage | Famille | Défaut attendu | Global | Batterie | Analytique | Compl. lin. | NIST |
|---|---|---|---|---|---|---|---|
| Modèle nul (PCG64, Fisher-Yates vectorisé) | contrôle | non détecté | 0 % | 5 % | 0 % | 0 % | 25 % |
| ChaCha20 + Fisher-Yates | CSPRNG | non détecté | 10 % | 10 % | 10 % | 5 % | 0 % |
| SHA-256 CTR + rejet | CSPRNG/DRBG | non détecté | 10 % | 10 % | 5 % | 5 % | 0 % |
| MT19937 + random.sample (Python) | PRNG F2-linéaire | non détecté | 5 % | 0 % | 10 % | 5 % | 0 % |
| PCG64 + Generator.choice (numpy) | PRNG (LCG permuté) | non détecté | 15 % | 10 % | 5 % | 5 % | 25 % |
| xoshiro256** + Fisher-Yates | PRNG F2-linéaire brouillé | non détecté | 5 % | 5 % | 10 % | 0 % | 0 % |
| Philox4x64 + échelle flottante | PRNG à compteur | non détecté | 15 % | 10 % | 10 % | 10 % | 0 % |
| MINSTD + échelle flottante | LCG premier | non détecté | 5 % | 5 % | 10 % | 0 % | 0 % |
| rand() MSVC + modulo | LCG 2^32 tronqué | biais modulo infime | 0 % | 0 % | 0 % | 5 % | 0 % |
| xorshift128 + modulo | PRNG F2-linéaire | complexité linéaire | 5 % | 5 % | 0 % | 0 % | 0 % |
| xorshift32 + modulo | PRNG F2-linéaire | complexité linéaire | 5 % | 10 % | 10 % | 15 % | 0 % |
| LCG32 état complet + modulo | LCG 2^32 | bits faibles périodiques | 100 % | 100 % | 100 % | 0 % | 25 % |
| xorshift32 + Fisher-Yates modulo (sans rejet) | PRNG F2-linéaire | complexité linéaire <= 32 | 100 % | 10 % | 15 % | 100 % | 0 % |
| LCG32 état complet + Fisher-Yates modulo | LCG 2^32 | parité de Chance figée | 100 % | 100 % | 100 % | 100 % | 100 % |
| LCG16 + modulo | LCG minuscule | période courte | 100 % | 100 % | 100 % | 0 % | 25 % |
| RANDU + échelle flottante | LCG défectueux | réseau 3D (15 plans) | 100 % | 100 % | 5 % | 0 % | 0 % |
| MT19937 réinitialisé à chaque tirage (graine 16 bits) | graine faible | collisions | 100 % | 100 % | 5 % | 0 % | 0 % |
| MT19937 réinitialisé avec la date (AAAAMMJJ) | graine prévisible | invisible statistiquement | 0 % | 0 % | 0 % | 0 % | 0 % |
| Boules pondérées ±2 % (24 vs 25 boules) | biais physique | — | 0 % | 0 % | 0 % | 0 % | 0 % |
| Boules pondérées ±5 % | biais physique | — | 50 % | 50 % | 55 % | 0 % | 0 % |
| Boules pondérées ±10 % | biais physique | — | 100 % | 100 % | 100 % | 0 % | 0 % |
| Poids linéaire en fonction du numéro (±10 %) | biais physique | — | 95 % | 95 % | 95 % | 5 % | 0 % |
| Une boule 20 % plus « probable » | biais physique | — | 10 % | 20 % | 25 % | 0 % | 0 % |

*Taux de détection (20 historiques par entrée ; NIST sur 4). Le modèle nul et les générateurs sains donnent le taux de fausses alarmes.*

- **Détectés à coup sûr** (≥ 80 %) : LCG32 état complet + modulo ; xorshift32 + Fisher-Yates modulo (sans rejet) ; LCG32 état complet + Fisher-Yates modulo ; LCG16 + modulo ; RANDU + échelle flottante ; MT19937 réinitialisé à chaque tirage (graine 16 bits) ; Boules pondérées ±10 % ; Poids linéaire en fonction du numéro (±10 %).
- **Indétectables avec ces données** : ChaCha20 + Fisher-Yates ; SHA-256 CTR + rejet ; MT19937 + random.sample (Python) ; PCG64 + Generator.choice (numpy) ; xoshiro256** + Fisher-Yates ; Philox4x64 + échelle flottante ; MINSTD + échelle flottante ; rand() MSVC + modulo ; xorshift128 + modulo ; xorshift32 + modulo ; MT19937 réinitialisé avec la date (AAAAMMJJ). Ces générateurs ne sont donc pas exclus par les tests : leur absence de signal ne dit rien.
- MT19937 réinitialisé chaque jour avec la date (AAAAMMJJ) est statistiquement invisible, mais il est prévisible. Seule la recherche de graines (§9) peut le tester.

![Taux de détection global par générateur (historiques simulés).](figures/fig05_puissance.png)

*Taux de détection global par générateur (historiques simulés).*

| Flux | Tirages | Puissance | Écart relatif RMS détectable |
|---|---|---|---|
| Loto 5/49 + Chance, tirage principal (2008-2026) | 2 846 | 50 % | 3,4 % |
| Loto 5/49 + Chance, tirage principal (2008-2026) | 2 846 | 80 % | 4,4 % |
| Ancien Loto 6/49, tous tirages (1976-2008) | 4 858 | 50 % | 2,4 % |
| Ancien Loto 6/49, tous tirages (1976-2008) | 4 858 | 80 % | 3,0 % |
| 5 premières boules sorties (1976-2026) | 7 704 | 50 % | 2,1 % |
| 5 premières boules sorties (1976-2026) | 7 704 | 80 % | 2,7 % |
| Période R7_T1 (2019-2026, tirage principal) | 1 112 | 50 % | 5,4 % |
| Période R7_T1 (2019-2026, tirage principal) | 1 112 | 80 % | 7,0 % |

*Plus petit biais des probabilités des 49 numéros détectable par le χ² global (α = 5 %), calcul analytique par la loi du χ² non centrée.*

![Biais détectable en fonction du nombre de tirages.](figures/fig11_biais_detectable.png)

*Biais détectable en fonction du nombre de tirages.*

## 9. Recherche de graines

Cette section teste directement l'hypothèse d'un générateur standard initialisé avec une graine prévisible, au niveau Identification : la seule preuve recevable serait la reproduction exacte de tirages. Les tirages principaux sont physiques ; ce test sert donc de contrôle de falsification, et il est surtout pertinent pour le Joker+ électronique.

- **Conventions déterministes** : 84 hypothèses sur les tirages principaux (6/49 et 5/49). Elles croisent Python random, numpy RandomState et Generator, rand() MSVC et glibc, java.util.Random avec, comme graine, la date (AAAAMMJJ, JJMMAAAA), l'identifiant FDJ, le rang du tirage, l'heure Unix de 20 h 15 ou de minuit. Aucune reproduction exacte. La plus petite p du recouvrement moyen est 0,020, soit 0,83 après Bonferroni.
- **Joker+ électronique** (depuis le 20/04/2020) : 42 hypothèses, aucune reproduction (p de Bonferroni minimale 1).

| Bibliothèque | Graines testées | Coïncidences attendues | Observées | p (Poisson) | Chance aussi correcte | p KS des décalages |
|---|---|---|---:|---|---:|---|
| msvc_rand | 40 985 246 | 21,5 | 13 | 0,070 | 0 | 9,1·10⁻⁴ |
| java_util_Random | 40 985 246 | 21,5 | 19 | 0,69 | 0 | 0,42 |

*Fenêtre de ±7 200 s autour de 20 h 30 (heure de Paris) pour chaque tirage 5/49 : nombre de graines qui reproduisent les 5 numéros.*

Le nombre de coïncidences est celui qu'on attend du seul hasard (environ une graine sur 1,9 million reproduit un tirage donné). Le numéro Chance n'est jamais reproduit en même temps. Un générateur réellement initialisé par l'heure aurait donné une coïncidence par tirage, soit des milliers. Les décalages des coïncidences MSVC ne sont pas uniformes (KS p = 9,1·10⁻⁴), mais ces coïncidences sont moins nombreuses que prévu. Sous permutation des tirages entre les dates, le KS reste bien calibré (4 permutations, p de 0,23 à 0,99). La valeur observée est donc une p nominale, à lire au milieu des quelque 130 tests de cette section : elle ne survit pas à la correction.

![Recherche de graines : écart standardisé de chaque hypothèse.](figures/fig10_graines.png)

*Recherche de graines : écart standardisé de chaque hypothèse.*

## 10. Classement des hypothèses

| Hypothèse | Données | Niveau | Plausibilité | Pour | Contre |
|---|---|---|---|---|---|
| Tirages principaux (boules) conformes à H0 | Tous les flux 1976-2026 | Observation (absence d'écart) | Très élevée | Documentation : machines, huissier, TV ; aucune p ajustée ≤ 0,05 hors R5 | Écart R5 (2017-2019) |
| Tirages principaux produits par un PRNG moderne ou un CSPRNG | Tirages principaux | Hypothèse non testable statistiquement | Très faible | — | Documentation (tirages physiques télévisés) ; indiscernable par construction |
| Générateur défectueux (LCG à bits faibles, RANDU, LCG 16 bits, graine 16 bits, xorshift32 sans rejet) | Tous les flux de tirages | Exclue | Quasi nulle | — | Puissance de 100 % et aucun signal ; complexités linéaires ≈ n/2 |
| Biais physique de boule ou de machine ≥ ±10 % | Tirages principaux | Exclue | Quasi nulle | — | Puissance de 100 % ; fréquences homogènes entre périodes |
| Biais physique de ±2 à 5 % | Tirages principaux | Non exclue | Indéterminée | — | Puissance de 0 à 50 % |
| Codes gagnants : DRBG ou PRNG certifié de bonne qualité | Codes 2017-2026 | Hypothèse compatible | Élevée | Homologation ANJ des générateurs (2022) ; aucun écart sur 45 tests | Algorithme non public |
| Codes gagnants : PRNG grossièrement défectueux | Codes 2017-2026 | Exclue (qualitativement) | Très faible | — | Modulos, NIST sur 452 000 bits, collisions conformes |
| Joker+ électronique ~2020 : PRNG ou CSPRNG standard | Joker+ 2020-2026 | Hypothèse compatible | Élevée | Règlement 2025 (« moyen électronique ») | Aucune rupture visible ; famille non identifiable |
| Graine prévisible (date, identifiant, heure) avec une bibliothèque standard | Tirages 6/49 et 5/49, Joker+ | Exclue pour les combinaisons testées | Très faible | — | Aucune reproduction (126 conventions ; ±2 h autour de 20 h 30 pour MSVC et Java) |
| Écart R5 : artefact d'archive (H-a) | Tirages 2017-2019 | Hypothèse | Moyenne | Suit exactement les bornes du fichier | Cohérence interne du fichier ; positions non copiées |
| Écart R5 : procédure ou matériel (H-b) | Tirages 2017-2019 | Hypothèse | Moyenne à faible | Spécifique au retard 1 | Forme du signal ; touche aussi les écarts de 3 jours |
| Écart R5 : hasard (H-c) | Tirages 2017-2019 | Hypothèse | Faible | Contexte exploratoire | p ≈ 10⁻³ après correction globale |
| Motifs d'ordre du 2e tirage 1990-2008 : écart réel | 2e tirage 6/49 | Observation non significative | Faible | z = 3,5 nominal | Non significatif après correction, diffus, absent du 1er tirage |

*Hypothèses classées par plausibilité. « Exclue » signifie que la puissance était suffisante et que l'effet attendu est absent.*

## 11. Réponse à la question centrale

**Peut-on identifier, dans les résultats historiques, des caractéristiques assez discriminantes pour remonter à la famille, voire à l'implémentation, du générateur de la FDJ ? Non, et ce n'est pas faute d'avoir cherché.**

1. **Pour les tirages principaux (1976-2026)**, il n'y a pas de générateur logiciel à identifier : les numéros sortent de machines à boules. Les tests confirment un tirage indiscernable d'un tirage idéal, sur 50 ans et dans chaque régime. La seule exception est l'écart de 2017-2019, qui relève de l'archive ou de la procédure, pas d'un algorithme.
2. **Pour les flux électroniques** (codes gagnants, Joker+ depuis 2020 environ), les données sont compatibles avec un générateur de bonne qualité, et une identification est hors de portée. À ce volume de données, les générateurs modernes (MT19937, PCG, xoshiro, Philox) ne se distinguent pas du hasard : notre étude de puissance le montre, ils ne sont pas détectés. Pour les CSPRNG (ChaCha20, DRBG à base de SHA-256), aucun test ne peut le faire, par construction.
3. **Ce qui a pu être établi** relève de l'exclusion. Les générateurs grossièrement défectueux auraient été vus. Les graines prévisibles les plus naturelles ne reproduisent rien. Un biais physique de ±10 % est exclu. C'est le maximum que permettent des données publiques de cette taille.
4. **Une identification exigerait** l'une de ces données : la spécification du générateur et des sorties brutes ; un défaut d'implémentation connu, testable par reproduction exacte ; ou des tirages électroniques en nombre bien plus grand (millions de valeurs). Voir §13.

## 12. Limites

- **Une seule source de données** : toutes les valeurs viennent des archives FDJ. Une erreur de transcription dans l'archive (hypothèse H-a) ne peut pas être détectée sans source indépendante.
- **Sources historiques non lues intégralement** : les sites fdj.fr et fdjunited.com étaient inaccessibles. Les faits documentaires viennent d'extraits de moteur de recherche et sont étiquetés comme tels.
- **Puissance finie** : 2 846 tirages 5/49 ne révèlent ni un biais de 2 % ni un générateur moderne. L'absence de signal ne prouve pas l'absence de défaut.
- **Zoo non exhaustif** : seules des familles représentatives ont été simulées. L'algorithme de conversion vers un tirage (modulo, rejet, flottant, Fisher-Yates) change la détectabilité.
- **Tests multiples** : 708 tests dans la batterie, plus une centaine pour NIST, le Joker, les codes et les graines. Les corrections appliquées sont données, mais les analyses de suivi d'un signal sont postérieures à sa détection.
- **Résolution Monte-Carlo** : les p-valeurs Monte-Carlo ont un plancher. Quand un signal le dépasse, nous utilisons la loi analytique, quand elle existe.
- **Codes gagnants** : seuls les 10 codes gagnants par tirage sont publiés, pas les codes attribués. La loi exacte attendue dépend du volume de prises, qui est inconnu.
- **Dates inconnues** (renouvellement des sphères, bascule du Joker+) : les ruptures ne sont testées que par balayage, avec une puissance moindre.

## 13. Données complémentaires nécessaires

| Priorité | Donnée | Détenteur | Ce qu'elle permettrait |
|---|---|---|---|
| 1 | Spécification du générateur électronique (TRNG ou DRBG, norme NIST SP 800-90A/B), rapport d'homologation ANJ 2022-P-042 et rapport d'audit du générateur | FDJ, ANJ | Seule voie vers une identification de famille ou d'implémentation |
| 2 | Sorties brutes du générateur (codes attribués, et pas seulement gagnants ; tirages Joker+ horodatés) | FDJ | Tests puissants (millions de valeurs) ; reproduction exacte |
| 3 | Procès-verbaux d'huissier et vidéos des tirages 2016-2019 | FDJ, commissaires de justice, INA | Trancher l'écart R5 : archive (H-a) ou réalité (H-b, H-c) |
| 4 | Source indépendante des résultats 2017-2019 (presse de l'époque, pages FDJ archivées) | Presse, Internet Archive | Vérifier les 310 lignes de loto2017.csv |
| 5 | Journaux de tirage : jeu de boules utilisé, machine, durée de brassage, incidents | FDJ | Tester les hypothèses physiques (boules, sphères, procédure) |
| 6 | Dates de renouvellement des sphères (après 2008) et du passage du Joker+ à l'électronique | FDJ, Ryo-Catteau | Tests de rupture pré-spécifiés, plus puissants qu'un balayage |
| 7 | Ordre de sortie du 2nd tirage (publié trié depuis 2019) | FDJ | Tests d'ordre sur ce flux |
| 8 | Heure exacte de chaque tirage et des tirages électroniques | FDJ | Recherche de graines horaires ciblée |
| 9 | Dates d'usage éventuel de la clause « moyen informatique ou mécanique » | FDJ | Isoler d'éventuels tirages non physiques |
| 10 | Tirages spéciaux (Super Loto, Grand Loto), archivés séparément | FDJ (archives publiques) | Échantillon supplémentaire avec les mêmes machines |

*Données qui feraient progresser l'enquête, par ordre de priorité.*

## 14. Reproductibilité

Tout le rapport est régénéré à partir des archives brutes par une seule commande. Les graines aléatoires dérivent toutes de la graine principale : deux exécutions avec les mêmes paramètres donnent les mêmes nombres, quel que soit le nombre de processus. Les cinq archives FDJ ne sont pas redistribuées avec le code : il faut les placer dans data/raw/, et leurs empreintes SHA-256 (data/raw/SHA256SUMS, tableau du §2) garantissent qu'il s'agit des mêmes fichiers.

```bash
pip install -r requirements.txt
(cd data/raw && sha256sum -c SHA256SUMS)   # vérifie les cinq archives FDJ
python -m lotoforensics run              # analyse complète puis figures et rapport
python -m lotoforensics run --quick      # vérification rapide (petits nombres de simulations)
python -m lotoforensics report           # régénère figures et rapport depuis reports/results/
python -m pytest -q                      # tests unitaires (générateurs de référence, conversions)
```

| Paramètre | Valeur |
|---|---|
| Version de lotoforensics | 1.0.0 |
| Date d'exécution | 2026-12-13 01:09:01 |
| Graine principale | 20261212 |
| Simulations (référence / principaux / sous-périodes) | 20 000 / 10 000 / 2 000 |
| Durée totale | 11,9 min |
| Python / numpy / scipy / pandas | 3.13.18 / 2.5.3 / 1.18.1 / 3.0.5 |
| Plateforme | Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39 |

*Extrait de reports/results/run_manifest.json.*

Principaux fichiers produits :

- base consolidée, dans data/processed/ : `loto_fdj_consolide.sqlite` et ses exports CSV (`draws.csv`, `joker.csv`, `winning_codes.csv`, `prizes.csv`, `regimes.csv`, `sources.csv`), avec les contrôles qualité (`data_quality_*.csv`) ;
- dans reports/results/ : `battery_all.csv`, chaque statistique de chaque flux, avec sa valeur, sa loi nulle, ses p-valeurs Monte-Carlo, analytique, Westfall-Young et BH ;
- `nist_linear_complexity.csv`, `periods.json`, `codes_tests.csv`, `joker_tests.csv` ;
- `power_summary.csv` et `power_detail.csv` (étude de puissance) ;
- `seeds_*.csv` (recherche de graines) et `followups.json` (analyses de suivi).

## Annexe A. Glossaire des statistiques

| Code | Famille | Description |
|---|---|---|
| `u.chi2_balls` | uniformité | χ² d'uniformité des 49 numéros (corrigé tirage sans remise) |
| `u.maxz_balls` | uniformité | écart standardisé maximal d'un numéro |
| `u.chi2_pos_sum` | uniformité | somme des χ² d'uniformité par position de sortie |
| `u.chi2_comp` | uniformité | χ² d'uniformité du numéro complémentaire |
| `c.chi2_chance` | Chance | χ² d'uniformité du numéro Chance |
| `s.chi2_sum` | structure | loi de la somme des numéros |
| `s.chi2_odd` | structure | loi du nombre de numéros impairs |
| `s.chi2_low` | structure | loi du nombre de numéros ≤ 24 |
| `s.chi2_consec` | structure | loi du nombre de paires consécutives |
| `s.chi2_range` | structure | loi de l'étendue (max - min) |
| `s.chi2_min` | structure | loi du plus petit numéro |
| `s.chi2_decades` | structure | loi du nombre de dizaines distinctes |
| `s.chi2_units` | structure | loi du nombre de chiffres des unités distincts |
| `o.chi2_pos_hom` | ordre/positions | homogénéité de la loi des valeurs entre positions de sortie |
| `o.chi2_pattern` | ordre/positions | motifs d'ordre relatif (k! permutations) |
| `o.chi2_ascents` | ordre/positions | nombre de montées dans l'ordre de sortie (loi eulérienne) |
| `o.corr_pos_value` | ordre/positions | \|corrélation\| rang de sortie / valeur |
| `o.chi2_comp_rank` | ordre/positions | rang du complémentaire parmi les 7 boules |
| `o.mi_consec` | ordre/positions | information mutuelle entre positions consécutives |
| `c.chi2_transition` | Chance | transitions Chance(t) -> Chance(t+1) (table 10x10) |
| `c.ljungbox10` | Chance | Ljung-Box (10 retards) sur la série Chance |
| `c.runs_parity` | Chance | test des runs sur la parité du numéro Chance |
| `c.repeat_rate` | Chance | taux de répétition du numéro Chance d'un tirage au suivant |
| `c.chi2_vs_balls` | Chance | indépendance Chance / numéros principaux (table 10x49) |
| `i.overlap_absz_lag1` | indépendance sérielle | nombre moyen de numéros communs avec le tirage précédent |
| `i.overlap_chi2_lag1` | indépendance sérielle | loi du nombre de numéros communs avec le tirage précédent |
| `i.overlap_sumz2` | indépendance sérielle | portemanteau des recouvrements, retards 1 à 20 |
| `i.chi2_transition` | indépendance sérielle | transitions numéro(t) -> numéro(t+1) (table 49x49) |
| `i.lb_numbers_sum` | indépendance sérielle | somme des Ljung-Box (10 retards) des 49 séries de présence |
| `i.lb_numbers_max` | indépendance sérielle | Ljung-Box maximal parmi les 49 séries de présence |
| `i.runs_numbers_sumz2` | indépendance sérielle | test des runs agrégé sur les 49 séries de présence |
| `i.chi2_gaps` | indépendance sérielle | loi des écarts entre apparitions (géométrique) |
| `i.gap_max` | indépendance sérielle | plus long écart observé entre deux apparitions |
| `i.ljungbox_sum20` | indépendance sérielle | Ljung-Box (20 retards) sur la série des sommes |
| `i.runs_sum_median` | indépendance sérielle | test des runs de la somme autour de sa médiane |
| `b.repeat_sets` | collisions | nombre de paires de tirages identiques (combinaison) |
| `b.repeat_sets_chance` | collisions | nombre de paires de tirages identiques (combinaison + Chance) |
| `b.coll4` | collisions | collisions de quadruplets (entropie de collision) |
| `b.coll3` | collisions | collisions de triplets |
| `p.chi2_pairs` | paires | χ² des 1176 paires co-tirées |
| `p.maxz_pairs` | paires | écart standardisé maximal d'une paire |
| `l.dft2_within` | réseau/spectral | test spectral discret 2D (paires consécutives d'un tirage) |
| `l.dft3_within` | réseau/spectral | test spectral discret 3D (triplets consécutifs d'un tirage) |
| `l.dft2_cross` | réseau/spectral | test spectral 2D dernière boule(t) / première boule(t+1) |
| `l.dft2_chance` | réseau/spectral | test spectral 2D sur Chance(t), Chance(t+1) |
| `e.shannon_balls` | entropie | entropie de Shannon de la loi marginale des numéros |
| `e.block2_chance` | entropie | entropie de blocs de 2 numéros Chance |
| `e.block3_chance` | entropie | entropie de blocs de 3 numéros Chance |
| `t.cusum_max` | ruptures | CUSUM maximal (pont brownien) parmi les 49 numéros |
| `t.cusum_chance_max` | ruptures | CUSUM maximal parmi les 10 numéros Chance |
| `t.pettitt_sum` | ruptures | test de rupture de Pettitt sur la série des sommes |
| `t.rolling_chi2_max` | ruptures | χ² maximal sur fenêtre glissante (balayage) |

*Statistiques de la batterie (lotoforensics/battery.py).*

## Annexe B. Statut des sources documentaires

Les sources documentaires sont étiquetées dans docs/historique.md : [P*] primaire connue par extrait, [S] secondaire, [S-code] code tiers, [D] constaté dans les archives, [I] inférence. Aucune source primaire n'a pu être lue en entier depuis l'environnement de travail. Toute citation doit être relue dans le texte officiel avant réutilisation.
