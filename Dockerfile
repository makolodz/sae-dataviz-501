# syntax=docker/dockerfile:1

# Les images de base sont épinglées par digest (builds reproductibles) ;
# Dependabot propose chaque semaine leur mise à jour.
# Les deux étapes DOIVENT utiliser la même image Python : le virtualenv
# construit dans « builder » pointe vers l'interpréteur de cette image.

# ---------------------------------------------------------------------------
# Étape 1 : dépendances, fichiers statiques et base SQLite
# ---------------------------------------------------------------------------
FROM ghcr.io/astral-sh/uv:0.13.14@sha256:c27ad011934a5ce853963fef628d402706dac38f6621bf9ccdae416e8fb225e8 AS uv

FROM python:3.14-slim@sha256:38252129834048ebaf378a26f982717f92dc6328708291e8638eb3d9c5940e58 AS builder

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /app

# Dépendances seules d'abord : cette couche reste en cache tant que
# pyproject.toml et uv.lock ne changent pas.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-default-groups --no-install-project

COPY . .

# La clé ci-dessous ne sert qu'au build et n'est pas conservée dans l'image finale.
# La base SQLite (tables internes de Django) est créée ici puis livrée en lecture
# seule. Les données BRFSS sont le Parquet versionné dans data/, lu par DuckDB.
RUN export DJANGO_SECRET_KEY=build-only-not-used-at-runtime \
    && /app/.venv/bin/python manage.py collectstatic --noinput \
    && /app/.venv/bin/python manage.py migrate --noinput \
    && chmod 0755 docker/entrypoint.sh

# ---------------------------------------------------------------------------
# Étape 2 : image d'exécution
# ---------------------------------------------------------------------------
FROM python:3.14-slim@sha256:38252129834048ebaf378a26f982717f92dc6328708291e8638eb3d9c5940e58 AS runtime

ENV PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DB_PATH=/app/db.sqlite3

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app

# Fichiers possédés par root : l'utilisateur « app » peut les lire mais pas
# les modifier (code, statiques et base SQLite en lecture seule).
COPY --from=builder /app /app

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/healthz', timeout=4).status == 200 else 1)"]

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "2", \
     "--worker-tmp-dir", "/dev/shm", \
     "--no-control-socket", \
     "--access-logfile", "-"]
