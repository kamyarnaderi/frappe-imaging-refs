#!/usr/bin/env bash
# Run only against new containers. No host ports, named volumes or site credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
net="imagerefs-$(date +%s)-$$"
db="$net-db"
cache="$net-cache"
runner="$net-runner"
cleanup() {
  docker rm -fv "$runner" "$cache" "$db" >/dev/null 2>&1 || true
  docker network rm "$net" >/dev/null || true
}
docker network create "$net" >/dev/null
trap cleanup EXIT
password=$(openssl rand -hex 20)
docker run -d --name "$db" --network "$net" --network-alias db \
  -e MARIADB_ROOT_PASSWORD="$password" mariadb:11.8 \
  --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci \
  --skip-character-set-client-handshake --innodb-snapshot-isolation=OFF >/dev/null
docker run -d --name "$cache" --network "$net" --network-alias cache redis:7-alpine >/dev/null
docker pull frappe/erpnext:v16.64.1
for _ in {1..60}; do
  if docker exec "$db" healthcheck.sh --connect --innodb_initialized; then break; fi
  sleep 2
done
docker exec "$db" healthcheck.sh --connect --innodb_initialized
docker run --name "$runner" --network "$net" --env SITE_PASS="$password" \
  -v "$PWD/imaging_refs:/opt/synthetic/imaging_refs:ro" \
  -v "$PWD/integration/site_test.py:/opt/synthetic/site_test.py:ro" \
  --entrypoint bash frappe/erpnext:v16.64.1 -ec '
    cd /home/frappe/frappe-bench
    export PYTHONPATH="/opt/synthetic:${PYTHONPATH:-}"
    ls -1 apps > sites/apps.txt
    bench set-config -g db_host db
    bench set-config -g redis_cache redis://cache:6379/0
    bench set-config -g redis_queue redis://cache:6379/1
    bench set-config -g redis_socketio redis://cache:6379/2
    bench new-site synthetic.localhost --db-root-password "$SITE_PASS" \
      --admin-password "$SITE_PASS" --mariadb-user-host-login-scope="%"
    echo imaging_refs >> sites/apps.txt
    bench --site synthetic.localhost install-app imaging_refs
    cd sites
    ../env/bin/python /opt/synthetic/site_test.py
  '
