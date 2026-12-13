# Historique technique et réglementaire du Loto FDJ (1976-2026)

Ce document rassemble ce que l'on sait de la production des numéros publiés par la FDJ : machines, procédures, parties électroniques, règles et archives. Il sert de cadre à l'analyse statistique. Il ne contient lui-même aucune analyse statistique, sauf les constats tirés des archives et notés **[D]**.

## Statut des sources (à lire d'abord)

Les sites `fdj.fr`, `cdn-media.fdj.fr`, `media.fdj.fr` et `fdjunited.com` n'étaient pas joignables depuis l'environnement de travail. Les contenus attribués à des sources primaires (FDJ, ANJ, Légifrance) viennent donc des **extraits renvoyés par un moteur de recherche** pour des URL précises, et non d'une lecture intégrale. **Chaque citation doit être relue dans le texte officiel avant toute réutilisation.**

| Étiquette | Signification |
|---|---|
| **[P\*]** | Source primaire (FDJ, FDJ United, ANJ, Légifrance-JORF, fabricant, WLA), connue par l'extrait d'un moteur de recherche |
| **[S]** | Source secondaire : presse, Wikipédia, sites de résultats |
| **[S-code]** | Code ou documentation tierce décrivant les fichiers FDJ (GitHub, module Go `fdj-sdk`) |
| **[D]** | Constaté dans les archives CSV analysées ici (voir `reports/results/data_summary.json`) |
| **[I]** | Inférence, à vérifier |

Aucune source n'a pu être lue directement en entier, à l'exception de prépublications sur arxiv.org.

---

## 1. D'où vient chaque nombre publié ?

C'est la question qui conditionne toute recherche de PRNG : **une signature de générateur pseudo-aléatoire n'est possible que pour les nombres produits par ordinateur.**

| Composante publiée | Mode de production | Période | Contrôle | Sources |
|---|---|---|---|---|
| 6 numéros + complémentaire (6/49) | Mécanique : machines Lantana, Tulipe, puis Stresa (Ryo-Catteau) ; le complémentaire est une 7e boule tirée de la même urne | 19/05/1976 - 04/10/2008 | Huissier | Règlement de 1990 [P\*] ; Wikipédia [S] |
| 5 numéros (5/49) | Mécanique gravitaire : sphère Ipomée de 500 mm, 49 boules en caoutchouc | depuis le 06/10/2008 | Huissier, puis commissaire de justice | Règlement 2008 [P\*] ; Ouest-France 15/05/2026 [S] |
| Numéro Chance (1/10) | Mécanique : petite sphère Ipomée, 10 boules rouges | depuis le 06/10/2008 | idem | idem ; interview FDJ 2025 [P\*] |
| 2nd tirage (5/49) | Mécanique : 3e sphère, boules violettes, 5 boules extraites simultanément ; publié trié | depuis le 04/11/2019 | Huissier | FDJ « 2nd tirage » [P\*] ; [D] pour le tri |
| Clause de repli | Le règlement autorise un tirage « par un moyen informatique ou mécanique » constaté par huissier ; aucun usage connu pour le Loto | au moins depuis 2019 | Huissier | Règlements 2019 et 2026 [P\*] |
| Codes Loto (1 lettre + 8 chiffres) | Informatique : attribution aléatoire (prises de 10 codes ou moins) ou séquentielle (au-delà) ; 10 gagnants tirés « par moyen informatique » parmi les codes attribués | depuis le 06/03/2017 | Constat d'huissier | Règlements, décisions ANJ [P\*] |
| Joker (7 chiffres) | « 7 appareils à 10 boules » | 18/10/1999 - 25/03/2006 | Huissier | Règlement Joker 1999 [P\*] |
| Joker+ | Mode non décrit dans les extraits (probablement physique au début) ; « moyen électronique » dans le règlement 2025 ; passage à l'électronique vers 2020, **date exacte inconnue** | 26/03/2006 - 29/03/2026 | Huissier / commissaire de justice | Règlements Joker+ [P\*] ; tirage-gagnant [S] |
| Numéro 7 | Simple changement de nom du Joker+ | depuis le 30/03/2026 | Commissaire de justice | ANJ 2025-140 [P\*] |
| Grilles « Flash » | Générées par le terminal de prise de jeu | depuis 1992 | — | Règlements 1996 et 2026 [P\*] |

