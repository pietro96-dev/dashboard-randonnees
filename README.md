# Mes randonnées 2026

Tableau de bord interactif construit à partir de mes propres traces GPS : 7 sorties en montagne enregistrées en 2026. Le projet va des fichiers GPX bruts à un site publié sur GitHub Pages, avec des outils open source.

**Tableau de bord en ligne : https://pietro96-dev.github.io/dashboard-randonnees/**

![Aperçu du tableau de bord](docs/apercu.png)

## Questions posées

- Combien de kilomètres, de dénivelé et d'heures de marche j'ai fait sur la saison ?
- À quelle vitesse est-ce que j'avance selon la pente (plat, montée, descente) ?
- La météo et la température changent-elles ma vitesse moyenne ?

## Pages du tableau de bord

- **Vue d'ensemble** : totaux de la saison, dénivelé cumulé, graphique distance / dénivelé / durée, vitesse selon le terrain et tableau de toutes les sorties.
- **Conditions météo** : vitesse moyenne selon la météo et selon la température.
- **Une sortie** : choix d'une randonnée, avec son profil d'altitude coloré selon la vitesse et sa vitesse par type de terrain.

## Méthode

1. **Nettoyage** (`src/clean_gpx.py`) : lecture des 7 fichiers GPX de deux appareils, filtre des sauts GPS, lissage de l'altitude, calcul de la distance, du dénivelé et des durées. Les points proches de mon domicile sont retirés. Le script écrit deux fichiers dans `data/clean/` : `points.csv` et `randonnées.csv`.
2. **Saisie manuelle** (`data/manual.csv`) : la météo, la température et le fait d'être seul ou accompagné.
3. **Base de données** (`src/build_db.py`, `sql/schema.sql`) : chargement dans DuckDB (`data/randos.duckdb`), avec les tables `points` et `sorties`. Le fichier `sql/analyses.sql` contient les requêtes d'analyse.
4. **Vérification** (`src/verify.py`) : affiche la table `sorties` pour contrôler que la préparation des données a fonctionné.
5. **Tableau de bord** (`dashboard/index.qmd`) : Quarto, Python et Plotly, publié sur GitHub Pages par GitHub Actions.

## Stack

Python, pandas, DuckDB, SQL, Plotly, Quarto, GitHub Actions et GitHub Pages.

## Limites

- Avec 7 sorties, un groupe (par exemple « pluie ») ne contient parfois qu'une ou deux randonnées. Les graphiques montrent des tendances, pas des preuves.
- La météo et la température sont des saisies manuelles, donc subjectives.
- Les points GPS sont allégés, et la distance parcourue est approximative.
- Les abords de mon domicile sont retirés avant publication.

## Structure du dépôt

```
.
├── .github/
│ └── workflows/
│ └── publish.yml
├── dashboard/
│ ├── _quarto.yml
│ └── index.qmd
├── data/
│ ├── clean/
│ │ ├── points.csv
│ │ └── randonnées.csv
│ ├── manual.csv
│ └── randos.duckdb
├── docs/
│ └── apercu.png
├── sql/
│ ├── analyses.sql
│ └── schema.sql
├── src/
│ ├── build_db.py
│ ├── clean_gpx.py
│ └── verify.py
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```


## Reproduire le projet

```bash
git clone [https://github.com/monnomutilisateur/dashboard-randonnees.git](https://github.com/monnomutilisateur/dashboard-randonnees.git)
cd dashboard-randonnees
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 src/clean_gpx.py   # nécessite ses propres fichiers GPX dans raw/
python3 src/build_db.py
python3 src/verify.py
cd dashboard && quarto preview
```
**Remarques :**
* Il faut aussi [installer Quarto](https://quarto.org/docs/get-started/).
* Pour réutiliser le tableau de bord, supprimer les fichiers gpx déjà présents dans le dossier `data/raw` et mettre vos propres fichiers gpx.

## Publication

Le site est publié sur GitHub Pages par GitHub Actions (`.github/workflows/publish.yml`). À chaque push sur la branche `main`, le workflow installe les dépendances, exécute le code du tableau de bord et publie le résultat sur la branche `gh-pages`. Le fichier `data/randos.duckdb` fait partie du dépôt, car le site est construit à partir de lui.

## Réalisation et outils

J'ai défini mes besoins et les questions à traiter, organisé les fichiers et les dossiers du projet, puis testé et corrigé le code. J'ai utilisé Perplexity pour générer une première version du code (nettoyage des GPX, base DuckDB, tableau de bord Quarto). Je l'ai ensuite relue, corrigée et adaptée à mes besoins et à mes préférences : choix des graphiques, couleurs, textes et mise en page.

## Licence

Le code de ce projet est distribué sous licence MIT. Consulte le fichier [LICENSE](LICENSE) pour plus de détails.

Les données personnelles de ce dépôt (traces GPS, `data/randos.duckdb`) sont publiées à titre d'exemple.