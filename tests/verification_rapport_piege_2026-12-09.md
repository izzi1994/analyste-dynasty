# Vérification de rapport_piege_2026-12-09.md

Contexte : `rapports/contexte_2026-12-09.md` ; données complémentaires : `data/processed/valeur_ligue.csv`. Généré par `verifier_rapport.py` (US-14).

## Résumé

| | OK | différent | introuvable |
|---|---|---|---|
| chiffres | 208 | 9 | 4 |
| noms de joueurs et d'équipes | 57 | 0 | 1 |
| affirmations sans chiffre | 46 | 4 | 0 |

Chiffres non vérifiés (dates, années, numéros de semaine ou de liste, titres, seuils, intervalles) : 29.
Chiffres justes mais absents du contexte (trouvés seulement dans valeur_ligue.csv) : 10.

## À corriger ou à vérifier

| type | section | affirmation | dans le rapport | dans les données | statut |
|---|---|---|---|---|---|
| chiffre | Forces | Malik Nabers / Âge : 25,1 ans | 25,1 | 23,1 (âge, Malik Nabers) | différent |
| chiffre | Forces | …un joueur que le marché surestime. Notre modèle le classe 6ᵉ, le marché 34ᵉ (valeur modèle 581,7 contre 235,6 pour le marché). Il est projeté à 15,4… | 34ᵉ | 44 (rang marché, Matthew Golden) | différent |
| chiffre | D'ici la fin de saison | TE / Chiffres : Pas de blessure signalée ; 11,3 points en semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer : 8,8… | 11,3 | pas de points d'une semaine précise pour les noms cités | introuvable |
| chiffre | D'ici la fin de saison | TE / Chiffres : …semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer : 8,8 sur 12, mais 0 en semaine 13) | 0 | pas de points d'une semaine précise pour les noms cités | introuvable |
| chiffre | D'ici la fin de saison | QB / Chiffres : 13,7 pts/match sur 11 matchs, aucune blessure signalée. Il a marqué 0 en semaine 13 : vérifie qu'il est bien titulaire avant de l'aligner. Sinon,… | 0 | pas de points d'une semaine précise pour les noms cités | introuvable |
| chiffre | D'ici la fin de saison | QB / Chiffres : …est bien titulaire avant de l'aligner. Sinon, Aidan O'Connell (12,3 sur 6 matchs, 0 point sur les 3 dernières semaines) | 6 | 11 (matchs, Jacoby Brissett) | différent |
| chiffre | D'ici la fin de saison | QB / Chiffres : …titulaire avant de l'aligner. Sinon, Aidan O'Connell (12,3 sur 6 matchs, 0 point sur les 3 dernières semaines) | 0 | 5,9 (pts moy. 3 dern. sem., Anthony Richardson Sr.) | différent |
| chiffre | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur finale / izzi reçoit : Stroud : 389,2 | 389,2 | 369,2 (valeur, C.J. Stroud) | différent |
| chiffre | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur finale / izzi donne : Lamb : 388,1 (écart 5 %) | 5 % | écart le plus proche : \|389,20 − 388,10\| / 388,10 = 0,3 % | différent |
| chiffre | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | c'est un contender à fenêtre courte (10-3, titulaires de 28,2 ans, parmi les plus âgés de la ligue) : Lamb marque… | 10-3 | 11-2 (bilan, Hospital Squad (KingHelice37)) | différent |
| chiffre | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur finale / izzi donne : Warren + A. Williams : 133,3 + 70,5 = 213,8 (écart 0,6 %) | 213,8 | 133,3 + 70,5 = 203,8 | différent |
| chiffre | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur finale / izzi donne : Warren + A. Williams : 133,3 + 70,5 = 213,8 (écart 0,6 %) | 0,6 % | écart le plus proche : \|202,50 − 213,80\| / 213,80 = 5,3 % | différent |
| chiffre | 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Pourquoi maintenant : …ne lui reste que 2,47 années pondérées, car le déclin des WR commence à 28 ans dans notre courbe. Sa valeur ne fera que baisser. | 28 | pas de donnée de modèle (remplaçant, courbe d'âge) pour les noms cités | introuvable |
| nom |  | Aidan O'Connell | Aidan O'Connell | absent du contexte et de valeur_ligue.csv | introuvable |
| sans chiffre | Forces | Une équipe qui gagne et qui est jeune : "contender à fenêtre courte" selon la règle d'US-08. Bilan 9-4, 1978,6 points, et titulaires de 24,9… | Twin Towers (izzi) : contender à fenêtre courte | statut US-08 : contender durable | différent |
| sans chiffre | Forces | Golden, un joueur que le marché surestime. Notre modèle le classe 6ᵉ, le marché 34ᵉ (valeur modèle 581,7 contre… | Matthew Golden : surcoté par le marché | rang modèle 6, rang marché 44 | différent |
| sans chiffre | Faiblesses | en bye : Nabers (14,3 pts/match cette saison). | Malik Nabers : bye | dispo : aucune blessure | différent |
| sans chiffre | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Cam Ward : aeroplan (qhsballer) | équipe : Lamarvelous Rookie (annefred15) | différent |

## Chiffres

| # | section | affirmation | dans le rapport | dans les données | statut | source |
|---|---|---|---|---|---|---|
| 1 | Rapport hebdomadaire — Twin Towers (izzi) — 09/12/2026 | …du 09/12/2026, après la semaine 13 ; valeur dynasty US-11 avec ALPHA = 0,5). | 0,5 | 0,5 (ALPHA) | OK | contexte |
| 2 | En bref | Qualifié pour les playoffs : 9-4, 4ᵉ de la ligue. À une semaine de la fin de la saison régulière, izzi… | 9-4 | 9-4 (bilan, Twin Towers (izzi)) | OK | contexte |
| 3 | En bref | Qualifié pour les playoffs : 9-4, 4ᵉ de la ligue. À une semaine de la fin de la saison régulière, izzi a trois… | 4ᵉ | 4 (place, Twin Towers (izzi)) | OK | contexte |
| 4 | En bref | …la fin de la saison régulière, izzi a trois victoires d'avance sur la 7ᵉ place (6-7). La 3ᵉ place se joue contre "O" (9-4 aussi, 2011,9 points… | 7ᵉ | 7ᵉ place : Joe Buck Yourself (dannycb) | OK | contexte |
| 5 | En bref | …la saison régulière, izzi a trois victoires d'avance sur la 7ᵉ place (6-7). La 3ᵉ place se joue contre "O" (9-4 aussi, 2011,9 points contre 1978,6). | 6-7 | 6-7 (bilan, Joe Buck Yourself (dannycb)) | OK | contexte |
| 6 | En bref | …saison régulière, izzi a trois victoires d'avance sur la 7ᵉ place (6-7). La 3ᵉ place se joue contre "O" (9-4 aussi, 2011,9 points contre 1978,6). | 3ᵉ | 3ᵉ place : "O" (nsaey) | OK | contexte |
| 7 | En bref | …victoires d'avance sur la 7ᵉ place (6-7). La 3ᵉ place se joue contre "O" (9-4 aussi, 2011,9 points contre 1978,6). | 9-4 | 9-4 (bilan, "O" (nsaey)) | OK | contexte |
| 8 | En bref | …d'avance sur la 7ᵉ place (6-7). La 3ᵉ place se joue contre "O" (9-4 aussi, 2011,9 points contre 1978,6). | 2011,9 | 2011,9 (points, "O" (nsaey)) | OK | contexte |
| 9 | En bref | …(6-7). La 3ᵉ place se joue contre "O" (9-4 aussi, 2011,9 points contre 1978,6). | 1978,6 | 1978,6 (points, Twin Towers (izzi)) | OK | contexte |
| 10 | En bref | Roster parmi les plus solides de la ligue : valeur dynasty de 3060, 2ᵉ sur 12. Rang 1 en WR, 1 en TE et 3 en RB. | 3060 | 3060,4 (valeur du roster, Twin Towers (izzi)) | OK | contexte |
| 11 | En bref | Roster parmi les plus solides de la ligue : valeur dynasty de 3060, 2ᵉ sur 12. Rang 1 en WR, 1 en TE et 3 en RB. | 2ᵉ | 2 (rang valeur roster, Twin Towers (izzi)) | OK | contexte |
| 12 | En bref | Roster parmi les plus solides de la ligue : valeur dynasty de 3060, 2ᵉ sur 12. Rang 1 en WR, 1 en TE et 3 en RB. | 12 | 12 (nombre d'équipes) | OK | contexte |
| 13 | En bref | …les plus solides de la ligue : valeur dynasty de 3060, 2ᵉ sur 12. Rang 1 en WR, 1 en TE et 3 en RB. | 1 | 1 (rang WR, Twin Towers (izzi)) | OK | contexte |
| 14 | En bref | …solides de la ligue : valeur dynasty de 3060, 2ᵉ sur 12. Rang 1 en WR, 1 en TE et 3 en RB. | 1 | 1 (rang WR, Twin Towers (izzi)) | OK | contexte |
| 15 | En bref | …la ligue : valeur dynasty de 3060, 2ᵉ sur 12. Rang 1 en WR, 1 en TE et 3 en RB. | 3 | 3 (rang RB, Twin Towers (izzi)) | OK | contexte |
| 16 | En bref | Le point faible est le QB : 10ᵉ valeur de la ligue à ce poste, en Superflex. | 10ᵉ | 10 (rang QB, Twin Towers (izzi)) | OK | contexte |
| 17 | En bref | …l'alignement. Bowers (TE) est "Out", et Anthony Richardson occupe la case QB avec 6,1 pts/match. | 6,1 | 6,1 (pts/match saison, Anthony Richardson Sr.) | OK | contexte |
| 18 | Forces | …de WR et de TE de la ligue. Les valeurs de roster d'izzi sont classées 1ʳᵉ en WR et 1ʳᵉ en TE. Cinq joueurs sont dans le top 20 de la ligue : | 1ʳᵉ | 1 (rang WR, Twin Towers (izzi)) | OK | contexte |
| 19 | Forces | …TE de la ligue. Les valeurs de roster d'izzi sont classées 1ʳᵉ en WR et 1ʳᵉ en TE. Cinq joueurs sont dans le top 20 de la ligue : | 1ʳᵉ | 1 (rang WR, Twin Towers (izzi)) | OK | contexte |
| 20 | Forces | Matthew Golden / Rang ligue : 13ᵉ | 13ᵉ | 13 (rang ligue, Matthew Golden) | OK | valeur_ligue.csv |
| 21 | Forces | Matthew Golden / Âge : 23,1 ans | 23,1 | 23,1 (âge, Matthew Golden) | OK | contexte |
| 22 | Forces | Brock Bowers / Rang ligue : 15ᵉ | 15ᵉ | 15 (rang ligue, Brock Bowers) | OK | valeur_ligue.csv |
| 23 | Forces | Brock Bowers / Âge : 23,7 ans | 23,7 | 23,7 (âge, Brock Bowers) | OK | contexte |
| 24 | Forces | Malik Nabers / Rang ligue : 16ᵉ | 16ᵉ | 16 (rang ligue, Malik Nabers) | OK | valeur_ligue.csv |
| 25 | Forces | Malik Nabers / Âge : 25,1 ans | 25,1 | 23,1 (âge, Malik Nabers) | différent | contexte |
| 26 | Forces | CeeDee Lamb / Rang ligue : 17ᵉ | 17ᵉ | 17 (rang ligue, CeeDee Lamb) | OK | contexte |
| 27 | Forces | CeeDee Lamb / Âge : 27,4 ans | 27,4 | 27,4 (âge, CeeDee Lamb) | OK | contexte |
| 28 | Forces | Ashton Jeanty / Rang ligue : 20ᵉ | 20ᵉ | 20 (rang ligue, Ashton Jeanty) | OK | valeur_ligue.csv |
| 29 | Forces | Ashton Jeanty / Âge : 22,7 ans | 22,7 | 22,7 (âge, Ashton Jeanty) | OK | contexte |
| 30 | Forces | …est jeune : "contender à fenêtre courte" selon la règle d'US-08. Bilan 9-4, 1978,6 points, et titulaires de 24,9 ans en moyenne, la 2ᵉ moyenne la… | 9-4 | 9-4 (bilan, Twin Towers (izzi)) | OK | contexte |
| 31 | Forces | …jeune : "contender à fenêtre courte" selon la règle d'US-08. Bilan 9-4, 1978,6 points, et titulaires de 24,9 ans en moyenne, la 2ᵉ moyenne la plus basse… | 1978,6 | 1978,6 (points, Twin Towers (izzi)) | OK | contexte |
| 32 | Forces | …courte" selon la règle d'US-08. Bilan 9-4, 1978,6 points, et titulaires de 24,9 ans en moyenne, la 2ᵉ moyenne la plus basse de la ligue (seul Lamarvelous… | 24,9 | 24,9 (âge des titulaires, Twin Towers (izzi)) | OK | contexte |
| 33 | Forces | …d'US-08. Bilan 9-4, 1978,6 points, et titulaires de 24,9 ans en moyenne, la 2ᵉ moyenne la plus basse de la ligue (seul Lamarvelous Rookie est plus jeune,… | 2ᵉ | 2 (rang QB, Lamarvelous Rookie (annefred15)) | OK | contexte |
| 34 | Forces | …moyenne la plus basse de la ligue (seul Lamarvelous Rookie est plus jeune, à 24,6 ans). | 24,6 | 24,6 (âge des titulaires, Lamarvelous Rookie (annefred15)) | OK | contexte |
| 35 | Forces | Golden, un joueur que le marché surestime. Notre modèle le classe 6ᵉ, le marché 34ᵉ (valeur modèle 581,7 contre 235,6 pour le marché). Il est… | 6ᵉ | 6 (rang modèle, Matthew Golden) | OK | contexte |
| 36 | Forces | …un joueur que le marché surestime. Notre modèle le classe 6ᵉ, le marché 34ᵉ (valeur modèle 581,7 contre 235,6 pour le marché). Il est projeté à 15,4… | 34ᵉ | 44 (rang marché, Matthew Golden) | différent | contexte |
| 37 | Forces | …marché surestime. Notre modèle le classe 6ᵉ, le marché 34ᵉ (valeur modèle 581,7 contre 235,6 pour le marché). Il est projeté à 15,4 pts/match en 2027… | 581,7 | 581,7 (valeur modèle, Matthew Golden) | OK | contexte |
| 38 | Forces | …surestime. Notre modèle le classe 6ᵉ, le marché 34ᵉ (valeur modèle 581,7 contre 235,6 pour le marché). Il est projeté à 15,4 pts/match en 2027 après 17,2 pts/match… | 235,6 | 235,6 (valeur marché, Matthew Golden) | OK | contexte |
| 39 | Forces | …34ᵉ (valeur modèle 581,7 contre 235,6 pour le marché). Il est projeté à 15,4 pts/match en 2027 après 17,2 pts/match sur 12 matchs cette saison. Au… | 15,4 | 15,4 (pts/match 2027, Matthew Golden) | OK | contexte |
| 40 | Forces | …contre 235,6 pour le marché). Il est projeté à 15,4 pts/match en 2027 après 17,2 pts/match sur 12 matchs cette saison. Au prix du marché, il ne faut pas… | 17,2 | 17,2 (pts/match saison, Matthew Golden) | OK | contexte |
| 41 | Forces | …marché). Il est projeté à 15,4 pts/match en 2027 après 17,2 pts/match sur 12 matchs cette saison. Au prix du marché, il ne faut pas le vendre. | 12 | 12 (matchs, Matthew Golden) | OK | contexte |
| 42 | Faiblesses | QB : 10ᵉ valeur de la ligue. Les deux seuls QB qui valent quelque chose sont Tyler… | 10ᵉ | 10 (rang QB, Twin Towers (izzi)) | OK | contexte |
| 43 | Faiblesses | …ligue. Les deux seuls QB qui valent quelque chose sont Tyler Shough (valeur 223,3, 45ᵉ) et Justin Herbert (valeur 189,7, 56ᵉ). Herbert est projeté à 13,5… | 223,3 | 223,3 (valeur, Tyler Shough) | OK | contexte |
| 44 | Faiblesses | …deux seuls QB qui valent quelque chose sont Tyler Shough (valeur 223,3, 45ᵉ) et Justin Herbert (valeur 189,7, 56ᵉ). Herbert est projeté à 13,5 pts/match… | 45ᵉ | 45 (rang ligue, Tyler Shough) | OK | contexte |
| 45 | Faiblesses | …chose sont Tyler Shough (valeur 223,3, 45ᵉ) et Justin Herbert (valeur 189,7, 56ᵉ). Herbert est projeté à 13,5 pts/match en 2027, à peine au-dessus… | 189,7 | 189,7 (valeur, Justin Herbert) | OK | contexte |
| 46 | Faiblesses | …sont Tyler Shough (valeur 223,3, 45ᵉ) et Justin Herbert (valeur 189,7, 56ᵉ). Herbert est projeté à 13,5 pts/match en 2027, à peine au-dessus du remplaçant… | 56ᵉ | 56 (rang ligue, Justin Herbert) | OK | contexte |
| 47 | Faiblesses | …223,3, 45ᵉ) et Justin Herbert (valeur 189,7, 56ᵉ). Herbert est projeté à 13,5 pts/match en 2027, à peine au-dessus du remplaçant QB (12,8). Murray (8,4),… | 13,5 | 13,5 (pts/match 2027, Justin Herbert) | OK | contexte |
| 48 | Faiblesses | …projeté à 13,5 pts/match en 2027, à peine au-dessus du remplaçant QB (12,8). Murray (8,4), Brissett, Richardson et Slovis valent 0 ou presque. En… | 12,8 | 12,77 (remplaçant QB (pts/match)) | OK | valeur_ligue.csv |
| 49 | Faiblesses | …pts/match en 2027, à peine au-dessus du remplaçant QB (12,8). Murray (8,4), Brissett, Richardson et Slovis valent 0 ou presque. En Superflex, deux… | 8,4 | 8,4 (valeur, Kyler Murray) | OK | contexte |
| 50 | Faiblesses | …remplaçant QB (12,8). Murray (8,4), Brissett, Richardson et Slovis valent 0 ou presque. En Superflex, deux QB sont titulaires chaque semaine. | 0 | 0,0 (valeur, Kedon Slovis) | OK | contexte |
| 51 | Faiblesses | Une profondeur sans valeur : 15 joueurs d'izzi valent 0. Parmi eux, Ekeler (31,3 ans, 4,7 pts/match projetés),… | 15 | 15 (joueurs à valeur 0, Twin Towers (izzi)) | OK | calcul |
| 52 | Faiblesses | …profondeur sans valeur : 15 joueurs d'izzi valent 0. Parmi eux, Ekeler (31,3 ans, 4,7 pts/match projetés), Tucker (4,3), Lloyd (6,2) et Henry (31,7… | 31,3 | 31,3 (âge, Austin Ekeler) | OK | contexte |
| 53 | Faiblesses | …sans valeur : 15 joueurs d'izzi valent 0. Parmi eux, Ekeler (31,3 ans, 4,7 pts/match projetés), Tucker (4,3), Lloyd (6,2) et Henry (31,7 ans). Ces… | 4,7 | 4,7 (pts/match 2027, Austin Ekeler) | OK | contexte |
| 54 | Faiblesses | …valent 0. Parmi eux, Ekeler (31,3 ans, 4,7 pts/match projetés), Tucker (4,3), Lloyd (6,2) et Henry (31,7 ans). Ces places de roster pourraient servir… | 4,3 | 4,3 (pts/match 2027, Sean Tucker) | OK | contexte |
| 55 | Faiblesses | …Parmi eux, Ekeler (31,3 ans, 4,7 pts/match projetés), Tucker (4,3), Lloyd (6,2) et Henry (31,7 ans). Ces places de roster pourraient servir à des jeunes. | 6,2 | 6,2 (pts/match 2027, MarShawn Lloyd) | OK | contexte |
| 56 | Faiblesses | …(31,3 ans, 4,7 pts/match projetés), Tucker (4,3), Lloyd (6,2) et Henry (31,7 ans). Ces places de roster pourraient servir à des jeunes. | 31,7 | 31,7 (âge, Hunter Henry) | OK | contexte |
| 57 | Faiblesses | "Out" : Bowers (0 point en moyenne sur les 3 dernières semaines, 8 matchs joués), Shough,… | 0 | 0,0 (pts moy. 3 dern. sem., Brock Bowers) | OK | contexte |
| 58 | Faiblesses | "Out" : Bowers (0 point en moyenne sur les 3 dernières semaines, 8 matchs joués), Shough, Deebo Samuel et Antonio Williams ; | 8 | 8 (matchs, Brock Bowers) | OK | contexte |
| 59 | Faiblesses | en bye : Nabers (14,3 pts/match cette saison). | 14,3 | 14,3 (pts/match saison, Malik Nabers) | OK | contexte |
| 60 | D'ici la fin de saison | TE / Chiffres : Pas de blessure signalée ; 11,3 points en semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer : 8,8… | 11,3 | pas de points d'une semaine précise pour les noms cités | introuvable |  |
| 61 | D'ici la fin de saison | TE / Chiffres : Pas de blessure signalée ; 11,3 points en semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer : 8,8 sur 12, mais 0 en semaine… | 8,7 | 8,7 (pts/match saison, Hunter Henry) | OK | contexte |
| 62 | D'ici la fin de saison | TE / Chiffres : Pas de blessure signalée ; 11,3 points en semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer : 8,8 sur 12, mais 0 en semaine 13) | 12 | 12 (matchs, Michael Mayer) | OK | contexte |
| 63 | D'ici la fin de saison | TE / Chiffres : …11,3 points en semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer : 8,8 sur 12, mais 0 en semaine 13) | 8,8 | 8,8 (pts/match saison, Michael Mayer) | OK | contexte |
| 64 | D'ici la fin de saison | TE / Chiffres : …points en semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer : 8,8 sur 12, mais 0 en semaine 13) | 12 | 12 (matchs, Michael Mayer) | OK | contexte |
| 65 | D'ici la fin de saison | TE / Chiffres : …semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer : 8,8 sur 12, mais 0 en semaine 13) | 0 | pas de points d'une semaine précise pour les noms cités | introuvable |  |
| 66 | D'ici la fin de saison | QB / Aligné : Anthony Richardson (6,1 pts/match sur 3 matchs) | 6,1 | 6,1 (pts/match saison, Anthony Richardson Sr.) | OK | contexte |
| 67 | D'ici la fin de saison | QB / Aligné : Anthony Richardson (6,1 pts/match sur 3 matchs) | 3 | 3 (matchs, Anthony Richardson Sr.) | OK | contexte |
| 68 | D'ici la fin de saison | QB / Chiffres : 13,7 pts/match sur 11 matchs, aucune blessure signalée. Il a marqué 0 en semaine… | 13,7 | 13,7 (pts/match saison, Jacoby Brissett) | OK | contexte |
| 69 | D'ici la fin de saison | QB / Chiffres : 13,7 pts/match sur 11 matchs, aucune blessure signalée. Il a marqué 0 en semaine 13 : vérifie… | 11 | 11 (matchs, Jacoby Brissett) | OK | contexte |
| 70 | D'ici la fin de saison | QB / Chiffres : 13,7 pts/match sur 11 matchs, aucune blessure signalée. Il a marqué 0 en semaine 13 : vérifie qu'il est bien titulaire avant de l'aligner. Sinon,… | 0 | pas de points d'une semaine précise pour les noms cités | introuvable |  |
| 71 | D'ici la fin de saison | QB / Chiffres : …vérifie qu'il est bien titulaire avant de l'aligner. Sinon, Aidan O'Connell (12,3 sur 6 matchs, 0 point sur les 3 dernières semaines) | 12,3 | 12 (nombre d'équipes) | OK | contexte |
| 72 | D'ici la fin de saison | QB / Chiffres : …est bien titulaire avant de l'aligner. Sinon, Aidan O'Connell (12,3 sur 6 matchs, 0 point sur les 3 dernières semaines) | 6 | 11 (matchs, Jacoby Brissett) | différent | contexte |
| 73 | D'ici la fin de saison | QB / Chiffres : …titulaire avant de l'aligner. Sinon, Aidan O'Connell (12,3 sur 6 matchs, 0 point sur les 3 dernières semaines) | 0 | 5,9 (pts moy. 3 dern. sem., Anthony Richardson Sr.) | différent | contexte |
| 74 | D'ici la fin de saison | WR / Chiffres : 17,2 pts/match ; le banc offre peu, car Lamb est en bye et Deebo et A. Williams… | 17,2 | 17,2 (pts/match saison, Matthew Golden) | OK | contexte |
| 75 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Âge / izzi reçoit : Stroud : 24,9 ans | 24,9 | 24,9 (âge, C.J. Stroud) | OK | contexte |
| 76 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Âge / izzi donne : Lamb : 27,4 ans | 27,4 | 27,4 (âge, CeeDee Lamb) | OK | contexte |
| 77 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur finale / izzi reçoit : Stroud : 389,2 | 389,2 | 369,2 (valeur, C.J. Stroud) | différent | contexte |
| 78 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur finale / izzi donne : Lamb : 388,1 (écart 5 %) | 388,1 | 388,1 (valeur, CeeDee Lamb) | OK | contexte |
| 79 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur finale / izzi donne : Lamb : 388,1 (écart 5 %) | 5 % | écart le plus proche : \|389,20 − 388,10\| / 388,10 = 0,3 % | différent | calcul |
| 80 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur modèle (rang) / izzi reçoit : Stroud : 417,0 (16ᵉ) | 417,0 | 417,0 (valeur modèle, C.J. Stroud) | OK | contexte |
| 81 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur modèle (rang) / izzi reçoit : Stroud : 417,0 (16ᵉ) | 16ᵉ | 16 (rang modèle, C.J. Stroud) | OK | contexte |
| 82 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur modèle (rang) / izzi donne : Lamb : 348,6 (24ᵉ) | 348,6 | 348,6 (valeur modèle, CeeDee Lamb) | OK | contexte |
| 83 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur modèle (rang) / izzi donne : Lamb : 348,6 (24ᵉ) | 24ᵉ | 24 (rang modèle, CeeDee Lamb) | OK | contexte |
| 84 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur marché (rang) / izzi reçoit : Stroud : 321,4 (31ᵉ) | 321,4 | 321,4 (valeur marché, C.J. Stroud) | OK | contexte |
| 85 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur marché (rang) / izzi reçoit : Stroud : 321,4 (31ᵉ) | 31ᵉ | 31 (rang marché, C.J. Stroud) | OK | contexte |
| 86 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur marché (rang) / izzi donne : Lamb : 427,7 (15ᵉ) | 427,7 | 427,7 (valeur marché, CeeDee Lamb) | OK | contexte |
| 87 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Valeur marché (rang) / izzi donne : Lamb : 427,7 (15ᵉ) | 15ᵉ | 15 (rang marché, CeeDee Lamb) | OK | contexte |
| 88 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Pts/match 2027 / izzi reçoit : Stroud : 17,1 | 17,1 | 17,1 (pts/match 2027, C.J. Stroud) | OK | contexte |
| 89 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Pts/match 2027 / izzi donne : Lamb : 16,2 | 16,2 | 16,2 (pts/match 2027, CeeDee Lamb) | OK | contexte |
| 90 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Années pondérées / izzi reçoit : Stroud : 5,72 | 5,72 | 5,72 (années pondérées, C.J. Stroud) | OK | valeur_ligue.csv |
| 91 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Années pondérées / izzi donne : Lamb : 2,47 | 2,47 | 2,47 (années pondérées, CeeDee Lamb) | OK | valeur_ligue.csv |
| 92 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | Pour izzi : un QB de 25 ans pour combler la plus grosse faiblesse. Il apporte +68 de valeur modèle,… | 25 | 24,9 (âge des titulaires, Twin Towers (izzi)) | OK | contexte |
| 93 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | …izzi : un QB de 25 ans pour combler la plus grosse faiblesse. Il apporte +68 de valeur modèle, et plus du double d'années productives. | +68 | C.J. Stroud − CeeDee Lamb = 68,4 (valeur modèle) | OK | calcul |
| 94 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | c'est un contender à fenêtre courte (10-3, titulaires de 28,2 ans, parmi les plus âgés de la ligue) : Lamb marque… | 10-3 | 11-2 (bilan, Hospital Squad (KingHelice37)) | différent | contexte |
| 95 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | c'est un contender à fenêtre courte (10-3, titulaires de 28,2 ans, parmi les plus âgés de la ligue) : Lamb marque plus tout de suite… | 28,2 | 28,2 (âge des titulaires, Hospital Squad (KingHelice37)) | OK | contexte |
| 96 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | …ans, parmi les plus âgés de la ligue) : Lamb marque plus tout de suite (22,6 pts/match cette saison, contre 20,1 pour Stroud) ; | 22,6 | 22,6 (pts/match saison, CeeDee Lamb) | OK | contexte |
| 97 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | …: Lamb marque plus tout de suite (22,6 pts/match cette saison, contre 20,1 pour Stroud) ; | 20,1 | 20,1 (pts/match saison, C.J. Stroud) | OK | contexte |
| 98 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | le marché lui donne +106 de valeur (427,7 contre 321,4) ; | +106 | CeeDee Lamb − C.J. Stroud = 106,3 (valeur marché) | OK | calcul |
| 99 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | le marché lui donne +106 de valeur (427,7 contre 321,4) ; | 427,7 | 427,7 (valeur marché, CeeDee Lamb) | OK | contexte |
| 100 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | le marché lui donne +106 de valeur (427,7 contre 321,4) ; | 321,4 | 321,4 (valeur marché, C.J. Stroud) | OK | contexte |
| 101 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | au poste de QB, il garde Bo Nix (valeur 260,8, 15,2 pts/match projetés) ; | 260,8 | 261 (valeur, Bo Nix) | OK | contexte |
| 102 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | au poste de QB, il garde Bo Nix (valeur 260,8, 15,2 pts/match projetés) ; | 15,2 | 15,2 (pts/match 2027, Bo Nix) | OK | contexte |
| 103 | 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | en WR, il passerait du 3ᵉ rang de la ligue à un rang encore plus fort. | 3ᵉ | 3 (rang WR, Hospital Squad (KingHelice37)) | OK | contexte |
| 104 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Âge / izzi reçoit : Ward : 24,3 ans | 24,3 | 24,3 (âge, Cam Ward) | OK | contexte |
| 105 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Âge / izzi donne : Warren + A. Williams : 24,3 ans + 22,1 ans | 24,3 | 24,3 (âge, Tyler Warren) | OK | contexte |
| 106 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Âge / izzi donne : Warren + A. Williams : 24,3 ans + 22,1 ans | 22,1 | 22,1 (âge, Antonio Williams) | OK | contexte |
| 107 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur finale / izzi reçoit : Ward : 202,5 | 202,5 | 202,5 (valeur, Cam Ward) | OK | contexte |
| 108 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur finale / izzi donne : Warren + A. Williams : 133,3 + 70,5 = 213,8 (écart 0,6 %) | 133,3 | 133,3 (valeur, Tyler Warren) | OK | contexte |
| 109 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur finale / izzi donne : Warren + A. Williams : 133,3 + 70,5 = 213,8 (écart 0,6 %) | 70,5 | 70,5 (valeur, Antonio Williams) | OK | contexte |
| 110 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur finale / izzi donne : Warren + A. Williams : 133,3 + 70,5 = 213,8 (écart 0,6 %) | 213,8 | 133,3 + 70,5 = 203,8 | différent | calcul |
| 111 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur finale / izzi donne : Warren + A. Williams : 133,3 + 70,5 = 213,8 (écart 0,6 %) | 0,6 % | écart le plus proche : \|202,50 − 213,80\| / 213,80 = 5,3 % | différent | calcul |
| 112 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur modèle (rang) / izzi reçoit : Ward : 298,9 (33ᵉ) | 298,9 | 298,9 (valeur modèle, Cam Ward) | OK | contexte |
| 113 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur modèle (rang) / izzi reçoit : Ward : 298,9 (33ᵉ) | 33ᵉ | 33 (rang modèle, Cam Ward) | OK | contexte |
| 114 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur modèle (rang) / izzi donne : Warren + A. Williams : 103,0 (75ᵉ) + 106,0 (74ᵉ) = 209,0 | 103,0 | 103,0 (valeur modèle, Tyler Warren) | OK | contexte |
| 115 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur modèle (rang) / izzi donne : Warren + A. Williams : 103,0 (75ᵉ) + 106,0 (74ᵉ) = 209,0 | 75ᵉ | 75 (rang modèle, Tyler Warren) | OK | contexte |
| 116 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur modèle (rang) / izzi donne : Warren + A. Williams : 103,0 (75ᵉ) + 106,0 (74ᵉ) = 209,0 | 106,0 | 106,0 (valeur modèle, Antonio Williams) | OK | contexte |
| 117 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur modèle (rang) / izzi donne : Warren + A. Williams : 103,0 (75ᵉ) + 106,0 (74ᵉ) = 209,0 | 74ᵉ | 74 (rang modèle, Antonio Williams) | OK | contexte |
| 118 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur modèle (rang) / izzi donne : Warren + A. Williams : 103,0 (75ᵉ) + 106,0 (74ᵉ) = 209,0 | 209,0 | 103,0 + 106,0 = 209,0 | OK | calcul |
| 119 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur marché (rang) / izzi reçoit : Ward : 106,0 (74ᵉ) | 106,0 | 106,0 (valeur marché, Cam Ward) | OK | contexte |
| 120 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur marché (rang) / izzi reçoit : Ward : 106,0 (74ᵉ) | 74ᵉ | 74 (rang marché, Cam Ward) | OK | contexte |
| 121 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur marché (rang) / izzi donne : Warren + A. Williams : 163,6 (59ᵉ) + 35,0 (102ᵉ) = 198,6 | 163,6 | 163,6 (valeur marché, Tyler Warren) | OK | contexte |
| 122 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur marché (rang) / izzi donne : Warren + A. Williams : 163,6 (59ᵉ) + 35,0 (102ᵉ) = 198,6 | 59ᵉ | 59 (rang marché, Tyler Warren) | OK | contexte |
| 123 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur marché (rang) / izzi donne : Warren + A. Williams : 163,6 (59ᵉ) + 35,0 (102ᵉ) = 198,6 | 35,0 | 35,0 (valeur marché, Antonio Williams) | OK | contexte |
| 124 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur marché (rang) / izzi donne : Warren + A. Williams : 163,6 (59ᵉ) + 35,0 (102ᵉ) = 198,6 | 102ᵉ | 102 (rang marché, Antonio Williams) | OK | contexte |
| 125 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Valeur marché (rang) / izzi donne : Warren + A. Williams : 163,6 (59ᵉ) + 35,0 (102ᵉ) = 198,6 | 198,6 | 163,6 + 35,0 = 198,6 | OK | calcul |
| 126 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Pts/match 2027 / izzi reçoit : Ward : 15,8 (16,0 sur 12 matchs cette saison) | 15,8 | 15,8 (pts/match 2027, Cam Ward) | OK | contexte |
| 127 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Pts/match 2027 / izzi reçoit : Ward : 15,8 (16,0 sur 12 matchs cette saison) | 16,0 | 16,0 (pts/match saison, Cam Ward) | OK | contexte |
| 128 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Pts/match 2027 / izzi reçoit : Ward : 15,8 (16,0 sur 12 matchs cette saison) | 12 | 12 (matchs, Cam Ward) | OK | contexte |
| 129 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Pts/match 2027 / izzi donne : Warren + A. Williams : 9,4 + 9,2 | 9,4 | 9,4 (pts/match 2027, Tyler Warren) | OK | contexte |
| 130 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Pts/match 2027 / izzi donne : Warren + A. Williams : 9,4 + 9,2 | 9,2 | 9,2 (pts/match 2027, Antonio Williams) | OK | contexte |
| 131 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Pour izzi : un 2ᵉ QB titulaire de 24 ans, avec +90 de valeur modèle. Warren n'est que le… | 2ᵉ | 2 (rang valeur roster, Twin Towers (izzi)) | OK | contexte |
| 132 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Pour izzi : un 2ᵉ QB titulaire de 24 ans, avec +90 de valeur modèle. Warren n'est que le TE remplaçant de Bowers… | 24 | 24,3 (âge, Tyler Warren) | OK | contexte |
| 133 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Pour izzi : un 2ᵉ QB titulaire de 24 ans, avec +90 de valeur modèle. Warren n'est que le TE remplaçant de Bowers ; A. Williams… | +90 | Cam Ward − Tyler Warren + Antonio Williams = 89,9 (valeur modèle) | OK | calcul |
| 134 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | …modèle. Warren n'est que le TE remplaçant de Bowers ; A. Williams est 88ᵉ de la ligue. | 88ᵉ | 88 (rang ligue, Antonio Williams) | OK | contexte |
| 135 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | c'est une équipe en reconstruction engagée (4-9), qui aligne les titulaires les plus jeunes de la ligue (24,6 ans) : elle… | 4-9 | 4-9 (bilan, Lamarvelous Rookie (annefred15)) | OK | contexte |
| 136 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | …engagée (4-9), qui aligne les titulaires les plus jeunes de la ligue (24,6 ans) : elle reçoit deux joueurs de 22 et 24 ans ; | 24,6 | 24,6 (âge des titulaires, Lamarvelous Rookie (annefred15)) | OK | contexte |
| 137 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | …titulaires les plus jeunes de la ligue (24,6 ans) : elle reçoit deux joueurs de 22 et 24 ans ; | 22 | 22,1 (âge, Antonio Williams) | OK | contexte |
| 138 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | …plus jeunes de la ligue (24,6 ans) : elle reçoit deux joueurs de 22 et 24 ans ; | 24 | 24,3 (âge, Cam Ward) | OK | contexte |
| 139 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | au poste de QB, elle est 2ᵉ de la ligue avec trois QB pour deux cases (Maye 601,0, Lamar Jackson 244,6,… | 2ᵉ | 2 (rang marché, Drake Maye) | OK | contexte |
| 140 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | …poste de QB, elle est 2ᵉ de la ligue avec trois QB pour deux cases (Maye 601,0, Lamar Jackson 244,6, Ward) : Ward est son surplus ; | 601,0 | 601,0 (valeur, Drake Maye) | OK | contexte |
| 141 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | …2ᵉ de la ligue avec trois QB pour deux cases (Maye 601,0, Lamar Jackson 244,6, Ward) : Ward est son surplus ; | 244,6 | 244,6 (valeur, Lamar Jackson) | OK | contexte |
| 142 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | le marché lui fait presque doubler la valeur (198,6 contre 106,0). | 198,6 | Tyler Warren + Antonio Williams = 198,6 (valeur marché) | OK | calcul |
| 143 | 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | le marché lui fait presque doubler la valeur (198,6 contre 106,0). | 106,0 | 106,0 (valeur marché, Cam Ward) | OK | contexte |
| 144 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Âge / izzi reçoit : Coleman : 23,0 ans | 23,0 | 23,0 (âge, Jonah Coleman) | OK | contexte |
| 145 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Âge / izzi donne : Hampton + Gordon : 23,5 ans + 22,6 ans | 23,5 | 23,5 (âge, Omarion Hampton) | OK | contexte |
| 146 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Âge / izzi donne : Hampton + Gordon : 23,5 ans + 22,6 ans | 22,6 | 22,6 (âge, Ollie Gordon II) | OK | contexte |
| 147 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur finale / izzi reçoit : Coleman : 201,4 | 201,4 | 201,4 (valeur, Jonah Coleman) | OK | contexte |
| 148 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur finale / izzi donne : Hampton + Gordon : 119,2 + 83,6 = 202,8 (écart 0,7 %) | 119,2 | 119,2 (valeur, Omarion Hampton) | OK | contexte |
| 149 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur finale / izzi donne : Hampton + Gordon : 119,2 + 83,6 = 202,8 (écart 0,7 %) | 83,6 | 83,6 (valeur, Ollie Gordon II) | OK | contexte |
| 150 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur finale / izzi donne : Hampton + Gordon : 119,2 + 83,6 = 202,8 (écart 0,7 %) | 202,8 | 119,2 + 83,6 = 202,8 | OK | calcul |
| 151 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur finale / izzi donne : Hampton + Gordon : 119,2 + 83,6 = 202,8 (écart 0,7 %) | 0,7 % | \|201,40 − 202,80\| / 202,80 = 0,7 % | OK | calcul |
| 152 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur modèle (rang) / izzi reçoit : Coleman : 310,2 (32ᵉ) | 310,2 | 310,2 (valeur modèle, Jonah Coleman) | OK | contexte |
| 153 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur modèle (rang) / izzi reçoit : Coleman : 310,2 (32ᵉ) | 32ᵉ | 32 (rang modèle, Jonah Coleman) | OK | contexte |
| 154 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur modèle (rang) / izzi donne : Hampton + Gordon : 82,1 (83ᵉ) + 167,2 (57ᵉ) = 249,3 | 82,1 | 82,1 (valeur modèle, Omarion Hampton) | OK | contexte |
| 155 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur modèle (rang) / izzi donne : Hampton + Gordon : 82,1 (83ᵉ) + 167,2 (57ᵉ) = 249,3 | 83ᵉ | 83 (rang modèle, Omarion Hampton) | OK | contexte |
| 156 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur modèle (rang) / izzi donne : Hampton + Gordon : 82,1 (83ᵉ) + 167,2 (57ᵉ) = 249,3 | 167,2 | 167,2 (valeur modèle, Ollie Gordon II) | OK | contexte |
| 157 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur modèle (rang) / izzi donne : Hampton + Gordon : 82,1 (83ᵉ) + 167,2 (57ᵉ) = 249,3 | 57ᵉ | 57 (rang modèle, Ollie Gordon II) | OK | contexte |
| 158 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur modèle (rang) / izzi donne : Hampton + Gordon : 82,1 (83ᵉ) + 167,2 (57ᵉ) = 249,3 | 249,3 | 82,1 + 167,2 = 249,3 | OK | calcul |
| 159 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur marché (rang) / izzi reçoit : Coleman : 92,7 (80ᵉ) | 92,7 | 92,7 (valeur marché, Jonah Coleman) | OK | contexte |
| 160 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur marché (rang) / izzi reçoit : Coleman : 92,7 (80ᵉ) | 80ᵉ | 80 (rang marché, Jonah Coleman) | OK | contexte |
| 161 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur marché (rang) / izzi donne : Hampton + Gordon : 156,2 (62ᵉ) + 0 (159ᵉ) = 156,2 | 156,2 | 156,2 (valeur marché, Omarion Hampton) | OK | contexte |
| 162 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur marché (rang) / izzi donne : Hampton + Gordon : 156,2 (62ᵉ) + 0 (159ᵉ) = 156,2 | 62ᵉ | 62 (rang marché, Omarion Hampton) | OK | contexte |
| 163 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur marché (rang) / izzi donne : Hampton + Gordon : 156,2 (62ᵉ) + 0 (159ᵉ) = 156,2 | 0 | 0,0 (valeur marché, Ollie Gordon II) | OK | contexte |
| 164 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur marché (rang) / izzi donne : Hampton + Gordon : 156,2 (62ᵉ) + 0 (159ᵉ) = 156,2 | 159ᵉ | 159 (rang marché, Ollie Gordon II) | OK | contexte |
| 165 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Valeur marché (rang) / izzi donne : Hampton + Gordon : 156,2 (62ᵉ) + 0 (159ᵉ) = 156,2 | 156,2 | 156,2 + 0 = 156,2 | OK | calcul |
| 166 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Pts/match 2027 / izzi reçoit : Coleman : 13,9 | 13,9 | 13,9 (pts/match 2027, Jonah Coleman) | OK | contexte |
| 167 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Pts/match 2027 / izzi donne : Hampton + Gordon : 10,2 + 11,3 | 10,2 | 10,2 (pts/match 2027, Omarion Hampton) | OK | contexte |
| 168 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Pts/match 2027 / izzi donne : Hampton + Gordon : 10,2 + 11,3 | 11,3 | 11,3 (pts/match 2027, Ollie Gordon II) | OK | contexte |
| 169 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Gain : +61 de valeur modèle. | +61 | Jonah Coleman − Omarion Hampton + Ollie Gordon II = 60,9 (valeur modèle) | OK | calcul |
| 170 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Risque : Coleman n'a joué que 8 matchs (16,2 pts/match), et le marché le classe 80ᵉ. | 8 | 8 (matchs, Jonah Coleman) | OK | contexte |
| 171 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Risque : Coleman n'a joué que 8 matchs (16,2 pts/match), et le marché le classe 80ᵉ. | 16,2 | 16,2 (pts/match saison, Jonah Coleman) | OK | contexte |
| 172 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | …Coleman n'a joué que 8 matchs (16,2 pts/match), et le marché le classe 80ᵉ. | 80ᵉ | 80 (rang marché, Jonah Coleman) | OK | contexte |
| 173 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Pourquoi aeroplan accepterait : c'est une équipe en reconstruction à lancer (6-7, titulaires de 28,7 ans). Elle reçoit deux RB de 22-23 ans, ce qui lui… | 6-7 | 6-7 (bilan, aeroplan (qhsballer)) | OK | contexte |
| 174 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | …accepterait : c'est une équipe en reconstruction à lancer (6-7, titulaires de 28,7 ans). Elle reçoit deux RB de 22-23 ans, ce qui lui donne de la profondeur… | 28,7 | 28,7 (âge des titulaires, aeroplan (qhsballer)) | OK | contexte |
| 175 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | …deux RB de 22-23 ans, ce qui lui donne de la profondeur (son rang RB est 8). Le marché lui donne +64 de valeur (156,2 contre 92,7). | 8 | 8 (place, aeroplan (qhsballer)) | OK | contexte |
| 176 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | …qui lui donne de la profondeur (son rang RB est 8). Le marché lui donne +64 de valeur (156,2 contre 92,7). | +64 | Omarion Hampton − Jonah Coleman = 63,5 (valeur marché) | OK | calcul |
| 177 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | …la profondeur (son rang RB est 8). Le marché lui donne +64 de valeur (156,2 contre 92,7). | 156,2 | 156,2 (valeur marché, Omarion Hampton) | OK | contexte |
| 178 | 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | …profondeur (son rang RB est 8). Le marché lui donne +64 de valeur (156,2 contre 92,7). | 92,7 | 92,7 (valeur marché, Jonah Coleman) | OK | contexte |
| 179 | 3 joueurs à vendre | Joueur : CeeDee Lamb (WR, 27,4 ans) | 27,4 | 27,4 (âge, CeeDee Lamb) | OK | contexte |
| 180 | 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Pourquoi maintenant : Le marché le cote plus haut que notre modèle : 15ᵉ contre 24ᵉ (427,7 contre 348,6). Il ne lui reste que 2,47 années pondérées,… | 15ᵉ | 15 (rang marché, CeeDee Lamb) | OK | contexte |
| 181 | 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Pourquoi maintenant : Le marché le cote plus haut que notre modèle : 15ᵉ contre 24ᵉ (427,7 contre 348,6). Il ne lui reste que 2,47 années pondérées, car le… | 24ᵉ | 24 (rang modèle, CeeDee Lamb) | OK | contexte |
| 182 | 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Pourquoi maintenant : Le marché le cote plus haut que notre modèle : 15ᵉ contre 24ᵉ (427,7 contre 348,6). Il ne lui reste que 2,47 années pondérées, car le déclin… | 427,7 | 427,7 (valeur marché, CeeDee Lamb) | OK | contexte |
| 183 | 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Pourquoi maintenant : …marché le cote plus haut que notre modèle : 15ᵉ contre 24ᵉ (427,7 contre 348,6). Il ne lui reste que 2,47 années pondérées, car le déclin des WR commence… | 348,6 | 348,6 (valeur modèle, CeeDee Lamb) | OK | contexte |
| 184 | 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Pourquoi maintenant : …notre modèle : 15ᵉ contre 24ᵉ (427,7 contre 348,6). Il ne lui reste que 2,47 années pondérées, car le déclin des WR commence à 28 ans dans notre courbe.… | 2,47 | 2,47 (années pondérées, CeeDee Lamb) | OK | valeur_ligue.csv |
| 185 | 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Pourquoi maintenant : …ne lui reste que 2,47 années pondérées, car le déclin des WR commence à 28 ans dans notre courbe. Sa valeur ne fera que baisser. | 28 | pas de donnée de modèle (remplaçant, courbe d'âge) pour les noms cités | introuvable |  |
| 186 | 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Ce qu'on peut espérer : Un jeune QB de valeur comparable, comme Stroud (369,2). | 369,2 | 369,2 (valeur, C.J. Stroud) | OK | contexte |
| 187 | 3 joueurs à vendre | Joueur : Justin Herbert (QB, 28,5 ans) | 28,5 | 28,5 (âge, Justin Herbert) | OK | contexte |
| 188 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : C'est le plus gros écart de l'équipe : 89ᵉ pour notre modèle (valeur 69,3), 32ᵉ pour le marché (310,2). Il est projeté… | 89ᵉ | 89 (rang modèle, Justin Herbert) | OK | contexte |
| 189 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : C'est le plus gros écart de l'équipe : 89ᵉ pour notre modèle (valeur 69,3), 32ᵉ pour le marché (310,2). Il est projeté à 13,5 pts/match, à peine… | 69,3 | 69,3 (valeur modèle, Justin Herbert) | OK | contexte |
| 190 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : …le plus gros écart de l'équipe : 89ᵉ pour notre modèle (valeur 69,3), 32ᵉ pour le marché (310,2). Il est projeté à 13,5 pts/match, à peine au-dessus… | 32ᵉ | 32 (rang marché, Justin Herbert) | OK | contexte |
| 191 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : …de l'équipe : 89ᵉ pour notre modèle (valeur 69,3), 32ᵉ pour le marché (310,2). Il est projeté à 13,5 pts/match, à peine au-dessus du remplaçant QB… | 310,2 | 310,2 (valeur marché, Justin Herbert) | OK | contexte |
| 192 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : …notre modèle (valeur 69,3), 32ᵉ pour le marché (310,2). Il est projeté à 13,5 pts/match, à peine au-dessus du remplaçant QB (12,8), et il a marqué 11,3… | 13,5 | 13,5 (pts/match 2027, Justin Herbert) | OK | contexte |
| 193 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : …(310,2). Il est projeté à 13,5 pts/match, à peine au-dessus du remplaçant QB (12,8), et il a marqué 11,3 pts/match sur 11 matchs cette saison. À vendre seulement… | 12,8 | 12,77 (remplaçant QB (pts/match)) | OK | valeur_ligue.csv |
| 194 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : …13,5 pts/match, à peine au-dessus du remplaçant QB (12,8), et il a marqué 11,3 pts/match sur 11 matchs cette saison. À vendre seulement si la cible 1… | 11,3 | 11,3 (pts/match saison, Justin Herbert) | OK | contexte |
| 195 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : …peine au-dessus du remplaçant QB (12,8), et il a marqué 11,3 pts/match sur 11 matchs cette saison. À vendre seulement si la cible 1 ou 2 aboutit, sinon… | 11 | 11 (matchs, Justin Herbert) | OK | contexte |
| 196 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : …pts/match sur 11 matchs cette saison. À vendre seulement si la cible 1 ou 2 aboutit, sinon izzi manquera de QB. | 2 | 2 (échanges cette saison, Twin Towers (izzi)) | OK | contexte |
| 197 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / À qui : Faufileux : contender à fenêtre courte (8-5) avec la 11ᵉ valeur QB de la ligue (Hurts 244,8, Penix 13, Geno Smith… | 8-5 | 8-5 (bilan, Faufileux (SneakHurts)) | OK | contexte |
| 198 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / À qui : Faufileux : contender à fenêtre courte (8-5) avec la 11ᵉ valeur QB de la ligue (Hurts 244,8, Penix 13, Geno Smith à 35,9 ans).… | 11ᵉ | 11 (rang QB, Faufileux (SneakHurts)) | OK | contexte |
| 199 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / À qui : …contender à fenêtre courte (8-5) avec la 11ᵉ valeur QB de la ligue (Hurts 244,8, Penix 13, Geno Smith à 35,9 ans). C'est l'équipe la plus active en échange… | 244,8 | 244,8 (valeur, Jalen Hurts) | OK | contexte |
| 200 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / À qui : …fenêtre courte (8-5) avec la 11ᵉ valeur QB de la ligue (Hurts 244,8, Penix 13, Geno Smith à 35,9 ans). C'est l'équipe la plus active en échange (5 cette… | 13 | 13 (valeur, Michael Penix Jr.) | OK | contexte |
| 201 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / À qui : …avec la 11ᵉ valeur QB de la ligue (Hurts 244,8, Penix 13, Geno Smith à 35,9 ans). C'est l'équipe la plus active en échange (5 cette saison). | 35,9 | 35,9 (âge, Geno Smith) | OK | contexte |
| 202 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / À qui : …13, Geno Smith à 35,9 ans). C'est l'équipe la plus active en échange (5 cette saison). | 5 | 5 (échanges cette saison, Faufileux (SneakHurts)) | OK | contexte |
| 203 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Ce qu'on peut espérer : …jeune joueur dans les 120-190 de valeur, par exemple Ladd McConkey (WR, 24,8 ans, 120,3, rang marché 67), avec un choix de draft en complément. | 24,8 | 24,8 (âge, Ladd McConkey) | OK | contexte |
| 204 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Ce qu'on peut espérer : …joueur dans les 120-190 de valeur, par exemple Ladd McConkey (WR, 24,8 ans, 120,3, rang marché 67), avec un choix de draft en complément. | 120,3 | 120,3 (valeur, Ladd McConkey) | OK | contexte |
| 205 | 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Ce qu'on peut espérer : …de valeur, par exemple Ladd McConkey (WR, 24,8 ans, 120,3, rang marché 67), avec un choix de draft en complément. | 67 | 67 (rang marché, Ladd McConkey) | OK | contexte |
| 206 | 3 joueurs à vendre | Joueur : DJ Moore (WR, 29,4 ans) | 29,4 | 29,4 (âge, DJ Moore) | OK | contexte |
| 207 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / Pourquoi maintenant : Valeur 48,0 : 113ᵉ pour notre modèle (15,1), 85ᵉ pour le marché (81,0). Il ne lui… | 48,0 | 48,0 (valeur, DJ Moore) | OK | contexte |
| 208 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / Pourquoi maintenant : Valeur 48,0 : 113ᵉ pour notre modèle (15,1), 85ᵉ pour le marché (81,0). Il ne lui reste que… | 113ᵉ | 113 (rang modèle, DJ Moore) | OK | contexte |
| 209 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / Pourquoi maintenant : Valeur 48,0 : 113ᵉ pour notre modèle (15,1), 85ᵉ pour le marché (81,0). Il ne lui reste que 1,22 année pondérée.… | 15,1 | 15,1 (valeur modèle, DJ Moore) | OK | contexte |
| 210 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / Pourquoi maintenant : Valeur 48,0 : 113ᵉ pour notre modèle (15,1), 85ᵉ pour le marché (81,0). Il ne lui reste que 1,22 année pondérée. Il est… | 85ᵉ | 85 (rang marché, DJ Moore) | OK | contexte |
| 211 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / Pourquoi maintenant : Valeur 48,0 : 113ᵉ pour notre modèle (15,1), 85ᵉ pour le marché (81,0). Il ne lui reste que 1,22 année pondérée. Il est encore utile en ce moment… | 81,0 | 81,0 (valeur marché, DJ Moore) | OK | contexte |
| 212 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / Pourquoi maintenant : …pour notre modèle (15,1), 85ᵉ pour le marché (81,0). Il ne lui reste que 1,22 année pondérée. Il est encore utile en ce moment (11,4 pts en moyenne… | 1,22 | 1,22 (années pondérées, DJ Moore) | OK | valeur_ligue.csv |
| 213 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / Pourquoi maintenant : …ne lui reste que 1,22 année pondérée. Il est encore utile en ce moment (11,4 pts en moyenne sur les 3 dernières semaines, 11,3 pts/match cette saison)… | 11,4 | 11,4 (pts moy. 3 dern. sem., DJ Moore) | OK | contexte |
| 214 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / Pourquoi maintenant : …utile en ce moment (11,4 pts en moyenne sur les 3 dernières semaines, 11,3 pts/match cette saison) : c'est le bon moment pour le vendre. | 11,3 | 11,3 (pts/match saison, DJ Moore) | OK | contexte |
| 215 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / À qui : …contender à fenêtre courte qui veut des points tout de suite : 010101010 (7-6, WR 7ᵉ) ou Faufileux (WR 6ᵉ). | 7-6 | 7-6 (bilan, 010101010 (010101010)) | OK | contexte |
| 216 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / À qui : …fenêtre courte qui veut des points tout de suite : 010101010 (7-6, WR 7ᵉ) ou Faufileux (WR 6ᵉ). | 7ᵉ | 7 (rang d'âge (1 = plus jeune), 010101010 (010101010)) | OK | calcul |
| 217 | 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / À qui : …veut des points tout de suite : 010101010 (7-6, WR 7ᵉ) ou Faufileux (WR 6ᵉ). | 6ᵉ | 6 (rang WR, Faufileux (SneakHurts)) | OK | contexte |
| 218 | Limites | …de titulaire en NFL ni des contrats. Par exemple, il n'explique pas les 0 point de Brissett et de Murray récemment. | 0 | 0,0 (valeur, Jacoby Brissett) | OK | contexte |
| 219 | Limites | Petits échantillons : les projections de Coleman (8 matchs), Bowers (8) et Murray (6) reposent sur peu de matchs. | 8 | 8 (matchs, Jonah Coleman) | OK | contexte |
| 220 | Limites | Petits échantillons : les projections de Coleman (8 matchs), Bowers (8) et Murray (6) reposent sur peu de matchs. | 8 | 8 (matchs, Brock Bowers) | OK | contexte |
| 221 | Limites | …échantillons : les projections de Coleman (8 matchs), Bowers (8) et Murray (6) reposent sur peu de matchs. | 6 | 6 (matchs, Kyler Murray) | OK | contexte |

## Noms de joueurs et d'équipes

| nom cité | dans les données | statut | source |
|---|---|---|---|
| Twin Towers (izzi) | Twin Towers (izzi) | OK | contexte |
| izzi | Twin Towers (izzi) | OK | contexte |
| "O" | "O" (nsaey) | OK | contexte |
| Bowers | Brock Bowers | OK | contexte |
| Anthony Richardson | Anthony Richardson Sr. | OK | contexte |
| Matthew Golden | Matthew Golden | OK | contexte |
| Brock Bowers | Brock Bowers | OK | contexte |
| Malik Nabers | Malik Nabers | OK | contexte |
| CeeDee Lamb | CeeDee Lamb | OK | contexte |
| Ashton Jeanty | Ashton Jeanty | OK | contexte |
| Lamarvelous Rookie | Lamarvelous Rookie (annefred15) | OK | contexte |
| Golden | Matthew Golden | OK | contexte |
| Tyler Shough | Tyler Shough | OK | contexte |
| Justin Herbert | Justin Herbert | OK | contexte |
| Herbert | Justin Herbert | OK | contexte |
| Murray | Kyler Murray | OK | contexte |
| Brissett | Jacoby Brissett | OK | contexte |
| Richardson | Anthony Richardson Sr. | OK | contexte |
| Slovis | Kedon Slovis | OK | contexte |
| Ekeler | Austin Ekeler | OK | contexte |
| Tucker | Sean Tucker | OK | contexte |
| Lloyd | MarShawn Lloyd | OK | contexte |
| Henry | Hunter Henry | OK | contexte |
| Shough | Tyler Shough | OK | contexte |
| Deebo Samuel | Deebo Samuel Sr. | OK | contexte |
| Antonio Williams | Antonio Williams | OK | contexte |
| Ollie Gordon II | Ollie Gordon II | OK | contexte |
| Nabers | Malik Nabers | OK | contexte |
| Hunter Henry | Hunter Henry | OK | contexte |
| Michael Mayer | Michael Mayer | OK | contexte |
| Jacoby Brissett | Jacoby Brissett | OK | contexte |
| Aidan O'Connell | absent du contexte et de valeur_ligue.csv | introuvable |  |
| Lamb | CeeDee Lamb | OK | contexte |
| Deebo | Deebo Samuel Sr. | OK | contexte |
| A. Williams | Antonio Williams | OK | contexte |
| C.J. Stroud | C.J. Stroud | OK | contexte |
| Hospital Squad | Hospital Squad (KingHelice37) | OK | contexte |
| Stroud | C.J. Stroud | OK | contexte |
| Bo Nix | Bo Nix | OK | contexte |
| Cam Ward | Cam Ward | OK | contexte |
| aeroplan | aeroplan (qhsballer) | OK | contexte |
| Tyler Warren | Tyler Warren | OK | contexte |
| Warren | Tyler Warren | OK | contexte |
| Maye | Drake Maye | OK | contexte |
| Lamar Jackson | Lamar Jackson | OK | contexte |
| Ward | Cam Ward | OK | contexte |
| Jonah Coleman | Jonah Coleman | OK | contexte |
| Omarion Hampton | Omarion Hampton | OK | contexte |
| Jeanty | Ashton Jeanty | OK | contexte |
| Coleman | Jonah Coleman | OK | contexte |
| Gordon | Ollie Gordon II | OK | contexte |
| Faufileux | Faufileux (SneakHurts) | OK | contexte |
| 010101010 | 010101010 (010101010) | OK | contexte |
| Hurts | Jalen Hurts | OK | contexte |
| Penix | Michael Penix Jr. | OK | contexte |
| Geno Smith | Geno Smith | OK | contexte |
| Ladd McConkey | Ladd McConkey | OK | contexte |
| DJ Moore | DJ Moore | OK | contexte |

## Affirmations sans chiffre

| section | affirmation | dans le rapport | dans les données | statut |
|---|---|---|---|---|
| En bref | Qualifié pour les playoffs : 9-4, 4ᵉ de la ligue. À une semaine de la fin de la saison régulière,… | Twin Towers (izzi) : qualifié pour les playoffs | 3 victoires d'avance sur la 7ᵉ place, 1 semaine(s) à jouer | OK |
| En bref | Priorité de la semaine 14 : corriger l'alignement. Bowers (TE) est "Out", et Anthony Richardson occupe la case QB avec 6,1 pts/match. | Brock Bowers : Out | dispo : Out | OK |
| En bref | Priorité de la semaine 14 : corriger l'alignement. Bowers (TE) est "Out", et Anthony Richardson occupe la case QB avec 6,1 pts/match. | Brock Bowers : TE | position : TE | OK |
| En bref | Les échanges sont fermés depuis la semaine 12. Les trois cibles ci-dessous sont à proposer à la… | échanges fermés | échanges fermés | OK |
| Forces | Matthew Golden / Pos. : WR | Matthew Golden : WR | position : WR | OK |
| Forces | Brock Bowers / Pos. : TE | Brock Bowers : TE | position : TE | OK |
| Forces | Malik Nabers / Pos. : WR | Malik Nabers : WR | position : WR | OK |
| Forces | CeeDee Lamb / Pos. : WR | CeeDee Lamb : WR | position : WR | OK |
| Forces | Ashton Jeanty / Pos. : RB | Ashton Jeanty : RB | position : RB | OK |
| Forces | Une équipe qui gagne et qui est jeune : "contender à fenêtre courte" selon la règle d'US-08. Bilan 9-4, 1978,6 points, et titulaires de 24,9… | Twin Towers (izzi) : contender à fenêtre courte | statut US-08 : contender durable | différent |
| Forces | Golden, un joueur que le marché surestime. Notre modèle le classe 6ᵉ, le marché 34ᵉ (valeur modèle 581,7 contre… | Matthew Golden : surcoté par le marché | rang modèle 6, rang marché 44 | différent |
| Faiblesses | "Out" : Bowers (0 point en moyenne sur les 3 dernières semaines, 8 matchs joués),… | Brock Bowers : Out | dispo : Out | OK |
| Faiblesses | "Out" : Bowers (0 point en moyenne sur les 3 dernières semaines, 8 matchs joués),… | Tyler Shough : Out | dispo : Out | OK |
| Faiblesses | "Out" : Bowers (0 point en moyenne sur les 3 dernières semaines, 8 matchs joués),… | Deebo Samuel Sr. : Out | dispo : Out | OK |
| Faiblesses | "Out" : Bowers (0 point en moyenne sur les 3 dernières semaines, 8 matchs joués),… | Antonio Williams : Out | dispo : Out | OK |
| Faiblesses | "Questionable" : Golden et Ollie Gordon II ; | Matthew Golden : Questionable | dispo : Questionable | OK |
| Faiblesses | "Questionable" : Golden et Ollie Gordon II ; | Ollie Gordon II : Questionable | dispo : Questionable | OK |
| Faiblesses | en bye : Nabers (14,3 pts/match cette saison). | Malik Nabers : bye | dispo : aucune blessure | différent |
| D'ici la fin de saison | Les échanges sont fermés. Seuls l'alignement et les joueurs libres peuvent encore aider. | échanges fermés | échanges fermés | OK |
| D'ici la fin de saison | TE / Aligné : Brock Bowers ("Out") | Brock Bowers : Out | dispo : Out | OK |
| D'ici la fin de saison | TE / Chiffres : Pas de blessure signalée ; 11,3 points en semaine 13 ; 8,7 pts/match sur 12 matchs (Michael Mayer… | Hunter Henry : aucune blessure | dispo : aucune blessure | OK |
| D'ici la fin de saison | QB / Chiffres : 13,7 pts/match sur 11 matchs, aucune blessure signalée. Il a marqué 0 en semaine 13 : vérifie qu'il est bien titulaire avant… | Jacoby Brissett : aucune blessure | dispo : aucune blessure | OK |
| D'ici la fin de saison | WR / Aligné : Matthew Golden ("Questionable") | Matthew Golden : Questionable | dispo : Questionable | OK |
| D'ici la fin de saison | WR / Chiffres : 17,2 pts/match ; le banc offre peu, car Lamb est en bye et Deebo et A. Williams sont "Out" | CeeDee Lamb : bye | dispo : bye | OK |
| D'ici la fin de saison | WR / Chiffres : …; le banc offre peu, car Lamb est en bye et Deebo et A. Williams sont "Out" | Antonio Williams : Out | dispo : Out | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | C.J. Stroud : QB | position : QB | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | C.J. Stroud : Hospital Squad (KingHelice37) | équipe : Hospital Squad (KingHelice37) | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | c'est un contender à fenêtre courte (10-3, titulaires de 28,2 ans, parmi les plus âgés de la ligue) : Lamb… | Hospital Squad (KingHelice37) : contender à fenêtre courte | statut US-08 : contender à fenêtre courte | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 1. C.J. Stroud (QB, Hospital Squad) contre CeeDee Lamb | c'est un contender à fenêtre courte (10-3, titulaires de 28,2 ans, parmi les plus âgés de la ligue) : Lamb marque plus tout de suite (22,6 pts/match cette saison,… | Hospital Squad (KingHelice37) : parmi les 3 âges les plus élevés | âge des titulaires 28,20 (extrêmes de la ligue : 24,60 à 28,70) | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Cam Ward : QB | position : QB | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | Cam Ward : aeroplan (qhsballer) | équipe : Lamarvelous Rookie (annefred15) | différent |
| 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | c'est une équipe en reconstruction engagée (4-9), qui aligne les titulaires les plus jeunes de la ligue (24,6 ans)… | Lamarvelous Rookie (annefred15) : reconstruction engagée | statut US-08 : reconstruction engagée | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 2. Cam Ward (QB, aeroplan) contre Tyler Warren et Antonio Williams | …une équipe en reconstruction engagée (4-9), qui aligne les titulaires les plus jeunes de la ligue (24,6 ans) : elle reçoit deux joueurs de 22 et 24 ans ; | Lamarvelous Rookie (annefred15) : titulaires les plus jeunes | âge des titulaires 24,60 (extrêmes de la ligue : 24,60 à 28,70) | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Jonah Coleman : RB | position : RB | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Jonah Coleman : aeroplan (qhsballer) | équipe : aeroplan (qhsballer) | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Pourquoi aeroplan accepterait : c'est une équipe en reconstruction à lancer (6-7, titulaires de 28,7 ans). Elle reçoit deux RB de 22-23 ans, ce qui… | aeroplan (qhsballer) : reconstruction à lancer | statut US-08 : reconstruction à lancer | OK |
| 3 cibles d'échange (pour la réouverture après la finale) › 3. Jonah Coleman (RB, aeroplan) contre Omarion Hampton et Ollie Gordon II | Attention : Gordon a été acquis en semaine 12 contre le choix 2027 R2 d'izzi. Ne le céder que si Coleman arrive. | Ollie Gordon II : acquis en semaine 12 contre le choix 2027 R2 | semaine 12 (27/11) — Twin Towers (izzi) : reçoit Ollie Gordon II (RB, MIA); Lamarvelous Rookie (annefred15) reçoit le … | OK |
| 3 joueurs à vendre | Joueur : CeeDee Lamb (WR, 27,4 ans) | CeeDee Lamb : WR | position : WR | OK |
| 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / Pourquoi maintenant : Le marché le cote plus haut que notre modèle : 15ᵉ contre 24ᵉ (427,7 contre 348,6). Il ne lui reste… | CeeDee Lamb : surcoté par le marché | rang modèle 24, rang marché 15 | OK |
| 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / À qui : Un contender à fenêtre courte : Hospital Squad (voir la cible 1), Faufileux ou 010101010. | Hospital Squad (KingHelice37) : contender à fenêtre courte | statut US-08 : contender à fenêtre courte | OK |
| 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / À qui : Un contender à fenêtre courte : Hospital Squad (voir la cible 1), Faufileux ou 010101010. | Faufileux (SneakHurts) : contender à fenêtre courte | statut US-08 : contender à fenêtre courte | OK |
| 3 joueurs à vendre | CeeDee Lamb (WR, 27,4 ans) / À qui : Un contender à fenêtre courte : Hospital Squad (voir la cible 1), Faufileux ou 010101010. | 010101010 (010101010) : contender à fenêtre courte | statut US-08 : contender à fenêtre courte | OK |
| 3 joueurs à vendre | Joueur : Justin Herbert (QB, 28,5 ans) | Justin Herbert : QB | position : QB | OK |
| 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Pourquoi maintenant : C'est le plus gros écart de l'équipe : 89ᵉ pour notre modèle (valeur 69,3), 32ᵉ pour le marché (310,2). Il… | Justin Herbert : plus gros écart de l'équipe | écart marché − modèle (top 100) : Justin Herbert 57 ; le plus gros : Justin Herbert 57 | OK |
| 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / À qui : Faufileux : contender à fenêtre courte (8-5) avec la 11ᵉ valeur QB de la ligue (Hurts 244,8, Penix 13, Geno Smith… | Faufileux (SneakHurts) : contender à fenêtre courte | statut US-08 : contender à fenêtre courte | OK |
| 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / À qui : …la ligue (Hurts 244,8, Penix 13, Geno Smith à 35,9 ans). C'est l'équipe la plus active en échange (5 cette saison). | Faufileux (SneakHurts) : le plus d'échanges | échanges cette saison 5 (extrêmes de la ligue : 1 à 5) | OK |
| 3 joueurs à vendre | Justin Herbert (QB, 28,5 ans) / Ce qu'on peut espérer : Un jeune joueur dans les 120-190 de valeur, par exemple Ladd McConkey (WR, 24,8 ans, 120,3, rang marché 67), avec un choix de draft en complément. | Ladd McConkey : WR | position : WR | OK |
| 3 joueurs à vendre | Joueur : DJ Moore (WR, 29,4 ans) | DJ Moore : WR | position : WR | OK |
| 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / À qui : Un contender à fenêtre courte qui veut des points tout de suite : 010101010 (7-6, WR 7ᵉ) ou Faufileux… | 010101010 (010101010) : contender à fenêtre courte | statut US-08 : contender à fenêtre courte | OK |
| 3 joueurs à vendre | DJ Moore (WR, 29,4 ans) / À qui : Un contender à fenêtre courte qui veut des points tout de suite : 010101010 (7-6, WR 7ᵉ) ou Faufileux… | Faufileux (SneakHurts) : contender à fenêtre courte | statut US-08 : contender à fenêtre courte | OK |
