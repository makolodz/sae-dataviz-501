# Sans assurance

L'atlas de l'accès aux soins aux États-Unis, d'après l'enquête BRFSS 2024 du
CDC. Application Django de visualisation de données (SAÉ Dataviz 501),
distribuée sous forme d'image Docker publique.

> **Étape du parcours :** BUT MMI, 3e année (semestre 5, décembre 2026), en parallèle de mon alternance. SAÉ 501 « Dataviz », réalisée en solo.

## Lancer l'image

```sh
docker run --rm -p 8000:8000 <namespace>/sae-dataviz-501:latest
```

Puis ouvrir <http://localhost:8000>.

| Page | Contenu |
|---|---|
| `/` | Atlas : carte des États et fiche d'un État comparée au pays |
| `/carte/` | Carte des États et classement, pour chacun des 10 indicateurs |
| `/inegalites/` | Quatre indicateurs selon le revenu, le diplôme, l'âge, l'origine, le milieu ou le sexe |
| `/non-assures/` | Profil des 18-64 ans sans couverture santé, comparé aux assurés |
| `/explorateur/` | Analyse à composer : indicateur, découpage, filtres combinables ; export CSV (`/explorateur/export.csv?…`) |
| `/methodologie/` | Source, calculs, définitions des indicateurs et limites |
| `/api/prevalence/` | API JSON : `?indicateur=…&par=…&<dimension>=<code>` (ex. `?indicateur=renoncement_cout&par=revenu&etat=48`) |

L'image est disponible pour `linux/amd64` et `linux/arm64` (Mac Apple Silicon).

| Variable | Défaut | Rôle |
|---|---|---|
| `DJANGO_SECRET_KEY` | clé éphémère générée au démarrage | Clé de signature (sessions, CSRF). À fixer pour conserver les sessions entre redémarrages. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Noms d'hôte acceptés. Garder `localhost` : le `HEALTHCHECK` l'utilise. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | _(vide)_ | Origines de confiance pour les formulaires (ex. `https://exemple.fr`). |
| `DJANGO_HTTPS` | `false` | `true` derrière un reverse proxy TLS (cookies sécurisés, HSTS, redirection). |
| `DJANGO_LOG_LEVEL` | `INFO` | Niveau de log (sortie standard). |

L'image fonctionne avec un système de fichiers en lecture seule
(`docker run --read-only --tmpfs /tmp …`) : la base SQLite est construite au
build et l'application n'y écrit jamais (sessions en cookies signés, admin
désactivé hors développement).

## Développement local

Prérequis : [uv](https://docs.astral.sh/uv/). uv installe lui-même Python 3.14.

Si la commande `uv` n'est pas reconnue (installation par `pip install --user uv`,
dont le dossier `Scripts` n'est pas dans le `PATH`), remplacer `uv` par
`python -m uv` dans les commandes ci-dessous.

```sh
uv sync                          # crée .venv (dépendances, outils dev et data)
cp .env.example .env             # configuration locale (DEBUG activé)
uv run --env-file .env python manage.py migrate
uv run --env-file .env python manage.py runserver
```

Puis ouvrir <http://127.0.0.1:8000>.

Vérifications identiques à la CI :

```sh
uv run --env-file .env ruff format --check .
uv run --env-file .env ruff check .
uv run --env-file .env mypy .
uv run --env-file .env pytest --cov
uv run --env-file .env python manage.py makemigrations --check --dry-run
```

`ruff format .` et `ruff check --fix .` corrigent automatiquement la plupart
des problèmes.

## Design

Direction « Atlas » : papier crème, encre marine, titres en Big Shoulders Display,
texte en Instrument Sans (polices hébergées par le site, licence SIL OFL 1.1).
Le corail est réservé à l'interface ; les données sont en bleu, sur un dégradé à
une seule teinte validé pour le contraste et le daltonisme, en mode clair et sombre.

- `brief.md` : le brief (esthétique, références, intention, garde-fous).
- `design-lab/` : les prototypes HTML de la démarche (5 directions, 3 variantes,
  visuels, mouvements, panneau de réglages). Exclus de l'image Docker.
  Pour les ouvrir : `python -m http.server 8090 --directory design-lab`.
- La page d'accueil (carte en tuiles et fiche d'un État) est rendue côté serveur
  et reste utilisable sans JavaScript ; `soins/static/soins/accueil.js` l'enrichit.
  Les animations sont coupées si le système demande moins d'animations.

## Workflow Git

Développement trunk-based : branches courtes, pull request vers `main`. `main`
est protégée, et une PR ne peut être fusionnée que si la CI est verte.

## CI/CD

| Workflow | Déclencheur | Rôle |
|---|---|---|
| [`ci.yml`](.github/workflows/ci.yml) | pull request (et appelé par `publish.yml`) | actionlint et zizmor (workflows), ruff, mypy, pytest (couverture ≥ 70 %), `check --deploy`, migrations, pip-audit, build Docker, scan Trivy (CVE critiques), smoke test |
| [`publish.yml`](.github/workflows/publish.yml) | push sur `main`, tag `vX.Y.Z` | vérifie la config Docker Hub, relance la CI puis publie l'image multi-arch sur Docker Hub |

Tags publiés :

| Événement | Tags |
|---|---|
| push sur `main` | `main`, `sha-<commit>` |
| tag `v1.2.0` | `1.2.0`, `1.2`, `latest`, `sha-<commit>` |
| tag `v1.3.0-rc.1` | `1.3.0-rc.1`, `sha-<commit>` |

Publier une version :

```sh
git tag v1.0.0 && git push origin v1.0.0
```

Dependabot propose chaque semaine les mises à jour des dépendances Python, des
images de base (épinglées par digest) et des actions GitHub (épinglées par SHA
de commit). Python reste volontairement figé en 3.14.

### Configuration du dépôt GitHub

1. Docker Hub → *Account settings* → *Personal access tokens* : créer un token
   **Read & Write**.
2. GitHub → *Settings* → *Secrets and variables* → *Actions* :
   - variable `DOCKERHUB_USERNAME` : namespace Docker Hub ;
   - secret `DOCKERHUB_TOKEN` : le token créé à l'étape 1.
3. GitHub → *Settings* → *Rules* : protéger `main` (PR obligatoire, checks
   `CI` requis, pas de force-push).

Les runners `ubuntu-24.04-arm` utilisés pour l'image arm64 sont gratuits pour
les dépôts **publics**. Si le dépôt devient privé, il faut repasser par
l'émulation QEMU.

## Données

L'application exploite le **BRFSS 2024** du CDC (enquête sur les comportements
de santé, 457 670 adultes), sous l'angle de l'accès aux soins. Les
microdonnées sont stockées dans un Parquet réduit (`data/`) et interrogées en
lecture seule avec DuckDB (`brfss/store.py`). Voir
[`data/README.md`](data/README.md) pour la source, la licence et la
régénération des données.
