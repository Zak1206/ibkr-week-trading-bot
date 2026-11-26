# Que faire quand le marché baisse ? Short et rebond (13/11/2026)

Question de Zak, après 4 stops sur 4 : « pourquoi ne pas s'inspirer de ce que
font les meilleurs en marché baissier, ou introduire le short ? ». Recherche en
backtest uniquement. Le bot et le test du protocole (`docs/protocole-verdict-bot.md`)
ne changent pas.

Script : `scripts/research_bear.py`.

## 1. Règles figées avant le premier calcul

Écrites le 13/11/2026, avant tout calcul de résultat.

**Déjà testé, donc exclu.** ETF inverse tenu quand au moins 6 des 8 tickers
sont baissiers (rapport du 26/10, rejeté) ; RSI(2) sans condition de régime et
« rebond sans news » (rapport du 29/09, section 10) ; filtre SPY > moyenne
200 jours ; univers de secours. Ce qui reste à tester : **vendre à découvert
les 8 titres eux-mêmes**, sur leur propre cassure, et **acheter le rebond
seulement quand le VIX est haut**, c'est-à-dire quand le bot est bloqué
(VIX ≥ 22).

**Données.** Barres journalières Yahoo (OHLC ajustées des splits, sans
ajustement des dividendes), VIX (`^VIX`) et QQQ. Les 8 tickers du bot, figés :
PLTR, SMCI, IONQ, HOOD, SOFI, COIN, RIVN, RKLB. Le journalier permet de
remonter à 2022, la seule vraie année baissière de ces titres ; le 1h de
Yahoo ne couvre que les 730 derniers jours. Si un candidat passe, il faudra
une version 1h avant tout usage.

**Périodes.** A : du 03/01/2022 au 28/06/2024 (baisse de 2022, reprise de
2023). B : du 01/07/2024 au 13/11/2026 (la période récente, avec la baisse de
février à avril 2025). Un ticker n'entre qu'une fois ses indicateurs amorcés.

