#!/usr/bin/env bash
# deploy/scripts/deploy.sh
# =========================
# Run manually on VPS when needed (CI/CD calls this automatically).
# Pulls latest GHCR images and does a rolling restart.
#
# Usage: bash /root/bah/deploy/scripts/deploy.sh

set -euo pipefail

DEPLOY_DIR="/root/bah"
COMPOSE="docker compose -f $DEPLOY_DIR/docker-compose.prod.yml"
GHCR_USER="junglicode"    # ← your GitHub username (lowercase)

RED='\033[0;31m'; GREEN='\033[0;32m'; CYAN='\033[0;36m'; NC='\033[0m'
info() { echo -e "${CYAN}[DEPLOY $(date '+%H:%M:%S')]${NC} $*"; }
ok()   { echo -e "${GREEN}[OK]${NC}    $*"; }
die()  { echo -e "${RED}[ERR]${NC}   $*"; exit 1; }

cd "$DEPLOY_DIR" || die "Deploy dir $DEPLOY_DIR not found"
[[ -f .env ]] || die ".env missing — copy .env.production to .env and fill secrets"

# ── 1. Pull latest code (nginx configs, scripts) ───────────────────────────
info "Pulling latest code..."
git fetch origin main && git reset --hard origin/main
ok "Code updated → $(git log -1 --oneline)"

# ── 2. Pull pre-built images from GHCR ────────────────────────────────────
info "Pulling images from GHCR..."
$COMPOSE pull api worker frontend
ok "Images pulled"

# ── 3. Ensure infra services are up ───────────────────────────────────────
info "Starting postgres + redis..."
$COMPOSE up -d postgres redis
sleep 5

# ── 4. Rolling restart of app services ────────────────────────────────────
info "Restarting app services..."
$COMPOSE up -d --remove-orphans
ok "All services started"

# ── 5. Health check ────────────────────────────────────────────────────────
info "Waiting for API to be healthy..."
for i in {1..20}; do
  if curl -sf http://127.0.0.1:8001/health &>/dev/null; then
    ok "API is healthy ✅"
    break
  fi
  [[ $i -eq 20 ]] && die "API unhealthy after 60s — run: docker compose -f $DEPLOY_DIR/docker-compose.prod.yml logs api"
  sleep 3
done

# ── 6. Prune old images ────────────────────────────────────────────────────
docker image prune -f
ok "Old images pruned"

# ── Summary ────────────────────────────────────────────────────────────────
echo ""
ok "=== Deploy complete ==="
$COMPOSE ps
echo ""
echo "  🌐  https://bah2026.sunhacks.in"
echo "  📖  https://bah2026.sunhacks.in/docs"
echo "  📋  Logs: docker compose -f $DEPLOY_DIR/docker-compose.prod.yml logs -f api"
