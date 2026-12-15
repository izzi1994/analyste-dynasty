# Analyste dynasty : des données à la décision dans une ligue de football fantasy

Ce projet transforme les données brutes d'une ligue de football fantasy en **recommandations chiffrées et
vérifiées** : qui garder, qui vendre, quel échange proposer. Il réunit une chaîne de données, un modèle
statistique simple, un rapport hebdomadaire rédigé par une IA générative et un contrôle automatique de ce rapport.

Le domaine est un loisir, mais le problème est celui de beaucoup d'organisations : **décider sous incertitude, avec
des données dispersées, et pouvoir faire confiance à un texte produit par une IA.**

**Application en ligne : [appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app)** : le WAR de chaque joueur de la ligue et
l'alignement optimal de la semaine, pour n'importe quelle ligue Sleeper : entre ton nom d'utilisateur, choisis ta
ligue.

---

## 1. Le problème

Dans une ligue **dynasty**, chaque manager garde ses joueurs d'une saison à l'autre, comme un portefeuille d'actifs.
Une bonne décision doit donc tenir compte à la fois :

- de la **production attendue** d'un joueur la saison prochaine ;
- de sa **rareté** : ce qu'il apporte de plus qu'un joueur disponible gratuitement à son poste ;
- de sa **durée de vie utile** : un joueur de 30 ans ne vaut pas un joueur de 23 ans au même niveau ;
- de la **situation de chaque équipe** : une équipe qui vise le titre cette année ne veut pas les mêmes joueurs qu'une
  équipe en reconstruction.

Sans outil, ces décisions reposent sur l'intuition et sur les classements d'experts, qui ne connaissent ni les règles
précises de la ligue (12 équipes, Superflex, barème PPR, cases flexibles) ni la composition des autres équipes.

**Question de départ :** comment aider l'équipe *Twin Towers (izzi)* à prendre de meilleures décisions, avec des
chiffres qu'on peut vérifier ?

## 2. L'approche

Le projet a été construit par petites étapes, une **user story** à la fois (US-01 à US-19, WAR-01 à
WAR-12, puis OPT-01 à OPT-05), chacune expliquée, validée, puis versionnée.

```
Sleeper (API de la ligue)          nflverse (statistiques NFL, consensus d'experts)
          │                                         │
          ▼                                         ▼
 1. Collecte et nettoyage ──────────────► 2. Analyse et modèle
    données brutes → Parquet typé            âge, statut des équipes, projection,
    (US-03 à US-06)                          valeur dynasty, choix de repêchage (US-07 à US-13)
                                                    │
                                                    ▼
                               3. Rapport hebdomadaire rédigé par une IA
                                  contexte compact + gabarit de prompt (US-12)
                                                    │
                                                    ▼
                               4. Vérification automatique du rapport (US-14)
                                  chaque chiffre, nom et affirmation contrôlé
                                                    │
                                                    ▼
                               5. Tableau de bord HTML lisible sur téléphone (US-15)
                                                    │
                                                    ▼
                               6. Aide à la décision : analyse d'échange, alertes de
                                  ballottage, calculateur d'échange (US-17 à US-19)
                                                    │
                                                    ▼
                               7. WAR : victoires apportées par chaque joueur, semaine
                                  par semaine, face au remplaçant (WAR-01 à WAR-12)
                                                    │
                                                    ▼
                               8. Optimisation de l'alignement : projection des points de
                                  la semaine (OPT-01), règles d'alignement (OPT-02),
                                  optimiseur d'alignement d'izzi (OPT-03, OPT-04), page
                                  « Alignement optimal » de l'application (OPT-05)
```

1. **Chaîne de données.** Les scripts `collecte.py` et `collecte_saison.py` récupèrent la ligue, les équipes, les
   effectifs, les points de chaque semaine et les transactions. `nettoyage.py` produit ensuite des fichiers Parquet
   typés, sans jamais modifier les données brutes. `historique.py` recalcule 4 saisons NFL (2022-2025) **au barème
   exact de la ligue** : 2 383 saisons-joueurs. Ce recalcul est identique à Sleeper à 0,1 point près sur 100 % des
   2 905 matchs comparés.
2. **Analyse et modèle.**
   - *Âge* (US-07) : pyramides d'âge par position pour chaque équipe.
   - *Statut* (US-08) : chaque équipe est classée selon ses points et l'âge de ses titulaires (« contender durable »,
     « reconstruction à lancer », etc.).
   - *Projection* (US-10) : régression linéaire des points par match de la saison suivante, comparée à une base naïve
     (« il fera comme l'an dernier »).
   - *Valeur dynasty* (US-11) : valeur = rareté × 17 matchs × années productives pondérées, mélangée au consensus
     d'experts par un curseur réglable (`ALPHA`).
   - *Choix de repêchage* (US-13) : valeur d'un choix futur, calée sur les trois repêchages passés de la ligue.
3. **Rapport généré par IA** (US-12). `rapport.py` rassemble l'essentiel dans un **contexte compact** d'environ
   6 000 mots : statuts, valeurs, alignement, transactions. Un **gabarit de prompt** (`prompts/rapport_hebdo.md`) fixe
   les règles : n'utiliser que le contexte, citer un chiffre pour chaque recommandation, proposer des échanges
   équilibrés à 15 % près, montrer pourquoi le partenaire accepterait. Le rapport du 9/12/2026 a été rédigé par un
   assistant IA (Claude) à partir de ce gabarit.
4. **Vérification** (US-14). `verifier_rapport.py` relit le rapport et confronte au contexte **chaque chiffre**,
   **chaque nom** de joueur ou d'équipe et **chaque affirmation sans chiffre** : statut d'une équipe, blessure, équipe
   d'un joueur, joueur « sous-coté ». Il recalcule aussi les sommes, les écarts en % et les différences de valeur.
5. **Restitution** (US-15). `dashboard.py` produit une page HTML autonome, sans serveur, avec 4 vues : statut des
   équipes, pyramide d'âge, top 10 des valeurs et cibles d'échange.
6. **Aide à la décision** (US-17). `analyse_echange.py` évalue une proposition d'échange précise et rend un verdict
   (accepter, contre-offre ou refuser) avec ses 3 raisons principales chiffrées. La valeur US-11 de chaque côté est
   ajustée de trois façons :
   - selon le **statut** d'izzi : un contender donne plus de poids à la saison qui vient, une équipe en
     reconstruction à l'avenir et aux choix de repêchage ;
   - selon l'**impact sur l'alignement de départ** d'izzi, recalculé avant et après l'échange ;
   - par une **prime de consolidation** : un très bon joueur vaut plus que deux moyens.

   `alertes_ballottage.py` (US-18) passe en revue les agents libres de la ligue (429 QB/RB/WR/TE au 9/12/2026).
   Pour chacun, il donne :
   - sa **valeur US-11**, calculée avec la même formule que pour les joueurs des rosters ;
   - sa **popularité récente** : nombre d'ajouts dans toutes les ligues Sleeper sur les dernières 72 h ;
   - l'**effet de son arrivée sur l'alignement** d'izzi, en libérant le joueur du banc qui a le moins de valeur
     (au moins 3 QB gardés, Superflex oblige).

   Une alerte est levée au-dessus d'un seuil de valeur (40 par défaut, environ le 70ᵉ centile des joueurs des
   rosters). Le 9/12/2026, aucun agent libre ne l'atteint : ils sont tous proches du niveau du remplaçant.

   `calculateur_echange.py` (US-19) met l'analyseur d'échange dans une **page HTML autonome**, lisible sur
   téléphone. On coche les joueurs et les choix de chaque côté, et le verdict est recalculé à chaque clic, avec
   les 4 étapes de l'ajustement, les 3 raisons et une contre-offre ajoutable en un clic. La page refait en
   JavaScript exactement les calculs d'`analyse_echange.py`. Un test vérifie que les deux donnent les mêmes
   résultats sur 7 échanges.
7. **WAR, victoires au-dessus du remplaçant** (WAR-01 à WAR-12). Combien de victoires un joueur a-t-il
   réellement apportées cette saison, comparé à ce qu'on aurait obtenu gratuitement à sa place ? La méthode,
   l'application et les résultats sont détaillés dans la section 4.