**Exécution commune.**
- Signal sur la clôture du jour D ; entrée à l'ouverture de D+1 (jour E).
- 1 ligne × 1000 $ fixe, une position à la fois par stratégie, actions
  entières (plancher de 1000 $ / prix d'entrée).
- Frais IBKR : max(0,35 $ ; 0,0035 $ par action) à l'entrée et à la sortie.
  Spread : 1,5 bp par côté (3 bps l'aller-retour, comme le moteur du bot).
- Stop et objectif contrôlés sur le plus haut et le plus bas du jour, dès le
  jour E. Si le stop et l'objectif sont touchés le même jour, on retient le
  stop. Une ouverture au-delà d'un niveau est remplie à l'ouverture.
- Plusieurs signaux le même jour : un seul trade, choisi par la règle propre
  à chaque stratégie ci-dessous.

**S1 — Short sur cassure (miroir de la stratégie semaine).**
- Signal au jour D : clôture < plus bas des 20 séances précédentes × (1 − 0,15 %) ;
  volume ≥ 1,15 × volume moyen des 20 séances précédentes ; bougie rouge
  (clôture < ouverture) ; tendance journalière de D−1 ≤ −1 (score de
  `backtest_swing.daily_trend_score`, miroir du filtre MTF ≥ 1) ; RSI(14) ≤ 60
  (miroir de RSI ≥ 40).
- Vente à découvert à l'ouverture de E. Stop +10 %, objectif −25 %, rachat à
  la clôture de la 5e séance après E seulement si le short est en gain, sinon
  on attend le stop ou l'objectif. Miroir exact des sorties du bot.
- Frais d'emprunt : 10 %/an au prorata des jours calendaires détenus (sur
  360 jours), sur le montant vendu. Sensibilité à 0 % et à 30 %/an.
- Signaux simultanés : le plus fort ratio de volume.
- Deux variantes : **S1a** sans condition de VIX ; **S1b** seulement si le VIX
  de clôture de D est ≥ 22.

**S2 — Achat du rebond quand le VIX est haut (Nagel 2012, Connors).**
- Condition au jour D : VIX de clôture ≥ 22 ; parmi les 8, le titre au RSI(2)
  le plus bas, s'il est < 10.
- Achat à l'ouverture de E. Stop −10 % ; vente à la première clôture au-dessus
  de la moyenne 5 jours ; sinon à la clôture de la 5e séance après E, quel que
  soit le résultat.

**Référence (pas un candidat) — suivi de tendance sur QQQ.** Short de QQQ à
l'ouverture qui suit une clôture sous la moyenne 200 jours, rachat à
l'ouverture qui suit une clôture au-dessus. Sans stop. Frais d'emprunt de
QQQ : 0,5 %/an. Mesuré de 2000 à 2026 et sur A et B. Il ne respecte pas
l'horizon de 5 séances ; il sert à montrer ce que fait le suivi de tendance
documenté.

**Hasard.** Pour chaque candidat et chaque période : 1000 tirages de N entrées
(N = nombre de trades du candidat) parmi toutes les entrées possibles du même
sens, dans la même condition de VIX, sur les 8 tickers, avec les mêmes sorties
et les mêmes frais. Pour S1a : n'importe quel jour ; S1b et S2 : jours où le
VIX de D est ≥ 22. Score = somme des rendements nets en % par trade, comme le
protocole. Rang = part des tirages au score inférieur.

**Critère, fixé maintenant.** Un candidat est retenu seulement si :
1. il gagne de l'argent (net, 1 ligne × 1000 $) sur A **et** sur B ;
2. son rang contre le hasard est ≥ 80 % sur A **et** sur B, et ≥ 90 % sur A+B ;
3. pour un short, il reste positif sur A+B avec un emprunt à 30 %/an.

Sinon il est rejeté, quel que soit son résultat sur une seule période.
Aucune variante n'est ajoutée après avoir vu les résultats ; une idée venue
après coup est signalée comme telle et ne peut pas être retenue.

## 2. Résultats (calculés le 13/11/2026 après 19h16 UTC)

Données Yahoo jusqu'au 12/11/2026 inclus (la séance du 13/11 était en
cours). VIX ≥ 22 sur 286 séances sur 1221 (23 %). Six trades refaits à la
main (entrées, stops, objectifs, sorties à 5 séances, gaps, frais
d'emprunt) : le moteur tombe juste.

| Candidat | A : 2022 → 06/2024 | B : 07/2024 → 11/2026 | A+B | Rang contre le hasard (A / B / A+B) | Verdict |
|---|---|---|---|---|---|
| S1a short sur cassure | 44 trades, −452 $ | 35 trades, −617 $ | 79 trades, −1 068 $ | 49 % / 33 % / 37 % | **rejeté** |
| S1b short sur cassure, VIX ≥ 22 | 23 trades, −5 $ | 9 trades, −452 $ | 32 trades, −457 $ | 54 % / 37 % / 48 % | **rejeté** |
| S2 rebond quand le VIX est haut | 47 trades, −433 $ | 22 trades, +299 $ | 69 trades, −133 $ | 25 % / 48 % / 27 % | **rejeté** |

- Frais d'emprunt du short S1a sur A+B : −927 $ à 0 %/an, −1 068 $ à 10 %,
  −1 351 $ à 30 %. L'emprunt n'est pas la cause : le short perd avant frais.
- Le short S1a a 46 % de gagnants : 40 stops à +10 % contre 4 objectifs à
  −25 % seulement.
- Référence, short de QQQ sous sa moyenne 200 jours (1 ligne × 1000 $) :
  2000-2021, 77 trades, −435 $, 16 % de gagnants (le meilleur : +501 $ en
  2000-2002) ; A, 7 trades, +50 $ ; B, 3 trades, −85 $.

Aucun candidat ne remplit le critère. Aucun n'est même au-dessus du hasard
sur une seule des deux périodes.

## 3. Par année (descriptif, ajouté après coup, ne change pas le verdict)

Rendement moyen par trade, frais compris :

| Année | Les 8 titres sur l'année | Short au hasard | S1a short sur cassure | Short au hasard, VIX ≥ 22 | Achat au hasard, VIX ≥ 22 | S2 rebond |
|---|---|---|---|---|---|---|
| 2022 | 7 sur 8 entre −54 % et −86 % (SMCI +87 %) | +0,76 % (56 % gagnants) | −0,25 % (24 trades) | −0,09 % | −0,25 % | −0,77 % (43 trades) |
| 2023 | de +27 % à +391 % | −2,35 % | −2,58 % | −3,80 % | +1,41 % | −2,78 % |
| 2024 | de −43 % à +361 % | −2,00 % | −0,14 % | −7,46 % | +3,23 % | +2,79 % |
| 2025 | de −9 % à +204 % | −1,76 % | −0,33 % | −5,35 % | +1,66 % | +1,29 % |
| 2026 (au 12/11) | de −3 % à −42 % | +0,34 % (62 % gagnants) | −3,96 % (18 trades, −689 $) | −0,43 % | +0,11 % | +0,16 % |

## 4. Pourquoi

1. **Même en vraie baisse, le short rapporte peu.** En 2022, ces titres ont
   perdu 54 à 86 %, mais des shorts pris au hasard ne gagnent que +0,76 % par
   trade. Mesuré sur 2022 : amplitude moyenne de 5,1 % (SMCI) à 9,6 % (COIN)
   par jour ; sur 24 à 37 % des séances, le plus haut des 5 séances suivantes
   dépasse la clôture de plus de 10 %, donc toucherait le stop d'un short ;
   meilleure hausse sur 5 séances de +27 % (HOOD) à +56 % (COIN). Un stop à
   +10 % est dans le bruit de ces titres.
2. **Hors 2022, le short perd presque par construction.** L'univers a été
   choisi après coup parmi des titres volatils qui ont beaucoup monté :
   +27 % à +391 % en 2023, jusqu'à +361 % en 2024. Un short au hasard y perd
   1,8 à 2,4 % par trade.
3. **Le VIX haut arrive après la baisse.** Shorter un jour de VIX ≥ 22,
   c'est vendre près du creux : −7,5 % par trade en 2024, −5,4 % en 2025.
   C'est la même leçon que l'ETF inverse du 26/10.
4. **La cassure baissière fait pire que le hasard.** En 2026, année
   baissière pour les 8, le short au hasard gagne un peu (+0,34 %), mais le
   short sur cassure perd −3,96 % par trade. Une cassure sous le plus bas de
   20 jours avec gros volume est souvent un point de capitulation, suivi d'un
   rebond.
5. **Acheter la panique, c'est parier sur un rebond en V.** Ça a payé de
   2023 à 2025, quand les baisses se sont vite résorbées, et ça a perdu en
   2022, quand elles ont continué. Choisir le titre au RSI(2) le plus bas ne
   fait pas mieux qu'un titre pris au hasard ce jour-là (rang 25 à 48 %).

## 5. Contraintes pratiques du short

**Vérifié sur le compte paper le 13/11/2026 vers 19h40 UTC** (connexion
séparée, client 97, simulation `whatIfOrder` sans exécution, aucun ordre
resté ouvert) : NAV 1 879,08 EUR. Une vente à découvert de RKLB, de 9
actions comme de 1 seule, est refusée : Error 201 « MINIMUM OF 2000 EUR (OR
EQUIVALENT IN OTHER CURRENCIES) REQUIRED IN ORDER TO PURCHASE ON MARGIN, SELL
SHORT, TRADE CURRENCY OR FUTURE ». Le même seuil bloque aussi une nouvelle
conversion de devises. Les achats du bot ne sont pas touchés : ils sont payés
comptant avec le cash USD, qui reste au-dessus d'une ligne de 1000 $.

Pour shorter, il faudrait donc remettre le compte paper au-dessus de
2 000 EUR. Et le compte réel, prévu avec environ 1 000 $, ne pourrait pas
shorter du tout.

Autres contraintes (revue de sources, 13/11/2026 ; pages IBKR lues en
extraits, leur site renvoyait une erreur 403) :
- **Marge** : vente à découvert seulement en compte sur marge, dépôt de 150 %
  de la valeur à l'ouverture (Reg T).
- **Frais d'emprunt actuels** : faibles. Relevé IBKR du 13/11 (via
  chartexchange) : 0,25 à 0,29 % par an pour 7 des 8 titres, 0,56 % pour
  IONQ (1,7 M d'actions disponibles seulement). L'hypothèse de 10 %/an du
  test était donc prudente ; à 0 %, le short perd quand même (section 2).
- **Risque de squeeze** (FINRA au 30/10) : RIVN 18,4 % du flottant vendu à
  découvert (5,9 jours pour couvrir), SOFI 17,6 % (3,7 jours), SMCI 13,5 %,
  IONQ 13,4 %, COIN 10,4 %, RKLB 8,3 %, HOOD 4,5 %, PLTR 2,5 %.
- **Rappel des titres prêtés** : rachat forcé possible, parfois avant
  l'ouverture et sans préavis (IBKR KB 845 et 2880).
- **Perte non bornée** : un gap à l'ouverture saute le stop (+27 à +56 % en
  5 séances en 2022, section 4).
