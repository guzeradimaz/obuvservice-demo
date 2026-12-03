#!/usr/bin/env bash
# Deploys public/ to https://guzerchuk.site/demo/obuvservice/
# Uses the shared ../deploy.sh when this repo sits inside ~/Desktop/lead-demos.
set -euo pipefail
cd "$(dirname "$0")"
[[ -x ../deploy.sh ]] && exec ../deploy.sh obuvservice "$@"
rsync -az --delete --exclude '.DS_Store' --exclude '_m.html' public/ root@217.77.1.166:/var/www/lead-demos/obuvservice/
ssh root@217.77.1.166 'chown -R www-data:www-data /var/www/lead-demos/obuvservice'
echo "Deployed: https://guzerchuk.site/demo/obuvservice/"
