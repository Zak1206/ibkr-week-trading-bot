# Protocole du verdict — stratégie « breakout semaine » (paper IBKR)

**Rédigé et figé le 30 septembre 2026, avant le premier trade de la stratégie.**
Ce protocole fixe à l'avance la mesure, le groupe de comparaison et les seuils.
Il ne pourra plus être choisi après avoir vu les résultats. Toute modification
invalide le test en cours et oblige à en redémarrer un nouveau, avec un
nouveau protocole daté.

## 1. Question posée
En conditions réelles (paper IBKR), les entrées de la stratégie font-elles
mieux que des entrées tirées au hasard, avec les mêmes actions, les mêmes
sorties et sur la même période ?

## 2. Ce qui est testé (figé)
- La configuration est le bloc « BREAKOUT SEMAINE » de `.env.ibkr_paper`,
  avec le code du 30/09/2026 (empreintes SHA-256 à la section 9).
- **Stratégie** : breakout 1h sur barres clôturées, VIX < 22, stop −10 %,
  objectif +25 %, sortie forcée après 5 séances seulement si le latent est positif
  (depuis le 06/10/2026, section 8), 1 position à la fois.
- **La règle d'entrée est testée en entier**, avec tous ses filtres : breakout,
  VIX < 22, tendance journalière, blocage autour des résultats, garde-fous.
  Les bots aléatoires n'appliquent **aucun** de ces filtres (section 4).
- **Univers figé** pendant tout le test : PLTR, SMCI, IONQ, HOOD, SOFI,
  COIN, RIVN, RKLB. La revue mensuelle (`universe_review.py`) signale, mais
  aucun ticker n'est remplacé avant le verdict final.
- **La taille des positions (paliers de +25 %) n'intervient pas dans le
  verdict**, qui est calculé en rendement par trade.

## 3. Mesure
- **Unité** : un trade clos (événement `trade_closed` du journal), daté après
  le 29/09/2026.
- **Rendement d'un trade paper** = (PnL en $ − commissions estimées) / montant
  investi. Les commissions estimées valent 2 ordres × max(0,35 $ ; 0,0035 $
  par action). Le spread est déjà inclus dans les prix réellement exécutés.
- **Score** = somme des rendements de tous les trades clos.

## 4. Groupe de comparaison : 1000 bots aléatoires
- **Mêmes 8 tickers, même période** : du 30/09/2026 à la dernière barre
  clôturée à la date de l'examen.
- **Entrées possibles** : l'ouverture de **chaque** barre 1h de séance de la
  période, sans aucun filtre (ni VIX, ni tendance, ni breakout).
