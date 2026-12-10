#!/bin/sh
set -eu

# Sans DJANGO_SECRET_KEY fournie, on génère une clé éphémère : l'image reste
# lançable d'un simple `docker run`, au prix de l'invalidation des sessions à
# chaque redémarrage. La clé est générée ici (et non dans settings.py) pour
# être partagée par tous les workers gunicorn.
if [ -z "${DJANGO_SECRET_KEY:-}" ]; then
    echo "AVERTISSEMENT : DJANGO_SECRET_KEY absente, une clé éphémère est générée." >&2
    DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
    export DJANGO_SECRET_KEY
fi

exec "$@"