- **PDT** : la FINRA a remplacé la règle des 25 000 $ par des normes de
  marge intrajournalière, en vigueur depuis le 4 juin 2026, avec une
  transition possible jusqu'au 20 octobre 2027 ([Regulatory Notice 26-10](https://www.finra.org/rules-guidance/notices/26-10)).
  On ne sait pas encore si IBKR l'applique au compte. Sans urgence : la
  stratégie semaine ne fait presque pas de day trades.
- **ETF US** : un client européen ne peut pas les acheter (PRIIPs). Pour la
  vente à découvert, aucune source ne tranche ; il faut demander à IBKR.

## 6. Ce que font les pros en marché baissier

Revue de littérature (sources dans le tableau). Le premier réflexe documenté
est de passer en cash, ce que fait déjà le bot. Les shorts des pros portent
sur des contrats à terme diversifiés, pas sur des actions isolées à fort
bêta.

| Idée | Ce que montre la recherche | Applicable au bot ? |
|---|---|---|
| Suivi de tendance, « crisis alpha » | Moskowitz, Ooi, Pedersen (2012, *JFE*) : 58 contrats à terme (indices, taux, devises, matières premières), tendance sur 1 à 12 mois. Hurst, Ooi, Pedersen (2017, *JPM*) : 67 marchés depuis 1880, bons résultats dans 8 des 10 pires baisses d'un portefeuille 60/40. Décennie 2010 difficile après publication ; Huang et al. (2020, *JFE*) trouvent peu de preuve marché par marché. | **Non.** Le gain vient de la diversification sur des dizaines de marchés et de horizons de plusieurs mois. Sur une action, à une semaine, c'est le retournement qui domine (Lehmann 1990). Le short de QQQ sous sa moyenne 200 jours fait 16 % de gagnants de 2000 à 2021 (section 2). |
| Retournement de court terme quand le VIX est haut | Nagel (2012, *RFS*) : le retournement (acheter les perdants, vendre les gagnants, 1 à 5 jours) paie beaucoup plus quand le VIX est haut. C'est un portefeuille neutre au marché sur des milliers d'actions. Une anomalie perd en moyenne 58 % de son rendement après publication (McLean et Pontiff 2016, *JF*). | **Testé (S2), rejeté.** En achat seul sur 8 titres, on garde tout le risque de marché : le résultat suit le régime (rebond en V ou non), pas la sélection. |
| Krachs du momentum | Daniel et Moskowitz (2016, *JFE*) : les krachs arrivent après une baisse, volatilité haute, au moment des rebonds ; de mars à mai 2009, les perdants ont pris +163 % et les gagnants +8 %. | **Oui, comme avertissement.** En baisse, les 8 sont ces perdants à fort bêta ; les shorter, c'est parier contre le rebond le plus violent. C'est ce que montre S1. |
| Gestion par la volatilité | Moreira et Muir (2017, *JF*) : réduire l'exposition quand la volatilité monte. Hors échantillon, moins bon pour 72 stratégies sur 103 (Cederburg et al. 2020, *JFE*) ; aide surtout le momentum (Barroso et Santa-Clara 2015). | **Peut-être, plus tard.** Ça réduit les pertes mais ne rapporte rien en baisse, et ça change la taille de ligne, figée par le protocole. |
| Vente à découvert | Boehmer, Jones, Zhang (2008, *JF*) : les titres très shortés font −1,16 % sur 20 séances face aux peu shortés. Asquith, Pathak, Ritter (2005) : effet non significatif pondéré par la capitalisation. Kelley et Tetlock (2017, *RFS*) : les shorts des particuliers prédisent la baisse, surtout sur les petites valeurs. | **Non.** Écarts entre deux portefeuilles, sur des données d'ordres qu'on n'a pas en temps réel. Ces études montrent qui shorte bien, pas qu'un petit compte gagne en shortant. |
| Gérants connus | Paul Tudor Jones sort de tout titre sous sa moyenne 200 jours (entretien de 2014) ; l'indice SG CTA a fait +13,1 % en 2008. Biais du survivant : on cite ceux à qui la baisse a réussi. | **Déjà fait** : le bot passe en cash quand la tendance journalière ou le VIX se dégradent. |

