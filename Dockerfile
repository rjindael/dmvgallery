# syntax=docker/dockerfile:1

FROM docker.io/oven/bun:1.3-alpine AS assets
WORKDIR /build
COPY package.json bun.lock ./
RUN bun install --frozen-lockfile
COPY vite.config.js ./
COPY srv/ui ./srv/ui
COPY app/ui ./app/ui
RUN bun run build

FROM docker.io/library/python:3.13-slim AS app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv/app

RUN useradd --create-home --uid 1000 circus
COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY --chown=circus:circus . .
COPY --from=assets --chown=circus:circus /build/app/static/build ./app/static/build
RUN chmod +x docker/entrypoint.sh && mkdir -p storage && chown circus:circus storage

USER circus
EXPOSE 8000
ENTRYPOINT ["docker/entrypoint.sh"]
CMD ["web"]