8. **Optimisation de l'alignement** (OPT-01 à OPT-09). Combien de points chaque joueur va-t-il marquer la
   semaine prochaine, et quels 11 titulaires aligner pour en marquer le plus, ou pour avoir le plus de chances de
   gagner, dans le vrai format de la ligue ? Rejoué sur la saison, l'optimiseur bat les choix réels du gérant
   (+22,7 points, 10-2 au lieu de 9-3). La méthode, le backtest et la page de l'application sont dans la section 5.

## 3. Résultats clés

### La projection bat la base naïve

Mesurée sur la saison 2025, que le modèle n'a jamais vue pendant l'entraînement (découpage dans l'ordre du temps) :

| Version du modèle | Erreur moyenne (MAE, pts/match) | Comparaison |
|---|---|---|
| Base naïve : « comme l'an dernier » | 2,68 | point de départ |
| Régression : âge, position, points de l'an dernier | **2,45** | −9 % |
| + correction des petits échantillons et des matchs joués | 2,46 sur un test élargi aux joueurs de moins de 4 matchs (2,52 sans la correction) | joueurs à moins de 4 matchs : **3,3 → 2,6** (−20 %) |
| + tendance sur deux saisons | **2,40** | petits échantillons : 2,64 → 2,44 |

- **Pourquoi le modèle gagne** : il corrige deux biais de la base naïve. Une saison exceptionnelle ne se répète qu'en
  partie (coefficient de 0,77 et non de 1), et les joueurs âgés déclinent (pour les 28-30 ans, l'erreur passe
  d'environ 3,1 à 2,4).
- **Le gain reste modeste** (environ 9 %) : blessures, changements d'équipe ou de rôle échappent à trois variables.
  Les QB sont les plus difficiles à prévoir (environ 4 pts/match d'erreur).

### Les corrections apportées au score de valeur

La première version du top 20 « ne faisait pas de sens » face au marché. Chaque écart a été diagnostiqué puis corrigé :

| Constat | Cause trouvée | Correction | Effet |
|---|---|---|---|
| Omar Cooper Jr. surévalué (15,65 pts/match sur 4 matchs) | la moyenne d'un petit échantillon était prise pour argent comptant | moyenne ramenée vers celle de la position selon les matchs joués | erreur sur les petits échantillons −20 % |
| C.J. Stroud 3ᵉ (31ᵉ pour le marché) | une seule belle saison (20,1 après 14,9) | variable de tendance sur deux saisons | Stroud 3ᵉ → 21ᵉ |
| Josh Allen 28ᵉ, CeeDee Lamb 43ᵉ | âge limite tranché (pleine valeur, puis plus rien) | courbe de déclin progressive par position, calée sur le marché | Allen → 2ᵉ, Lamb → 17ᵉ ; accord avec le marché **0,61 → 0,73** |
| Harold Fannin Jr. (TE) 20ᵉ (66ᵉ pour le marché) | rareté des TE gonflée (remplaçant TE trop bas : 7,4) | remplaçant calculé avec les vraies cases de la ligue et l'usage réel des cases flexibles | remplaçant TE 7,84 ; Fannin → 50ᵉ |
| Notre modèle et le marché se contredisent | chacun voit ce que l'autre ignore | mélange réglable `ALPHA` (0,5 par défaut) | accord avec le marché sur son top 60 : 0,83 |

### Ce que la vérification a trouvé

| Test | Résultat |
|---|---|
| Rapport du 9/12/2026 rédigé par l'IA | 216 chiffres justes, 57 noms sur 57 existants, 50 affirmations sans chiffre confirmées |
| Chiffres **absents des données fournies à l'IA** | **5**, par exemple « 11,3 points en semaine 13 » : un détail qui n'était pas dans le contexte |
| Chiffres justes, mais pris hors du contexte | 10 (rang dans la ligue, années pondérées) : ajoutés depuis au contexte |
| Copie du rapport avec **10 erreurs insérées** (chiffres, statut, mauvaise équipe, joueur inventé, somme fausse) | **10 sur 10 détectées** |

### Pour l'équipe

Au 9/12/2026, *Twin Towers (izzi)* est « contender durable » : 9-4, 4ᵉ de la ligue, et la 2ᵉ moyenne d'âge des
titulaires la plus basse. Son roster a la 2ᵉ valeur de la ligue, avec 5 joueurs dans le top 20. Son point faible est
le poste de QB, 10ᵉ en valeur. Le rapport hebdomadaire en tire 3 cibles d'échange et 3 joueurs à vendre, tous chiffrés.

Passées dans l'analyseur d'échange, deux de ces cibles sont acceptées : Cam Ward et Jonah Coleman, avec un rapport
valeur reçue / donnée de 1,25 et 1,24. La première, C.J. Stroud contre CeeDee Lamb, est **refusée** (0,80) : les
valeurs sont proches (369 contre 388), mais pour un contender, perdre Lamb, son meilleur WR projeté, coûte
3,3 points par semaine à l'alignement. Le rapport ne comparait que les valeurs : cet écart montre l'intérêt d'un
outil qui tient compte de la situation de l'équipe.

## 4. Le WAR : combien de victoires vaut un joueur ?

Le score de valeur d'US-11 regarde l'avenir, en points par match. Le WAR (*wins above replacement*) regarde la saison
en cours, et en **victoires** : combien de matchs un joueur a-t-il fait gagner, par rapport au remplaçant qu'on aurait
aligné à sa place ? Une victoire est l'unité qui compte vraiment au classement.

### La méthode, en quatre étapes

1. **La difficulté de la semaine** (`war_distributions.py`, WAR-01) : moyenne et écart-type des scores des 12
   équipes. Une semaine où tout le monde marque beaucoup rend chaque point moins décisif.
2. **Les deux références** (`war_references.py`, WAR-02), chaque semaine et pour chaque position :
   - le **titulaire moyen**, lu dans les alignements réels de la ligue ;
   - le **remplaçant** : le meilleur joueur non titulaire au rang de remplacement d'US-11, agents libres compris.
3. **Le calcul** (`war.py`, WAR-03). On place le joueur, puis le remplaçant, dans une équipe moyenne à la place du
   titulaire moyen. Chaque score donne une probabilité de battre un adversaire tiré au hasard dans la ligue :
   Φ((score − moyenne) / (écart-type × √2)). Le WAR de la semaine est la différence entre les deux probabilités.
4. **Le statut de chaque semaine** (WAR-04), d'après le calendrier, les effectifs et les snaps nflverse :
   - « bye » si l'équipe NFL du joueur ne joue pas ;
   - « absent » s'il n'apparaît ni dans les stats ni dans les snaps (blessure, inactif, suspension) ;
   - « joué » sinon.

   Le WAR n'est calculé que pour les semaines jouées ; il reste vide, et non à zéro, en bye et en absence. On en
   tire deux mesures saison :
   - le **WAR total**, contribution réelle à l'équipe, absences comprises ;
   - le **WAR par match joué**, niveau du joueur quand il est sur le terrain.

   Leur écart (WAR par match × absences) donne les victoires perdues à cause des absences.

### L'application

En ligne : **[appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app)** (Streamlit Community Cloud).

**Pour n'importe quelle ligue Sleeper.** L'application s'ouvre sur une page d'accueil : on entre son nom
d'utilisateur Sleeper, elle retrouve ses ligues NFL de la saison en cours, et on choisit la sienne dans un menu.
Tout suit alors cette ligue et l'équipe de l'utilisateur, sur les deux pages : indicateurs, joueurs surlignés,
joueurs superposés aux médianes, alignement optimal et adversaire de la semaine. Le choix est gardé dans l'adresse
(`…streamlit.app/?user=izzi&league=1328439004818853888`) : un lien partagé rouvre directement la bonne ligue.

- **Ligues supportées** : cases QB, RB, WR, TE et FLEX ; aussi K et DEF, que l'optimiseur aligne avec les
  projections Sleeper (le WAR, lui, porte sur QB, RB, WR et TE). En best ball, le WAR fonctionne et la page
  Alignement montre le meilleur alignement projeté, puisque Sleeper aligne lui-même.
- **Non supportées**, avec un message clair : les ligues à joueurs défensifs individuels (DL, LB, DB) et celles dont
  la saison n'a pas commencé. Nom introuvable, compte sans ligue cette saison ou utilisateur absent de la ligue ont
  aussi leur message.
- **Sous le capot** : `contexte.py` retient la ligue et l'utilisateur de chaque visiteur (deux visiteurs sur deux
  ligues ne se mélangent pas) ; les données et l'optimiseur sont mis en cache par ligue ; une autre ligue que celle
  d'izzi écrit ses fichiers dans `data/ligues/<league_id>/` et calcule une fois son historique à son propre barème.
  Ce dossier est vidé à chaque démarrage du serveur (une seule fois, jamais pendant qu'un visiteur l'utilise) : il
  ne grossit pas indéfiniment avec les ligues ouvertes.
  Testé sur 5 ligues du compte d'izzi (10 à 18 équipes, SUPER_FLEX, K et DEF, best ball) : 8 à 17 secondes au
  premier chargement d'une ligue.

Les liens des gérants de la ligue d'izzi (Dynasty pour les nazzes) :

| Équipe | Gérant | Lien personnel |
|---|---|---|
| 010101010 | 010101010 | [`?user=010101010&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=010101010&league=1328439004818853888) |
| aeroplan | qhsballer | [`?user=qhsballer&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=qhsballer&league=1328439004818853888) |
| CerebralCharles | CerebralCharles | [`?user=cerebralcharles&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=cerebralcharles&league=1328439004818853888) |
| Faufileux | SneakHurts | [`?user=sneakhurts&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=sneakhurts&league=1328439004818853888) |
| Hospital Squad | KingHelice37 | [`?user=kinghelice37&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=kinghelice37&league=1328439004818853888) |
| Joe Buck Yourself | dannycb | [`?user=dannycb&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=dannycb&league=1328439004818853888) |
| Lamarvelous Rookie | annefred15 | [`?user=annefred15&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=annefred15&league=1328439004818853888) |
| OMGTheyKilledKenny | Douminic | [`?user=douminic&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=douminic&league=1328439004818853888) |
| Strib club | isaacvez | [`?user=isaacvez&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=isaacvez&league=1328439004818853888) |
| Twin Towers | izzi | [`?user=izzi&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=izzi&league=1328439004818853888) |
| wheninRome | marcann | [`?user=marcann&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=marcann&league=1328439004818853888) |
| “O” | nsaey | [`?user=nsaey&league=…`](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app/?user=nsaey&league=1328439004818853888) |

`app_war.py` (Streamlit, WAR-05 à WAR-07, WAR-10 à WAR-12) met ces résultats à portée de clic :
- **filtres** : positions, équipe du classement (la sienne par défaut, une autre, toute la ligue ou les agents
  libres) et recherche par nom ;
- **trois indicateurs** : WAR total de l'équipe choisie, son meilleur joueur et son rang parmi les 12 équipes ;
- **un classement triable** : WAR total, WAR par match joué et matchs joués ;
- **le WAR par position** : pour QB, RB, WR ou TE, un graphique en barres de tous les joueurs de la ligue, du plus
  grand WAR au plus petit, ceux d'izzi en orange. On choisit la mesure : WAR total, ou WAR par match joué (joueurs
  avec au moins 4 matchs seulement). Un curseur limite l'affichage aux meilleurs ;
- **les tiers et les chutes** sur ce même graphique : un trait rouge marque chaque chute d'au moins 0,10 victoire
  (0,010 par match) entre deux joueurs voisins, et les joueurs entre deux chutes forment un tier. Un tier dont tous
  les joueurs tiennent dans la hauteur d'une chute est plat (fond vert) : ils se valent. Un tableau résume chaque
  tier (taille, WAR haut et bas, chute vers le suivant, joueurs d'izzi) ; le seuil se règle. Chez les RB, Gibbs
  est seul en tête avec 0,70 victoire d'avance, et Jeanty forme un tier plat avec Henry ;
- **le WAR hebdomadaire par position, médiane et bande** : pour chaque position, la médiane du WAR de la semaine
  en tirets et une bande entre le 25ᵉ et le 75ᵉ percentile, calculées sur les joueurs des rosters de la ligue qui
  ont joué (sans les agents libres). Les joueurs d'izzi sont superposés en lignes pleines, nommés au bout de leur
  ligne (par défaut les 2 meilleurs de chaque position). Une option affiche un petit graphique par position ;
- **le graphique du WAR hebdomadaire et cumulé** de plusieurs joueurs, avec un trou dans la courbe pour chaque bye
  ou absence ;
- **des alertes**, surlignées sur le graphique et listées dans un tableau, avec des seuils réglables :
  - **zone morte** : la moyenne mobile du WAR reste sous le niveau du remplaçant pendant au moins 3 matchs ;
  - **chute** : la moyenne mobile tombe d'au moins 0,10 victoire par match sous la moyenne des matchs précédents
    du joueur.

**Dans le cloud, sans fichiers locaux** (DEP-02). L'application n'a besoin que du dépôt. Les données sont
séparées en deux :
- **les saisons passées**, qui ne changent plus : `data/historique.parquet` (2 383 lignes, 60 Ko au lieu de 138 Ko
  en CSV) est versionné, c'est le seul fichier de `data/` qui l'est ;
- **la saison en cours**, qui change chaque semaine : au démarrage, `donnees_saison.py` relit la ligue, les
  alignements, les matchups et la base des joueurs Sleeper, les stats nflverse, puis recalcule le WAR et les
  projections. Le résultat est gardé une heure (`st.cache_data(ttl=3600)`) et la barre latérale affiche l'heure
  du dernier chargement. Si les API sont injoignables, l'application garde les derniers fichiers de `data/`.

Temps de chargement initial, mesuré dans une copie du dépôt sans aucune donnée ni cache : **13,5 secondes**
jusqu'au premier affichage (dont 4,9 s pour les points de chaque semaine et 3,5 s pour les stats nflverse), puis
0,1 s tant que le cache est valide. Sous les 30 secondes visées, aucune optimisation n'a été nécessaire ; la
première, si l'hébergeur était plus lent, serait de lire les matchups des semaines en parallèle.

**Mettre à jour à la demande** (DEP-04). Un bouton « Mettre à jour les données », dans la barre latérale de chaque
page, vide le cache et recharge la saison sans attendre l'heure, par exemple juste avant de fixer son alignement.
Il refuse une mise à jour moins de 5 minutes après la précédente, pour ménager les API ; un indicateur de
chargement affiche le temps écoulé. Toutes les heures sont affichées en heure de l'Est (America/Toronto), alors
que le serveur, dans le cloud, est en UTC.

Les statuts de blessure suivent la même mise à jour : ils sont lus dans les projections Sleeper, retéléchargées à
chaque calcul de l'optimiseur, et non plus dans la base des joueurs, que Sleeper demande de ne lire qu'une fois par
jour. Un joueur déclaré Out le dimanche matin est donc écarté dès le clic suivant. Les 351 joueurs QB, RB, WR et TE
des rosters de la ligue figurent tous dans les projections ; la base ne sert plus qu'en secours (joueur absent des
projections, Sleeper injoignable), et la page indique la source du statut.

### Ce que le WAR révèle (semaines 1 à 13 de 2026)

- **Jahmyr Gibbs mène la ligue avec 2,61 victoires.** CeeDee Lamb, d'izzi, est 3ᵉ avec 2,02, sans avoir manqué
  un seul match.
- **izzi totalise 10,23 victoires au-dessus du remplaçant, 3ᵉ total de la ligue.** Mais l'équipe n'est que 8ᵉ sur
  12 au poste de RB.
- **Le WAR total et le WAR par match racontent deux histoires.** Brock Bowers n'est que 56ᵉ au total (8 matchs,
  4 absences), mais 4ᵉ d'izzi par match. Puka Nacua a perdu 0,83 victoire en 5 absences, le plus grand écart de la
  ligue.
- **Les alertes signalent 4 zones mortes en cours chez izzi** : Klare, Tucker, Lloyd et Warren. Ce sont les
  premiers joueurs à remettre en question avant le prochain ballottage. Lamb et Jeanty ont chacun connu une chute,
  terminée depuis.

### WAR et valeur dynasty : deux mesures qui s'accordent, sauf pour l'âge et les blessures

`war_vs_valeur.ipynb` (WAR-08) compare le WAR de la saison au score de valeur d'US-11.

![WAR de la saison 2026 et valeur dynasty US-11](graphiques/19_war_vs_valeur.png)

- **Les deux mesures s'accordent nettement.** La corrélation de rang (Spearman) vaut **0,79** sur les 322 joueurs
  des rosters qui ont joué. La valeur finale s'accorde mieux avec le WAR que notre modèle seul (0,76) ou le marché
  seul (0,71).
- **Les plus gros écarts forment deux familles :**
  - **l'âge** : Kirk Cousins (35ᵉ au WAR, 137ᵉ en valeur), Derrick Henry et Tony Pollard. Ils gagnent des matchs
    maintenant, mais US-11 ne leur voit presque plus d'années productives. Ce sont des cibles bon marché pour une
    équipe qui joue le titre ;
  - **les blessures** : Jaxson Dart (128ᵉ au WAR, 27ᵉ en valeur) et De'Von Achane. Ils n'ont joué que 2 et 3 matchs,
    alors qu'US-11 s'appuie sur leur saison 2025 complète.
- **Chez izzi, Justin Herbert a le plus gros écart** : 56ᵉ en valeur, grâce au marché (32ᵉ), mais 123ᵉ au WAR. Il
  vaudrait mieux l'échanger pendant que le marché le cote encore haut.

## 5. Optimiseur d'alignement

### En bref

**Le problème.** Chaque semaine, il faut choisir 11 titulaires parmi une trentaine de joueurs, dans 7 types de
cases dont plusieurs sont flexibles (un RB peut jouer en RB, en FLEX, en WRRB_FLEX ou en SUPER_FLEX), en tenant
compte des semaines de repos (bye) et des blessures. La décision revient 17 fois par saison, et un mauvais choix
peut coûter un match. C'est un petit problème d'allocation de ressources sous incertitude, du même type qu'une
affectation d'équipes à des postes ou d'un budget à des projets.

**La méthode, en 4 étapes.**

1. **Projeter les points de chaque joueur.** L'outil utilise les projections de Sleeper (Rotowire), recalculées
   au barème exact de la ligue : sur 2 706 projections passées, elles se trompent de 5,0 points en moyenne. Le
   modèle maison sert de secours et de point de comparaison (5,3 points d'erreur) : une moyenne pondérée (90 %
   moyenne de la saison, 10 % trois derniers matchs) rétrécie vers la saison précédente (*shrinkage* : elle pèse
   comme 3 matchs), avec une prime mesurée pour les joueurs de 2e année. L'incertitude de chaque joueur
   (écart-type de ses scores) est elle aussi rétrécie vers celle de sa position.
2. **Respecter les règles d'alignement Sleeper.** Les 11 cases et les positions admises dans chacune sont lues
   sur l'API de la ligue. Sont écartés d'office les joueurs en bye, blessés (Out, IR, suspendus…) ou en réserve ;
   chaque titulaire incertain (Questionable) reçoit un remplaçant de secours.
3. **Optimiser exactement.** Choisir les titulaires qui maximisent les points projetés est un problème
   d'affectation joueurs → cases, un programme linéaire en nombres entiers que l'algorithme hongrois de `scipy`
   résout exactement, en quelques millisecondes. Un remplissage case par case se tromperait avec les cases
   flexibles.
4. **Viser la victoire, pas seulement les points** (mode « victoire max »). L'outil énumère les 20 meilleurs
   alignements et garde celui qui maximise la probabilité de battre l'adversaire de la semaine,
   Φ((μ izzi − μ adversaire) / √(σ² izzi + σ² adversaire)) : favori, on réduit la variance ; outsider, on l'augmente.

**Le résultat : un backtest sur la vraie saison.** Pour chaque semaine 2 à 13 de 2026, l'optimiseur refait sa
recommandation avec les seules informations disponibles avant les matchs, puis on la compare, en vrais points, aux
titulaires que le gérant a réellement alignés, et au vrai score de l'adversaire.

| | Points sur la saison, face au gérant | Bilan |
|---|---|---|
| Gérant (choix réels) | — | 9 victoires, 3 défaites |
| Optimiseur, projections Sleeper | **+22,7 points** | **10-2** : une défaite devient une victoire, aucune victoire perdue |
| Optimiseur, première version (moyenne des points passés) | −27,8 points | 9-3 |

La première version perdait face au gérant : une moyenne de points passés ne voit ni l'actualité ni les
changements de rôle, et le gérant suivait déjà les projections Sleeper (cinq semaines sur douze, son alignement est
exactement celui qu'elles recommandent). Le backtest a servi à diagnostiquer cet écart et à changer de source de
projection. L'optimiseur apporte alors ce qu'un humain fait mal chaque semaine : explorer toutes les combinaisons
des cases flexibles et appliquer les règles sans oubli.

**Limites, dites franchement.**
- **Statuts de blessure historiques** : Sleeper ne donne que les statuts d'aujourd'hui, inutilisables pour
  rejouer le passé sans tricher. Le backtest utilise à la place les rapports officiels de blessures de chaque
  semaine (nflverse, publiés avant les matchs) et la liste des inactifs. La date exacte de certaines mises en IR
  reste inconnue (21 cas joueur-semaine au plus).
- **Projections Sleeper passées** : elles sont horodatées après les matchs ; on a vérifié qu'elles ne sont pas
  recalées sur les résultats (même erreur que la veille d'un match, gros matchs non anticipés).
- **12 semaines, c'est peu** : chaque semaine se joue sur un ou deux choix serrés, et l'écart total porte une
  incertitude d'environ ±35 points. Le gain de précision mesuré sur 2 706 projections est l'argument le plus solide.

![Page « Alignement optimal » de l'application : alignement actuel et recommandé, points max et victoire max](graphiques/21_page_alignement_optimal.png)

La page « Alignement optimal » de l'application Streamlit compare l'alignement enregistré dans Sleeper et
l'alignement recommandé case par case, puis les alignements « points max » et « victoire max » avec leur
probabilité de victoire. En semaine 14, l'alignement du gérant était déjà optimal.

Les sous-sections suivantes détaillent chaque étape.

### La projection des points

`projections.py` (OPT-01) projette les points de chaque joueur pour la semaine suivante :

    projection = 0,1 × moyenne des 3 derniers matchs joués + 0,9 × moyenne saison

Les semaines bye et absent de `war_hebdo.csv` sont ignorées : un joueur blessé garde ses 3 derniers matchs
réellement joués. La méthode est testée sur les semaines passées : chaque semaine de 2 à 13 est projetée avec les
seules semaines d'avant, comme en temps réel, puis comparée aux points réels des joueurs des rosters
(2 706 projections).

| Position | Erreur moyenne, méthode | Erreur moyenne, moyenne saison seule |
|---|---|---|
| QB | 6,91 | 6,92 |
| RB | 5,42 | 5,42 |
| WR | 5,48 | 5,47 |
| TE | 5,06 | 5,05 |
| Toutes | 5,59 | 5,59 |

**La forme récente n'apporte rien.** Plus on donne de poids aux 3 derniers matchs, plus l'erreur augmente : 5,59
points avec la moyenne saison seule, 5,65 à parts égales, 5,83 avec la forme récente seule. Un score de semaine
varie d'environ 7 points ; 3 matchs ne suffisent pas à séparer un vrai changement de niveau d'une série de chance.
Même quand la forme s'écarte de plus de 5 points de la moyenne saison (153 cas), suivre la forme fait plus d'erreur
(8,42 points) que l'ignorer (6,70). Le poids de 0,1 garde une petite part de forme pour un coût quasi nul ; le
script réaffiche l'erreur de chaque poids à chaque exécution, pour revoir ce choix.

La projection ne sait pas si le joueur jouera : la colonne `absent_derniere_semaine` signale ceux qui ont manqué
la dernière semaine. Elle ignore aussi l'adversaire et les changements de rôle.

**La saison précédente, elle, aide beaucoup** (OPT-08). Chaque projection est tirée vers les points par match du
joueur la saison précédente (`data/historique.parquet`), qui comptent pour 3 matchs : 75 % du poids en semaine 2, 20 % après
12 matchs. Une recrue part du 25e percentile de sa position. L'erreur moyenne passe de 5,59 à 5,29 points, de 6,14 à
5,38 sur les semaines 2 à 5, et baisse à chaque position. Deux ajustements sont mesurés sur les saisons 2022 à 2025
(1 066 paires de saisons consécutives), puis vérifiés sur 2026 :
- **2e année** : les joueurs sortant de leur saison de recrue font 0,86 point par match de mieux que prévu (± 0,28),
  surtout les RB (+2,1). La médiane n'est que de +0,54 : quelques gros bonds, comme Matthew Golden (5,0 points par
  match en 2025, 17,2 en 2026), tirent la moyenne. La prime de +0,86 réduit de moitié leur biais en 2026.
- **changement d'équipe** : ces joueurs ne font pas mieux dans leur nouvelle équipe, plutôt moins bien
  (−1,2 point par match, des vétérans libérés pèsent dans le groupe), mais leur saison précédente prédit moins bien
  la suivante (corrélation 0,65 contre 0,83). Elle ne pèse que 2 matchs au lieu de 3.

Corriger la projection par le rôle mesuré dans les snaps (part des snaps des derniers matchs) augmente l'erreur :
comme la forme récente, c'est surtout du bruit.

### Les projections Sleeper

Même améliorée, une moyenne de points passés ne voit ni l'actualité, ni les changements de rôle, ni les inactifs.
Depuis OPT-08, l'optimiseur utilise donc les **projections de Sleeper** (fournies par Rotowire) :
`projections_sleeper.py` télécharge les statistiques projetées de chaque joueur (cibles, verges, touchés, bonus…) et
les recalcule au barème exact de la ligue. Les semaines passées sont gardées en cache dans
`data/raw/projections_sleeper/` ; la semaine à venir est relue à chaque calcul, car elle bouge jusqu'au coup
d'envoi. La projection maison sert de secours (Sleeper injoignable, joueur non projeté) et de comparaison.

| Position | Erreur moyenne, projection maison | Erreur moyenne, Sleeper |
|---|---|---|
| QB | 6,71 | 5,75 |
| RB | 5,17 | 4,85 |
| WR | 5,15 | 5,05 |
| TE | 4,66 | 4,55 |
| Toutes (2 706 projections) | 5,29 | **5,01** |

Mélanger les deux n'apporte rien (5,00 avec 75 % Sleeper). Les projections Sleeper des semaines passées sont
horodatées environ 35 heures après le coup d'envoi : on a vérifié qu'elles ne sont pas recalées sur les résultats.
Téléchargées le lendemain des matchs, celles de la semaine 14 ont la même erreur que les autres, les matchs de plus
de 31 points étaient projetés à 18 et les matchs à 0 point à 3,8. Elles intègrent en revanche les inactifs du jour
de match : pour en profiter, il faut relancer l'optimiseur (ou « Actualiser ») peu avant les matchs. Un joueur que
Sleeper liste sans statistiques (bye, blessé, remplaçant) vaut 0 point.

### Les règles d'alignement de la ligue

`regles_alignement.py` (OPT-02) lit le format de la ligue Sleeper, pour que l'optimiseur respecte le vrai
format : 11 titulaires, 14 places de banc, 3 en IR et 3 en taxi.

| Case | Nombre | Positions admises |
|---|---|---|
| QB | 1 | QB |
| RB | 2 | RB |
| WR | 2 | WR |
| TE | 1 | TE |
| FLEX | 1 | RB/WR/TE |
| WRRB_FLEX | 3 | RB/WR |
| SUPER_FLEX | 1 | QB/RB/WR/TE |

On peut donc aligner 1 ou 2 QB, de 2 à 7 RB, de 2 à 7 WR et de 1 à 3 TE. Les trois WRRB_FLEX font la particularité
de la ligue : un TE n'entre que par la FLEX ou la SUPER_FLEX. Un joueur est admis selon toutes ses positions
fantasy Sleeper : Travis Hunter, « DB », est admis en WR. Un code de case inconnu arrête le script plutôt que
d'être ignoré. Vérifiées sur les 131 titulaires des 12 équipes, les règles ne signalent qu'une anomalie : la case
QB laissée vide par Faufileux.

### L'optimiseur d'alignement

`optimiseur.py` (OPT-03, OPT-04) choisit les 11 titulaires d'izzi qui maximisent la somme des points projetés, chaque case
recevant un joueur admis et chaque joueur au plus une case. C'est un problème d'affectation, résolu exactement
(algorithme hongrois de `scipy`) : un remplissage case par case peut se tromper avec les FLEX et la SUPER_FLEX.
Le roster est lu en direct sur Sleeper. Sont exclus avant l'optimisation, et listés avec leur raison, les joueurs
dont l'équipe est en bye (calendrier nflverse), les blessés Out, IR, suspendus, PUP, non disponibles ou en protocole
Covid (champ `injury_status` lu dans les projections Sleeper, relues à chaque calcul ; la base des joueurs,
retéléchargée une fois par jour, sert de secours), et ceux en IR ou dans le taxi du roster. Les Questionable et
Doubtful restent alignables, avec un avertissement et un plan de secours : l'optimisation est relancée sans eux, et
le plan dit qui entre du banc et quel titulaire change de case. Un simple échange dans la même case ne suffit pas :
sans WR disponible sur le banc, le secours d'un WR passe par Malik Nabers, qui glisse de la FLEX en WR, Tyler Warren
prenant la FLEX.

Pour la semaine 14, l'alignement optimal est projeté à **151,8 points, 9,6 de plus que l'alignement alors
enregistré dans Sleeper** : faire entrer Jacoby Brissett, Ollie Gordon II et Kyler Murray, faire sortir Justin
Herbert, Tyler Warren et Anthony Richardson. CeeDee Lamb (22,7 points projetés) est en bye et Tyler Shough est Out.
Cinq titulaires sont Questionable ; leur forfait coûterait de 0,9 point (Gordon) à 8,9 points (Bowers). Comme la
projection se trompe de 5 à 7 points en moyenne, un écart de 1 ou 2 points entre deux joueurs reste un choix serré.

À total égal, un titulaire actuel garde sa case : plusieurs cases admettent les mêmes joueurs (trois WRRB_FLEX, la
FLEX…), et sans ce départage l'optimiseur proposait des changements de case sans aucun gain.

### La page « Alignement optimal »

La deuxième page de l'application (`app_war.py`, OPT-05) montre la recommandation sans passer par le terminal :
- en haut, le **gain projeté** (+9,6 points en semaine 14), les totaux actuel et recommandé, et la liste des
  joueurs à faire entrer et sortir dans Sleeper ;
- l'alignement **actuel dans Sleeper et le recommandé côte à côte, case par case**, avec les points projetés de
  chaque joueur : en rouge les joueurs qui sortent, en vert ceux qui entrent, en bleu ceux qui changent de case ;
  ⚠ marque les Questionable et Doubtful ;
- un avertissement par **titulaire incertain**, avec son plan de secours et ce qu'il coûterait ;
- l'**heure de mise à jour** du roster, des statuts de blessure et des projections, un bouton « Actualiser » qui
  relit Sleeper, et la liste repliable des joueurs exclus et du banc.

### Points max ou victoire max

Maximiser les points projetés n'est pas tout à fait maximiser les chances de gagner : favori, on a intérêt à un
score peu dispersé, qui protège l'avance ; outsider, à un score dispersé, qui laisse une chance de gros match.
L'optimiseur a donc un second mode (OPT-06) :

    P(victoire) = Φ((μ izzi − μ adversaire) / √(σ² izzi + σ² adversaire))

- **Écart-type de chaque joueur** (`projections.py`) : la dispersion de ses scores autour de sa propre moyenne,
  rétrécie vers celle de sa position quand il a peu de matchs :
  `variance = ((n − 1) · s² + 8 · variance de position) / ((n − 1) + 8)`. La variance de position est celle des
  joueurs des rosters autour de leur propre moyenne : QB 7,7, RB 6,6, WR 6,5, TE 5,7 points d'écart-type.
- **Adversaire** : l'équipe qui a le même `matchup_id` qu'izzi dans Sleeper. On suppose qu'il aligne son meilleur
  alignement par points, avec les mêmes exclusions.
- **Candidats** : les 20 meilleurs alignements d'izzi par points projetés, distincts par leurs titulaires. Ils sont
  énumérés exactement (méthode de Lawler : « sans le titulaire 1 », « avec lui mais sans le 2 »…), ce qu'un
  contrôle par force brute sur les 2 320 alignements possibles de la semaine 14 confirme.
- **Choix** : celui des 20 qui maximise P(victoire). Les scores des joueurs sont supposés indépendants.

**Le poids de la position compte plus que le joueur.** Sur les semaines 4 à 13, la vraisemblance des points réels
est la meilleure entre 8 et 20 pseudo-matchs de position (−3,371 à −3,369, contre −3,453 avec 1) ; 8 est retenu,
la plus petite valeur du plateau. Avec ce poids, 69 % des scores tombent à moins d'un écart-type de la projection
maison, ce qu'attend une loi normale (68 %). Sleeper ne donne pas d'écart-type : ceux-ci servent aussi avec ses
projections. Une douzaine de matchs ne suffit pas à distinguer un joueur « régulier » d'un joueur « explosif » : les
écarts-types d'une même position restent proches (de 4,9 à 9,0 points chez izzi).

**Conséquence : les deux modes diffèrent rarement.** En semaine 14, avec les projections Sleeper, izzi est
outsider de 6,5 points face à OMGTheyKilledKenny (157,9 projetés, écart-type 23,6) : 42,3 % de chances avec
l'alignement points max, et aucun des 19 suivants ne fait mieux. Même avec un adversaire fictif entre 110 et 200 points, le choix reste le même. Le mode
sert quand un joueur a un profil vraiment à part ; l'explication affichée dit alors qui entre, qui sort, combien de
points coûte l'échange et combien de probabilité il rapporte.

La page « Alignement optimal » montre les deux alignements côte à côte, avec leur probabilité de victoire, les
joueurs qui ne figurent que dans l'un des deux en jaune, l'explication, et le tableau des 20 candidats. Hors ligne,
le mode n'est pas calculé : l'adversaire de la semaine se lit sur Sleeper.

### L'optimiseur face aux vrais choix d'izzi

`backtest_optimiseur.py` (OPT-07) rejoue la saison : pour chaque semaine de 2 à 13, il refait la recommandation de
l'optimiseur avec les seules informations disponibles avant les matchs, puis la juge sur les vrais points Sleeper,
face aux titulaires qu'izzi a réellement alignés et au vrai score de l'adversaire. La semaine 1 est sautée : aucun
match ne la précède.

Ce que l'optimiseur sait avant la semaine t : les projections Sleeper de la semaine (ou la projection maison,
calculée sur les semaines < t), le roster d'izzi de
cette semaine-là (matchup Sleeper), les byes, le **rapport officiel de blessures** de la semaine (nflverse, publié
le vendredi), les joueurs en réserve NFL (IR, PUP, suspendus) et les **inactifs du jour de match**, annoncés
90 minutes avant chaque coup d'envoi, donc avant que le joueur soit verrouillé dans Sleeper.

| | Gain sur l'alignement réel | Bilan |
|---|---|---|
| Titulaires réels d'izzi | — | 9-3 |
| Optimiseur, projections Sleeper (OPT-08) | **+22,7 points** (+1,9 par semaine) | **10-2** (1 victoire gagnée, 0 perdue) |
| Optimiseur, projection maison avec a priori, inactifs connus | −38,8 points | 7-5 (1 gagnée, 3 perdues) |
| Optimiseur, projection maison d'OPT-01, inactifs connus | −27,8 points | 9-3 (1 gagnée, 1 perdue) |
| Optimiseur, projection d'OPT-01, rapport du vendredi seul | −102,6 points | 8-4 |
| Meilleur alignement a posteriori (avec le futur) | +271,3 points | — |

![Backtest de l'optimiseur : gain cumulé sur l'alignement réel](graphiques/20_backtest_optimiseur.png)

**Avec la projection maison, l'optimiseur ne battait pas le gérant.** Il promettait +123 points projetés sur la
saison ; il en perdait 28 et ne faisait mieux que 4 semaines sur 12. Trois raisons :
- **les débuts de saison** : de la semaine 3 à 5 (−27 points), les projections reposent sur 1 à 3 matchs, et
  l'optimiseur sort Brock Bowers ou Malik Nabers pour des joueurs moins sûrs ;
- **le rôle des joueurs** : en semaines 11 et 12, il préfère Jacoby Brissett et Deebo Samuel Sr. à Justin Herbert
  et Antonio Williams (21 et 22 points) ; le gérant savait des choses que la moyenne saison ignore ;
- **les inactifs** : sans eux, l'optimiseur aligne 5 joueurs Questionable finalement inactifs (Bowers en semaines
  11 et 12) à 0 point, et le retard passe de 28 à 103 points. Régler l'alignement après l'annonce des inactifs
  vaut plus que n'importe quel raffinement de projection.

L'a priori de la saison précédente, meilleur sur toute la ligue, ne change rien à ce constat : −38,8 points. Sur
12 semaines avec un ou deux choix serrés par semaine (±15 points chacun), le backtest est trop bruité (environ ±35
points) pour départager deux projections proches ; l'erreur sur 2 706 projections est l'argument solide.

**Avec les projections Sleeper, l'optimiseur bat le gérant** : +22,7 points, mieux ou aussi bien 9 semaines sur 12,
et la semaine 7 perdue devient une victoire, sans aucune victoire perdue. Cinq semaines sur douze, l'alignement
réel d'izzi est exactement celui que recommandent ces projections : le gérant s'en sert déjà, et c'est ce qui
rendait une simple moyenne de points incapable de le battre.

**Fuites d'information du futur**, listées par le script à chaque exécution :
1. statuts de blessure Sleeper : ce sont ceux d'aujourd'hui → remplacés par le rapport de la semaine ;
2. statut « absent » de `war_hebdo.csv` (constaté après le match) → jamais utilisé ;
3. projections : le script vérifie chaque semaine qu'elles ne dépendent que des semaines précédentes ;
4. poids de la forme récente (0,1), choisi en voyant toute la saison → sans effet : avec la moyenne saison seule,
   les alignements sont identiques chaque semaine ;
5. statut de réserve NFL des effectifs hebdomadaires : date de l'instantané inconnue, une mise en IR postérieure au
   match est possible (21 exclusions joueur-semaine concernées au plus) ;
6. taxi squad actuel appliqué à toute la saison (approximation), positions Sleeper actuelles (stables) ;
7. projections Sleeper : horodatées après les matchs, mais non recalées sur les résultats (voir plus haut) ;
   elles intègrent les inactifs, publiés avant le coup d'envoi.

## 6. Décisions et leçons

- **Toujours comparer à une base naïve.** Un modèle n'a d'intérêt que s'il bat la règle la plus simple. Le test se
  fait **dans l'ordre du temps** (on apprend sur 2023-2024, on teste sur 2025) : un tirage au hasard aurait laissé le
  modèle « voir le futur » et paraître meilleur qu'il n'est.
- **Le biais de petit échantillon.** 4 bons matchs ne font pas un joueur à 15 points. Plutôt que d'exclure ces joueurs,
  on ramène leur moyenne vers celle de leur position. La force de cette correction (k ≈ 1 à 2 matchs « fictifs ») est
  **mesurée dans les données** (bruit d'un match à l'autre / écart réel entre joueurs), et non choisie au jugé.
- **La rareté des TE, ou l'importance des règles métier.** La valeur d'un joueur dépend de ce qu'on peut obtenir à sa
  place. Un niveau de remplacement approximatif gonflait tous les TE. Le calcul exact, à partir des cases de la ligue
  et de la façon dont les managers remplissent vraiment les cases flexibles (42 % de TE en FLEX, 80 % de QB en
  SUPER_FLEX), a réglé le problème. Un paramètre `BETA` permet de tester l'alternative : sans rareté, le top 50 compte
  38 QB.
- **Le marché comme garde-fou, pas comme vérité.** Le consensus d'experts sert à caler la courbe d'âge et peut être
  mélangé au modèle par le curseur `ALPHA`. Les **désaccords** entre les deux, comme Matthew Golden (6ᵉ pour nous,
  44ᵉ pour le marché), deviennent des pistes d'échange plutôt que des erreurs à cacher.
- **Vérifier une IA générative, pas seulement lui faire confiance.**
  - Le gabarit impose des règles (n'utiliser que le contexte, citer les chiffres), mais l'IA a quand même utilisé
    5 chiffres qu'on ne lui avait pas fournis.
  - Un contrôle automatique, chiffre par chiffre, rend ces écarts visibles en quelques secondes.
  - Le contrôle a lui-même été testé : on lui a soumis des erreurs connues, et il les a toutes trouvées.
  - La vérification a aussi servi à **améliorer le contexte**, et pas seulement à corriger le rapport.
- **Des étapes courtes et validées.** Chaque user story est expliquée avant d'être codée, validée par le responsable,
  puis versionnée. Chaque correction du modèle est montrée en « avant / après » avant d'être appliquée.

## 7. Limites et prochaines étapes

**Limites connues**
- **Projection** :
  - le test ne porte que sur une saison (2025) ;
  - le modèle ne connaît ni le volume de jeu (cibles, courses), ni les blessures, ni les changements d'équipe ;
  - la progression des jeunes joueurs n'est pas modélisée.
- **Courbe d'âge** : elle est calée sur le marché, dont elle reprend les éventuelles erreurs. Pour les QB, elle bute
  sur la borne de 38 ans.
- **Recrues sans match NFL** : seule leur valeur marché est disponible. Le consensus couvre 329 des 351 joueurs des
  rosters.
- **Choix de repêchage** : le rang d'un choix futur est estimé (classement actuel, puis moyenne du classement et de la
  valeur du roster), et l'historique ne compte que 3 repêchages.
- **Vérificateur** :
  - il ne lit pas les nombres écrits en lettres et ne repère pas un nom inconnu d'un seul mot ;
  - un chiffre sans unité peut être validé par coïncidence ;
  - il dit si un chiffre existe dans les données, pas si la recommandation est bonne.
- **Rapport** : la rédaction par l'IA se fait encore par copier-coller du prompt dans un assistant.
- **Analyseur d'échange** : ses réglages (poids par statut, consolidation, seuils du verdict) sont des choix
  raisonnables, pas des valeurs mesurées. L'alignement ignore les blessures et les semaines de bye.
- **Alertes de ballottage** : la popularité Sleeper vient surtout de ligues annuelles. Elle signale un besoin
  immédiat (blessure, remplaçant d'une semaine), pas une valeur dynasty. Le seuil de 40 est un choix raisonné, pas
  une valeur mesurée.
- **Calculateur d'échange** : la page contient les données du jour où elle a été générée. Il faut relancer
  `calculateur_echange.py` après chaque mise à jour des valeurs.
- **WAR** :
  - les scores d'équipe sont supposés suivre une loi normale, et l'équipe du joueur est une équipe
    moyenne de la semaine ;
  - l'équipe fantasy affichée est celle du roster actuel, pas celle de chaque semaine ;
  - deux règles de la ligue (`st_ff`, `st_fum_rec`, équipes spéciales) ne sont pas calculables avec nflverse et
    sont ignorées ;
  - avec 1 ou 2 matchs, le WAR par match est trop instable pour conclure (seuil de 4 matchs pour les écarts) ;
  - un joueur présent seulement dans les snaps (équipes spéciales, blocage) compte comme ayant joué, avec
    0 point : son WAR baisse (Max Klare, −0,58) ;
  - les effectifs nflverse n'ont pas de ligne en semaine de bye : l'équipe est reprise de la semaine précédente.
    Un joueur sans équipe NFL cette semaine-là est compté « absent » ;
  - les seuils des alertes (moyenne mobile sur 3 matchs, zone morte dès 3 matchs, chute dès 0,10) sont des choix
    raisonnés, pas des valeurs mesurées ;
  - la comparaison avec US-11 se fait en rangs, et seulement pour les joueurs à valeur positive : la valeur
    s'arrête à 0, ce qui met près de la moitié des joueurs ex æquo.
- **Probabilité de victoire** (OPT-06) : la somme des variances des titulaires sous-estime l'incertitude d'une
  équipe. Sur les semaines 4 à 13, l'écart réel entre score et projection vaut 1,36 fois l'écart-type calculé : les
  joueurs d'une même équipe NFL ne sont pas indépendants, et l'erreur de la projection elle-même est ignorée. Les
  matchs donnés gagnés à 91 % en moyenne l'ont été à 79 %. L'adversaire est supposé aligner son meilleur
  alignement, pas celui qu'il a vraiment enregistré.
- **Projections de la semaine** (OPT-08) : elles dépendent d'une adresse Sleeper non documentée, qui peut changer
  (la projection maison prend alors le relais, 5,3 points d'erreur moyenne au lieu de 5,0) ; un joueur listé sans
  statistiques vaut 0 ; le backtest repose sur les versions que Sleeper garde, pas sur des copies datées d'avant
  les matchs.

**Prochaines étapes**
1. Enrichir la projection avec le volume de jeu et les changements d'équipe, et faire varier l'effet de l'âge selon
   la position (pistes notées dans `modele_projection.ipynb`).
2. Automatiser la chaîne chaque semaine : collecte → valeurs → contexte → rapport par API → vérification → tableau
   de bord. Un rapport qui échoue à la vérification ne serait pas publié.
3. Ajouter au contexte les joueurs libres, les points de chaque semaine et l'âge de début du déclin par position : ce
   sont les informations qui manquaient à l'IA.
4. Mesurer après coup si les échanges recommandés ont réellement amélioré l'équipe.
5. Calibrer l'incertitude d'équipe du mode victoire max (facteur mesuré de 1,36, ou corrélations entre coéquipiers
   NFL).
6. Archiver chaque semaine, avant les matchs, les projections Sleeper de la semaine à venir : le backtest
   reposerait sur des versions dont on connaît l'heure, et l'adresse non documentée de Sleeper pourrait changer.

## 8. Comment l'exécuter

**Données et confidentialité** (DEP-03). Le projet n'utilise aucune clé ni aucun mot de passe : l'API Sleeper
et nflverse sont publiques. Le dépôt ne contient aucune donnée brute (`data/` n'est pas versionné, sauf les
statistiques NFL publiques de `data/historique.parquet`) ; `.gitignore` exclut aussi les fichiers de secrets
(`.env`, `.streamlit/secrets.toml`) au cas où un déploiement en ajouterait. Les rapports, notebooks et graphiques
montrent en revanche l'identifiant de la ligue, les pseudos Sleeper et les noms d'équipe de ses 12 gérants : ils
sont publiés avec l'accord de la ligue.

**Prérequis** : Python 3.12, une connexion Internet (API Sleeper et nflverse) et Google Chrome pour l'export
des images. L'identifiant de la ligue est dans `collecte.py` (`LEAGUE_ID`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-notebooks.txt   # en plus, pour exécuter les notebooks
```

**Déployer sur Streamlit Community Cloud** (DEP-05), déjà fait : [application en ligne](https://appwarpy-mg7trcov7z4bng9hirvqx2.streamlit.app). Dépôt `izzi1994/analyste-dynasty`, branche `main`, fichier
principal `app_war.py` (à la racine), et dans les réglages avancés **Python 3.12** (version locale : 3.12.9).
`requirements.txt` suffit : aucune clé ni aucun secret n'est nécessaire, et l'application recrée elle-même ses
données au démarrage (`data/historique.parquet` est le seul fichier de données versionné). Vérifié dans un clone
neuf du dépôt, avec un environnement neuf et un serveur à l'heure UTC.

**Chaîne complète**, dans l'ordre (le dossier `data/` n'est pas versionné, sauf `data/historique.parquet` ; le reste
est recréé par ces commandes) :

```bash
# 1. Données
python collecte.py            # ligue, gérants, rosters → data/raw/
python collecte_saison.py     # points par semaine, transactions → data/raw/
python nettoyage.py           # → data/clean/*.parquet
python historique.py          # 4 saisons NFL au barème de la ligue → data/historique.parquet (versionné)

# 2. Analyses (notebooks exécutés en ligne de commande, graphiques dans graphiques/)
jupyter nbconvert --to notebook --execute --inplace pyramide_age.ipynb       # US-07
jupyter nbconvert --to notebook --execute --inplace statut_equipes.ipynb     # US-08
jupyter nbconvert --to notebook --execute --inplace modele_projection.ipynb  # US-10
jupyter nbconvert --to notebook --execute --inplace valeur_dynasty.ipynb     # US-11 → valeur_ligue.csv
jupyter nbconvert --to notebook --execute --inplace valeur_choix.ipynb       # US-13 → valeur_choix.csv

# 3. Rapport hebdomadaire
python rapport.py --prompt    # contexte → rapports/contexte_AAAA-MM-JJ.md, puis affiche le prompt rempli
#   → coller le prompt dans un assistant IA, enregistrer sa réponse dans rapports/rapport_AAAA-MM-JJ.md

# 4. Vérification du rapport
python verifier_rapport.py rapports/rapport_AAAA-MM-JJ.md   # → rapports/verification_rapport_AAAA-MM-JJ.md
python tests/test_verifier_rapport.py                       # test sur la copie piégée (10 erreurs)

# 5. Restitution
python dashboard.py           # → dashboard/index.html (double-clic pour l'ouvrir)
python rapport_top20.py       # → rapports/top20_ligue.html (top 20 avec curseur modèle / marché)

# 6. Analyse d'une proposition d'échange (joueurs ou choix « AAAA Rn Équipe », séparés par des virgules)
python analyse_echange.py --donne "Tyler Warren,Antonio Williams" --recoit "Cam Ward"
python analyse_echange.py --donne "Justin Herbert,2028 R1 izzi" --recoit "Bo Nix"
python calculateur_echange.py # → dashboard/echange.html, le même calcul dans une page à cocher
python tests/test_calculateur_echange.py   # la page et le script donnent les mêmes résultats (Chrome requis)

# 7. Alertes de ballottage (agents libres)
python alertes_ballottage.py              # seuil de valeur par défaut (40) → alertes/alertes_AAAA-MM-JJ.md
python alertes_ballottage.py --seuil 0    # tout voir, pour calibrer le seuil
python alertes_ballottage.py --heures 24  # popularité sur les dernières 24 h

# 8. WAR (victoires au-dessus du remplaçant), dans cet ordre
python war_distributions.py   # WAR-01 → data/processed/distributions_semaines.csv, graphiques/18_*.png
python war_references.py      # WAR-02 → data/processed/references_semaines.csv
python war.py                 # WAR-03, WAR-04 → data/processed/war_hebdo.csv (statut joué / absent / bye),
                              # affiche le top 15, les joueurs d'izzi et les 10 plus grands écarts
streamlit run app_war.py      # WAR-05 à WAR-07, WAR-10 à WAR-12 → application sur http://localhost:8501
                              # DEP-02 : recharge elle-même la saison (pas besoin des commandes ci-dessus)
                              # OPT-05, OPT-06 → page « Alignement optimal » sur http://localhost:8501/alignement
jupyter nbconvert --to notebook --execute --inplace war_vs_valeur.ipynb   # WAR-08 → graphiques/19_war_vs_valeur.png
python projections.py         # OPT-01, OPT-06, OPT-08 → data/processed/projections_semaine.csv (maison, Sleeper, retenue, écart-type),
                              # ecarts_types_positions.csv, erreur par position et choix du rétrécissement
python regles_alignement.py   # OPT-02 → data/processed/regles_alignement.json (--api : relit en direct)
python optimiseur.py          # OPT-03, OPT-04, OPT-06 → exclus, alignement optimal, secours, victoire max, alignement_izzi.csv
python donnees_saison.py      # DEP-02 : toute la saison en cours depuis les API, avec le temps de chaque étape
python backtest_optimiseur.py # OPT-07, OPT-08 → data/processed/backtest_optimiseur.csv, graphiques/20_backtest_optimiseur.png
                              # (--hors-ligne : roster de data/raw au lieu de l'API Sleeper)
```

**Où trouver quoi**

| Fichier | Rôle |
|---|---|
| `collecte.py`, `collecte_saison.py`, `nettoyage.py`, `historique.py` | chaîne de données |
| `data/historique.parquet` | saisons passées au barème de la ligue, seule donnée versionnée |
| `contexte.py`, `comptes.py` | multi-utilisateur : ligue et utilisateur courants, comptes et ligues Sleeper, ligues supportées |
| `donnees_saison.py` | saison en cours rechargée depuis les API, avec le WAR et les projections, pour l'application |
| `projection.py`, `marche.py` | modèle de projection, consensus du marché |
| `pyramide_age.ipynb`, `statut_equipes.ipynb`, `modele_projection.ipynb`, `valeur_dynasty.ipynb`, `valeur_choix.ipynb` | analyses expliquées pas à pas, avec graphiques et commentaires datés |
| `prompts/rapport_hebdo.md`, `rapport.py` | gabarit de prompt et construction du contexte |
| `rapports/` | contextes, rapports, vérifications et page du top 20 |
| `verifier_rapport.py`, `tests/` | vérification des rapports, tests du vérificateur et du calculateur |
| `dashboard.py`, `dashboard/` | tableau de bord ; pages générées, non versionnées |
| `analyse_echange.py` | verdict sur une proposition d'échange (réglages en constantes en haut du fichier) |
| `calculateur_echange.py` | calculateur d'échange en page HTML autonome |
| `alertes_ballottage.py`, `alertes/` | alertes sur les agents libres et leurs résultats datés |
| `war_distributions.py`, `war_references.py`, `war.py` | WAR : distributions des scores, références par position, WAR par joueur et par semaine, statuts et écarts |
| `app_war.py` | application Streamlit : page WAR (filtres, indicateurs d'izzi, classement, WAR par position, graphique et alertes) et page « Alignement optimal » (actuel et recommandé, gain, secours, points max ou victoire max) |
| `apparence.py` | apparence de l'application : couleurs des graphiques, bandeau « terrain » (ballon sur la semaine en cours) et style des indicateurs ; thème clair et sombre dans `.streamlit/config.toml` |
| `war_vs_valeur.ipynb` | comparaison du WAR et de la valeur US-11 : corrélations et plus gros écarts expliqués |
| `projections.py` | projection maison de la semaine à venir (moyenne, saison précédente) et son écart-type, comparée à Sleeper sur les semaines passées |
| `projections_sleeper.py` | projections Sleeper d'une semaine, au barème de la ligue, avec cache |
| `regles_alignement.py` | règles d'alignement de la ligue (cases, FLEX, SUPER_FLEX) et positions admises de chaque joueur |
| `optimiseur.py` | alignement optimal d'izzi pour la semaine à venir, comparé à l'alignement actuel, et mode victoire max face à l'adversaire |
| `backtest_optimiseur.py` | l'optimiseur rejoué sur la saison sans information du futur, face aux vrais choix d'izzi |
| `demo_war.md` | texte d'une minute pour présenter le WAR en démo |
| `demo_optimiseur.md` | texte d'une minute pour présenter l'optimiseur et son backtest en démo |
| `graphiques/` | graphiques exportés en PNG |

## Auteur

**Ismael Saidi**. Le projet a été développé avec l'aide de Claude (Anthropic), un assistant IA, utilisé pour le code,
les analyses et la rédaction du rapport hebdomadaire. Chaque étape a été expliquée, puis validée par l'auteur avant
d'être versionnée.
