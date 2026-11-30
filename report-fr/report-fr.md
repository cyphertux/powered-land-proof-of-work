# Bitcoin face à l’IA : migration des mineurs et sécurité du réseau (2027–2035)

30 novembre 2026 · Cyphertux

## 1. Résumé exécutif

L’IA est déjà plus rentable que le minage sur les sites que recherchent ses locataires. Elle ne menace pas Bitcoin en soi : elle déplace le minage, réduit son hashrate de 10 à 20 % par rapport à un monde sans IA dans les scénarios de migration, et accélère une érosion du coût d’attaque dont les moteurs principaux restent le prix du BTC et les halvings.

Convention : montants en dollars US (USD), M = million, Md = milliard.

**Réponses aux cinq questions**

1. **L’IA est-elle structurellement plus rentable ?** Oui, mais seulement pour la fraction des sites miniers compatibles avec ses exigences (raccordement, fiabilité, échelle). Un MW loué à l’IA rapporte environ deux fois un MW minier au hashprice actuel ([Blockhead](https://www.blockhead.co/2026/11/11/bitcoin-miners-q3-three-majors-earn-most-of-their-revenue-from-ai-while-others-sell-bitcoin-to-fund-the-pivot/), [CoinShares via The Block](https://www.theblock.co/news/markets/2026-09-15-bitcoin-price-recovery-unlikely-lure-ai-focused-miners-back-coinshares-says-414844)). Notre calcul : +0,35 M USD/an de marge économique par MW brut loué, contre une marge proche de zéro pour le mineur marginal. \[Publié + Inf.\]
2. **Seuil de bascule.** Le minage égale l’IA à un hashprice d’environ 45 USD/PH/jour en 2027 (fourchette 18 à 64), contre 29 fin novembre 2026. Côté IA, l’avantage disparaît sous \~95 USD/kW IT/mois de loyer (71 à 143 selon le capex). La libre entrée ramène la marge minière marginale vers zéro : la bascule dépend surtout des loyers et de la demande IA, pas du prix du BTC. \[Inf.\]
3. **Part du hashrate affectée.** Au moins 35 EH/s sont déjà programmés pour quitter les mineurs cotés, soit 3 à 4 % du réseau. Nos scénarios convertissent 8 à 26 % du hashrate actuel, plafonnés par le stock de sites compatibles IA. Effet net en 2033 face à un contrefactuel sans IA : −1 % (A), −10 % (B), −17 % (C), −20 % (D) si les sites convertis sont remplaçables ; −4 %, −20 %, −32 % et −47 % s’ils ne le sont pas. \[Hyp.\]
4. **Conséquences.** Le security budget en dollars ne dépend pas de l’IA : il résulte du protocole et du prix. L’IA agit sur le hashrate, le coût d’attaque et la géographie : la part américaine passerait de 35,6 % à 10–19 % en 2035 (C, B), au profit de juridictions moins transparentes. \[Inf.\]
5. **Risque systémique.** Seulement si la migration coïncide avec un prix durablement bas et des frais insuffisants (scénario D). Le hashrate y chute de 73 % d’ici 2033 et le coût d’attaque en capex tombe à \~5 Md USD, contre \~26 Md USD aujourd’hui. Sans IA, le même choc de prix produirait déjà −66 % : l’IA ajoute environ 7 points. \[Hyp.\]

**Niveau de preuve.** Les faits sur la migration sont solides (dépôts SEC et résultats du T3 2026). Les projections sont conditionnelles : elles dépendent d’abord du prix du BTC (−26 % à +25 % sur le hashrate 2035 pour ±30 % de prix), puis de l’efficacité des ASIC et du prix de l’énergie. Le volume de sites convertis pèse peu à long terme (moins de 2 %), car d’autres mineurs reprennent la place, à condition que des sites de remplacement existent ; sinon l’effet de l’IA double à peu près (−32 % en C en 2033). Après lecture intégrale du corpus, deux études sont écartées ou nuancées (Krause, Lim) ; aucune conclusion n’en dépend.

## 2. Problématique et hypothèses de recherche

La question testée : Bitcoin devient-il le client le moins rentable des infrastructures énergétiques qui l’ont fait naître, et cela fragilise-t-il les incitations qui financent sa sécurité entre 2027 et 2035 ?

L’étude ne cherche pas à montrer que l’IA « tue » Bitcoin. Elle sépare quatre phénomènes souvent confondus : baisse du hashrate, hausse de la concentration, baisse du coût d’attaque, vulnérabilité réelle du consensus.

**Hypothèses testées**

| Code | Hypothèse | Verdict |
| --- | --- | --- |
| H1 | Sur un site compatible, un MW loué à l’IA crée plus de valeur qu’un MW minier | Confirmée au T3 2026 ; dépend des loyers (seuil \~95 USD/kW IT/mois) |
| H2 | La migration réduit durablement le hashrate | Partiellement : −10 à −20 % vs contrefactuel dans les scénarios de migration, surtout via le coût de l’énergie marginale ; jusqu’à −32 % en C si les sites convertis ne sont pas remplaçables |
| H3 | La migration réduit le security budget en dollars | Rejetée : le budget dépend du protocole, du prix et des frais |
| H4 | La migration déplace géographiquement le hashrate | Confirmée dans les données 2026 (US en baisse, Russie en hausse) |
| H5 | IA, halvings et prix bas peuvent se renforcer jusqu’au risque systémique | Conditionnelle : seulement en scénario D |

**Niveaux de preuve** (repérés entre crochets dans tout le document)

- \[Fait\] donnée historique ou mesure vérifiable, avec sa date.
- \[Publié\] conclusion d’une étude identifiée, non refaite ici.
- \[Hyp.\] paramètre ou sortie du modèle de la section 12.
- \[Inf.\] conclusion analytique tirée de plusieurs éléments.

Données collectées entre le 24 et le 28 novembre 2026. Les résultats des sociétés portent sur le trimestre clos le 30 septembre 2026 (exercice fiscal T1 2027 pour IREN, juillet–septembre 2026).

## 3. Audit critique de la littérature fournie

Les 12 références existent ; aucune n’est inventée. Après lecture intégrale de 11 d’entre elles (PDF fournis le 28 novembre), une est à écarter (Krause), une à manier avec prudence (Lim), et seul l’article IEEE de Zhang et al. reste vérifié par ses seules métadonnées. Aucune conclusion de ce rapport ne repose sur Krause ou Lim.

| # | Référence | Statut éditorial | Vérification | Corrections et limites |
| --- | --- | --- | --- | --- |
| 1 | [Nikolich, From Mining to Compute](https://experts.illinois.edu/en/publications/from-mining-to-compute-site-conversion-speculative-development-an/) | Working paper SSRN, 33 p. ; communication de conférence selon l’université | Lu intégralement : 571 projets, 319 sites miniers, dont 69 sites miniers actuels ou anciens | Trois dates circulent : 7 janvier (dossier), juin (PDF), 31 juillet 2026 (Illinois). Mesure les sites, pas le hashrate. Sur infrastructure minière, 50 des 65 sites IA sont déjà bâtis (77 %), contre 16 % des projets neufs. |
| 2 | [Zhang, Chung, Xie, IEEE ESM](https://api.crossref.org/works/10.1109/ESM.2026.3658019) | Magazine IEEE, évalué | Métadonnées seules : vol. 2, n° 3, p. 56–64, août 2026, Harvard | PDF non fourni : l’apport décrit dans le dossier reste non vérifié. |
| 3 | [Wu, Where AI meets blockchain](https://www.jbs.cam.ac.uk/2026/where-ai-meets-blockchain-assets-agents-and-blind-spots/) | Billet institutionnel CCAF, non évalué | 2 700 MW, 11 sociétés, 10–16 %, plus de 70 Md USD confirmés | Les 2 700 MW sont dits « engagés » dans le texte mais « opérationnels » dans la légende. Les 10–16 % sont un contrefactuel. |
| 4 | [Krause, From Hash to Hosting](https://api.crossref.org/works/10.2139/ssrn.6965682) | Working paper SSRN, 17 p., non évalué ; professeur associé émérite, Marquette | Lu intégralement ; chiffres du résumé confirmés | **À écarter** : statistique de Johansen négative (impossible), hashrate exprimé avec une erreur d’un facteur 1 000, « inversion causale » jamais testée. Détail ci-dessous. |
| 5 | [Majumder, Hashprice moderates…](https://arxiv.org/abs/2606.00587) | Preprint arXiv (v2, 3 juin 2026) | Résultat confirmé | Le cahier des charges écrit « modulates » : le titre exact est « moderates ». Affiliations non affichées sur arXiv. |
| 6 | [Voica, Panait, Iacob, Energies](https://www.mdpi.com/1996-1073/19/2/338) | Article de perspective, évalué | Toutes les métadonnées confirmées | Chiffres de seconde main. Incohérences internes : 90–140 TWh contre 100–170 TWh pour le minage ; énergie de GPT-4 contradictoire entre texte et tableau. |
| 7 | [Li, Ren, Bellos](https://api.crossref.org/works/10.2139/ssrn.6316042) | Working paper SSRN, 66 p., version du 28 février 2026 | Lu : modèle théorique non calibré, la calibration étant annoncée « en cours » | La date de 2024 du dossier renvoie à une version antérieure. Seul Li (George Mason) a une affiliation affichée. Suppose l’entraînement IA flexible, ce que contredit Voica et al. (moins de 5 % effaçable). |
| 8 | [CCAF, Funding Bitcoin’s Future](https://www.jbs.cam.ac.uk/faculty-research/centres/alternative-finance/publications/funding-bitcoins-future-paying-for-security-as-the-block-subsidy-fades/) | Rapport institutionnel (avec Fii), oct. 2026, 63 p. | Lu intégralement ; indicateurs au 4 octobre : frais 0,67 %, coût d’attaque 1,41 % de la capitalisation, revenu 0,69 %, volatilité ×11,7, HHI des pools \~1 500 | Correction de ma première lecture : un encadré (p. 44) traite du virage IA. Il conclut que l’IA surenchérit sur le minage pour les terrains raccordés, sans chiffrer l’effet. |
| 9 | [Lim, Security Budget…](https://api.crossref.org/works/10.2139/ssrn.6816419) | Working paper SSRN, 38 p., chercheur indépendant (Singapour) | Lu intégralement ; −47 % et −70 % confirmés | **À manier avec prudence** : hashrate de départ pris en 2024 pour une simulation qui démarre en avril 2026 ; le « coût d’attaque » est un coût d’électricité par jour, pas un capex. Détail ci-dessous. |
| 10 | [Schär, Thürkauf, Yermack, NBER w35443](https://www.nber.org/papers/w35443) | Working paper NBER, juillet 2026, 72 p., non évalué | Lu intégralement | Les courses de blocs restent rares : 284 sur 412 804 blocs (0,069 %). L’effet des écarts de frais est significatif mais encore petit ; il grandit quand la subvention baisse. |
| 11 | [Gill, Stinner, Tyrell, iScience](https://pmc.ncbi.nlm.nih.gov/articles/PMC13634397/) | Article évalué | 112 sites, 9 234,5 MW, +19,9 % la nuit confirmés | Publié en ligne le 23 septembre 2026, pas le 16 octobre. Conclut que les mineurs n’absorbent pas les surplus : argument contraire au n°7. |
| 12 | [Pass, Economics of PoUW](https://arxiv.org/abs/2606.06700) | Preprint arXiv théorique | Confirmé (v1, 4 juin 2026) | Le dossier numérote deux « document 12 » et l’exclut puis l’inclut. Le papier conclut que le coût d’attaque reste lié à la récompense de bloc. |

**Trois constats d’audit**

- Seuls 3 des 12 textes sont évalués par des pairs (n°2, 6, 11). Les résultats centraux sur la sécurité (n°8, 9, 10) viennent de rapports et de working papers.
- Aucune étude ne modélise ensemble migration vers l’IA et sécurité ; le CCAF l’évoque sans la chiffrer. C’est le vide que comblent les sections 12 à 14.
- Deux résultats empiriques affaiblissent l’argument de flexibilité du minage (n°5 et 11) ; le texte qui le soutient (n°7) n’est pas calibré.

**Krause : pourquoi l’écarter** (lecture du PDF, 17 p.)

1. **Test de Johansen impossible.** La statistique de trace publiée vaut −2,6029. Par construction, elle ne peut pas être négative ; la note qui invoque la petite taille de l’échantillon est fausse. Une valeur négative avec p = 0,236 ressemble à un test d’Engle-Granger mal étiqueté. \[Inf.\]
2. **Unité fausse d’un facteur 1 000.** Le hashrate est donné en EH/s avec un maximum de 1,16 et une moyenne de 0,29 ; le réseau a en réalité dépassé 1 000 EH/s. Les valeurs sont en ZH/s. \[Fait\]
3. **« Inversion causale » non testée.** Les tests de Granger portent sur tout l’échantillon 2015–2026, sans comparaison avant/après 2023. Le résultat central du papier ne découle donc pas de ses propres tests. \[Fait\]
4. **Échantillon incohérent.** Période annoncée 2014–2026 (résumé), 2010–2026 (introduction) ou 2015–2026 (données) ; les sous-périodes se chevauchent (882 observations cumulées pour 597). \[Fait\]
5. **Tests fragiles.** Corrélations de séries non stationnaires comparées par un test de Fisher ; test CUSUM sans date de rupture ; aucune variable IA. \[Fait\]
6. **Interprétation à rebours.** Le papier suggère que la demande IA pourrait maintenir ou accroître le hashrate, alors que les données 2026 montrent l’inverse. \[Inf.\]

**Lim : ce qui tient et ce qui ne tient pas** (lecture du PDF, 38 p.)

- **Calibration incohérente.** Le hashrate et l’efficacité de départ (625,5 EH/s, 32,1 J/TH) sont pris en avril–juin 2024, mais le prix et les frais en janvier–mars 2026, pour une simulation qui démarre en avril 2026. Le hashrate réel y était en moyenne de 958 EH/s ([Coin Metrics](https://github.com/coinmetrics/data)). Le texte cite par ailleurs 656 EH/s comme point de départ, ce qui contredit son propre tableau. \[Fait\]
- **Le « coût d’attaque » est un flux.** C’est la facture d’électricité quotidienne d’un attaquant payé 0,027 USD/kWh. Le −70 % le fait passer d’environ 7 à 2,1 M USD par jour, sans rien dire du coût d’achat du matériel. \[Fait\]
- **Ce qui reste utile.** La décomposition coût d’attaque = 0,51 × (coût de l’attaquant / coût du mineur marginal) × budget, les coûts réels tirés des 10-K de quatre mineurs cotés, et un dossier de réplication. \[Publié\]
- **Recoupement avec notre modèle.** Comparés au hashrate réel d’avril 2026 (958 EH/s en moyenne selon Coin Metrics), ses niveaux de fin 2032 (730, 457 et 345 EH/s) équivaudraient à −24 % (optimiste), −52 % (stagnation) et −64 % (faiblesse conjointe). Nos scénarios A, B, C et D donnent −19 %, −40 %, −45 % et −68 % en 2032. La calibration de Lim rend ce rapprochement indicatif seulement. \[Inf.\]

Sources complémentaires retenues : [Budish, QJE 2025](https://econpapers.repec.org/RePEc:oup:qjecon:v:140:y:2025:i:1:p:1-62.) sur l’arbitrage flux/stock du coût d’attaque, et [Kılıç et Akar, arXiv oct. 2026](https://arxiv.org/abs/2610.22451) sur le rôle du coût du capital dans l’équilibre du hashrate.

## 4. État actuel du marché mondial du minage

Fin novembre 2026, le minage traverse sa pire rentabilité depuis le halving de 2024 : hashprice proche des plus bas historiques, coût cash des mineurs cotés supérieur au prix du BTC, et premier recul annuel du hashrate depuis l’interdiction chinoise de 2021. \[Fait\]

| Indicateur | Valeur | Date | Source |
| --- | --- | --- | --- |
| Hashrate (moyenne 7 jours) | 1 033 EH/s | 23 nov. 2026 | [Hashrate Index](https://beta.hashrateindex.com/blog/hashrate-index-roundup-november-23-2026/) |
| Variation annuelle du hashrate | −8 % | 24 nov. 2026 | [Glassnode via KuCoin](https://www.kucoin.com/news/flash/bitcoin-hash-rate-drops-8-year-over-year-first-decline-since-2021-china-mining-ban) |
| Hashprice | 29,36 USD/PH/jour | 23 nov. 2026 | [Hashrate Index](https://beta.hashrateindex.com/blog/hashrate-index-roundup-november-23-2026/) |
| Prix BTC (référence Luxor) | \~61 600 USD (55 500 au plus bas le 21 nov.) | 23 nov. 2026 | [KuCoin / Luxor](https://www.kucoin.com/blog/older-bitcoin-mining-rigs-hit-shutdown-prices-as-mining-profitability-deteriorates-in-november-2026) |
| Difficulté | +7,61 % au réajustement | 27 nov. 2026 | [TokenPost](https://www.tokenpost.com/news/investing/63526) |
| Frais moyens par bloc | 0,0201 BTC | semaine au 23 nov. 2026 | [KuCoin / Luxor](https://www.kucoin.com/blog/older-bitcoin-mining-rigs-hit-shutdown-prices-as-mining-profitability-deteriorates-in-november-2026) |
| Part des frais dans le revenu | 0,67 % | 90 jours au 4 oct. 2026 | [CCAF](https://www.jbs.cam.ac.uk/wp-content/uploads/2026/10/ccaf-2026-funding-bitcoins-future.pdf) |
| Revenu annuel des mineurs | 17,04 Md USD (2025) ; 12,0 Md USD annualisés (2026) | 4 oct. 2026 | [CCAF](https://www.jbs.cam.ac.uk/wp-content/uploads/2026/10/ccaf-2026-funding-bitcoins-future.pdf) |
| Coût cash moyen des mineurs cotés | \~75 500 USD par BTC | T2 2026 | [CoinShares via The Block](https://www.theblock.co/news/markets/2026-09-15-bitcoin-price-recovery-unlikely-lure-ai-focused-miners-back-coinshares-says-414844) |
| Concentration des pools | 3 premiers : 60,8 % ; 6 premiers : 83 % | 30 jours au 4 oct. 2026 | [CCAF](https://www.jbs.cam.ac.uk/wp-content/uploads/2026/10/ccaf-2026-funding-bitcoins-future.pdf) |

**Lecture.**

- Au prix actuel, le réseau est au-dessus de son équilibre de long terme : notre modèle situe le hashrate soutenable à \~767 EH/s à 60 000 USD. Les machines déjà payées tournent encore, mais les modèles anciens atteignent leur prix d’arrêt (S19 XP à \~66 000 USD par BTC pour 0,06 USD/kWh). \[Inf. + Fait\]
- Le marché des ASIC est déprimé : promotions Bitmain à 3–8 USD/TH selon les modèles ([Yahoo Finance](https://finance.yahoo.com/news/bitmain-slashes-asic-prices-amid-074447470.html)). Un ASIC bon marché abaisse aussi le coût d’entrée d’un attaquant (section 11). \[Fait + Inf.\]
- Le contexte de prix pèse plus que l’IA sur la conjoncture actuelle : le BTC a perdu plus de la moitié de sa valeur depuis son record d’octobre 2025 ([The Block](https://www.theblock.co/amp/post/395259/bitcoin-miners-face-breakeven-pressure-as-ai-pivot-accelerates-coinshares-says)). \[Fait\]

## 5. Cartographie des mineurs cotés et de leurs activités IA/HPC

Les contrats annoncés dépassent 150 Md USD, mais seuls \~0,75 GW IT sont opérationnels sur \~4 GW IT contractés par cinq d’entre elles (Core Scientific, Galaxy, Hut 8, Riot, TeraWulf). L’essentiel des revenus IA est donc encore à venir (2027–2028). \[Fait + Inf.\]

| Société | IA/HPC contracté | Valeur annoncée | Stade le plus avancé | Minage |
| --- | --- | --- | --- | --- |
| [Core Scientific](https://www.blockhead.co/2026/11/11/bitcoin-miners-q3-three-majors-earn-most-of-their-revenue-from-ai-while-others-sell-bitcoin-to-fund-the-pivot/) | 590 MW IT (CoreWeave), 485 MW facturés | plus de 24 Md USD ; plus de 700 M USD annualisés | Opérationnel | Sortie au T4 2026 ; \~42 M USD payés pour annuler 15 EH/s de machines |
| [IREN](https://www.streetinsider.com/Press+Releases/IREN+Reports+Q1+FY27+Results/27299461.html) | Programme \~0,3 GW IT (cloud IA, Microsoft) | Carnet 20,3 Md USD | Opérationnel partiel ; IA = 200 M USD contre 28 M USD de minage au trimestre | Sortie quasi complète fin 2026 |
| [TeraWulf](https://www.financialcontent.com/article/gnwcq-2026-11-6-terawulf-reports-third-quarter-2026-results) | 102 MW IT en service, 336 MW en construction, 401 MW (Anthropic, 20 ans) | \~19 Md USD pour le seul site Justified | Opérationnel partiel ; HPC = 83 % du CA | Fin des 145 MW restants en cours |
| [Cipher](https://www.financialcontent.com/article/gnwcq-2026-11-2-cipher-digital-provides-third-quarter-2026-business-update) | Barber Lake (20 ans) et autres baux | 9,1 Md USD (Barber Lake) ; \~16,6 Md USD au total | Premiers loyers au T3 2026 | Sortie probable fin 2027 |
| [Riot](https://www.riotplatforms.com/riot-platforms-reports-third-quarter-2026-financial-results-and-strategic-highlights/) | 1 151 MW IT, dont Corsicana 910 MW (15 ans) | \~38 Md USD | 25 MW en service (AMD) ; le reste d’ici mi-2028 | Maintenu ; 20 264 BTC vendus en 9 mois |
| [Hut 8](https://quartr.com/events/hut-8-corp-hut-q3-2026_ojCm5ogg) | 949 MW IT | \~26,6 Md USD (durée de base) | En construction : 1 330 MW ; première salle au T2 2027 | Via sa filiale American Bitcoin |
| [Galaxy](https://blockspace.media/insight/galaxy-helios-reports-quarterly-ebitda/) | 526 MW IT engagés par CoreWeave (Helios I–III) | non publiée ici | 133 MW IT en service ; 79 M USD de marge brute ajustée au T3 | Ancien site minier, plus de minage |
| [CleanSpark](https://www.sec.gov/Archives/edgar/data/0000827876/000119312526476040/clsk-20260930.htm) | Sandersville (20 ans) ; 1 818 MW de puissance contractée | 6,6 Md USD | Contracté | Maintenu (47,3 EH/s en mars 2026) |
| [Bitdeer](https://finviz.com/news/419864/bitdeer-reports-unaudited-third-quarter-2026-results-record-revenue-of-us3207-million-adjusted-ebitda-up-173-to-us696-million) | Tydal (Norvège, 16 ans), Johor 65,1 MW ; Rockdale 563 MW à l’étude | 4,7 Md USD (Tydal) ; carnet cloud IA 2,9 Md USD | Contracté / en construction | En hausse : 3 855 BTC au T3 ; ASIC maison à 9,45 J/TH |
| [MARA](https://www.sec.gov/Archives/edgar/data/1507605/000150760526000026/q326shareholderletter.htm) | Aucun bail IA signé ; pipeline de 1,9 GW vers \~4,8 GW | — | Annoncé | Maintenu : 71,2 EH/s ; minage = 96,8 % du CA au T3 |

**Points clés.**

- Trois profils émergent : les sortants (Core, IREN, TeraWulf, Cipher, Keel ex-Bitfarms arrêté en juin), les hybrides (Riot, Hut 8, CleanSpark, Bitdeer) et les mineurs maintenus (MARA). \[Fait\]
- Les annonces mélangent des définitions hétérogènes (carnet, valeur de base, options d’extension). La somme de 150 Md USD est donc un ordre de grandeur, pas un revenu attendu. \[Inf.\]
- La transition est financée en partie par la vente de BTC : environ 31 000 BTC cédés par neuf sociétés, soit \~69 jours d’émission ([Blockhead](https://www.blockhead.co/2026/11/11/bitcoin-miners-q3-three-majors-earn-most-of-their-revenue-from-ai-while-others-sell-bitcoin-to-fund-the-pivot/)). MARA a vendu 13 597 BTC après le trimestre pour rembourser 750 M USD de dette ([The Block](https://theblock.co/news/business/2026-11-09-mara-q3-earnings-net-profit-bitcoin-sale-ai-pivot-436950)). \[Fait\]
- Les locataires sont concentrés : CoreWeave, Anthropic, Microsoft, Fluidstack adossé à Google. Un choc sur l’un d’eux toucherait plusieurs mineurs à la fois. \[Inf.\]
- Hors périmètre coté, les données manquent : mineurs privés, russes, chinois ou éthiopiens ne publient rien de comparable.

## 6. Rentabilité comparée IA / minage et seuil de bascule

À capacité électrique égale, un MW loué à l’IA dégage \~0,35 M USD/an de marge économique, contre une perte de \~0,07 M USD pour un MW minier neuf au hashprice de novembre 2026. L’écart tient moins au chiffre d’affaires qu’à la nature du revenu : loyer fixe en dollars sur 15–20 ans, électricité payée par le locataire. \[Hyp.\]

**Compte d’exploitation annuel par MW** (hypothèses centrales, détail dans le fichier de modèle)

| Usage | Revenu (M USD) | Coûts cash (M USD) | Marge cash (M USD) | Annuité du capex (M USD) | Marge économique (M USD) |
| --- | --- | --- | --- | --- | --- |
| Minage, ASIC 15 J/TH, hashprice 29 USD, électricité 45 USD/MWh | 0,71 | 0,46 | 0,25 | 0,32 (ASIC 15 USD/TH, 4 ans, 10 %) | −0,07 |
| Bail IA triple net, 140 USD/kW IT/mois, 0,7 MW IT par MW brut | 1,18 | 0,09 | 1,08 | 0,74 (8 M USD/MW IT, 15 ans, 10 %) | +0,35 |

Ces ordres de grandeur recoupent les estimations publiées : environ 1,5 M USD de profit annuel par MW pour l’IA contre 0,5 M USD pour le minage selon CoinShares (avant capex), et un ratio de revenu de 1,8 à 2,4 selon Blockhead. \[Publié\]

**Seuil de bascule.** Un site compatible reste au minage tant que le hashprice dépasse le niveau où les deux usages se valent :

```math
HP^{*} = \frac{V_{IA} + c \cdot 10^{6}/e}{365 \cdot 1000/e}
```

Ici V\_IA est la marge économique IA par MW brut, c le coût complet minier par TH et par an, e l’efficacité en J/TH. Le prix BTC de parité s’en déduit : P\* = HP\* × H / (144 × (subvention + frais)).

**Hashprice de parité en 2027 (USD/PH/jour) selon le loyer et le capex IA**

| Loyer IA (USD/kW IT/mois) | Capex 6 M USD/MW IT | Capex 8 M USD/MW IT | Capex 12 M USD/MW IT |
| --- | --- | --- | --- |
| 100 | 39,9 | 32,8 | 18,5 |
| 140 | 51,8 | 44,7 | 30,5 |
| 180 | 63,8 | 56,6 | 42,4 |

À 1 000 EH/s, le cas central (44,7 USD) correspond à un BTC de \~99 000 USD avant le halving de 2028 et \~195 000 USD après, avec des frais de 0,02 puis 0,03 BTC par bloc. \[Hyp.\]

**Ce que le seuil signifie vraiment.**

- Le hashrate n’est pas fixe : quand le prix monte, de nouveaux mineurs entrent et ramènent le hashprice vers le coût marginal. Dans nos quatre scénarios, le hashprice reste entre 20 et 35 USD, toujours sous la parité de la même année (29 à 46 USD), dont il atteint au plus 96 %. \[Hyp.\]
- La parité n’est donc atteinte que lors de hausses rapides et transitoires du prix. Tant que V\_IA reste positif, un site compatible a intérêt à basculer dès qu’un locataire IA se présente. \[Inf.\]
- Le vrai seuil est côté IA : sous \~95 USD/kW IT/mois avec 8 M USD/MW IT de capex (71 à 143 USD selon le capex, 85 à 106 selon un taux de 8 à 12 %), la conversion détruit de la valeur. Les baux observés vont de \~120 (Core Scientific) à \~165 USD (Riot Corsicana). \[Hyp. + Fait\]
- Riot indique un capex d’environ 6 M USD par MW IT pour Corsicana, environ la moitié d’un bâtiment Tier 3, grâce à un bail de terrain équipé où le locataire finance l’aménagement ([Riot, 8-K](https://www.sec.gov/Archives/edgar/data/0001167419/000110465926122368/riot-ex99d1.htm)). Ce montage rend l’IA rentable même avec des loyers plus bas. \[Fait\]
- Risques que ce calcul ne capture pas : retards de livraison (IREN a reporté une partie de sa capacité à janvier 2027), dépendance à quelques locataires, financement à 9,875 % pour Galaxy Helios II. \[Fait\]

## 7. Analyse énergétique et géographique

La concurrence IA/minage n’est pas mondiale : elle se joue dans quelques réseaux électriques — Texas en tête, puis Canada, pays nordiques et Golfe. Elle porte moins sur les kWh que sur les raccordements de qualité, que l’IA capte en priorité. \[Inf.\]

**Deux charges qui ne se ressemblent pas** ([Voica et al., 2026](https://www.mdpi.com/1996-1073/19/2/338)) \[Publié\]

| Caractéristique | Minage Bitcoin | IA (entraînement) | IA (inférence) |
| --- | --- | --- | --- |
| Part effaçable de la charge | 60–80 % en 2 à 15 min | moins de 5 % | 5–20 % |
| Disponibilité exigée | 90–95 % | 99,9–99,99 % | — |
| Densité par baie | 4–8 kW | 40–100 kW | 10–30 kW |
| Construction neuve | 800–1 500 USD/kW | 3 000–6 000 USD/kW | 1 500–3 000 USD/kW |
| Conversion depuis un site minier | — | 2 000–4 000 USD/kW | 1 500–2 500 USD/kW |

Le retour de l’IA vers le minage coûte seulement 300–800 USD/kW selon la même source. L’irréversibilité vient donc des baux de 15–20 ans, pas de la technique. \[Publié + Inf.\]

**La flexibilité du minage est plus faible qu’affirmé.**

- Au Texas, la réponse des mineurs aux prix de l’électricité diminue quand le hashprice est élevé ; les réseaux surestimeraient leur flexibilité ([Majumder](https://arxiv.org/abs/2606.00587)). \[Publié\]
- L’arrivée d’un site minier a relevé les prix nocturnes locaux de 8,1 USD/MWh, soit +19,9 % ; les mineurs ne se comportent pas comme une demande qui absorbe les surplus ([Gill et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC13634397/)). \[Publié\]
- Conséquence : l’argument « Bitcoin stabilise les réseaux renouvelables » ([Li et al.](https://api.crossref.org/works/10.2139/ssrn.6316042)) reste théorique et ne protège pas les mineurs de la concurrence de l’IA. \[Inf.\]

**Le Texas concentre le risque.** Le Texas comptait 4 789 MW de minage validés fin 2024, environ la moitié de la capacité américaine. ERCOT suit plus de 438 GW de demandes de raccordement de grandes charges, à \~89 % des data centers ([ERCOT](https://www.ercot.com/files/docs/2026/06/18/Trending-Topics-ERCOT-s-New-Batch-Connection-Process-for-Large-Electricity-Users-v2.pdf)). La nouvelle procédure par lots et l’examen d’impact local imposé aux sites crypto de 25 MW et plus compliquent les nouveaux raccordements miniers ([Utility Dive](https://utilitydive.com/news/ercot-texas-puc-data-center-audit/828472)). \[Fait\]

**Régions** (parts de hashrate Hashrate Index ; intensité de la concurrence IA = appréciation de l’auteur)

| Région | Part du hashrate | Concurrence IA pour l’énergie | Tendance 2026 |
| --- | --- | --- | --- |
| États-Unis | 35,6 % (\~335 EH/s, T4) | Forte (Texas, Pennsylvanie, New York) | De \~400 à \~335 EH/s sur l’année |
| Russie | 18,1 % (\~170 EH/s, T4) | Faible (sanctions, peu de locataires IA) | En hausse (+8 EH/s au T4) |
| Chine | \~11,7 % (\~110 EH/s, T4) | Moyenne (IA nationale, minage non autorisé) | En baisse (contrôles au Xinjiang) |
| Paraguay | 4,7 % (T3) | Faible | +26 % sur un an |
| Émirats et Oman | \~5,8 % (T3) | Forte et croissante | Émirats en recul, conversions vers l’IA |
| Canada | 2,6 % (T3) | Forte (hydroélectricité recherchée) | En recul, conversions vers l’IA |
| Éthiopie | \~2,5 % | Faible | Volatile : un tiers perdu au T4 |
| Kazakhstan | \~1,8 % (T2) | Faible à moyenne | En recul (pression réglementaire) |

Sources : [Heatmap T3 2026](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q3-2026/), [Heatmap T4 2026](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q4-2026-c/), [Heatmap T1 2026](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q1-2026/). Les données par pays sont des estimations de localisation des pools, pas des mesures directes.

**L’IA peut rendre des sites miniers obsolètes sans les racheter.** En captant les postes sources et les files d’attente de raccordement, elle bloque l’expansion des mineurs dans les zones à réseau solide. La croissance du minage se déplace vers l’énergie isolée ou politiquement chère pour les locataires occidentaux : Russie, Paraguay, Pakistan, Éthiopie. \[Inf.\]

## 8. Transformation structurelle de l’industrie minière

Les grands mineurs cotés deviennent des développeurs d’énergie et de data centers ; le minage y devient une activité d’attente qui fait tourner les sites avant leur location. Le hashrate, lui, passe progressivement à des opérateurs privés, souvent hors des États-Unis. \[Inf.\]

**Ce que disent les entreprises elles-mêmes** \[Fait\]

- MARA se présente comme une entreprise d’infrastructure adossée à l’énergie, avec pour objectif de maximiser la valeur de chaque MW ([MARA, lettre T3](https://www.sec.gov/Archives/edgar/data/1507605/000150760526000026/q326shareholderletter.htm)).
- CleanSpark se définit désormais comme développeur de data centers, « jusqu’à récemment » concentré sur le minage ([10-K 2026](https://www.sec.gov/Archives/edgar/data/0000827876/000119312526476040/clsk-20260930.htm)).
- CoinShares juge qu’une remontée du BTC ne ferait pas revenir les mineurs engagés dans l’IA ; seuls Riot, MARA, HIVE et Bitdeer pourraient rajouter du minage ([The Block](https://www.theblock.co/news/markets/2026-09-15-bitcoin-price-recovery-unlikely-lure-ai-focused-miners-back-coinshares-says-414844)).

**Réponses aux questions de l’axe III**

| Question | Réponse | Niveau |
| --- | --- | --- |
| Les mineurs deviennent-ils des entreprises d’infrastructure ? | Oui pour 7 des 10 sociétés étudiées ; MARA, CleanSpark et Bitdeer restent hybrides | \[Fait\] |
| Le minage devient-il secondaire ? | Oui chez Core, IREN, TeraWulf, Cipher ; non chez MARA (96,8 % du CA) | \[Fait\] |
| Les cotés ont-ils un avantage pour signer avec l’IA ? | Oui : accès aux marchés de capitaux, financements de projet, contreparties notées | \[Inf.\] |
| Les petits mineurs restent-ils compétitifs ? | Pas pour l’IA (échelle, crédit) ; mais ils récupèrent la part de hashrate libérée | \[Inf.\] |
| La concentration du secteur s’accélère-t-elle ? | Dans l’IA, oui ; dans le minage, la sortie des grands cotés peut au contraire diluer les opérateurs | \[Inf.\] |
| Les infrastructures peuvent-elles être reconverties en masse ? | Seulement les sites à réseau fiable et grande puissance : nous estimons ce stock à \~260 EH/s équivalent au maximum | \[Hyp.\] |
| L’IA peut-elle racheter les sites ? | Déjà tenté : [rachat de Core Scientific par CoreWeave rejeté par les actionnaires le 30 octobre 2025](https://www.theblock.co/news/deals/2025-10-30-core-scientific-vote-sinks-9-billion-coreweave-deal-halting-merger-ai-cloud-bitcoin-miner-376959) ; les baux remplacent les rachats | \[Fait\] |
| Les nouveaux ASIC compensent-ils ? | Partiellement : 9,45 J/TH chez Bitdeer ; l’efficacité fait monter le hashrate par MW, pas la marge du site | \[Fait + Inf.\] |

**Reconversion d’infrastructure ≠ migration de puissance de calcul.** Les 2 700 MW engagés dans l’IA fin 2025 équivalaient à 10–16 % du hashrate selon le CCAF, mais le hashrate a quand même battu ses records au-dessus de 1 000 EH/s fin 2025. Une partie des machines a été redéployée ailleurs, et de nouveaux sites hors des cotés ont pris le relais. \[Fait + Inf.\]

**Un choc de demande pour les fabricants d’ASIC.** Annulations de commandes (Core Scientific), baisses de prix chez Bitmain, sortie des plus gros acheteurs historiques. Un marché d’ASIC rétréci et dominé par quelques fabricants, majoritairement asiatiques, est un point de concentration à surveiller. \[Inf.\]

## 9. Conséquences sur le hashrate et la décentralisation

La migration se voit déjà dans les données : le hashrate recule de 8 % sur un an, pour la première fois depuis 2021, et sa géographie glisse des États-Unis vers la Russie. \[Fait\]

![Part du hashrate par pays, T4 2025 à T4 2026](figures/fig1_hashrate_by_country.png)

*Source : Hashrate Index, Global Hashrate Heatmap, éditions T4 2025 à T4 2026 ; Chine T4 2026 déduite de la part cumulée des trois premiers pays (65,4 %)*

**Ce que montrent les données 2026** \[Fait\]

- Le hashrate américain est passé de \~400 EH/s (janvier) à \~335 EH/s (octobre) ; Hashrate Index attribue les reculs américains, canadiens et émiratis aux conversions vers l’IA et le HPC ([Heatmap T4 2026](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q4-2026-c/)).
- La croissance vient de juridictions à faible concurrence IA : Russie +8 EH/s et Pakistan multiplié par plus de trois au T4 2026.
- Les trois premiers pays restent à \~65 % : la concentration change de visage plus qu’elle ne s’aggrave.
- Côté pools, trois acteurs produisent 60,8 % des blocs et six en produisent 83 % (CCAF). Aucune donnée ne relie cette concentration à l’IA. Le HHI des pools est d’environ 1 500, mais des accords de partage de modèles de bloc autour d’AntPool rendent la concentration réelle plus forte que ne le montrent les étiquettes de pool (CCAF).

**Projection de la part américaine du hashrate en 2035** \[Hyp.\]

| Scénario | Part US 2035 | Lecture |
| --- | --- | --- |
| Contrefactuel sans IA (B0) | 35 % | Stable |
| A Coexistence | 28 % | Léger glissement |
| B Migration partielle | 19 % | Les États-Unis perdent près de la moitié de leur part |
| C Migration massive | 10 % | Neuf dixièmes du hashrate hors des États-Unis |

Ces niveaux reposent sur deux paramètres que les données ne fixent pas : la part américaine des conversions et celle des nouvelles entrées. En faisant varier la première de 60 à 100 % et la seconde de 10 à 40 %, la part US 2035 va de 0 à 19 % en C et de 12 à 25 % en B, contre 33 à 36 % sans IA. La baisse est robuste, son ampleur ne l’est pas : les valeurs centrales sont illustratives. \[Hyp.\]

**Cinq effets à distinguer**

1. **Niveau** : le hashrate baisse de 10 à 20 % par rapport à un monde sans IA dans les scénarios de migration (section 13). \[Hyp.\]
2. **Réaction aux halvings** : la migration ne change pas leur effet mécanique, mais retire des sites qui auraient pu absorber la baisse en restant ouverts. \[Inf.\]
3. **Transparence** : les mineurs cotés américains publient leurs capacités ; leurs successeurs russes, pakistanais ou éthiopiens, rarement. Le suivi du réseau devient plus difficile. \[Inf.\]
4. **Exposition étatique** : une part croissante du hashrate sous des États capables de réquisitionner ou d’interdire augmente le risque de censure, plus que celui d’une attaque à 51 % achetée. \[Inf.\]
5. **Sensibilité à l’électricité** : en allant vers l’énergie isolée et bon marché, le minage devient plus dépendant de quelques sources (gaz brûlé, hydroélectricité d’Asie centrale et d’Amérique du Sud). \[Inf.\]

## 10. Évolution du security budget et halvings 2028 et 2032

Le security budget ne dépend pas de l’IA : il est fixé par le protocole, le prix et les frais. Les halvings de 2028 et 2032 le coupent mécaniquement ; même avec +15 %/an de prix (A), il reste sous son niveau de 2025 jusqu’en 2035. \[Hyp.\]

![Revenu annuel des mineurs par scénario, 2026–2035](figures/fig2_miner_revenue.png)

*Source : Modèle de l’étude (section 12) · revenu annuel des mineurs 2026–2035 ; référence 2025 : CCAF, Funding Bitcoin’s Future, p. 23*

- **Arithmétique des halvings.** Garder la valeur en dollars de la subvention exige \~19 % de hausse du prix par an. Au prix moyen 2026 (73 180 USD), la subvention tombe à 5,96 Md USD/an après 2028 et 2,98 Md USD après 2032 ([CCAF](https://www.jbs.cam.ac.uk/wp-content/uploads/2026/10/ccaf-2026-funding-bitcoins-future.pdf)). \[Publié\]
- **Les frais ne prennent pas le relais d’ici 2035.** Ils pèsent 0,67 % du revenu, ont rarement dépassé 5 % depuis 2010 et sont 11,7 fois plus volatils que le prix (CCAF). Dans nos scénarios, leur part atteint 16 % en 2035 (A), 7 % (B, C) et moins de 4 % (D). \[Publié + Hyp.\]
- **Rapporté à la valeur sécurisée, le budget fond partout.** Il passe de \~82 points de base de la capitalisation en 2026 à 20–22 points en 2033, quel que soit le scénario. Le CCAF mesurait 69 points au 4 octobre 2026, dans la fourchette de 0,5 à 1,5 % qu’il cite comme référence ; nos scénarios passent tous sous ce plancher après 2028. \[Publié + Hyp.\]
- **Une partie du budget ne protège pas.** Lim estime que le coût d’attaque reste sous 36 % du budget : le reste rémunère des rentes et des coûts qu’un attaquant n’aurait pas à payer ([Lim](https://api.crossref.org/works/10.2139/ssrn.6816419)). \[Publié\]

**Les cinq facteurs se renforcent-ils ?** Partiellement. Baisse de la subvention, hausse du coût de l’énergie, concurrence de l’IA, concentration et frais insuffisants se cumulent sur le hashrate et sur la géographie. Ils ne se cumulent pas sur le budget en dollars, qui reste insensible à l’IA. La boucle dangereuse passe par le prix : un hashrate plus faible et plus concentré peut peser sur la confiance, donc sur le prix, donc sur le budget. Cette boucle n’est pas modélisée ici. \[Inf.\]

## 11. Coût des attaques et vulnérabilités réelles

Le coût d’une attaque majoritaire par achat de matériel tombe de \~26 Md USD aujourd’hui à 9–14 Md USD en 2033 dans les scénarios A à C, et \~5 Md USD en D. Rapporté à la capitalisation, il passe de \~2,2 % à moins de 0,5 % dans tous les scénarios : la pente vient surtout des halvings et de la baisse du prix des ASIC, bien plus que de l’IA. \[Hyp.\]

**Point de départ publié.** Le CCAF chiffre à 24,58 Md USD le coût d’acquérir 51/49 du hashrate honnête au 4 octobre 2026, soit 1,41 % de la capitalisation (BTC à \~87 000 USD), et note que la location de hashrate SHA-256 est négligeable ([CCAF](https://www.jbs.cam.ac.uk/wp-content/uploads/2026/10/ccaf-2026-funding-bitcoins-future.pdf)). Dans le modèle de Lim, le coût d’attaque (une facture d’électricité quotidienne, pas un capex) reste sous 36 % du security budget dans ses quatre scénarios ([Lim](https://api.crossref.org/works/10.2139/ssrn.6816419)). \[Publié\]

**Coût d’attaque modélisé**

| Scénario | Capex 2029 (Md USD) | Capex 2033 (Md USD) | Capex / capitalisation 2033 | Énergie d’attaque 2033 (M USD/jour) |
| --- | --- | --- | --- | --- |
| Fin 2026 (départ) | — | 26,1 (départ) | 2,16 % (départ) | 16,9 (départ) |
| A Coexistence | 17,0 | 14,3 | 0,46 % | 9,6 |
| B Migration partielle | 15,0 | 10,0 | 0,44 % | 7,6 |
| C Migration massive | 14,3 | 9,2 | 0,40 % | 7,8 |
| D Stress systémique | 11,3 | 5,0 | 0,44 % | 4,2 |
| Contrefactuel B0 (sans IA) | 16,1 | 11,1 | 0,49 % | 7,4 |

L’IA retire 1,9 Md USD de coût d’attaque en 2033 dans le scénario C, soit 17 % du contrefactuel. Le passage de 26 à 11,1 Md USD sans IA provient du halving de 2032, de la baisse du prix du matériel et d’un hashrate initial trop élevé pour les prix actuels. \[Hyp.\]

**Quatre phénomènes à ne pas confondre**

1. **Baisse du hashrate** : certaine en B, C, D. Elle ne signifie rien seule, car le coût d’attaque dépend aussi du prix des machines et de l’énergie. \[Inf.\]
2. **Hausse de la concentration** : géographique, oui (section 9) ; par pool, aucune donnée ne montre d’effet de l’IA. Les six premiers pools font déjà 83 % des blocs. \[Fait + Inf.\]
3. **Baisse du coût d’attaque** : réelle mais dominée par les halvings ; l’IA retire 17 % du coût du contrefactuel en 2033 (C), soit environ 11 % de la baisse depuis 2026. \[Hyp.\]
4. **Vulnérabilité réelle** : un attaquant doit réunir des machines, plusieurs GW d’électricité pendant des jours et une coordination. Ce seuil reste hors de portée d’acteurs privés dans A, B et C ; en D il devient accessible à un État. \[Inf.\]

**Les vecteurs plus plausibles qu’un achat de 51 %**

- **Coordination des pools** : trois pools produisent 60,8 % des blocs. Une pression étatique sur les pools ou les fabricants coûte moins cher qu’un achat de matériel. \[Inf.\]
- **Réorganisations motivées par les frais** : les écarts de frais entre blocs adjacents sont associés à des tentatives de réorganisation et à des délais plus longs entre blocs ([Schär et al.](https://www.nber.org/papers/w35443)). Ce risque croît quand la subvention diminue, indépendamment de l’IA. \[Publié\]
- **Matériel inactif** : les sorties des cotés et les promotions de Bitmain abaissent le prix des ASIC sur le marché secondaire. Budish rappelle que l’attaque devient bien moins dissuasive quand l’attaquant ne perd pas la valeur de son capital spécialisé ([Budish, QJE 2025](https://econpapers.repec.org/RePEc:oup:qjecon:v:140:y:2025:i:1:p:1-62.)). \[Publié + Inf.\]
- **Le minage utile ne change pas l’équation** : Pass montre que le coût d’une attaque reste lié à la récompense de bloc même quand le calcul est réutilisable ([Pass](https://arxiv.org/abs/2606.06700)). \[Publié\]

## 12. Modèle quantitatif 2027–2035

Le modèle est annuel et reproductible : huit équations, une vingtaine de paramètres documentés, et un fichier Excel où chaque cellule bleue peut être modifiée. Il ne prédit pas le prix du BTC : le prix et les frais sont des hypothèses de scénario. \[Hyp.\]

**Logique.** Le revenu des mineurs est fixé par le protocole et le prix. La libre entrée fait tendre le hashrate vers le niveau où les coûts absorbent ce revenu. L’IA agit par deux canaux : elle retire des sites (choc transitoire, en partie compensé) et renchérit l’énergie du mineur marginal (effet durable).

Revenu des mineurs (N = 52 560 blocs par an, s = subvention moyenne, f = frais par bloc, P = prix moyen) :

```math
R_t = N \, (s_t + f_t) \, P_t
```

Coût complet de l’entrant marginal par TH et par an (e en J/TH, p en USD/MWh, u disponibilité, o autres coûts cash, k prix ASIC) :

```math
c_t = \frac{e_t \cdot 8{,}76 \cdot u \cdot p_t}{1000}(1+o) + k_t \cdot CRF(r, L)
```

Hashrate d’équilibre et ajustement (θ part du revenu absorbée par les coûts, κ vitesse d’ajustement, ρ part relocalisée, Conv conversions vers l’IA) :

```math
H^{*}_t = \frac{\theta \, R_t}{c_t}
```

```math
H_t = H_{t-1} + \kappa \,(H^{*}_t - H_{t-1}) - (1-\rho)\, Conv_t
```

Coût d’attaque en capex, calibré sur le benchmark du CCAF (25,04 USD/TH en 2026) :

```math
A_t = \tfrac{51}{49} \, H_t \cdot k^{att}_{2026} \cdot \frac{k_t}{k_{2026}}
```

Le prix de l’énergie marginale suit p\_t = p\_2026 × (1 + g)^n + prime IA\_t. Sans IA, g vaut 1,5 % par an (scénario A et contrefactuels) ; l’IA le porte à 2 % en B et 2,5 % en C et D, et ajoute une prime qui atteint 5 USD/MWh en B et 10 en C et D. Les deux traduisent la demande d’électricité de l’IA et la rareté croissante des raccordements bon marché qu’elle soustrait aux mineurs.

**Paramètres centraux**

| Paramètre | Valeur | Fondement |
| --- | --- | --- |
| Hashrate de départ | 1 000 EH/s | 1 033 EH/s (moy. 7 j, 23 nov. 2026) |
| Part US du hashrate de départ | 35,6 % | Hashrate Index, T4 2026 |
| Prix de l’électricité marginale 2026 | 45 USD/MWh | Médiane de l’enquête CCAF 2025 |
| Croissance du prix de l’électricité | 1,5 %/an ; 2 % en B ; 2,5 % en C et D | Plus rapide quand l’IA accroît la demande |
| Efficacité de l’entrant 2026 | 15 J/TH, puis −6 %/an | S21 Pro/XP ; 9,45 J/TH déjà chez Bitdeer |
| Prix ASIC 2026 | 15 USD/TH, puis −5 %/an | Hashrate Index ; promotions à 3–8 USD/TH |
| Autres coûts cash | 23 % de l’électricité | Électricité = 81,1 % des opex cash (CCAF) |
| Part du revenu absorbée (θ) | 0,90 | Rente infra-marginale de 10 % |
| Vitesse d’ajustement (κ) | 0,38 par an | Estimée sur données mensuelles 2014–2026, intervalle à 95 % : 0,17–0,54 (article, section 4) |
| Part relocalisée (ρ) | 0,5 | Machines revendues ou déplacées |
| Stock de sites convertibles | 260 EH/s au plus (C, D) | \~60 % du hashrate US + Canada, Golfe, pays nordiques |
| Part des conversions aux États-Unis | 80 % | Conversions observées en 2026 |
| Loyer IA | 140 USD/kW IT/mois | Entre Core Scientific (\~120) et Riot (\~165) |
| Capex IA | 8 M USD/MW IT | Riot : \~6 (terrain équipé) à \~12 (Tier 3) |

**Limites assumées.**

- Un seul mineur marginal représentatif ; pas de courbe d’offre détaillée par pays.
- Le hashrate de départ est au-dessus de l’équilibre calculé (\~767 EH/s à 60 000 USD) : toutes les trajectoires commencent par une baisse. Les niveaux absolus sont donc moins robustes que les écarts entre scénarios.
- La part des pools et le comportement stratégique des mineurs ne sont pas modélisés.
- La répartition géographique suit une règle simple ; une part américaine proche de zéro en D est un artefact à lire comme « marginale ».
- La vitesse d’ajustement κ résiste aux tests de l’article (section 4.4) : un test de bornes ARDL confirme une relation de long terme dont l’élasticité au revenu est proche de 1 ; des frontières de coût plus souples donnent un ajustement plus rapide (0,51 à 0,53) ; sur les fenêtres récentes, l’estimation baisse (0,20 à 0,23) mais n’est plus significative. L’effet de l’IA en C varie peu : de −14,8 % à −17,0 % en 2033 pour κ entre 0,10 et 0,80.
- La capacité de remplacement des sites convertis est résumée par un seul paramètre : 0 dans le cas central, testé à 0,5 et 1 en section 14.

**Recoupement externe.** Rapportés au hashrate réellement observé en avril 2026 (958 EH/s, Coin Metrics), les niveaux de fin 2032 de Lim donnent −24 à −64 % selon ses scénarios ; nos scénarios A à D donnent −19 à −68 % en 2032. Les deux modèles, construits différemment, aboutissent à des ordres de grandeur proches (section 3). \[Inf.\]

Le fichier `workbook/bitcoin_ai_mining_model_2027_2035.xlsx` contient les quatre scénarios, deux contrefactuels sans IA, la matrice des seuils et les résultats des tests de sensibilité.

## 13. Les quatre scénarios : projections 2027–2035

À prix égal, la migration massive (C) laisse un hashrate inférieur de 16 à 17 % à un monde sans IA à partir de 2032 ; seul le scénario D, qui ajoute un prix durablement bas, divise le hashrate par près de quatre d’ici 2035. \[Hyp.\]

![Hashrate par scénario, 2026–2035](figures/fig3_hashrate_scenarios.png)

*Source : Modèle de l’étude (section 12) · hashrate moyen annuel, 2026–2035, quatre scénarios et un contrefactuel*

Toutes les trajectoires baissent d’abord : à 60 000 USD, le réseau actuel est au-dessus de son équilibre, et le halving de 2028 coupe le revenu. Les écarts entre scénarios sont plus robustes que les niveaux absolus (section 12).

**Hypothèses par scénario** (séries annuelles complètes dans le fichier de modèle)

| Scénario | Prix BTC moyen 2027 → 2035 (USD) | Frais par bloc 2027 → 2035 (BTC) | Hashrate converti, cumul (EH/s) | Électricité marginale 2035 (USD/MWh) |
| --- | --- | --- | --- | --- |
| A Coexistence | 65 000 → 199 000 (+15 %/an) | 0,025 → 0,15 | 80 | 51 |
| B Migration partielle | 62 000 → 133 000 (+10 %/an) | 0,02 → 0,06 | 180 | 59 |
| C Migration massive | identique à B | identique à B | 260 | 66 |
| D Stress systémique | 55 000 → 45 000 (2029) → 60 000 | 0,018 → 0,03 | 260 | 66 |

**Résultats complémentaires**

| Scénario | Hashrate 2033 vs contrefactuel sans IA | Part des frais 2035 | Part US du hashrate 2035 |
| --- | --- | --- | --- |
| A Coexistence | −1,0 % | 16,1 % | 28 % |
| B Migration partielle | −9,9 % | 7,1 % | 19 % |
| C Migration massive | −17,0 % | 7,1 % | 10 % |
| D Stress systémique | −20,1 % (vs D0) | 3,7 % | marginale |

**Ce qui invaliderait chaque scénario**

- **A** : une croissance du prix inférieure à \~15 %/an ou des frais bloqués sous 1 % après 2028 ; ou une nouvelle vague de baux IA au-delà des 35 EH/s déjà annoncés.
- **B** : des loyers IA sous \~95 USD/kW IT/mois, ou un blocage des raccordements par ERCOT et les États.
- **C** : un ralentissement de la demande IA (loyers GPU en baisse) ou un stock de sites convertibles inférieur à 260 EH/s.
- **D** : un retour du prix au-dessus du coût cash des cotés (\~75 000 USD) avant le halving de 2028, ou un marché des frais durablement actif.

## 14. Stress tests et analyses de sensibilité

Le résultat le plus robuste de l’étude : le volume de sites convertis compte peu à long terme (moins de 2 % sur le hashrate 2035 pour un volume de ±50 %), parce que d’autres mineurs reprennent la place. Ce qui compte, c’est le prix du BTC, l’efficacité des machines et le coût de l’énergie marginale, sur lequel l’IA pèse par sa prime et par une hausse plus rapide des prix. \[Hyp.\]

![Sensibilité du hashrate 2035, scénario C](figures/fig4_sensitivity_c_2035.png)

*Source : Modèle de l’étude (script src/scenario_summary.py) · scénario C, hashrate 2035, neuf paramètres variant un à un*

**Stress tests** (variantes du scénario C, sauf mention)

| Test | Hashrate 2033 (EH/s) | Revenu 2033 (Md USD) | Coût d’attaque capex 2033 (Md USD) | Lecture |
| --- | --- | --- | --- | --- |
| Référence C | 506 | 4,8 | 9,2 | — |
| S1 Prix divisé par deux dès le halving de 2028 | 263 | 2,4 | 4,8 | Proche de D : la coïncidence halving + krach est le vrai risque |
| S2 Frais à 0,25 BTC par bloc dès 2030 | 589 | 6,0 | 10,7 | Des frais élevés compensent environ 80 % de l’effet de l’IA |
| S3 Correction de l’IA : 90 EH/s de sites reviennent au minage en 2029–2031 | 615 | 4,8 | 11,2 | Retour au niveau sans IA dès 2030 |
| S4a Aucune relocalisation des machines | 474 | 4,8 | 8,6 | Effet faible : la libre entrée domine |
| S4b Relocalisation totale | 537 | 4,8 | 9,8 | Idem |

**Enseignements**

- Le canal durable de l’IA est la prime sur l’énergie marginale : la doubler retire 9 % de hashrate en 2035, la supprimer en ajoute 11 %. \[Hyp.\]
- Un marché des frais actif (S2) est le meilleur antidote : à 0,25 BTC par bloc, les frais dépassent 24 % du revenu en 2033. \[Hyp.\]
- La coïncidence d’un krach et d’un halving (S1) est le scénario à surveiller ; l’IA n’en est pas la cause. \[Inf.\]
- Le cas d’une IA qui se replie (S3) reste plausible : la conversion inverse coûte 300–800 USD/kW, mais les baux de 15–20 ans la limitent aux sites non encore loués. \[Publié + Inf.\]
- **Si les sites convertis ne sont pas remplaçables**, l’effet de l’IA en 2033 passe de −17 % à −32 % en C (−20 % en B, −47 % en D), et le coût d’attaque de C tombe à 7,5 Md USD au lieu de 9,2. La rareté fait monter le hashprice jusqu’à la parité avec l’IA en 2034 : la migration s’arrête alors d’elle-même. \[Hyp.\]
- **Sur 216 combinaisons** de prix, frais, électricité, conversions et remplacement, la trajectoire du prix explique 78 % de la variance du logarithme du hashrate 2033, l’électricité 7 %, les conversions 5 %, les frais 4 % et le remplacement 3 %. Le coût d’attaque passe sous 5 Md USD dans 31 combinaisons, toutes à prix stable ou baissier, et jamais sans IA. Le constat tient avec un seuil de 3 Md USD, pas de 10 Md USD : à ce niveau, la moitié des combinaisons de prix et de frais passent sous le seuil même sans IA. Ce décompte ne mesure pas une probabilité, et le coût d’attaque est un coût de remplacement du matériel, pas le prix d’une attaque réelle. \[Hyp.\]

## 15. Contre-arguments et mécanismes de résilience

Le contre-argument le plus solide est la libre entrée : le hashrate libéré par l’IA est largement repris par d’autres mineurs, ce qui limite l’effet durable à \~10–20 %. Le plus faible est la flexibilité électrique du minage, contredite par deux études empiriques de 2026. \[Inf.\]

| Contre-argument | Évaluation | Solidité |
| --- | --- | --- |
| ASIC et GPU ne sont pas interchangeables | Vrai, mais sans effet : ce qui migre, c’est le site et son raccordement, pas les machines | Faible |
| Les infrastructures IA exigent un autre réseau | Vrai : seule une fraction des sites est convertible, d’où notre plafond de 260 EH/s | Forte |
| Le minage est interruptible, pas l’IA | Vrai techniquement, mais la flexibilité réelle est surestimée (Majumder ; Gill et al.) | Moyenne |
| L’IA finance le minage des hybrides | Vrai chez Bitdeer, Riot, Hut 8 ; mais Riot et MARA vendent du BTC pour financer l’IA, pas l’inverse | Moyenne |
| La baisse du hashrate améliore la marge des restants | Vrai : c’est le mécanisme de libre entrée du modèle ; il explique pourquoi le volume converti pèse moins de 2 % en 2035 | Forte |
| De nouveaux mineurs entrent | Observé : Russie +8 EH/s, Pakistan ×3 au T4 2026 ; mais hors des juridictions les plus transparentes | Forte |
| Une hausse du BTC rétablit le minage | Vrai pour le hashrate total (−26 % à +25 % en 2035 pour ±30 % de prix) ; faux pour les sites déjà loués 15–20 ans | Forte pour le réseau, faible pour les sites |
| Les coûts de conversion freinent la migration | Partiel : 2 000–4 000 USD/kW, mais le montage « terrain équipé » de Riot divise le capex par deux | Moyenne |
| L’économie de l’IA peut se corriger | Possible, non observé : les loyers GPU montent fin 2026. Une correction ramènerait \~110 EH/s en 2033 (stress test S3) | Moyenne |
| De nouveaux financements de la sécurité émergeront | Spéculatif : les frais ont rarement dépassé 5 % du revenu depuis 2010 ; un scénario à 0,25 BTC par bloc remonte le hashrate 2033 de 16 % | Faible à ce stade |

**Ce qui se dégage.** La résilience du réseau est réelle mais a un prix : elle passe par un déplacement du minage vers l’énergie dont personne d’autre ne veut. C’est exactement l’hypothèse directrice, « Bitcoin client le moins rentable », mais sans effondrement. \[Inf.\]

Le marché des loyers GPU reste tendu : l’indice Silicon Data du H100 est passé de 2,00 à 2,88 USD par GPU-heure entre décembre 2025 et octobre 2026 ([FourWeekMBA](https://fourweekmba.com/ai-nvidia-h100-rent-hits-2-88-an-hour-up-44-since-december/)). Aucun signe de correction de l’IA à la date de l’étude. \[Fait\]

**Un frein sous-estimé : la réaction politique aux data centers.** New York a suspendu pour un an, le 14 juillet 2026, les permis de data centers de plus de 50 MW, et 15 États envisagent des interdictions ou restrictions ([Nikolich](https://experts.illinois.edu/en/publications/from-mining-to-compute-site-conversion-speculative-development-an/)). Ces freins ralentissent les conversions et protègent indirectement le minage existant, mais ils visent aussi les nouveaux sites miniers, comme l’examen d’impact texan. \[Publié + Inf.\]

## 16. Indicateurs avancés à surveiller

Dix indicateurs suffisent à savoir dans quel scénario on se trouve ; trois d’entre eux signalent tôt un glissement vers D : le prix sous le coût cash des cotés, la part des frais sous 2 % après le halving de 2028, et la part américaine du hashrate sous 25 %. \[Inf.\]

| Indicateur | Niveau fin nov. 2026 | Seuil d’alerte | Ce qu’il signale | Source et fréquence |
| --- | --- | --- | --- | --- |
| Hashprice (USD/PH/jour) | 29,4 | Sous 25 pendant 3 mois | Sorties forcées, glissement vers D | Hashrate Index, hebdomadaire |
| Prix BTC / coût cash des cotés | \~0,8 (61 600 / 75 500) | Sous 1 plus de deux trimestres | Ventes de trésorerie, accélération des sorties | CoinShares, trimestriel |
| Part des frais dans le revenu | 0,67 % | Sous 2 % après le halving de 2028 | Budget de sécurité sans relais | CCAF, mensuel |
| Part US du hashrate | 35,6 % | Sous 25 % | Déplacement vers des juridictions opaques | Hashrate Index, trimestriel |
| Part Russie + Chine | \~30 % | Au-dessus de 35 % | Risque de pression étatique | Hashrate Index, trimestriel |
| Trois premiers pools | 60,8 % | Au-dessus de 65 % | Coordination plus facile | CCAF, mempool, mensuel |
| Loyer IA signé (USD/kW IT/mois) | 120–165 | Sous 95 | Fin de l’avantage IA, retour possible au minage | Dépôts SEC, trimestriel |
| Loyers GPU (H100, USD/heure) | 2,88 (oct. 2026) | Baisse de plus de 30 % sur un an | Correction de l’IA, report des projets | Silicon Data, hebdomadaire |
| MW IT opérationnels / contractés chez les cotés | \~0,75 / \~4 GW | Retards de plus de deux trimestres | Risque d’exécution, possible retour au minage | Dépôts SEC, trimestriel |
| BTC vendus par les cotés | \~31 000 BTC en 2026 (9 sociétés) | Plus de 90 jours d’émission par an | Pression vendeuse et financement de la sortie | Rapports trimestriels |

Le cadre SBHI du CCAF (part des frais, volatilité des frais, revenu/capitalisation, coût d’attaque/capitalisation, concentration des pools) couvre le volet sécurité ; ce tableau y ajoute le volet IA. \[Publié + Inf.\]

## 17. Conclusions et implications stratégiques

Oui, Bitcoin devient le client le moins rentable des infrastructures qui l’ont fait naître, mais ce n’est pas une menace existentielle : c’est un déplacement. Le réseau garde sa sécurité en achetant l’énergie que personne d’autre ne veut, au prix d’une géographie moins transparente et d’une marge de sécurité qui dépend encore plus du prix et des frais. \[Inf.\]

**Ce que l’étude établit**

1. La migration vers l’IA est réelle, rapide et largement irréversible pour les sites concernés, à cause des baux de 15–20 ans. \[Fait\]
2. Elle ne réduit pas le security budget en dollars ; elle réduit le hashrate qu’il achète, de 10 à 20 % dans les scénarios de migration. \[Hyp.\]
3. Le principal déterminant de la sécurité reste le couple prix–halvings : sans IA, le coût d’attaque baisserait déjà de 57 % d’ici 2033 en B0. \[Hyp.\]
4. Le risque systémique n’apparaît que par conjonction : prix bas durable, frais négligeables après 2028 et migration massive. L’IA aggrave alors une situation qu’elle ne crée pas. \[Hyp. + Inf.\]
5. Le risque le plus sous-estimé n’est pas le 51 % acheté sur le marché, mais la concentration géographique et la capacité d’un État à contraindre pools et fabricants. \[Inf.\]

**Implications**

- **Détenteurs institutionnels, émetteurs d’ETF, dépositaires** : intégrer à leur suivi des risques le coût d’attaque rapporté à la valeur sécurisée et la part du hashrate par juridiction ; allonger les délais de confirmation pour les gros règlements si le coût d’attaque passe sous \~5 Md USD.
- **Mineurs** : la valeur est dans le MW raccordé, pas dans le TH. Les sites non convertibles doivent viser l’énergie isolée et la flexibilité rémunérée ; les sites convertibles, négocier tant que les loyers restent au-dessus de \~95 USD/kW IT/mois.
- **Développeurs et communauté** : la question du financement de la sécurité après 2032 devient concrète ; les propositions qui rendent aux mineurs le contrôle des modèles de bloc réduisent le levier des pools, comme le recommande le CCAF.
- **Régulateurs énergétiques** : la flexibilité minière ne doit pas être prise pour acquise dans la planification des réseaux (Majumder ; Gill et al.).

**Questions ouvertes** : niveau réel des frais après 2028 ; capacité de l’énergie isolée à absorber 200–300 EH/s ; solidité financière des locataires IA ; recalibrage du modèle de Lim sur l’état réel d’avril 2026 ; contenu de l’article IEEE de Zhang et al., seul texte du corpus non lu.

## 18. Bibliographie vérifiée et sources

Toutes les pages listées ont été ouvertes entre le 24 et le 30 novembre 2026. Les PDF des n°1, 4, 7, 8, 9 et 10 ont été lus intégralement le 28 novembre ; le n°2 n’a pas pu l’être.

**Corpus fourni (audité en section 3)**

1. Nikolich, A. (2026). [From Mining to Compute: Site Conversion, Speculative Development, and the Assembly of U.S. AI Infrastructure](https://experts.illinois.edu/en/publications/from-mining-to-compute-site-conversion-speculative-development-an/). University of Illinois ; SSRN 7147618 (PDF de juin 2026, 33 p.).
2. Zhang, Q., Chung, S., Xie, L. (2026). [From Crypto Mining to Artificial Intelligence Training](https://api.crossref.org/works/10.1109/ESM.2026.3658019). IEEE Energy Sustainability Magazine 2(3), 56–64. DOI 10.1109/ESM.2026.3658019.
3. Wu, W. (2026). [Where AI meets blockchain: assets, agents and blind spots](https://www.jbs.cam.ac.uk/2026/where-ai-meets-blockchain-assets-agents-and-blind-spots/). CCAF, 6 mai 2026.
4. Krause, D. (2026). [From Hash to Hosting](https://api.crossref.org/works/10.2139/ssrn.6965682). SSRN 6965682. À écarter (section 3).
5. Majumder, S. (2026). [Hashprice moderates the electricity demand response of Bitcoin miners](https://arxiv.org/abs/2606.00587). arXiv 2606.00587v2.
6. Voica, M. C., Panait, M., Iacob, Ş. V. (2026). [Energy Demand, Infrastructure Needs and Environmental Impacts of Cryptocurrency Mining and Artificial Intelligence](https://www.mdpi.com/1996-1073/19/2/338). Energies 19(2), 338.
7. Li, J., Ren, H., Bellos, I. (2026). [Bitcoin Mining (and Maybe AI Training) for Carbon Emission Reduction](https://api.crossref.org/works/10.2139/ssrn.6316042). SSRN 6316042 (version du 28 février 2026).
8. Wu, W., Neumueller, A., Wang, C. (2026). [Funding Bitcoin’s Future: Paying for Security as the Block Subsidy Fades](https://www.jbs.cam.ac.uk/wp-content/uploads/2026/10/ccaf-2026-funding-bitcoins-future.pdf). CCAF et Fii, octobre 2026, 63 p.
9. Lim, B. C. (2026). [Bitcoin’s Security Budget at the Subsidy-to-Fee Transition](https://api.crossref.org/works/10.2139/ssrn.6816419). SSRN 6816419. À manier avec prudence (section 3).
10. Schär, F., Thürkauf, D., Yermack, D. (2026). [Unruly by Design: Fee Volatility and Strategic Attacks in Bitcoin Mining](https://www.nber.org/papers/w35443). NBER WP 35443.
11. Gill, M., Stinner, J., Tyrell, M. (2026). [Local electricity price effects of Bitcoin mining in renewable-rich energy systems](https://pmc.ncbi.nlm.nih.gov/articles/PMC13634397/). iScience 29(10), 117584.
12. Pass, R. (2026). [The Economics of Proof-of-Useful-Work](https://arxiv.org/abs/2606.06700). arXiv 2606.06700v1.

**Littérature complémentaire**

- Budish, E. (2025). [Trust at Scale: The Economic Limits of Cryptocurrencies and Blockchains](https://econpapers.repec.org/RePEc:oup:qjecon:v:140:y:2025:i:1:p:1-62.). Quarterly Journal of Economics 140(1), 1–62.
- Kılıç, H. S., Akar, N. (2026). [Capital Costs Protect the Network](https://arxiv.org/abs/2610.22451). arXiv 2610.22451.

**Données de marché et énergie**

- Hashrate Index : [Roundup du 23 nov. 2026](https://beta.hashrateindex.com/blog/hashrate-index-roundup-november-23-2026/) ; heatmaps [T1](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q1-2026/), [T2](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q2-2026/), [T3](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q3-2026/), [T4 2026](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q4-2026-c/), [T4 2025](https://hashrateindex.com/blog/global-hashrate-heatmap-update-q4-2025/).
- [CoinShares, rapport minier T2 2026 (The Block)](https://www.theblock.co/news/markets/2026-09-15-bitcoin-price-recovery-unlikely-lure-ai-focused-miners-back-coinshares-says-414844) ; [CoinShares T1 2026 (The Block)](https://www.theblock.co/amp/post/395259/bitcoin-miners-face-breakeven-pressure-as-ai-pivot-accelerates-coinshares-says).
- [Blockhead, mineurs au T3 2026](https://www.blockhead.co/2026/11/11/bitcoin-miners-q3-three-majors-earn-most-of-their-revenue-from-ai-while-others-sell-bitcoin-to-fund-the-pivot/) ; [KuCoin / Luxor, prix d’arrêt des machines](https://www.kucoin.com/blog/older-bitcoin-mining-rigs-hit-shutdown-prices-as-mining-profitability-deteriorates-in-november-2026) ; [Glassnode via KuCoin](https://www.kucoin.com/news/flash/bitcoin-hash-rate-drops-8-year-over-year-first-decline-since-2021-china-mining-ban) ; [TokenPost, difficulté](https://www.tokenpost.com/news/investing/63526).
- [ERCOT, procédure Batch Zero](https://www.ercot.com/files/docs/2026/06/18/Trending-Topics-ERCOT-s-New-Batch-Connection-Process-for-Large-Electricity-Users-v2.pdf) ; [Utility Dive](https://utilitydive.com/news/ercot-texas-puc-data-center-audit/828472).
- [Silicon Data, indice H100 (FourWeekMBA)](https://fourweekmba.com/ai-nvidia-h100-rent-hits-2-88-an-hour-up-44-since-december/) ; [Bitmain, baisse des prix ASIC (Yahoo Finance)](https://finance.yahoo.com/news/bitmain-slashes-asic-prices-amid-074447470.html).
- [Coin Metrics, données réseau communautaires (btc.csv)](https://github.com/coinmetrics/data), quotidiennes 2014–2026, consultées le 30 novembre 2026 ; elles servent à estimer la vitesse d’ajustement κ et à recaler Lim.

**Documents d’entreprises (T3 2026)**

- [Riot, communiqué](https://www.riotplatforms.com/riot-platforms-reports-third-quarter-2026-financial-results-and-strategic-highlights/) et [8-K](https://www.sec.gov/Archives/edgar/data/0001167419/000110465926122368/riot-ex99d1.htm) ; [MARA, lettre aux actionnaires](https://www.sec.gov/Archives/edgar/data/1507605/000150760526000026/q326shareholderletter.htm) ; [CleanSpark, 10-K 2026](https://www.sec.gov/Archives/edgar/data/0000827876/000119312526476040/clsk-20260930.htm) ; [IREN, T1 FY27](https://www.streetinsider.com/Press+Releases/IREN+Reports+Q1+FY27+Results/27299461.html) ; [TeraWulf](https://www.financialcontent.com/article/gnwcq-2026-11-6-terawulf-reports-third-quarter-2026-results) ; [Cipher](https://www.financialcontent.com/article/gnwcq-2026-11-2-cipher-digital-provides-third-quarter-2026-business-update) ; [Hut 8](https://quartr.com/events/hut-8-corp-hut-q3-2026_ojCm5ogg) ; [Bitdeer](https://finviz.com/news/419864/bitdeer-reports-unaudited-third-quarter-2026-results-record-revenue-of-us3207-million-adjusted-ebitda-up-173-to-us696-million) ; [Galaxy Helios](https://www.galaxy.com/newsroom/galaxy-completes-phase-i-of-its-helios-data-center-campus).
