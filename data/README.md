# Données

## Source

**Behavioral Risk Factor Surveillance System (BRFSS) 2024**, Centers for
Disease Control and Prevention (CDC) :
<https://www.cdc.gov/brfss/annual_data/annual_2024.html>

Données du gouvernement fédéral américain, dans le domaine public. La source
est citée dans l'application.

| Fichier | Versionné | Contenu |
|---|---|---|
| `LLCP2024.XPT` | non (1,09 Go, ignoré par git et Docker) | Fichier brut du CDC (SAS XPORT), 457 670 répondants, 301 variables |
| `brfss2024_acces.parquet` | oui (≈ 6 Mo) | Extrait recodé : plan de sondage, 14 dimensions, 10 indicateurs d'accès aux soins |
| `docs/Overview_2024-508.pdf` | oui | Présentation méthodologique de l'enquête (CDC) |

Le codebook officiel 2024, qui détaille chaque code, est disponible sur la
page du CDC ci-dessus (« Codebook »). Le référentiel `brfss/variables.py`
reprend les codes utilisés et indique comment chaque variable est recodée.

## Régénérer le Parquet

1. Télécharger le fichier « 2024 BRFSS Data (SAS Transport Format) » sur la
   page du CDC et extraire `LLCP2024.XPT` dans `data/`.
2. Lancer :

   ```sh
   uv sync
   uv run --env-file .env python manage.py prepare_brfss data/LLCP2024.XPT
   ```

Les tests `brfss/tests/test_data.py` vérifient que le Parquet reproduit
exactement des estimations publiées par le CDC (au centième de point et à
l'effectif près).

## Règles d'usage

- Toujours pondérer par `poids` (`_LLCPWT`).
- Les non-réponses (refus, « ne sait pas », non posé) sont des valeurs
  manquantes, exclues du dénominateur.
- `strate` et `psu` servent au calcul des intervalles de confiance selon le plan
  de sondage (niveau 3).
