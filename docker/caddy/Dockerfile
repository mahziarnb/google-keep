# Production proxy image (P1-T12, ADR-001): Caddy with the built frontend
# inside, so Production has no web container and nothing is mounted.
# Built from the repository root:
#   docker build -f docker/caddy/Dockerfile .
# Dockerfile.dockerignore next to this file limits the context to frontend/
# and docker/caddy/.

# --- Build stage: type check and build the Vue app ---
FROM node:22.23.5-bookworm-slim AS build

WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund --loglevel=error

COPY frontend/ ./
# vue-tsc --noEmit, then vite build into dist/.
RUN npm run build

# --- Runtime stage: Caddy serves dist/ and proxies /api ---
FROM caddy:2.11.9-alpine

COPY docker/caddy/snippets.caddy /etc/caddy/snippets.caddy
# The image's default command runs /etc/caddy/Caddyfile.
COPY docker/caddy/Caddyfile.prod /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