Points de comparaison :
- Keno : électronique depuis le 20/04/2020 environ [S].
- EuroDreams : électronique dès son lancement fin 2023, « solution informatique certifiée par un organisme indépendant » [P\*].

---

## 2. Chronologie des formules et régimes d'analyse

Les régimes R1 à R7 sont ceux du code (`lotoforensics/config.py`). Leurs bornes sont tirées des données **[D]** puis recoupées avec les règles.

| Régime | Dates (premier et dernier tirage observés) | Formule | Calendrier | Changement documenté |
|---|---|---|---|---|
| R1 | 19/05/1976 - 07/03/1984 | 6/49 + complémentaire | 1 tirage par semaine, le mercredi (34 jeudis et 1 vendredi **[D]**) | Lancement [P\*] |
| R2 | 10/03/1984 - 08/09/1990 | idem | mercredi + samedi | Ajout du samedi, 1984 [P\*] ; date exacte [S], confirmée **[D]** |
| R3 | 12/09/1990 - 04/10/2008 | idem, **deux tirages successifs** (1er et 2e) | mercredi + samedi | Règlement du 27/08/1990 [P\*] |
| R4 | 06/10/2008 - 04/03/2017 | 5/49 + Chance 1/10 (deux sphères) | lundi, mercredi, samedi | Règlement du 10/09/2008 [P\*] |
| R5 | 06/03/2017 - 25/02/2019 | idem ; nouvelle grille de gains, codes gagnants | idem | Formule de mars 2017 [P\*] / [S] |
| R6 | 27/02/2019 - 02/11/2019 | idem | idem | **Aucune règle trouvée** : coupure d'archive seulement [S-code] |
| R7 | 06/11/2019 - 12/12/2026 (dernier tirage disponible) | idem + 2nd tirage 5/49 sans Chance | idem | Règlement du 26/08/2019, 1er 2nd tirage le 04/11/2019 [P\*] |

Faits vérifiés dans les archives **[D]** :
- Le premier tirage (19/05/1976) est 31-15-33-27-36-48, complémentaire 34. Cela tranche une contradiction entre sites secondaires.
- 1976 compte 32 tirages : 27 le mercredi et 5 le jeudi, dont le 2e tirage, le jeudi 03/06/1976.
- La semaine 22 de 1976 n'a pas de tirage.
- **Le tirage du lundi 04/11/2019 manque** dans les deux archives. La numérotation officielle saute de 131 à 133.
- Le 2nd tirage (depuis 2019) est publié trié pour les 1 112 tirages, alors que le tirage principal est publié dans l'ordre de sortie.
- Le Joker de 1999-2006 n'est présent que sur les lignes du 2e tirage de `loto.csv`.
- La colonne `numero_7` de `loto_201911.csv` couvre tout l'historique de cette archive, y compris la période Joker+.

Autres jalons, sans effet direct sur les numéros tirés [P\*] / [S] :
- 1992 : système Flash.
- 1995-1996 : Loto 7.
- 1996 : premier Super Loto (tirages spéciaux, archivés séparément et non analysés ici).
- 2002 : passage à l'euro.
- 21/11/2019 : privatisation.
- 2020 : l'ANJ devient le régulateur.
- 06/03/2025 : FDJ UNITED.
- Évolutions du taux de retour : 55,35 %, puis 54,85 %, puis 54,35 %.
- Formule annoncée pour le 04/10/2027 (grille à 2,30 €).

---

## 3. Matériel de tirage et procédures

### Machines

- **Fabricant** : Ryo-Catteau (Wattrelos, Nord), fournisseur de toutes les machines de la FDJ [P\*] / [S]. Le brassage est **gravitaire mécanique** : deux plateaux contrarotatifs à picots à la base de la sphère. Ce ne sont pas des machines à air (fiches Ipomée et Stresa du fabricant [P\*]).
- **Modèles** [S] (Wikipédia, recoupée par Ouest-France et FDJ United) :
  - Lantana (1976-1980) ;
  - Tulipe (années 1980) ;
  - Stresa (1990-2008, sphère de 700 mm) ;
  - deux Ipomée depuis le 06/10/2008.
