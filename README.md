# Le rapport du lundi qui se vérifie tout seul

**Un projet de Johanne Pamegne** — automatisation et agents IA · [Portfolio](https://johanne.vorchex.tech) · [LinkedIn](https://www.linkedin.com/in/johanne-pamegne)

Chaque lundi matin, un script Python lit l'export des ventes de la semaine, **trouve et traite les erreurs du fichier**, calcule les chiffres clés, fait rédiger un commentaire par l'IA, puis **vérifie chaque nombre de ce commentaire** avant d'envoyer le rapport. Les mêmes données, déjà propres, alimentent un tableau de bord Power BI.

**L'IA ne calcule rien.** Tous les chiffres viennent du code, et un commentaire qui contient un seul nombre inconnu est rejeté.

Démonstration réalisée sous ma marque **VorcheX** pour une entreprise **fictive**, *Maison Lumen* (luminaires vendus à des commerces). Les données sont fictives elles aussi : 3 150 commandes sur 8 semaines, avec 9 erreurs glissées exprès dans la dernière semaine.

[![La démo en vidéo (48 s, avec le son)](docs/apercu-video.png)](docs/demo-video.mp4)

▶ **[La démo en vidéo (48 s, avec le son)](docs/demo-video.mp4)**

## Ce que le rapport montre

**L'erreur évitée.** Additionné tel quel, le fichier de la semaine 47 aurait annoncé **126 196 € et +47,0 %**. Après les contrôles, le vrai chiffre est **83 957 € et −2,2 %**. Le rapport affiche cet écart chaque semaine (42 239 € d'erreurs écartées), avec le détail par cause.

**Une IA dont chaque chiffre est vérifié, sous vos yeux.** Dans le commentaire, chaque nombre retrouvé dans les calculs est surligné en vert ; au survol, une bulle indique son origine. Bilan affiché : *18 nombres cités, 18 retrouvés, 0 inventé*.

![Le rapport de la semaine 47](docs/apercu-rapport.png)

## Le problème de départ

Dans beaucoup de PME, le rapport du lundi est fait à la main : copier l'export, coller dans Excel, corriger ce qui cloche, refaire les graphiques, écrire trois lignes de commentaire. Une à deux heures chaque semaine, et deux risques :

- **une erreur dans le fichier passe inaperçue** (une commande importée deux fois, une virgule oubliée qui transforme 416 € en 41 616 €) et fausse tout le rapport ;
- **le commentaire ne correspond pas aux chiffres**. Avec une IA, c'est pire : elle peut écrire un pourcentage plausible mais faux.

## Ce que fait le script, dans l'ordre

| Étape | Fichier | Ce qui se passe |
|---|---|---|
| 1. Contrôler | [controles.py](rapport_lundi/controles.py) | 6 règles : doublons retirés, champs vides, région retrouvée par le code postal, valeurs impossibles, montant différent de quantité × prix. **Chaque décision est notée**, avec le numéro de commande. |
| 2. Calculer | [indicateurs.py](rapport_lundi/indicateurs.py) | Chiffre d'affaires, commandes, panier moyen, variations, régions, historique : uniquement sur les lignes propres. Puis **l'erreur évitée** : le même calcul sur le fichier brut, pour chiffrer ce que les contrôles ont empêché. |
| 3. Commenter | [commentaire.py](rapport_lundi/commentaire.py) | Claude reçoit **seulement les chiffres calculés**. Le script extrait chaque nombre de sa réponse et le compare à cette liste. Un seul nombre inconnu : texte rejeté, second essai. Deuxième refus, ou pas d'IA : un commentaire écrit par des règles fixes prend le relais. **Le rapport part toujours.** |
| 4. Mettre en page | [rapport_html.py](rapport_lundi/rapport_html.py) | Une page HTML autonome, lisible dans un navigateur ou un e-mail. Chaque nombre du commentaire y est relié à son origine. |
| 5. Exporter | [export_powerbi.py](rapport_lundi/export_powerbi.py) | 4 fichiers CSV propres pour Power BI ([guide](powerbi/GUIDE-POWER-BI.md)). |
| 6. Envoyer | [envoi.py](rapport_lundi/envoi.py) | Par e-mail, si les accès sont réglés. Sinon, l'étape est ignorée. |
| Chaque lundi | [rapport-du-lundi.yml](.github/workflows/rapport-du-lundi.yml) | GitHub Actions lance les tests, puis le rapport, à 6 h (UTC). **Si un test échoue, rien ne part.** |

## Les 9 erreurs glissées, et ce qui en est fait

