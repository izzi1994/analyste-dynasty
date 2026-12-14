# Démo de l'optimiseur d'alignement : texte d'une minute

*À lire à voix normale (environ 170 mots). Entre crochets, ce qu'on montre à l'écran : `streamlit run app_war.py`,
page « Alignement optimal », puis `graphiques/20_backtest_optimiseur.png`.*

---

[Page « Alignement optimal » : le tableau case par case]

Chaque semaine, je dois choisir 11 titulaires parmi une trentaine de joueurs, avec des cases flexibles, des blessures
et des semaines de repos. J'ai construit un optimiseur qui résout ce choix exactement : il projette les points de
chaque joueur, applique les règles de ma ligue et trouve la meilleure combinaison parmi des milliers.

[Ouvrir `graphiques/20_backtest_optimiseur.png`]

Mais un modèle qui marche sur le papier ne prouve rien. Je l'ai donc rejoué sur toute ma saison, semaine par
semaine, avec seulement l'information disponible avant les matchs, et je l'ai comparé à mes vrais choix.

[Montrer la ligne pointillée grise]

La première version perdait : 28 points de moins que moi sur la saison. Le backtest m'a montré pourquoi : une moyenne
de points passés ne voit ni les blessures du jour ni les changements de rôle. J'ai changé de source de projection, et
vérifié qu'elle n'utilisait pas d'information du futur.

[Montrer la ligne bleue et l'annotation « victoire gagnée »]

Résultat : l'optimiseur fait 23 points de plus que moi et transforme une défaite en victoire, 10-2 au lieu de 9-3,
sans me faire perdre un seul match.

Ce que je retiens : le plus utile n'était pas l'algorithme, c'était le test honnête qui m'a dit que j'avais tort.