- **Renouvellements après 2008** : la sphère principale aurait été renouvelée vers 2010, puis les deux sphères remplacées par une nouvelle génération d'Ipomée. **Date inconnue.**
- **3e sphère** (2nd tirage) depuis le 04/11/2019 : modèle inconnu.

### Boules

- Caoutchouc massif, 5 cm, 26 g selon la FDJ (25 g selon Ouest-France). Fabriquées par Hutchinson (Roubaix) sur cahier des charges Ryo-Catteau [P\*] / [S].
- Certifiées **deux fois par an** par un organisme extérieur dont le nom n'est pas public : masse, taille, rebond, radiographie [P\*].
- **Plusieurs jeux officiels utilisés « à tour de rôle »**, plus un jeu certifié sur un site de secours [P\*].
- Le nombre de jeux, les tolérances et la règle de rotation ne sont pas publics.
- Jeux spéciaux de couleurs différentes pour certains tirages spéciaux [S].

### Procédure actuelle [P\*]

- Répétition à 18 h 15. Autorisation de tirage à 20 h 20, tirage une dizaine de minutes plus tard, dans les studios FDJ de Boulogne-Billancourt.
- Double saisie de la combinaison sous contrôle du commissaire de justice. Diffusion sur TF1 en différé.
- Le commissaire de justice compte les boules, contrôle l'horizontalité des sphères et dresse le procès-verbal, qui seul fait foi.
- Incidents prévus par le règlement : boule coincée (non extraite), lecture par vidéo, tirage complémentaire, report « dès que possible ».

### Incidents publics

**Aucun incident documenté** (tirage annulé ou refait, contestation) n'a été trouvé pour le Loto français. Ce résultat négatif vient d'une recherche limitée.

---

## 4. Composantes électroniques

### Codes Loto (depuis le 06/03/2017) [P\*]

- **Format** : 1 lettre + 8 chiffres, de A 0000 0000 à Z 9999 9999.
- **Attribution** :
  - **aléatoire** « parmi les codes disponibles » pour une prise de 10 codes ou moins, dans la plage A 0000 0000 – V 8214 7230 ;
  - **séquentielle** au-delà, dans la plage V 8214 7231 – Z 9999 9999.
- **Tirage** des 10 codes gagnants « par moyen informatique » **parmi les seuls codes attribués et enregistrés**, constaté par huissier.
- **Conséquence pour l'analyse [I]** : la loi d'un code gagnant n'est pas uniforme sur l'espace théorique. C'est un mélange :
  - des codes aléatoires (uniformes sur la plage A–V, si le générateur est bon) ;
  - des codes séquentiels, dont la position reflète un compteur du volume de prises multiples.

### Joker+ / Numéro 7

- Règlement : « désignation au hasard de sept numéros parmi dix numéros possibles compris entre zéro et neuf ». Le règlement 2025 précise « par un moyen électronique » [P\*].
- Le passage à l'électronique daterait de 2020, avec celui du Keno (20/04/2020), dans le cadre d'un plan d'économies [S]. **Date exacte non trouvée.** L'analyse teste une rupture au 20/04/2020 et balaie aussi toutes les dates possibles.

### Générateurs d'aléa

- L'ANJ a homologué les « systèmes de générateurs d'aléa » de la FDJ (décision n° 2022-P-042 du 09/02/2022, homologation ODE-LO-HOM-080) [P\*]. **Son périmètre n'est pas connu** (en ligne seulement ? codes ? Joker+ ?).
- Le cadre d'homologation de l'ANJ exige le code source du générateur et un rapport d'audit spécifique [P\*].
- **Algorithme, matériel (TRNG, DRBG), laboratoire certificateur et fournisseur : non publics.**
- La FDJ se déclare certifiée ISO 27001 et WLA-SCS [P\*].
- IGT est le fournisseur principal du système central depuis 2000, avec une migration vers IGT Aurora prévue en 2023 [S].

---

## 5. Régulation

- **Avant 2020** :
  - décret n° 75-613 du 10/07/1975 ;
  - décret n° 78-1067 du 09/11/1978 ;
  - règlements publiés au Journal officiel ;
  - tutelle du ministère du Budget ;
  - COJER (2006) et Comité consultatif des jeux (loi 2010-476) [P\*].