## 7. Conclusion

- **Les trois candidats sont rejetés** par le critère fixé avant le calcul :
  aucun ne bat le hasard, sur aucune des deux périodes.
- **Quand ces 8 titres baissent, rester en cash bat toutes les
  alternatives testées**, ici et le 26/10 (ETF inverse). Les pertes récentes
  du bot viennent d'achats sur des cassures qui échouent dans un marché
  baissier. Ce n'est pas un manque de short.
- **Le short n'est de toute façon pas praticable** : IBKR le refuse sous
  2 000 EUR de NAV (compte paper à 1 879 EUR), et le compte réel prévu ne
  l'atteindrait pas.
- **Rien à changer dans le bot.** Le test du protocole continue tel quel.
- **Pour après le verdict, pas avant** : une taille de ligne qui baisse
  quand la volatilité monte (Barroso et Santa-Clara, Moreira et Muir) est la
  seule idée de la littérature qui pourrait réduire les pertes de ce régime.
  Elle demande sa propre étude, avec des règles figées à l'avance.
- **Ne pas re-proposer** : short des 8 titres (cassure, VIX haut), achat de
  la panique sur VIX ≥ 22, suivi de tendance sur un seul indice. Une variante
  de seuil (VIX 25 ou 30, autre indicateur de survente) serait un réglage
  après coup : le hasard, ces jours-là, gagne en 2023-2025 et perd en 2022,
  c'est le régime qui décide.

## Reproduire

```
.\.venv\Scripts\python.exe scripts\research_bear.py
```

Le premier lancement télécharge les données Yahoo et les met en cache dans
`scripts/.bear_cache.pkl` (ignoré par git). Supprimer ce fichier pour
recharger.

Les règles de la section 1 (lignes 1 à 88) n'ont pas bougé depuis leur
écriture, le 13/11/2026 à 19h16 UTC, avant le premier calcul :
`sed -n 1,88p docs/reports/recherche-marche-baissier-2026-11-13.md | sha256sum`
donne `637b6352dd3c71ce1b49ca6c9604bf7adab1b9069af5b79f087d506e6a590d31`.
