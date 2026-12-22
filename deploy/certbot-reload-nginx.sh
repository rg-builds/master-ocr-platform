#!/bin/sh
# certbot deploy hook: reload nginx after a certificate renews, so it serves
# the new one. Installed into /etc/letsencrypt/renewal-hooks/deploy/ (see
# deploy/DEPLOY.md step 6). certbot runs it as root.
set -e
cd "${APP_DIR:-/home/ubuntu/master-ocr-platform}"
docker compose exec -T nginx nginx -s reload
