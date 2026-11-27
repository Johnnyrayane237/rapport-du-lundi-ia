# Brancher Power BI sur le rapport du lundi

Le script Python fait le travail difficile : contrôler, nettoyer et calculer. Power BI ne fait que **lire des fichiers déjà propres** et les afficher. Chaque lundi, les fichiers sont réécrits ; dans Power BI, un clic sur **Actualiser** suffit.

> Le fichier Power BI (`.pbix`) n'est pas fourni : il se construit en 15 minutes avec les étapes ci-dessous, dans Power BI Desktop (gratuit, sous Windows). C'est aussi un très bon exercice à montrer en entretien.

## Les 4 fichiers produits (dossier `sortie/powerbi/`)

| Fichier | Une ligne = | Sert à |
|---|---|---|
| `ventes_propres.csv` | une vente qui a passé tous les contrôles | les chiffres, les filtres par région, catégorie, semaine |
| `anomalies.csv` | une erreur trouvée, avec l'action prise | la page « qualité des données » |
| `regions_semaine.csv` | une région, pour la semaine analysée | le classement des régions et leur variation |
| `historique.csv` | une semaine | la courbe sur 8 semaines |

Les fichiers sont en UTF-8 avec BOM (`utf-8-sig`) : les accents s'affichent correctement dans Excel et dans Power BI.

## Étape 1 : importer

1. **Accueil › Obtenir les données › Texte/CSV**, choisir `ventes_propres.csv`, puis **Transformer les données**.
2. Vérifier les types : `date` en *Date*, `montant_ht` et `prix_unitaire_ht` en *Nombre décimal*, `quantite` et `semaine` en *Nombre entier*, `code_postal` en **Texte** (sinon « 06000 » devient « 6000 »).
3. Recommencer pour les trois autres fichiers, puis **Fermer et appliquer**.

Astuce : dans Power Query, remplacer le chemin du fichier par un **paramètre** `Dossier`. Sur un autre ordinateur, on change le paramètre et tout le rapport suit.

## Étape 2 : les mesures (DAX)

À créer dans la table `ventes_propres` (**Modélisation › Nouvelle mesure**) :

```DAX
CA HT = SUM ( ventes_propres[montant_ht] )

Commandes = DISTINCTCOUNT ( ventes_propres[id_commande] )

Panier moyen HT = DIVIDE ( [CA HT], [Commandes] )

CA semaine précédente =
VAR s = MAX ( ventes_propres[semaine] )
RETURN
    CALCULATE ( [CA HT], REMOVEFILTERS ( ventes_propres[semaine] ), ventes_propres[semaine] = s - 1 )

Variation CA % = DIVIDE ( [CA HT] - [CA semaine précédente], [CA semaine précédente] )
```

Et dans la table `anomalies` :

```DAX
Anomalies = COUNTROWS ( anomalies )

Lignes exclues =
CALCULATE ( [Anomalies], LEFT ( anomalies[action], 7 ) IN { "Retirée", "Exclue " } )
```

Formater `Variation CA %` en pourcentage avec une décimale, et `CA HT` en euros sans décimale.

## Étape 3 : la page

- En haut, 4 **cartes** : `CA HT`, `Commandes`, `Panier moyen HT`, `Anomalies`.
- Un **segment** sur `ventes_propres[semaine]` (sélection unique, dernière semaine par défaut).
- Une **courbe** : axe `historique[numero]`, valeur `historique[ca]`.
- Un **histogramme groupé** : axe `ventes_propres[region]`, valeur `CA HT`, info-bulle `Variation CA %`.
- Un **tableau** des anomalies : `type`, `id_commande`, `detail`, `action`, avec une mise en forme conditionnelle sur `action` (rouge si « Exclue » ou « Retirée », orange si « à compléter », vert sinon).

## Limite connue

Le numéro de semaine repart à 1 en janvier : `s - 1` ne relie pas la semaine 1 à la semaine 52. Pour un usage sur plusieurs années, on ajouterait une colonne `annee_semaine` (par exemple `2026-47`) et une table de dates. Pour la démonstration sur 8 semaines de novembre, ce n'est pas nécessaire.
