"""Nettoie les CSV de data/raw/ et les enregistre en Parquet dans data/clean/.

Les fichiers bruts ne sont jamais modifiés. Pour chaque fichier :
    - types : identifiants en texte, dates en vraies dates, entiers et booléens corrects ;
    - valeurs manquantes : colonnes vides ou inutiles supprimées, noms d'équipe complétés ;
      les manques « normaux » (pas d'enchère hors waiver, pas de poste pour un remplaçant…)
      restent vides ;
    - joueurs retraités : colonne `retraite` (vrai/faux) ajoutée, aucune ligne supprimée.

Le Parquet garde les types : pd.read_parquet("data/clean/transactions.parquet") suffit.

Utilisation :
    python collecte.py && python collecte_saison.py   # si les données brutes sont à rafraîchir
    python nettoyage.py
"""

from pathlib import Path

import pandas as pd

from equipe import charger_joueurs

from contexte import Chemin

# Dossiers de la ligue courante : data/ pour la ligue d'izzi, data/ligues/<league_id>/ pour une autre.
DOSSIER_RAW = Chemin("raw")
DOSSIER_CLEAN = Chemin("clean")

# Identifiants Sleeper : des codes, pas des nombres. Lus en texte pour ne pas devenir
# 7607.0 quand la colonne a des trous, ni casser sur une défense ("KC").
IDENTIFIANTS = ["player_id", "user_id", "owner_id", "league_id", "transaction_id",
                "draft_id", "previous_league_id"]


def lire(nom):
    """Lit un CSV brut en gardant les identifiants en texte."""
    colonnes = pd.read_csv(DOSSIER_RAW / nom, nrows=0).columns
    return pd.read_csv(DOSSIER_RAW / nom, dtype={c: "string" for c in IDENTIFIANTS if c in colonnes})


def textes(df, colonnes):
    for c in colonnes:
        df[c] = df[c].astype("string")
    return df


def est_retraite(joueurs, pid):
    """Retraité si Sleeper le dit (statut « Retired » ou active = false).

    « Inactive » = blessé sur IR, pas retraité. Un joueur sans équipe reste agent libre (FA).
    Vide si le joueur est absent de la base ou si la ligne n'a pas de joueur (pick, FAAB).
    """
    if pd.isna(pid) or pid not in joueurs:
        return pd.NA
    j = joueurs[pid]
    return j.get("status") == "Retired" or j.get("active") is False


def ajouter_retraite(df, joueurs):
    df["retraite"] = pd.array([est_retraite(joueurs, pid) for pid in df["player_id"]], dtype="boolean")
    return df


def nettoyer_ligue():
    df = lire("ligue.csv")
    # Colonnes entièrement vides (avatar, brackets de playoffs pas encore créés…).
    return df.dropna(axis=1, how="all")


def nettoyer_gerants():
    df = lire("gerants.csv")
    # Les réglages de notifications (metadata.*), settings (toujours vide) et league_id
    # (toujours la même ligue) n'apportent rien à l'analyse.
    df = df[["user_id", "display_name", "team_name", "is_owner", "is_bot"]].copy()
    # Sans nom d'équipe choisi, Sleeper affiche le pseudo : on fait pareil.
    df["team_name"] = df["team_name"].fillna(df["display_name"])
    df["is_owner"] = df["is_owner"].astype("boolean")
    df["is_bot"] = df["is_bot"].fillna(False).astype("boolean")  # absent = pas un bot
    return textes(df, ["display_name", "team_name"])


def nettoyer_rosters():
    df = lire("rosters.csv")
    return textes(df, ["record", "streak"])


def nettoyer_roster_joueurs(joueurs):
    df = lire("roster_joueurs.csv")
    df = textes(df, ["nom", "position", "equipe_nfl", "statut", "poste_alignement"])
    # poste_alignement vide = le joueur n'est pas titulaire : c'est normal, on le laisse vide.
    return ajouter_retraite(df, joueurs)


def nettoyer_points(joueurs):
    df = lire("points_semaines.csv")
    df["matchup_id"] = df["matchup_id"].astype("Int64")  # vide si l'équipe n'a pas de match
    df["titulaire"] = df["titulaire"].astype("boolean")
    df = textes(df, ["nom", "position", "equipe_nfl"])
    return ajouter_retraite(df, joueurs)


def nettoyer_transactions(joueurs):
    df = lire("transactions.csv")
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d %H:%M")
    # Enchère en dollars entiers ; vide hors waiver.
    df["enchere_faab"] = df["enchere_faab"].astype("Int64")
    df = textes(df, ["type", "statut", "mouvement", "nom", "position", "equipe_nfl", "detail"])
    # player_id, nom… vides sur les lignes de pick et de FAAB : normal, on les laisse vides.
    return ajouter_retraite(df, joueurs)


def main():
    joueurs = charger_joueurs()
    fichiers = {
        "ligue": nettoyer_ligue(),
        "gerants": nettoyer_gerants(),
        "rosters": nettoyer_rosters(),
        "roster_joueurs": nettoyer_roster_joueurs(joueurs),
        "points_semaines": nettoyer_points(joueurs),
        "transactions": nettoyer_transactions(joueurs),
    }

    DOSSIER_CLEAN.mkdir(parents=True, exist_ok=True)
    for nom, df in fichiers.items():
        df.to_parquet(DOSSIER_CLEAN / f"{nom}.parquet", index=False)
        print(f"  {nom + '.parquet':<24} {len(df):>5} lignes, {len(df.columns):>3} colonnes")

    retraites = pd.concat([fichiers[n].loc[fichiers[n]["retraite"].fillna(False), ["player_id", "nom"]]
                           for n in ("roster_joueurs", "points_semaines", "transactions")]).drop_duplicates()
    print(f"Joueurs retraités repérés : {len(retraites)}"
          + (f" ({', '.join(retraites['nom'].dropna())})" if len(retraites) else ""))
    print(f"Fichiers enregistrés dans {DOSSIER_CLEAN}")


if __name__ == "__main__":
    main()