| Erreur | Nombre | Action |
|---|---|---|
| Commande en double | 2 | Retirée (la première est gardée) |
| Date manquante | 1 | Exclue du calcul, à compléter |
| Région vide | 1 | Retrouvée grâce au code postal |
| Code postal vide | 3 | Vente gardée, fiche client à compléter |
| Quantité négative | 1 | Exclue du calcul, à vérifier |
| Montant ×100 (virgule oubliée) | 1 | Exclue du calcul, à vérifier |

Sans ces contrôles, le montant faussé à lui seul gonflerait le chiffre d'affaires de la semaine d'environ 41 000 €, soit près de 50 %.

## Essayer

Il faut Python 3.11 ou plus récent.

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

```bash
python -m rapport_lundi --generer-demo --sans-ia
```

Le rapport s'écrit dans `sortie/dernier-rapport.html`. Les options :

| Option | Effet |
|---|---|
| `--generer-demo` | recrée les ventes fictives avant de lancer le rapport |
| `--sans-ia` | n'appelle pas Claude : commentaire écrit par les règles |
| `--semaine 2026-11-16` | analyse la semaine qui commence ce lundi-là (par défaut : la dernière semaine complète) |
| `--donnees chemin.csv` | lit un autre fichier de ventes |

Les réglages (seuils, régions, colonnes obligatoires, modèle d'IA) sont dans [config.json](config.json).

### Avec l'IA

La clé Claude se règle dans une variable d'environnement, **jamais dans le code** :

```bash
set ANTHROPIC_API_KEY=ta-clé
```

Sur GitHub, elle se range dans *Settings › Secrets and variables › Actions*, sous le nom `ANTHROPIC_API_KEY`. Même chose pour l'envoi par e-mail : `SMTP_HOTE`, `SMTP_PORT`, `SMTP_UTILISATEUR`, `SMTP_MOT_DE_PASSE`, `RAPPORT_DESTINATAIRES`.

## Les tests

```bash
pytest -q
```

33 tests, en 5 fichiers :

- [test_controles.py](tests/test_controles.py) : chaque règle sur une vente abîmée exprès ;
- [test_indicateurs.py](tests/test_indicateurs.py) : les chiffres sur un exemple calculable à la main, et l'erreur évitée recomptée sur le fichier brut ;
- [test_commentaire.py](tests/test_commentaire.py) : un nombre inventé est détecté, un calcul fait par l'IA est refusé, le second essai et le relais par les règles fonctionnent. Une **fausse IA** remplace Claude : les tests ne coûtent rien et donnent toujours le même résultat ;
- [test_generateur.py](tests/test_generateur.py) : les données de démo sont reproductibles et les 9 pièges sont tous trouvés ;
- [test_rapport_html.py](tests/test_rapport_html.py) : la page affiche l'erreur évitée, et aucun nombre du commentaire n'y est marqué comme inventé.

## Choix techniques

- **Python et pandas** plutôt qu'un outil sans code : les contrôles sont des règles précises, qu'on veut tester une par une.
- **L'IA rédige, le code calcule.** C'est le même principe que dans mes autres projets : l'IA ne fixe jamais un prix et n'invente jamais un chiffre.
- **Vérification par comparaison des nombres** plutôt que par une seconde IA : c'est simple, rapide, gratuit, et le résultat ne dépend pas du hasard.
- **Le rapport part toujours.** Une panne de l'IA ou du réseau ne bloque jamais le lundi matin.
- **Power BI lit des données déjà propres.** Les règles vivent à un seul endroit : le code Python testé.

## Limites connues

- Les nombres écrits **en toutes lettres** (« quarante ») ne sont pas contrôlés. Une amélioration possible : demander à l'IA d'écrire tous les nombres en chiffres et rejeter les nombres en lettres.
- Le contrôle vérifie que chaque nombre existe dans les faits, **pas qu'il est attaché au bon sujet** : écrire « l'Est progresse de 20 % » avec le chiffre de l'Île-de-France passerait. Une piste : vérifier aussi le couple région-variation.
- La démonstration recrée des données fictives à chaque lancement ; en vrai, le script lirait l'export de la semaine (CSV ou base de données).
- Le fichier Power BI (`.pbix`) n'est pas fourni : le [guide](powerbi/GUIDE-POWER-BI.md) explique comment le construire en 15 minutes.

## Arborescence

```
rapport_lundi/        le programme, une étape par fichier
tests/                les 33 tests
config.json           les réglages
powerbi/              le guide Power BI et les mesures DAX
.github/workflows/    le lancement automatique du lundi
docs/                 la capture du rapport et la vidéo de démo
```