- **Rendement de chaque entrée possible** : un trade entré à l'ouverture de
  la barre, avec les mêmes sorties (stop −10 %, objectif +25 %, sortie après
  5 séances seulement si la clôture est au-dessus de l'entrée, depuis le 06/10/2026)
  et les mêmes coûts que le moteur de backtest (0,35 $ minimum par
  ordre, 0,0035 $ par action, 3 bps de spread, une position de 1000 $). Une
  entrée dont le trade n'est pas terminé à la date de l'examen est exclue.
- **Chaque bot tire exactement N entrées** au hasard parmi toutes les entrées
  possibles de la période, N étant le nombre de trades clos du paper. Son
  score est la somme de leurs rendements. Tous les bots couvrent donc toute
  la période avec le même nombre de trades que le paper. Le score étant une
  somme de rendements par trade, un chevauchement de positions ne le change
  pas.
- **Rang du paper** = % des 1000 bots dont le score est inférieur à celui du
  paper.
- **Rang du backtest** : la stratégie est simulée sur la même période, avec
  le même moteur (`scripts/research_engine.py`). Son score, sur ses N'
  trades, est comparé de la même façon à 1000 bots tirant N' entrées. Ce
  second rang neutralise l'écart d'exécution entre les vrais fills du paper et
  le spread modélisé des bots.
- **Rang retenu = le plus bas des deux.**

## 5. Examens et décisions (seuils fixés aujourd'hui)
Le « rang » est le rang retenu de la section 4 : le plus bas entre celui du
paper et celui du backtest. Le nombre de trades est celui du paper.

L'examen à 30 trades ne peut qu'arrêter le test, jamais conclure à un
avantage. Regarder deux fois ne gonfle donc pas le risque de faux positif,
qui reste sous 5 % à 60 trades.

| examen | condition | décision |
|---|---|---|
| avant 30 trades | — | **aucun verdict**, quel que soit le résultat (sauf coupe-circuit) |
| **à 30 trades** | rang < 50 % | **ARRÊT** : la stratégie ne bat pas le hasard. Pas de réglage pour la « sauver ». |
| à 30 trades | rang ≥ 50 % | **on continue** jusqu'à 60 trades |
| **à 60 trades** | rang ≥ 95 % | **avantage démontré** : passage envisageable en réel, avec 1000 $ propres |
| à 60 trades | 50 % ≤ rang < 95 % | **NON CONCLUANT, accepté d'avance** : pas de passage en réel sur la base de ce test |
| à 60 trades | rang < 50 % | **ARRÊT** |
| à tout moment | coupe-circuit configuré du bot déclenché (`RISK_MAX_DRAWDOWN_PCT` : 50 % sous le plus haut au 30/09/2026, valeur liée aux paliers de taille) | **ARRÊT**, verdict « échec » |

## 6. Contrôle secondaire (non décisif)
On compare le paper au backtest de la même période, avec les mêmes règles,
trade par trade (`track_week_strategy.py`). Un trade paper absent du backtest,
ou l'inverse, signale un **problème d'exécution** à corriger, pas un
résultat de la stratégie. Une correction de bug qui ne change pas les
décisions est autorisée et notée dans ce document, avec la date.

## 7. Ce qu'on s'interdit pendant le test
- Changer un paramètre de la stratégie, l'univers, la mesure, les seuils ou
  la date de départ.
- Exclure des trades (« celui-là ne compte pas »).
- Regarder le rang avant 30 trades pour décider de quoi que ce soit.
- Relancer le test sur une autre période choisie après coup.

## 8. Journal des modifications autorisées
| date | modification | effet sur les décisions |
|---|---|---|
| 30/09/2026 | création du protocole | — |
| 30/09/2026, avant tout trade | bots : N entrées tirées sur toute la période, au lieu des « N premiers trades » | évite de comparer des bots sur une période plus courte, ou sur moins de trades, que le paper |
| 30/09/2026, avant tout trade | bots explicitement sans filtre (VIX, tendance, breakout) | on teste toute la règle d'entrée |
| 30/09/2026, avant tout trade | rang retenu = min(rang du paper, rang du backtest) | neutralise l'écart d'exécution réel / simulé |
| 30/09/2026, avant tout trade | coupe-circuit désigné par sa clé de config (50 %) | lève l'ambiguïté avec l'ancienne valeur de 35 % |
| 30/09/2026, 18h50, avant tout trade | `main.py` : les textes de log et de justification affichent l'intervalle scanné (`YF_INTERVAL`, 1h en paper) au lieu de « 15m » écrit en dur. Empreinte `b21c9931…` → `2186d73d…` | aucun : texte seulement. Parité 250/250, tests 78 + 52 OK |
| 06/10/2026, 21h | `TRADING_MAX_HOLD_ONLY_IF_PROFIT=1` : la sortie forcée après 5 séances ne vend que si le latent est strictement positif. En perte, à plat ou sans prix, on attend le SL −10 % ou le TP +25 % déjà posés chez IBKR. Même règle dans le suivi backtest (`research_engine.py`, `track_week_strategy.py`). | oui : une ligne en perte n'est plus coupée au bout de 5 séances. Les chiffres du rapport du 29/09 sont ceux de l'ancienne règle (sortie quel que soit le P/L). |
| 08/10/2026 (noté le 17/10) | `ibkr_execution.py` : le port 4004 (port paper du conteneur Gateway, déploiement `deploy/oracle/`) compte comme paper dans le message de connexion au démarrage. | aucun : libellé du message seulement. |
| 12/10/2026 | `main.py` : le message Telegram « Heartbeat cycle » inclut le PnL latent (total et par ligne), même calcul que le cockpit. Empreinte `5786e859…` → `039652d0…` (notée le 17/10). | aucun : texte seulement. |
| 17/10/2026 | Les empreintes de la section 9 portent sur les fichiers en LF, comme dans le dépôt GitHub (`.gitattributes`). Celles de `ibkr_execution.py`, `broker_hooks.py`, `research_engine.py` et `track_week_strategy.py` notées le 30/09 et le 06/10 avaient été calculées sur la copie locale en CRLF : même contenu, seules les fins de ligne diffèrent. Vérification : `git show 1af77d8:ibkr_execution.py \| sed 's/$/\r/' \| sha256sum` donne `eba8f13d…`. | aucun : fins de ligne seulement. |
| 22/10/2026 | `main.py` (correction de parité) : la tendance journalière (MTF) et le VIX d'une barre 1h viennent des séances closes **avant le jour de cette barre**, comme dans le backtest. Avant, la barre de 15h30, lue à 16h00 ou le lendemain avant 10h30, utilisait la bougie du jour même (encore provisoire à 16h00), et le VIX était lu en direct pendant la séance. Une clôture journalière vide renvoyée par Yahoo est ignorée (elle mettait la tendance à −2). Plus d'ordre d'achat après 16h00 (IBKR le rejette, Error 201) : la barre est relue au premier scan de la séance suivante, avec une entrée à l'ouverture comme dans le backtest. Cas réel : ACHETER PLTR le 21/10 à 16h00 (tendance +1 au lieu de 0), rejeté par IBKR. Empreinte `039652d0…` → `785adc4f…`. | oui, retour au comportement testé : sur 3 ans, 21 signaux de 15h30 que le backtest ne prend pas sont supprimés, aucun signal du backtest n'est perdu. Parité 250/250 avec journalier et VIX fournis jusqu'au jour de la barre inclus (le contrôle négatif, correctif retiré, trouve un achat hors backtest). Tests 95 + 52 OK. |
| 22/10/2026, avant l'ouverture | `main.py` et `ibkr_execution.py` (sûreté d'exécution, suite à un audit) : calendrier NYSE (fériés jusqu'en 2028, fermetures à 13h00 les 27/11 et 24/12/2026) et clôture stricte, donc plus aucun ordre un jour férié ou après la clôture (le 19/06, 16 ordres étaient partis bourse fermée) ; ordre non rempli dans le délai annulé et annulation attendue, sans second ordre ni SL/TP reposé tant qu'elle n'est pas confirmée ; rapprochement IBKR / `positions.json` en début de cycle (ordres orphelins annulés, position inconnue du bot reprise en gestion et journalisée `ibkr_reconcile`) ; SL/TP manquant reposé à chaque cycle ; vente constatée sans fill retrouvé : niveau SL ou TP le plus proche du cours (source `estime_niveau_*`) au lieu du cours ; heure des fills IBKR lue en UTC (décalage de 4 h) et PDT daté sur le fill ; arrêt propre sur SIGTERM (l'ordre en cours se termine) ; secrets masqués dans les logs ; `positions.json` illisible : achats bloqués et fichier protégé. | aucun sur les règles : protège l'exécution. |
| 22/10/2026, avant l'ouverture | Parité d'exécution, `main.py` et `.env.ibkr_paper` : un signal ne vaut qu'au premier scan qui suit la clôture de sa barre (une barre lue à :30 n'est plus achetée à :00) ; pas d'entrée dans le scan d'une sortie après 5 séances (le backtest garde la ligne jusqu'à la clôture) ; pas d'achat sur des bougies non Yahoo ; ligne = exactement 1000 $ × 1,25^k (le bot ajoutait jusqu'à +10 % : 880 $ au lieu de 800 $ pour PLTR) et actions arrondies à l'inférieur (`IBKR_WHOLE_SHARE_ROUND_NEAREST=0`, avant : au plus proche, jusqu'à +40 %). Empreintes `785adc4f…` → `87487c98…` (`main.py`), `81a0828f…` → `db8be9ae…` (`ibkr_execution.py`), `b663a82f…` → `f1a18ee4…` (`.env.ibkr_paper`). | oui, retour au backtest : les achats que le backtest ne fait pas disparaissent (environ 7 sur 85 en 3 ans d'après l'audit). La taille ne change pas le score (rendements en %), seulement les dollars et la distance au coupe-circuit. Parité 250/250, tests 126 + 65 OK. |
| 22/10/2026 | `scripts/track_week_strategy.py` applique le protocole à la lettre : départ le 30/09 (le code partait du 29/09) ; trades « void » comptés et signalés (section 7) ; corrections du journal appliquées ; contrôle inverse de la section 6 (trades du backtest absents du paper) ; blocage avant résultats appliqué au backtest du suivi, comme dans le bot ; sorties sans fill IBKR signalées. Règles des bots (section 4) inchangées. Empreinte `feb952c6…` → `b6f60d81…`. | peut changer N, le score et le rang du backtest (essai sur la copie locale : 42,8 % → 42,1 %). Tests 34 OK. |
| 26/10/2026 | `ibkr_execution.py` (sûreté d'exécution) : délai de 90 s sur les requêtes IBKR (`IBKR_REQUEST_TIMEOUT_SEC` ; par défaut, `ib_insync` attend sans limite) ; si les positions IBKR ne se rafraîchissent pas, le rapprochement du cycle est sauté au lieu de travailler sur un cache peut-être vide, qui aurait fait annuler le SL/TP d'une vraie position. Cas réel : le 23/10, le `reqPositions` du cycle de 04h30 UTC est parti pendant le reset quotidien des serveurs IBKR (04h27 → 04h32 UTC) ; sans réponse, le bot est resté bloqué 17 h 15, toute la séance, jusqu'au redémarrage de la Gateway à 23h45. Empreinte `db8be9ae…` → `78b24e6f…`. | aucun sur les règles : protège l'exécution. Le backtest du suivi n'a aucun trade le 23/10, rien n'a été manqué. Tests 126 + 70 + 34 OK. |
| 26/10/2026 | Contrôle de la section 6 (0 trade paper sur 2 retrouvé dans le backtest, 0 sur 1 dans l'autre sens), constat sans modification : la Gateway IBKR du PC est restée éteinte du 30/09 à 19h01 au 05/10 à 19h00 (aucun journal Gateway du 01/10 au 04/10), donc le bot n'a pas pu prendre SMCI le 02/10 (backtest : −10,08 %, sortie le 12/10). Le backtest, en position SMCI jusqu'au 12/10 avec une seule ligne, ne pouvait pas prendre RKLB le 06/10 ni PLTR le 09/10, dont les signaux existent bien dans le backtest (RKLB : même barre de 9h30, même entrée à 10h30). Aucune règle d'entrée n'est en cause. Ajout sur la VM, hors fichiers à empreinte : `watch_gateway.sh` redémarre le bot et alerte sur Telegram s'il n'écrit plus rien depuis 45 min. | aucun. Le score du paper n'est pas corrigé (section 7) ; le rang retenu reste le plus bas des deux. |
| 29/10/2026, avant l'ouverture | Constat, puis correction du compte paper (aucune règle ni paramètre changé). Le 28/10, le signal ACHETER SOFI (barre de 9h30) a été refusé par IBKR aux scans de 10h30 et 11h00 : 8 ordres, tous en Error 201 « MINIMUM OF 2000 EUR … REQUIRED IN ORDER TO PURCHASE ON MARGIN ». Le compte ne contenait que des EUR (2 163,96 EUR) : chaque achat d'action US empruntait des USD. Après les SL de RKLB et PLTR, le solde USD était de −193,17 USD (commissions comprises) et la NAV de 1 989,37 EUR, sous les 2 000 EUR qu'IBKR exige pour prêter. Le 29/10 à 11h28 UTC, 2 160 EUR ont été convertis en USD à 1,11475 : 2 214,69 USD et 2,17 EUR de cash, NAV 1 987,49 EUR. Les achats sont désormais payés comptant ; l'achat SOFI de 47 actions, simulé par IBKR sans exécution (`whatIfOrder`), est accepté. | aucun sur les règles. SOFI du 28/10 manque au paper ; son score n'est pas corrigé (section 7). |
| 29/10/2026, avant l'ouverture | `ibkr_execution.py` : le rapprochement IBKR / `positions.json` ne compte que les actions (`secType` STK). La conversion EUR → USD laisse chez IBKR une position de change `CASH EUR −2160`, que le bot aurait signalée « À DÉCOUVERT » sur Telegram à chaque cycle. Empreinte `78b24e6f…` → `7aee0fac…`. | aucun sur les règles : le bot ne trade que des actions. Tests 126 + 72 + 34 OK. |
| 29/10/2026, avant l'ouverture | `ibkr_execution.py` (sûreté d'exécution) : un ordre refusé par IBKR (Error 201) est reconnu tout de suite. Après l'erreur, IBKR renvoie le statut `Inactive`, qui effaçait le `Cancelled` posé par `ib_insync` : le bot croyait l'ordre bloqué, attendait tout le délai (20 s pour le MIDPRICE, 90 s au marché), annulait un ordre déjà mort (Error 10147) et retentait. D'où, pour SOFI le 28/10, 4 ordres par scan et le message « Timeout 90s sans fill » au lieu de la raison du refus. Désormais, un MIDPRICE refusé passe aussitôt au marché, et un refus au marché arrête l'achat sans reconnexion ni 2e ordre, avec la raison d'IBKR dans le message. Le 2e essai après un vrai délai dépassé garde la même taille : il retirait 15 % (`IBKR_ORDER_RETRY_SIZE_MULT=0.85`, retiré du `.env`), soit 40 actions SOFI au lieu de 47. Vérifié contre IBKR paper avec des ordres impossibles : refus détecté en 0,3 s, aucun ordre resté ouvert. Empreinte `7aee0fac…` → `37ab5c74…`. | oui, retour à la règle : la ligne vaut exactement 1000 $ × 1,25^k, même au 2e essai. Aucun effet sur les signaux. Tests 126 + 86 + 34 OK. |
| 13/11/2026 | Contrôle de la section 6, constat puis correction de `scripts/track_week_strategy.py`. Le suivi marquait « = backtest » le SOFI paper du 29/10 : il acceptait une entrée à ±1 jour et ne comparait pas la sortie. Ce n'est pas le même trade. Le backtest achète SOFI le 28/10 à 10h30 (16,87) et sort le 04/11 à la clôture, au bout de 5 séances en gain (+3,00 % net). Le paper, refusé le 28/10 (Error 201, ligne du 29/10), a pris le nouveau signal SOFI du 29/10 (barre de 9h30, 17,36), que le backtest, déjà en position, ne pouvait pas prendre. Avec un jour de retard, sa 5e séance tombait le 05/11 : SL dans la matinée (−10,11 %). Correction : entrée le même jour de bourse (New York), possible depuis la parité du 22/10 (bot et backtest achètent à la même barre), et sortie comparée (même jour, rendement à moins de 1 point), sinon « SORTIE DIFFERENTE ». Le jour de sortie se lit sur le fill IBKR (`exit_fill_ts_utc`) quand la vente a été constatée après coup. Empreinte `b6f60d81…` → `7fa516cf…`. | aucun sur N, le score ni le rang (−40,44 %, rang 14,0 %, avant et après) : seul le contrôle de la section 6 change, de 2/4 à 1/4 trades paper retrouvés et de 2/3 à 1/3 dans l'autre sens. Le SOFI du 28/10 manque au paper, son score n'est pas corrigé (section 7). Tests 42 OK. |
| 13/11/2026, séance en cours (après le scan de 14h00 New York) | `ibkr_execution.py` : l'heure d'un fill de vente vient de `Fill.time` (heure de réception en UTC, posée par `ib_insync` pour un fill reçu en direct ; heure d'exécution avec fuseau pour un fill relu par `reqExecutions`). L'heure d'exécution du message en direct était 1 h trop tôt depuis le passage à l'heure d'hiver : stop RKLB du 13/11 noté 14:02:14Z au lieu de 15:02:14Z (10:02 New York, confirmé par les logs et par `reqExecutions` : « 20261113 10:02:14 US/Eastern ») ; SOFI du 05/11 noté 14:50:35Z au lieu d'environ 15:50Z. Cause probable : une heure sans fuseau lue comme celle du conteneur (Europe/Paris). Conséquences évitées : le filtre « fill après l'entrée » pouvait écarter un stop rempli moins d'1 h après l'achat (2 h l'été), d'où un prix de sortie estimé. Le compteur PDT, qui ne lit que la date, n'était pas touché. Empreinte `37ab5c74…` → `9bda889b…`. | aucun sur les règles : heure du journal seulement. Les deux `exit_fill_ts_utc` déjà écrits restent tels quels (même jour, le score ne dépend que des prix). Tests 126 + 90 + 42 OK, sur le PC et dans le conteneur. |

## 9. Empreintes (preuve que rien n'a changé)
`python scripts/track_week_strategy.py --hashes` recalcule ces empreintes.
Si l'une d'elles change sans ligne datée à la section 8, le test n'est plus
valide.

| fichier | SHA-256 au 30/09/2026 |
|---|---|
| main.py | `87487c988502b769acbbd472a73fa4ed33bf748549de84c08a0bd816e3a12f1b` (le 22/10 avant l'ouverture, voir section 8 ; le 22/10 à 2h `785adc4ffa42dd36468a303b96efcb8701489b3ea0498b57fc7f56a95d40768e` ; au 12/10 `039652d06106cdc4dd65c067eef7a1716d18580dbdaf1f2a513ff3d3ff0a8a9c` ; au 06/10 `5786e8598dac5e97778512731734c8c745f70b3e8e475a8f22a7e423f35d937a` ; au 30/09 18h50 `2186d73d54bf838e98bb35e34f4176ace69180a9b5c64a6e2bdf90d826394a54`) |
| ibkr_execution.py | `9bda889b3da7364118a1ad2366175650f3ff050cc97c27aaa23de16b8081db5f` (le 13/11, heure des fills, voir section 8 ; le 29/10, refus IBKR `37ab5c741e8db404a3f7323e6b486f9639680216d0be6cb20c33c3d651db866d` ; le 29/10, rapprochement `7aee0facf0ed261669f0740615855a98c49e73d1526ae0ea8c372e94e932dd60` ; le 26/10 `78b24e6fdff7ce6d5467cc92a3355d75ccdcd0198bebcbf2b077746aa41fa149` ; le 22/10 `db8be9aefc985e388a4f48f2930355b6c9a670b0575d2c6814dff71a0bdec548` ; au 08/10 `81a0828f595837a655177e32f10db967bb94ce9e8ac5401c1224e5bde1135cb2`, voir section 8 ; au 30/09 `eba8f13d133a3e7c9253e8efd69a50f43f6898c05046c1aede215c737a2f1eb2` en CRLF) |
| broker_hooks.py | `f8f4124b8fe3ce8f7014a8222d17fdc6d55b44fab3e045ca7491705b1a61c151` (inchangé depuis le 30/09 ; `b5dd0f68338d3541bc67bd0369832673b2a455c349dcab0e96546094d545649e` en CRLF) |
| .env.ibkr_paper | `f1a18ee4ba1c3885dc17f18262acbc0f0aa0cafd525f1b95b462c8498287a7a4` (le 22/10, fichier en CRLF, voir section 8 ; au 06/10 `b663a82fe1f21f1024c579f8b607966e7b25c524b4285f2f666a4239563fe34a` ; au 30/09 `9ac8b917f833913f1ab21e9aff472bbfb11a0de3e85bf0fc54d11912e55ab3ec`) |
| scripts/research_engine.py | `ec5b166e2f38af4947b1910c326e5a39858da3184b18097a6448f5ab383f296f` (le 06/10 ; en CRLF `64d0f5e4131b0d4a1013202091b2005644b5fa011fce6145719a186d681ce1b4` ; au 30/09 `62578c9a0aba7f43ffe554546921fed07d1d2778e16bc0cb51d8ad7291b9b588` en CRLF) |
| scripts/backtest_swing.py | `b18546626bdccfe56469a7f863e78d0717443dd54c2272b56f158530755e7934` |
| scripts/track_week_strategy.py | `7fa516cf91bf3f8af1910d215e90a47febfbf8b4397359d0c86b4f2026be61a7` (le 13/11, contrôle de la section 6, voir section 8 ; le 22/10 `b6f60d815d81079c2e95a796d98442e2758d5331be655f28fe235e6da0690fe4` ; au 06/10 `feb952c63328c1f877af05a551db97bd16214b2ceea6abea89589d0388e476bf` ; en CRLF `db9bce7a8094f4545c6de45edc8945cdf23ca3f77e534bc9f56689e27def204f` ; au 30/09 `958a343f6ca5d534043d8860ff97c14fc1a249d9e5db79f6c9a8ec6fa0e3edfb` en CRLF) |

L'empreinte de ce document est enregistrée dans la ligne du 30/09/2026 de
`scripts/track_log.jsonl`. Un document ne peut pas contenir sa propre
empreinte.

**Pour dater le protocole de façon vérifiable**, envoie-toi aujourd'hui ce
fichier par e-mail (ou colle-le dans ton projet « Opération Quant »).
L'horodatage du message fera foi.

