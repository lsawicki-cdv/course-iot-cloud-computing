#!/usr/bin/env bash
# Local SUPLA Cloud + SUPLA Server (supla-docker) with one demo account.
# Usage:  ./setup-supla.sh            (safe to run again)
set -euo pipefail
cd "$(dirname "$0")"

SUPLA_EMAIL="${SUPLA_EMAIL:-student@anylock.local}"
SUPLA_PASSWORD="${SUPLA_PASSWORD:-anylock123}"     # local demo only

if [ ! -d supla-docker ]; then
  git clone --depth 1 https://github.com/SUPLA/supla-docker.git
fi

if [ ! -f supla-docker/.env ]; then
  ./supla-docker/supla.sh || true          # first run only generates .env (random DB password + secret)
  sed -i 's|^SUPLA_HOST_ADDRESS=.*|SUPLA_HOST_ADDRESS=localhost|' supla-docker/.env
  sed -i 's|^MAILER_DSN=.*|MAILER_DSN=null://null|' supla-docker/.env
  echo "Created supla-docker/.env (host: localhost, ports 80/443, no e-mail)."
fi

# SUPLA's migrations fail on MariaDB 12.3 (syntax error near "= @path"), so use 11.8 LTS instead.
sed -i -e 's|^DATABASE_IMAGE=mariadb:12\.3.*|DATABASE_IMAGE=mariadb:11.8|' \
       -e 's|^DATABASE_VERSION=mariadb-12\.3.*|DATABASE_VERSION=mariadb-11.8.10|' supla-docker/.env

./supla-docker/supla.sh start

echo "Waiting for SUPLA Cloud to finish database migrations..."
# Apache starts only after the migrations succeed; a working DB connection alone is not enough.
ready=
for i in $(seq 1 60); do
  if docker exec supla-cloud pgrep -x apache2 >/dev/null 2>&1; then ready=1; break; fi
  sleep 3
done
if [ -z "$ready" ]; then
  echo "SUPLA Cloud did not start. Last log lines:" >&2
  docker logs --tail 40 supla-cloud >&2
  exit 1
fi

# supla-server gives up for good if it starts before the migrations are done, so restart it now.
docker restart supla-server >/dev/null

./supla-docker/supla.sh console supla:user:create --if-not-exists "$SUPLA_EMAIL" "$SUPLA_PASSWORD"

cat <<MSG

SUPLA is up:
  Web UI : https://localhost   (self-signed certificate: accept the browser warning)
  Login  : $SUPLA_EMAIL / $SUPLA_PASSWORD
  Server : localhost:2016 (devices, TLS) and :2015

Next: start the virtual device
  cd virtual-device && docker compose up -d --build
MSG