- **Depuis le 01/01/2020** : l'ANJ (ordonnance 2019-1015) homologue les règlements du Loto et les générateurs d'aléa [P\*].
- **Littérature** : aucune étude académique publiée sur le caractère aléatoire des tirages du Loto FDJ n'a été trouvée. Les travaux existants portent sur le **choix des joueurs** (Roger & Broihanne 2006, 2007) [P\*].
- Références méthodologiques :
  - Coronel-Brizio et al. 2008, *Physica A* (arXiv:0806.4595) ;
  - Hassler & Pohle 2022 (arXiv:2009.02198), sur le biais de « data snooping ».

---

## 6. Contradictions et inconnues qui limitent l'analyse

| Sujet | État | Conséquence pour l'analyse |
|---|---|---|
| Dates des changements de machine après 2008 | Inconnues | Impossible de tester une rupture « machine » au-delà de 2008 autrement qu'en balayant toutes les dates |
| Tirage au sort du jeu de boules et de la machine avant chaque tirage | Non documenté | Un effet lié à un jeu de boules ne peut pas être attribué |
| Date du passage du Joker+ à l'électronique | Inconnue (vers 2020) | Rupture testée au 20/04/2020 et par balayage |
| Algorithme et matériel du générateur des codes et du Joker+ | Non publics | Aucune identification possible sans spécification ni sorties brutes |
| Périmètre de l'homologation ANJ 2022-P-042 | Non lu | — |
| Coupure d'archive de février 2019 (R5 / R6) | Aucune règle trouvée | R5 et R6 sont analysés séparément, puis ensemble |
| Tirage manquant du 04/11/2019 | Constaté **[D]** | Une paire « consécutive » 02/11 → 06/11 de plus dans les tests d'indépendance |
| Masse d'une boule | 26 g (FDJ) contre 25 g (presse) | Aucune |
| Heure du tirage | 20 h 20 - 20 h 30 aujourd'hui, environ 20 h 05 autrefois | Fenêtre de recherche de graines de ±2 h autour de 20 h 30 |

---

## 7. Sources principales

Liens repris des extraits ; à relire.

- Règlement du Loto de 1990 : https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000524561
- Règlement du Loto de 2008 : https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000019507242
- Modification de 2019 (2nd tirage, clause « moyen informatique ou mécanique ») : https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000039304445
- Règlement Joker de 1999 : https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000762632
- Règlement Joker+ 2025 : https://cdn-media.fdj.fr/static/contrib/files/pdf/reglement-Joker%2B-2025.pdf
- Règlement Loto de mars 2026 : https://cdn-media.fdj.fr/static/contrib/files/pdf/reglement-loto-mars-2026.pdf
- ANJ 2022-P-042 (générateurs d'aléa) : https://anj.fr/sites/default/files/2022-02/decision_FDJ_ODE-LO-HOM-080_20220208%20GNA.pdf
- ANJ 2025-140 (Numéro 7) : https://anj.fr/sites/default/files/2025-07/D%C3%A9cision%202025-140_IP_Num%C3%A9ro7-PDV-Ligne.pdf
- FDJ, secrets des boules : https://www.fdj.fr/mag/coulisses/franc-jeux-loto-secrets
- FDJ, coulisses du tirage : https://www.fdj.fr/mag/coulisses/article-interview-coulisses-tirage-loto
- FDJ, rôle du commissaire de justice : https://www.fdj.fr/mag/en-coulisses/article-role-commissaire-de-justice-tirage-loto
- Ryo-Catteau, fiches Ipomée et Stresa : https://www.ryo-catteau.com/en/ipomee.htm ; https://www.ryo-catteau.com/en/stresa.htm
- Wikipédia, Loto (jeu de la Française des jeux) : https://fr.wikipedia.org/wiki/Loto_(jeu_de_la_Fran%C3%A7aise_des_jeux)
- Keno et Joker+ électroniques : https://tirage-gagnant.com/51807/keno-et-joker-tirages-electroniques/
- Archives officielles : https://www.fdj.fr/jeux-de-tirage/loto/historique
