# Peut-on battre le hasard au Loto ? Stratégies testées, protocole et grilles pour les cinq prochains tirages

*Analyse statistique indépendante, sans lien avec la FDJ ni l'ANJ · phase 2 de l'enquête lotoforensics · données jusqu'au tirage du 12/12/2026 inclus · grilles pré-enregistrées, empreinte SHA-256 `37582df943e8d0f6…` · lotoforensics 1.0.0*

> **Ce qu'il faut retenir**
>
> - **Prédire les numéros : aucun signal hors échantillon.** 23 caractéristiques du passé (fréquences sur 50 à 500 tirages, moyennes exponentielles, retards, répétitions, voisins, associations, transitions, jour de la semaine, second tirage, numéro Chance) ont été testées sur 1 529 tirages jamais utilisés pour les régler : aucune ne survit à la correction pour comparaisons multiples (plus petite p de Holm 0,23). Dans le backtest chronologique, les stratégies A à D ne trouvent pas plus de bons numéros que le hasard (p de Holm = 1).
> - **Une structure exploitable existe, mais chez les joueurs.** Les numéros de 32 à 48 sont joués en moyenne 19 % de moins que la moyenne (jusqu'à 32 % pour le 35), parce que beaucoup de joueurs choisissent des dates. Estimée sur le passé seulement, cette popularité prédit le nombre de gagnants des tirages suivants (corrélation 0,89 hors échantillon ; pente mesurée 1,51, la théorie prévoit 1,49).
> - **La stratégie E (combinaisons peu jouées) ne gagne pas plus souvent, elle gagne plus quand elle gagne.** Hors échantillon, ses grilles gagnantes ont touché 1,19 fois le rapport moyen de leur rang (z = 10,4). Espérance sur les rangs 3 à 9 : 1,00 € par grille contre 0,75 € pour une grille quelconque, pour une mise de 2,20 € : la perte moyenne diminue, elle ne disparaît pas.
> - **Le signal 2017-2019 (R5) est exclu.** Suivi en temps réel, il n'aurait été détecté qu'en août 2018 et la sentinelle serait restée allumée 175 tirages après sa disparition : bilan non significatif (p = 0,084). Il reste surveillé, sans valeur prédictive.
> - **Les grilles des cinq prochains tirages** (14, 16, 19, 21 et 23 décembre 2026) sont données en section 2 et pré-enregistrées avant le premier tirage, avec un protocole fixé à l'avance : métrique principale, correction de Holm, horizon de 312 tirages, règles d'abandon.
> - **Cinq tirages ne prouveront rien.** Seul un avantage de +180 % serait détectable. Chaque grille, quelle que soit la stratégie, a une chance sur 19 068 840 de gagner le premier rang et environ une chance sur 6 de gagner quelque chose.

## 1. Méthodologie

Le point de départ est la conclusion de la phase 1 : aucun défaut du générateur n'est détectable dans les résultats publiés. Cette phase ne s'y arrête pas. Elle cherche toute structure qui pourrait servir à choisir des grilles, et l'évalue comme un investisseur évalue une stratégie : hors échantillon, contre une référence aléatoire, avec correction pour comparaisons multiples. Une anomalie historique ne compte comme capacité prédictive que si elle se reproduit sur des tirages qui n'ont pas servi à la trouver.

### Données

- 2 846 tirages principaux 5 numéros sur 49 + numéro Chance, du 06/10/2008 au 12/12/2026 (régimes R4 à R7 de la phase 1, mêmes règles pour le tirage principal). L'ancien Loto 6/49 (1976-2008) obéit à une autre loi et n'est pas mélangé à ces tirages.
- Pour chaque tirage, les nombres de gagnants et les rapports de chaque rang : ils mesurent ce que jouent les joueurs, ce qui fonde la stratégie E.
- Vérification des dernières données (13/12/2026) : le tirage du 09/12/2026 (20-25-31-33-45, Chance 5) est recoupé par la presse ; celui du 12/12/2026 (9-16-32-33-47, Chance 9, un gagnant du premier rang à 4 000 000 €) provient de l'archive officielle, et le montant du gros lot annoncé pour ce tirage concorde. Aucune donnée manquante n'a été complétée.
- Calendrier : tirages principaux les lundis, mercredis et samedis. Les cinq prochains sont ceux des 14, 16, 19, 21 et 23/12/2026. Le Grand Loto de Noël du vendredi 25/12/2026 est un tirage spécial, hors protocole.

### Aucune fuite d'information

- Toute grille destinée au tirage t est calculée avec les seuls tirages antérieurs à t. Un test unitaire vérifie qu'ajouter ou modifier des tirages futurs ne change aucune grille passée.
- Les grilles sont émises par blocs de 5 tirages, exactement comme dans le protocole réel : le bloc est fixé avant son premier tirage, donc les grilles des tirages 2 à 5 ne voient pas les tirages 1 à 4.
- Découpage chronologique : les 500 premiers tirages (2008-2012) servent d'historique initial ; 817 tirages (R4, 2012-2017) servent d'**apprentissage** pour choisir les réglages ; 1 529 tirages (R5 à R7, 2017-2026) forment le **test**, réglages gelés.

### Référence aléatoire et métriques

- Référence : une grille témoin T uniforme par tirage (graine = empreinte SHA-256 de la date), et 10 000 portefeuilles d'une grille uniforme par tirage évalués sur les mêmes tirages, avec les vrais rapports.
- **Métrique principale**, fixée avant tout calcul de grille : nombre moyen de bons numéros (sur 5) par grille. Sous le hasard : 25/49 = 0,5102, écart-type 0,648 par grille ; loi exacte (somme d'hypergéométriques), test unilatéral.
- Comparaisons multiples : correction de Holm sur la famille {A, B, C, D, E}. Les réglages sont choisis sur l'apprentissage, puis jugés sur le test.
- Métriques secondaires : probabilité d'au moins 2 bons numéros, numéro Chance trouvé (10 % attendu), gain par grille hors rangs 1 et 2 (vrais rapports), et pour E le rapport relatif touché quand la grille gagne.

### Les stratégies

| Stratégie | Principe | Réglages testés | Réglage retenu |
|---|---|---|---|
| A · fréquences récentes pondérées | Numéros les plus sortis récemment, pondération exponentielle (une sortie ancienne compte moins). | demi-vie 25, 50, 100 ou 250 tirages | demi-vie 100 tirages |
| B · numéros en retard et en déficit | Numéros les moins sortis sur une fenêtre et/ou en plus long retard (« ils doivent sortir »). | fenêtre 100, 250 ou 500 tirages, avec ou sans retard, ou retard seul | déficit sur 100 tirages |
| C · associations et dépendance sérielle | Paires de numéros sorties ensemble plus souvent qu'attendu ; sentinelle de dépendance entre tirages consécutifs (signal R5) qui, allumée, fait reprendre le dernier tirage. | associations sur 500 tirages ou depuis 2008 | associations depuis 2008 + sentinelle |
| D · diversification du portefeuille | Diversification : pour chaque tirage, les numéros que les autres grilles du portefeuille ne couvrent pas, en évitant de répéter les grilles D précédentes. | aucun réglage | — |
| E · combinaisons peu jouées (popularité) | Combinaisons les moins jouées par les autres joueurs, d'après les nombres de gagnants publiés : même probabilité de gain, rapports plus élevés. | aucun réglage (modèle réestimé avant chaque bloc) | — |
| T · témoin uniforme | Témoin : grille uniforme reproductible. | — | — |

*Chaque stratégie produit, pour chaque tirage du bloc, la k-ième meilleure combinaison selon son propre critère (k = 1 à 5). Le numéro Chance suit la même logique sur les 10 valeurs.*

## 2. Les grilles des cinq prochains tirages

Grilles calculées avec toutes les données jusqu'au 12/12/2026, émises en un seul bloc et pré-enregistrées. Empreinte SHA-256 du fichier `reports/strategie/grilles_preenregistrees.json` : `37582df943e8d0f6e25f1b4c7399da4927bdb64aed10c83fab186dd68530164c`. Le fichier est publié par un commit horodaté avant la clôture des prises de jeu du lundi 14/12/2026. Il fixe aussi les règles d'évaluation de la section 7.

| Stratégie | lun. 14/12 | mer. 16/12 | sam. 19/12 | lun. 21/12 | mer. 23/12 |
|---|---|---|---|---|---|
| A · fréquences récentes pondérées | 18-30-31-32-45 · C3 | 4-18-30-32-45 · C3 | 4-30-31-32-45 · C3 | 10-18-30-32-45 · C3 | 10-30-31-32-45 · C3 |
| B · numéros en retard et en déficit | 11-12-40-42-43 · C6 | 11-12-42-43-44 · C6 | 11-12-42-43-47 · C6 | 11-12-28-42-43 · C6 | 11-40-42-43-44 · C6 |
| C · associations et dépendance sérielle | 1-3-13-22-31 · C1 | 1-3-13-31-49 · C1 | 5-6-13-15-24 · C1 | 3-13-15-24-41 · C1 | 5-13-15-24-41 · C1 |
| D · diversification du portefeuille | 4-8-14-29-38 · C8 | 9-15-16-23-25 · C7 | 1-10-26-28-49 · C10 | 2-6-20-21-36 · C4 | 3-17-18-22-48 · C5 |
| E · combinaisons peu jouées (popularité) | 35-36-39-40-46 · C1 | 32-35-36-40-41 · C1 | 35-36-40-41-46 · C1 | 34-35-39-40-46 · C1 | 32-34-35-40-41 · C1 |
| T · témoin uniforme | 4-14-22-34-44 · C4 | 14-31-36-44-46 · C6 | 20-29-40-41-43 · C5 | 4-10-23-27-28 · C10 | 17-21-22-45-49 · C1 |

*Vue d'ensemble : 5 numéros puis le numéro Chance (C). Le témoin T sert uniquement de référence pour le protocole.*

### Tirage du lundi 14/12/2026

| Stratégie | Numéros | Chance | Justification | Confiance dans la stratégie |
|---|---|---:|---|---|
| A | 18-30-31-32-45 | 3 | Grille n° 1 des combinaisons au plus fort poids récent (moyenne exponentielle, demi-vie 100 tirages). Rang de chaque numéro : 18 (4e), 30 (1er), 31 (5e), 32 (2e), 45 (3e). Chance 3 : la plus sortie récemment. | très faible |
| B | 11-12-40-42-43 | 6 | Numéros les plus en déficit sur les 100 derniers tirages (attendu : 10,2 sorties). Sorties observées : 11 (3), 12 (6), 40 (7), 42 (6), 43 (5). Chance 6 : la moins sortie sur 100 tirages. | très faible |
| C | 1-3-13-22-31 | 1 | Clique de 5 numéros dont les 10 paires sont sorties ensemble plus souvent qu'attendu depuis 2008 (somme des écarts réduits : 17,9). Sentinelle sérielle éteinte (26 paires de tirages consécutifs à 2 numéros communs ou plus sur 312, p = 0,31) : aucune reprise du dernier tirage. Chance 1 : la plus associée aux numéros de la grille n° 1. | très faible |
| D | 4-8-14-29-38 | 8 | Numéros absents des grilles A, B, C et E de ce tirage (18 numéros couverts) et des grilles D précédentes du bloc. Chance 8 : la moins utilisée par les autres grilles. | nulle sur la prédiction, certaine sur la diversification |
| E | 35-36-39-40-46 | 1 | Combinaison parmi les moins jouées. Taux de jeu estimé de chaque numéro (100 = moyenne) : 35 (68), 36 (73), 39 (73), 40 (78), 46 (80). Chance 1 : choisie par 7,7 % des joueurs (10 % si uniforme). | élevée sur le rapport, nulle sur la probabilité de gagner |
| T | 4-14-22-34-44 | 4 | Grille uniforme, graine = SHA-256 de « lotoforensics-temoin-<date> » : référence pour la comparaison. | sans objet |

### Tirage du mercredi 16/12/2026

| Stratégie | Numéros | Chance | Justification | Confiance dans la stratégie |
|---|---|---:|---|---|
| A | 4-18-30-32-45 | 3 | Grille n° 2 des combinaisons au plus fort poids récent (moyenne exponentielle, demi-vie 100 tirages). Rang de chaque numéro : 4 (6e), 18 (4e), 30 (1er), 32 (2e), 45 (3e). Chance 3 : la plus sortie récemment. | très faible |
| B | 11-12-42-43-44 | 6 | Numéros les plus en déficit sur les 100 derniers tirages (attendu : 10,2 sorties). Sorties observées : 11 (3), 12 (6), 42 (6), 43 (5), 44 (7). Chance 6 : la moins sortie sur 100 tirages. | très faible |
| C | 1-3-13-31-49 | 1 | Clique de 5 numéros dont les 10 paires sont sorties ensemble plus souvent qu'attendu depuis 2008 (somme des écarts réduits : 17,1). Sentinelle sérielle éteinte (26 paires de tirages consécutifs à 2 numéros communs ou plus sur 312, p = 0,31) : aucune reprise du dernier tirage. Chance 1 : la plus associée aux numéros de la grille n° 1. | très faible |
| D | 9-15-16-23-25 | 7 | Numéros absents des grilles A, B, C et E de ce tirage (19 numéros couverts) et des grilles D précédentes du bloc. Chance 7 : la moins utilisée par les autres grilles. | nulle sur la prédiction, certaine sur la diversification |
| E | 32-35-36-40-41 | 1 | Combinaison parmi les moins jouées. Taux de jeu estimé de chaque numéro (100 = moyenne) : 32 (71), 35 (68), 36 (73), 40 (78), 41 (80). Chance 1 : choisie par 7,7 % des joueurs (10 % si uniforme). | élevée sur le rapport, nulle sur la probabilité de gagner |
| T | 14-31-36-44-46 | 6 | Grille uniforme, graine = SHA-256 de « lotoforensics-temoin-<date> » : référence pour la comparaison. | sans objet |

### Tirage du samedi 19/12/2026

| Stratégie | Numéros | Chance | Justification | Confiance dans la stratégie |
|---|---|---:|---|---|
| A | 4-30-31-32-45 | 3 | Grille n° 3 des combinaisons au plus fort poids récent (moyenne exponentielle, demi-vie 100 tirages). Rang de chaque numéro : 4 (6e), 30 (1er), 31 (5e), 32 (2e), 45 (3e). Chance 3 : la plus sortie récemment. | très faible |
| B | 11-12-42-43-47 | 6 | Numéros les plus en déficit sur les 100 derniers tirages (attendu : 10,2 sorties). Sorties observées : 11 (3), 12 (6), 42 (6), 43 (5), 47 (7). Chance 6 : la moins sortie sur 100 tirages. | très faible |
| C | 5-6-13-15-24 | 1 | Clique de 5 numéros dont les 10 paires sont sorties ensemble plus souvent qu'attendu depuis 2008 (somme des écarts réduits : 16,7). Sentinelle sérielle éteinte (26 paires de tirages consécutifs à 2 numéros communs ou plus sur 312, p = 0,31) : aucune reprise du dernier tirage. Chance 1 : la plus associée aux numéros de la grille n° 1. | très faible |
| D | 1-10-26-28-49 | 10 | Numéros absents des grilles A, B, C et E de ce tirage (20 numéros couverts) et des grilles D précédentes du bloc. Chance 10 : la moins utilisée par les autres grilles. | nulle sur la prédiction, certaine sur la diversification |
| E | 35-36-40-41-46 | 1 | Combinaison parmi les moins jouées. Taux de jeu estimé de chaque numéro (100 = moyenne) : 35 (68), 36 (73), 40 (78), 41 (80), 46 (80). Chance 1 : choisie par 7,7 % des joueurs (10 % si uniforme). | élevée sur le rapport, nulle sur la probabilité de gagner |
| T | 20-29-40-41-43 | 5 | Grille uniforme, graine = SHA-256 de « lotoforensics-temoin-<date> » : référence pour la comparaison. | sans objet |

### Tirage du lundi 21/12/2026

| Stratégie | Numéros | Chance | Justification | Confiance dans la stratégie |
|---|---|---:|---|---|
| A | 10-18-30-32-45 | 3 | Grille n° 4 des combinaisons au plus fort poids récent (moyenne exponentielle, demi-vie 100 tirages). Rang de chaque numéro : 10 (7e), 18 (4e), 30 (1er), 32 (2e), 45 (3e). Chance 3 : la plus sortie récemment. | très faible |
| B | 11-12-28-42-43 | 6 | Numéros les plus en déficit sur les 100 derniers tirages (attendu : 10,2 sorties). Sorties observées : 11 (3), 12 (6), 28 (7), 42 (6), 43 (5). Chance 6 : la moins sortie sur 100 tirages. | très faible |
| C | 3-13-15-24-41 | 1 | Clique de 5 numéros dont les 10 paires sont sorties ensemble plus souvent qu'attendu depuis 2008 (somme des écarts réduits : 16,5). Sentinelle sérielle éteinte (26 paires de tirages consécutifs à 2 numéros communs ou plus sur 312, p = 0,31) : aucune reprise du dernier tirage. Chance 1 : la plus associée aux numéros de la grille n° 1. | très faible |
| D | 2-6-20-21-36 | 4 | Numéros absents des grilles A, B, C et E de ce tirage (20 numéros couverts) et des grilles D précédentes du bloc. Chance 4 : la moins utilisée par les autres grilles. | nulle sur la prédiction, certaine sur la diversification |
| E | 34-35-39-40-46 | 1 | Combinaison parmi les moins jouées. Taux de jeu estimé de chaque numéro (100 = moyenne) : 34 (73), 35 (68), 39 (73), 40 (78), 46 (80). Chance 1 : choisie par 7,7 % des joueurs (10 % si uniforme). | élevée sur le rapport, nulle sur la probabilité de gagner |
| T | 4-10-23-27-28 | 10 | Grille uniforme, graine = SHA-256 de « lotoforensics-temoin-<date> » : référence pour la comparaison. | sans objet |

### Tirage du mercredi 23/12/2026

| Stratégie | Numéros | Chance | Justification | Confiance dans la stratégie |
|---|---|---:|---|---|
| A | 10-30-31-32-45 | 3 | Grille n° 5 des combinaisons au plus fort poids récent (moyenne exponentielle, demi-vie 100 tirages). Rang de chaque numéro : 10 (7e), 30 (1er), 31 (5e), 32 (2e), 45 (3e). Chance 3 : la plus sortie récemment. | très faible |
| B | 11-40-42-43-44 | 6 | Numéros les plus en déficit sur les 100 derniers tirages (attendu : 10,2 sorties). Sorties observées : 11 (3), 40 (7), 42 (6), 43 (5), 44 (7). Chance 6 : la moins sortie sur 100 tirages. | très faible |
| C | 5-13-15-24-41 | 1 | Clique de 5 numéros dont les 10 paires sont sorties ensemble plus souvent qu'attendu depuis 2008 (somme des écarts réduits : 16,5). Sentinelle sérielle éteinte (26 paires de tirages consécutifs à 2 numéros communs ou plus sur 312, p = 0,31) : aucune reprise du dernier tirage. Chance 1 : la plus associée aux numéros de la grille n° 1. | très faible |
| D | 3-17-18-22-48 | 5 | Numéros absents des grilles A, B, C et E de ce tirage (17 numéros couverts) et des grilles D précédentes du bloc. Chance 5 : la moins utilisée par les autres grilles. | nulle sur la prédiction, certaine sur la diversification |
| E | 32-34-35-40-41 | 1 | Combinaison parmi les moins jouées. Taux de jeu estimé de chaque numéro (100 = moyenne) : 32 (71), 34 (73), 35 (68), 40 (78), 41 (80). Chance 1 : choisie par 7,7 % des joueurs (10 % si uniforme). | élevée sur le rapport, nulle sur la probabilité de gagner |
| T | 17-21-22-45-49 | 1 | Grille uniforme, graine = SHA-256 de « lotoforensics-temoin-<date> » : référence pour la comparaison. | sans objet |

### Degré de confiance, et non probabilité de gagner

| Stratégie | Confiance | Pourquoi |
|---|---|---|
| A · fréquences récentes pondérées | très faible | Aucune caractéristique de fréquence récente ne prédit les tirages hors échantillon ; le réglage retenu en 2012-2017 ne fait pas mieux que le hasard ensuite. |
| B · numéros en retard et en déficit | très faible | Le retard et le déficit ne prédisent rien (sophisme du joueur) ; backtest nul. |
| C · associations et dépendance sérielle | très faible | Les associations de numéros ne se reproduisent pas hors échantillon ; la composante sérielle est éteinte (signal R5 absent depuis 2019). |
| D · diversification du portefeuille | nulle sur la prédiction, certaine sur la diversification | D ne change pas l'espérance de bons numéros ; il garantit seulement que le portefeuille couvre plus de numéros (mathématique, pas statistique). |
| E · combinaisons peu jouées (popularité) | élevée sur le rapport, nulle sur la probabilité de gagner | La popularité estimée sur le passé prédit le nombre de gagnants des tirages suivants (validé hors échantillon) ; E gagne aussi rarement qu'une autre grille, mais gagne plus quand il gagne. |

*La confiance porte sur le principe de la stratégie, mesuré hors échantillon. Elle n'est pas une probabilité de gain.*

Probabilités réelles, identiques pour toutes les grilles : premier rang (5 numéros + Chance) une chance sur 19 068 840 ; 5 bons numéros (avec ou sans Chance), une sur 1 906 884 ; un gain quelconque, environ une sur 6 (dont 55 % de gains au seul numéro Chance, remboursés 2,20 €). Aucune des stratégies ne modifie ces nombres.

### Mon choix, si une seule grille par tirage devait être jouée

**La grille E.** C'est la seule stratégie dont le mécanisme est démontré hors échantillon, et son bénéfice ne dépend d'aucune prédiction du tirage : il vient du partage des gains. Sous les règles actuelles, quand elle gagne, la grille E du 14/12 touche en moyenne 1,17 fois le rapport d'une grille quelconque à 2 bons numéros, 1,52 fois à 3 et 2,13 fois à 4 ; le numéro Chance 1, le moins choisi (7,7 % des joueurs), ajoute un facteur 1,26 aux rangs avec Chance. Son espérance sur les rangs 3 à 9 passe de 0,75 € à 1,00 € par grille de 2,20 €. D n'apporte rien en espérance : il réduit seulement le risque que toutes les grilles d'un portefeuille perdent ensemble. Pour jouer plusieurs grilles, la conséquence logique est de prendre des combinaisons peu jouées qui se recouvrent peu. A, B et C restent dans le protocole pour être testées, pas parce que je leur prête un avantage.

En moyenne, une grille quelconque rend environ 54 % de sa mise (estimation sur 2019-2026, gros lot compris) et une grille E un peu plus ; le Loto reste un jeu où l'on perd en moyenne. Ces grilles sont un protocole d'expérience, pas un placement.

## 3. Réexamen prédictif des données

### État actuel (descriptif)

| Fenêtre | Attendu par numéro | Plus sortis (sorties) | Moins sortis (sorties) |
|---|---|---|---|
| 50 derniers tirages | 5,1 | 32 (11), 45 (11), 4 (8), 18 (8), 26 (8) | 11 (1), 34 (1), 27 (2), 43 (2), 12 (3) |
| 100 derniers tirages | 10,2 | 32 (17), 18 (16), 15 (15), 30 (15), 31 (15) | 11 (3), 43 (5), 12 (6), 42 (6), 28 (7) |
| 250 derniers tirages | 25,5 | 30 (37), 45 (37), 18 (36), 32 (35), 10 (34) | 11 (15), 43 (15), 46 (16), 28 (19), 44 (19) |
| 500 derniers tirages | 51,0 | 30 (71), 31 (62), 36 (61), 3 (60), 13 (60) | 43 (34), 44 (35), 11 (37), 33 (39), 48 (40) |

*Situation avant le tirage du 14/12/2026 (données jusqu'au 12/12/2026).*

Plus longs retards : 11 (37 tirages), 48 (33 tirages), 34 (29 tirages), 36 (26 tirages), 13 (21 tirages), 18 (17 tirages). Retard moyen attendu entre deux sorties : 9,8 tirages. Numéro Chance : 6 (1 sortie), 10 (5 sorties), 8 (8 sorties), 1 (8 sorties), 4 (8 sorties), 9 (12 sorties), 5 (13 sorties), 2 (13 sorties), 7 (15 sorties), 3 (17 sorties) sur les 100 derniers tirages (10 attendues).

Ces écarts sont de l'ampleur attendue sous le hasard : sur 49 numéros, il y en a toujours quelques-uns à ±2 écarts-types. La question utile est de savoir s'ils annoncent quelque chose.

### Les caractéristiques du passé prédisent-elles le tirage suivant ?

Méthode : pour chaque tirage, on classe les 49 numéros selon une caractéristique calculée avant ce tirage, puis on regarde le rang centile moyen des 5 numéros tirés. Sans pouvoir prédictif, il vaut 0,5 et sa loi exacte est connue (tirage sans remise des 49 centiles) : on en tire un écart réduit z par période, puis une correction de Holm par famille (numéros, Chance) et par période.

![Écarts réduits par caractéristique, en apprentissage et en test. Les points passent d'un côté à l'autre de zéro d'une période à l'autre : c'est la signature du bruit.](figures/s1_caracteristiques.png)

*Écarts réduits par caractéristique, en apprentissage et en test. Les points passent d'un côté à l'autre de zéro d'une période à l'autre : c'est la signature du bruit.*

| Caractéristique | Cible | Centile moyen | z | p | p (Holm) |
|---|---|---|---|---|---|
| fréquence, 50 derniers tirages | numéros | 0,492 | −2,45 | 0,014 | 0,23 |
| moyenne exponentielle (200) | numéros | 0,495 | −1,72 | 0,085 | 1 |
| moyenne exponentielle (50) | numéros | 0,495 | −1,65 | 0,099 | 1 |
| fréquence, 500 derniers | numéros | 0,496 | −1,43 | 0,15 | 1 |
| sorti au tirage précédent | numéros | 0,502 | +1,38 | 0,17 | 1 |
| fréquence depuis 2008 | numéros | 0,496 | −1,28 | 0,20 | 1 |
| fréquence, même jour de semaine | numéros | 0,496 | −1,22 | 0,22 | 1 |
| fréquence, 100 derniers | numéros | 0,496 | −1,21 | 0,23 | 1 |

*Les 8 meilleurs résultats de la période de test (1 529 tirages). Aucun n'est significatif après correction.*

Le résultat le plus fort va à l'inverse de la stratégie A : les numéros fréquents sur les 50 derniers tirages sortent un peu moins souvent ensuite (z = −2,45, p = 0,014). Après correction, p = 0,23 : rien n'autorise à en faire une règle, et la même caractéristique n'était pas significative en apprentissage.

### Associations entre numéros

Les paires sorties ensemble plus souvent qu'attendu se reproduisent-elles ? Pour chaque tirage, on compare la somme des écarts de co-occurrence passés de ses 10 paires à celle de 200 tirages uniformes simulés : apprentissage R4 (2012-2017) z = +0,51 (p = 0,61) ; test R5-R7 (2017-2026) z = +0,82 (p = 0,41) ; R5 (2017-2019) z = +0,64 (p = 0,52) ; R6 (2019) z = +0,03 (p = 0,98) ; R7 (2019-2026) z = +0,60 (p = 0,55). Aucune mémoire des associations.

### Structures de combinaison

| Structure | Corrélation apprentissage | Corrélation test | p test (Holm) |
|---|---|---|---|
| somme des numéros | −0,02 | −0,08 | 0,013 |
| étendue (plus grand − plus petit) | −0,01 | +0,00 | 0,96 |
| nombre d'impairs | −0,02 | +0,07 | 0,052 |
| numéros de 1 à 24 | +0,04 | −0,09 | 0,0058 |
| paires consécutives | −0,01 | −0,02 | 0,92 |
| dizaines distinctes | +0,02 | +0,03 | 0,88 |
| numéro Chance | −0,04 | +0,04 | 0,56 |

*Corrélation entre un tirage et le suivant : somme, étendue, nombre d'impairs, de numéros 1-24, de paires consécutives, de dizaines distinctes, numéro Chance.*

Deux mesures liées franchissent le seuil corrigé sur 2017-2026 : la somme et le nombre de petits numéros. Un tirage riche en petits numéros y est suivi d'un tirage un peu plus pauvre en petits numéros (corrélation −0,08 pour la somme). Mais l'effet est absent en apprentissage (2012-2017 : −0,02 et +0,04) et de signe inverse sur l'ensemble de R4 (2008-2017 : +0,05 et +0,05). Découvert dans les données de test, il ne remplit pas le critère de reproduction : c'est une anomalie historique, enregistrée comme hypothèse exploratoire F à vérifier sur les tirages futurs (puissance d'environ 40 % à 312 tirages si l'effet est réel). Même réel, il ne vaudrait que quelques pour cent de bons numéros en plus.

Par ailleurs, choisir une grille « typique » (somme centrale, autant de pairs que d'impairs) ne sert à rien : ces profils sortent plus souvent parce qu'ils regroupent plus de combinaisons, mais chaque combinaison garde exactement la même probabilité.

### Différences entre périodes

Les quatre régimes 5/49 ne diffèrent sur aucun critère prédictif, à une exception près : l'excès de numéros communs entre tirages consécutifs en R5 (section 5). La popularité des numéros chez les joueurs, elle, est stable d'un régime à l'autre (section 6).

## 4. Stratégies et backtest chronologique

### Choix des réglages sur l'apprentissage

| Réglage | Bons numéros, apprentissage | Bons numéros, test | Retenu |
|---|---|---|---|
| A demi-vie 100 tirages | 0,5362 | 0,5010 | oui |
| A demi-vie 25 tirages | 0,5117 | 0,5160 |  |
| A demi-vie 250 tirages | 0,5153 | 0,4944 |  |
| A demi-vie 50 tirages | 0,5166 | 0,5134 |  |
| B déficit sur 100 tirages | 0,5558 | 0,5186 | oui |
| B déficit sur 100 tirages + retard | 0,5436 | 0,5324 |  |
| B déficit sur 250 tirages | 0,5178 | 0,5232 |  |
| B déficit sur 250 tirages + retard | 0,5178 | 0,5278 |  |
| B déficit sur 500 tirages | 0,5448 | 0,5311 |  |
| B déficit sur 500 tirages + retard | 0,5264 | 0,5114 |  |
| B retard seul | 0,5276 | 0,5291 |  |
| C associations depuis 2008 + sentinelle | 0,5460 | 0,5049 | oui |
| C associations sur 500 tirages + sentinelle | 0,5350 | 0,5147 |  |

*Attendu sous le hasard : 0,5102. Le réglage retenu est le meilleur de sa famille en apprentissage.*

![Corrélation entre performance d'apprentissage et de test sur les 13 réglages : 0,17.](figures/s3_parametres.png)

*Corrélation entre performance d'apprentissage et de test sur les 13 réglages : 0,17.*

Le meilleur réglage de B en apprentissage dépasse le hasard de +8,9 % (p brute 0,022) ; sur le test, il ne fait plus que +1,7 %. C'est le biais de sélection attendu quand on retient le maximum de plusieurs essais bruités.

### Résultats hors échantillon (2017-2026)

| Stratégie | Bons numéros par grille | Écart au hasard | z | p | p (Holm) | Centile parmi 10 000 portefeuilles | Chance trouvée | ≥ 2 bons numéros | Gain par grille (rangs 3-9) |
|---|---|---|---|---|---|---|---|---|---|
| A · fréquences récentes pondérées | 0,5010 | −1,8 % | −0,56 | 0,71 | 1 | 28 % | 9,7 % | 7,2 % | 0,57 € |
| B · numéros en retard et en déficit | 0,5186 | +1,7 % | +0,51 | 0,31 | 1 | 70 % | 10,7 % | 7,0 % | 0,85 € |
| C · associations et dépendance sérielle | 0,5049 | −1,0 % | −0,32 | 0,63 | 1 | 37 % | 9,5 % | 7,8 % | 0,65 € |
| D · diversification du portefeuille | 0,5108 | +0,1 % | +0,04 | 0,49 | 1 | 51 % | 9,9 % | 8,6 % | 0,74 € |
| E · combinaisons peu jouées (popularité) | 0,5232 | +2,6 % | +0,79 | 0,22 | 1 | 78 % | 10,1 % | 8,1 % | 0,81 € |
| T · témoin uniforme | 0,5003 | −1,9 % | −0,60 | 0,72 | — | 27 % | 9,7 % | 6,1 % | 0,61 € |

*1 529 grilles par stratégie. Gain : rapports réels, rangs 1 et 2 exclus (trop rares pour être comparés).*

![Cumul des bons numéros au-delà de l'attendu, période de test.](figures/s2_backtest_cumul.png)

*Cumul des bons numéros au-delà de l'attendu, période de test.*

Aucune stratégie ne sort de l'enveloppe à 95 % des portefeuilles aléatoires. Les gains par grille diffèrent davantage, mais ils dépendent de quelques gains rares de 4 bons numéros (environ 450 €) : avec un écart-type d'environ 9,8 € par grille, ces différences sont illisibles sur 1 529 tirages. La mesure plus fine ci-dessous les départage.

### Rapport touché quand la grille gagne

| Stratégie | Gains, apprentissage | Multiplicateur, apprentissage | z (app.) | Gains, test | Multiplicateur, test | z (test) | p (test) |
|---|---|---|---|---|---|---|---|
| A · fréquences récentes pondérées | 63 | 1,00 | +0,27 | 80 | 0,99 | −0,29 | 0,61 |
| B · numéros en retard et en déficit | 73 | 1,04 | +2,08 | 79 | 1,03 | +1,47 | 0,071 |
| C · associations et dépendance sérielle | 73 | 1,01 | +0,39 | 86 | 0,99 | −0,83 | 0,80 |
| D · diversification du portefeuille | 54 | 0,98 | −1,03 | 102 | 0,98 | −1,21 | 0,89 |
| E · combinaisons peu jouées (popularité) | 44 | 1,20 | +7,95 | 96 | 1,19 | +10,37 | 1,7·10⁻²⁵ |
| T · témoin uniforme | 68 | 1,01 | +0,46 | 69 | 1,00 | +0,20 | 0,42 |

*Moyenne géométrique du rapport touché divisé par le rapport moyen du même rang, sur les rangs à rapport variable (R4 : rangs 3 à 5 ; R7 : rangs 3 à 8). Une grille uniforme vaut 1.*

C'est la mesure qui sépare E des autres : sur les deux périodes, chaque gain de E vaut environ 19 % de plus que le gain moyen du même rang, avec un écart réduit de 7,9 en apprentissage et 10,4 en test. Les autres stratégies restent autour de 1.

## 5. Le signal R5 (2017-2019) : exploitable ou à exclure ?

| Régime | Tirages | Numéros communs avec le précédent | Attendu | Paires à ≥ 2 communs | Attendu (paires) | p (brute) |
|---|---|---|---|---|---|---|
| R4 | 1 316 | 0,496 | 0,510 | 99 | 98,1 | 0,48 |
| R5 | 310 | 0,629 | 0,510 | 47 | 23,1 | 3,1·10⁻⁶ |
| R6 | 107 | 0,514 | 0,510 | 9 | 8,0 | 0,40 |
| R7 | 1 112 | 0,508 | 0,510 | 84 | 82,9 | 0,47 |

*Recouvrement entre tirages consécutifs par régime.*

L'effet est strictement de retard 1 (aucun excès entre un tirage et celui d'avant-veille ou plus loin), présent dans les quatre trimestres de R5, et il s'arrête net au changement de règles de mars 2019. Ce profil évoque une procédure propre à cette période (hypothèse H-b de la phase 1) ou un artefact d'archive (H-a) plutôt qu'une propriété durable de la machine.

Test d'exploitabilité, sans regard en arrière : une sentinelle fixée à l'avance (test binomial unilatéral du nombre de paires consécutives à ≥ 2 numéros communs sur les 312 derniers tirages, seuil 0,01) reprend le dernier tirage tant qu'elle est allumée. Elle s'allume du 18/08/2018 au 11/04/2020 : 258 tirages joués, recouvrement moyen 0,566 contre 0,510 attendu (z = +1,38, p = 0,084). Les 83 tirages de fin de R5 rapportent (0,747), mais les 175 tirages suivants annulent le gain.

![Nombre de paires de tirages consécutifs partageant au moins 2 numéros, fenêtre glissante de 312 tirages.](figures/s4_r5_sentinelle.png)

*Nombre de paires de tirages consécutifs partageant au moins 2 numéros, fenêtre glissante de 312 tirages.*

**Décision : exclu de la prédiction.** Une sentinelle « améliorée » qui s'éteindrait au changement de règles aurait été rentable, mais ce serait la construire en connaissant la fin de l'histoire. Le signal reste surveillé par la stratégie C (sentinelle actuellement éteinte : 26 paires sur 312, p = 0,31) ; il ne reçoit aucune valeur prédictive tant qu'une réapparition n'est pas confirmée par des tirages futurs.

## 6. La popularité des numéros, fondement de la stratégie E

Le tirage ignore les joueurs, mais les rapports dépendent d'eux : à partir du rang 2, la masse à partager est divisée entre les gagnants du rang. Les nombres de gagnants publiés révèlent donc ce que jouent les joueurs. Trois mesures par tirage (régimes R5 à R7, rangs ventilés par numéro Chance) :

- la part des joueurs qui ont choisi le numéro Chance tiré : gagnants « 2 bons + Chance » / gagnants « 2 bons » ;
- le nombre de grilles jouées N, déduit des gagnants du rang 9 ;
- la popularité de la combinaison tirée au niveau de chaque rang : u_k = log(gagnants à k bons numéros / (N × probabilité de k bons numéros)). exp(−u_k) est le multiplicateur de rapport par rapport à des joueurs qui joueraient au hasard.

![Multiplicateur de rapport observé selon le nombre de numéros supérieurs à 31 dans le tirage.](figures/s6_multiplicateurs.png)

*Multiplicateur de rapport observé selon le nombre de numéros supérieurs à 31 dans le tirage.*

Un modèle simple (popularité additive de chaque numéro, plus quatre motifs : paires consécutives, finales identiques, progressions, étendue) est estimé avant chaque bloc avec les seuls tirages antérieurs, puis confronté aux tirages du bloc. Au premier ordre, la théorie prévoit que u2, u3 et u4 répondent à la popularité avec des pentes 1,49, 2,49 et 3,49 relativement à l'indicateur y = log G3 − log G2 utilisé pour l'estimation.

| Mesure | Tirages (test) | Corrélation hors échantillon | Corrélation R7 | Pente | Pente théorique |
|---|---|---|---|---|---|
| u2 : popularité au rang 2 bons | 1 529 | 0,893 | 0,894 | 1,51 | 1,49 |
| u3 : popularité au rang 3 bons | 1 529 | 0,922 | 0,920 | 2,51 | 2,49 |
| u4 : popularité au rang 4 bons | 1 529 | 0,874 | 0,872 | 3,45 | 3,49 |
| y = log G3 − log G2 (modèle complet) | 1 529 | 0,858 | 0,857 | 1,00 | 1 |
| y (numéros seuls) | 1 529 | 0,731 | 0,733 | 0,91 | 1 |
| part du numéro Chance tiré | 1 426 | 0,973 | 0,972 | 0,91 | 1 |

*Validation chronologique, période de test 2017-2026.*

![Popularité prédite avant chaque tirage et popularité mesurée.](figures/s7_calibration.png)

*Popularité prédite avant chaque tirage et popularité mesurée.*

![Taux de jeu estimé de chaque numéro, modèle estimé sur 2008-2026.](figures/s5_popularite.png)

*Taux de jeu estimé de chaque numéro, modèle estimé sur 2008-2026.*

Les joueurs choisissent des dates : les numéros 1 à 31 sont surjoués, le 7 le plus (135 pour une moyenne de 100), les numéros 32 à 48 sous-joués (jusqu'à 68). Côté motifs, une paire de numéros consécutifs rend la combinaison moins jouée (les joueurs évitent les suites), des finales identiques ou une progression la rendent plus jouée. Numéro Chance : le 7 est choisi par 14,1 % des joueurs, le 1 par 7,7 % et le 10 par 7,9 % (corrélation hors échantillon 0,97).

| Rang | Probabilité | Rapport moyen R7 | Grille quelconque | Multiplicateur E | Grille E |
|---|---|---|---|---|---|
| 3 | 1 sur 86 677 | 2 470,55 € | 0,029 € | 2,68 | 0,076 € |
| 4 | 1 sur 9 631 | 449,04 € | 0,047 € | 2,13 | 0,099 € |
| 5 | 1 sur 2 016 | 54,44 € | 0,027 € | 1,91 | 0,052 € |
| 6 | 1 sur 224 | 20,96 € | 0,094 € | 1,52 | 0,142 € |
| 7 | 1 sur 144 | 10,50 € | 0,073 € | 1,47 | 0,107 € |
| 8 | 1 sur 16 | 4,42 € | 0,276 € | 1,17 | 0,323 € |
| 9 | 1 sur 11 | 2,20 € | 0,204 € | 1,00 | 0,204 € |
| Total 3 à 9 |  |  | 0,749 € |  | 1,003 € |

*Espérance de gain par grille de 2,20 € (règles actuelles), rangs 3 à 9. Multiplicateurs de E : modèle estimé sur 2017-2026, appliqué à la grille E du 14/12 ; le rang 9 (2,20 €) est fixe.*

Les rangs 1 et 2 ajoutent en moyenne 0,44 € à une grille quelconque. E y gagne aussi (moins de co-gagnants), mais l'effet n'est pas mesurable sur si peu de gagnants et n'est pas compté. Limites : le modèle suppose que les habitudes des joueurs restent stables (elles le sont depuis 2008) ; il est linéaire ; une modification des règles de partage par la FDJ supprimerait l'avantage. Le choix précis de l'objectif de E (pondération par rang, garde-fous) a été fait en connaissant les données jusqu'en 2026 : le backtest de E est donc un peu optimiste, et c'est le protocole prospectif qui tranchera.

## 7. Protocole prospectif pré-enregistré

| Élément | Règle |
|---|---|
| Stratégies et paramètres | A, B, C, D, E et témoin T tels que décrits en section 1, réglages gelés (A demi-vie 100 tirages, B déficit sur 100 tirages, C associations depuis 2008 + sentinelle). Code gelé : empreintes SHA-256 des modules dans le fichier pré-enregistré. |
| Données | archive officielle FDJ jusqu'au dernier tirage publié avant le bloc ; pour E, nombres de gagnants publiés. |
| Validation sans fuite | blocs de 5 tirages ; grilles calculées avec les tirages antérieurs au bloc, publiées (commit + SHA-256) avant le premier tirage du bloc. |
| Nombre de grilles | 1 grille par stratégie et par tirage, identique pour toutes (6 grilles par tirage, témoin compris). |
| Métrique principale | nombre moyen de bons numéros par grille, comparé à 25/49 ; test unilatéral exact ; famille {A, B, C, D, E}, correction de Holm, risque global 5 %. |
| Horizon | analyse principale à 312 tirages (2 ans) ; point de futilité à 156 tirages ; premier bilan descriptif après ce bloc. |
| Suivi continu | e-processus de pari par stratégie (λ = 0,1) : arrêt anticipé pour efficacité si l'e-valeur dépasse 100 (valide à tout instant, Bonferroni). |
| Famille E | E1 : corrélation entre popularité prédite et mesurée des tirages futurs, jugée à 30 tirages ; E2 : rapport relatif des gains de E (rangs 3 à 8) > 1 ; Holm à 5 %. |
| Hypothèse exploratoire F | corrélation négative entre sommes de tirages consécutifs, testée à 312 tirages, hors famille principale ; aucune grille n'en dépend. |
| Comparaison aléatoire | 10 000 portefeuilles uniformes d'une grille par tirage, évalués sur les mêmes tirages et rapports ; grille témoin T. |
| Abandon | stratégie arrêtée si, à 156 tirages, elle trouve moins de 25/49 bons numéros en moyenne, ou si elle n'est pas significative (Holm) à 312 tirages ; E arrêtée si E1 échoue à 30 tirages ou si les règles de partage changent ; tout changement de règles du jeu arrête le protocole. |
| Interdits | aucune modification rétroactive ; une stratégie modifiée devient une nouvelle stratégie, évaluée à partir de zéro ; pas de mélange de régimes ; second tirage hors protocole. |

*Le fichier pré-enregistré contient ces règles sous forme lisible par machine.*

### Analyse de puissance

![Avantage minimal détectable selon le nombre de tirages observés.](figures/s8_puissance.png)

*Avantage minimal détectable selon le nombre de tirages observés.*

| Avantage réel | Tirages nécessaires (1 grille) | Durée | Tirages nécessaires (10 grilles) |
|---|---|---|---|
| +2 % | 40 479 | 259,5 ans | 4 048 |
| +5 % | 6 477 | 41,5 ans | 648 |
| +10 % | 1 619 | 10,4 ans | 162 |
| +20 % | 405 | 2,6 ans | 40 |
| +50 % | 65 | 0,4 an | 6 |

*Puissance 80 %, test unilatéral, Bonferroni sur 5 stratégies, risque global 5 %.*

Avec ce protocole, un avantage de +23 % serait détecté en 2 ans, +32 % en un an, +180 % sur ce seul bloc. Un avantage réaliste de quelques pour cent demanderait des décennies. Le test de E (E1) est beaucoup plus puissant : avec une corrélation attendue proche de 0,9, une dizaine de tirages suffit à la confirmer.

## 8. Autocritique

### Biais identifiés et parades

- **Fouille de données.** 23 caractéristiques × 5 périodes, 13 réglages, 35 tests de structure : des « découvertes » à p < 0,05 sont inévitables. Parade : correction de Holm, apprentissage et test séparés.
- **Biais de sélection des réglages.** Le meilleur réglage d'apprentissage est surestimé (B : +8,9 % puis +1,7 %). Parade : jugement sur le test seulement.
- **Sophisme du joueur.** B suppose que les numéros en retard « doivent » sortir ; un tirage sans mémoire ne rattrape rien. Le backtest le confirme.
- **Confondre anomalie et prédiction.** R5 et l'anti-persistance de la somme sont réels dans l'archive mais ne se reproduisent pas. Parade : exiger une validation sur des tirages qui n'ont pas servi à les trouver.
- **Fuite d'information.** Parade : calcul strictement chronologique, blocs de 5, test unitaire.
- **Degrés de liberté du chercheur sur E.** L'objectif de E a été affiné en regardant les données complètes (par exemple l'abandon du terme d'étendue, qui poussait à inclure un petit numéro). Parade partielle : la mesure du backtest est chronologique et le mécanisme est validé par la théorie ; la parade complète est le protocole prospectif.
- **Risque de modèle.** La popularité pourrait évoluer (mode des numéros, jeux automatiques « Flash ») ; elle est réestimée avant chaque bloc et surveillée par E1.

### Significatif ou coïncidence

| Résultat | Statut | Preuve |
|---|---|---|
| Popularité des numéros → rapports de gains | significatif et robuste | hors échantillon, chaque régime, pentes conformes à la théorie (corrélation 0,89) |
| Rapports plus élevés des grilles E gagnantes | significatif | z = 7,9 (2012-2017) et 10,4 (2017-2026) |
| Excès de numéros communs en R5 | significatif dans l'archive, non exploitable | p ≈ 0,001 (phase 1, correction incluse) ; absent depuis 2019 ; temps réel p = 0,084 |
| Anti-persistance de la somme (2017-2026) | anomalie non reproduite | absente sur 2012-2017, de signe inverse sur 2008-2017 ; hypothèse F à tester |
| Fréquences sur 50 tirages (z = −2,45) | coïncidence | p de Holm 0,23 |
| Réglage B en apprentissage (+8,9 %) | artefact de sélection | test : +1,7 % |

### Conclusion

J'ai testé les quatre familles d'approches demandées et une cinquième, sans m'arrêter à la conclusion de la phase 1. Résultat : **aucun avantage démontré pour prédire les numéros**, et **un avantage démontré sur ce que rapporte une grille gagnante**, par le choix de combinaisons peu jouées. Ce second avantage est réel et mesurable, mais il ne transforme pas le Loto en jeu favorable. Ce qui me ferait changer d'avis sur A, B ou C : une performance significative après correction de Holm sur les tirages futurs du protocole, et non une nouvelle anomalie trouvée dans l'archive.

## 9. Reproduction

```bash
python -m lotoforensics strategie          # analyses, backtest, figures, rapport, grilles
sha256sum reports/strategie/grilles_preenregistrees.json   # vérifie l'empreinte publiée
python -m pytest tests/                    # dont le test de non-fuite
```

Résultats agrégés dans `reports/strategie/resultats/`, figures dans `reports/strategie/figures/`. Le détail tirage par tirage du backtest (dérivé des rapports FDJ) reste hors du dépôt, comme les archives elles-mêmes.
