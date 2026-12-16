#!/usr/bin/env bash
# Creates .env with strong random secrets, then starts Postiz.
# Usage: ./setup.sh your.domain.com
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  domain="${1:-}"
  if [ -z "$domain" ]; then
    read -rp "Domain for Postiz (e.g. postiz.krasa.pk): " domain
  fi
  rand() { openssl rand -hex "$1"; }
  sed -e "s|^POSTIZ_DOMAIN=.*|POSTIZ_DOMAIN=${domain}|" \
      -e "s|^JWT_SECRET=.*|JWT_SECRET=$(rand 32)|" \
      -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(rand 16)|" \
      -e "s|^TEMPORAL_DB_PASSWORD=.*|TEMPORAL_DB_PASSWORD=$(rand 16)|" \
      .env.example > .env
  chmod 600 .env
  echo "Created .env – add your Instagram app id/secret to it, then run: docker compose up -d"
else
  echo ".env already exists – leaving it alone."
fi

docker compose pull
docker compose up -d
echo
echo "Postiz is starting. In 1-2 minutes open: https://$(grep ^POSTIZ_DOMAIN= .env | cut -d= -f2)"
