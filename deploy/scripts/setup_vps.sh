#!/usr/bin/env bash
# deploy/scripts/setup_vps.sh
# ============================
# Run ONCE on a fresh VPS (Ubuntu 22.04) as root.
# Sets up Docker, creates /root/bah, and provisions SSL.
#
# Usage: bash setup_vps.sh

set -euo pipefail
DOMAIN="bah2026.sunhacks.in"
DEPLOY_DIR="/root/bah"
EMAIL="your@email.com"   # ← change to your email for Let's Encrypt

RED='\033[0;31m'; GREEN='\033[0;32m'; CYAN='\033[0;36m'; NC='\033[0m'
info()  { echo -e "${CYAN}[SETUP]${NC} $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
die()   { echo -e "${RED}[ERR]${NC}   $*"; exit 1; }

[[ $EUID -ne 0 ]] && die "Must be run as root"

# ── 1. System update ──────────────────────────────────────────────────────────
info "Updating system packages..."
apt-get update -qq && apt-get upgrade -y -qq
apt-get install -y -qq curl git ufw

# ── 2. Docker ─────────────────────────────────────────────────────────────────
if ! command -v docker &>/dev/null; then
  info "Installing Docker..."
  curl -fsSL https://get.docker.com | sh
  systemctl enable --now docker
  ok "Docker installed"
else
  ok "Docker already installed: $(docker --version)"
fi

# ── 3. Firewall ───────────────────────────────────────────────────────────────
info "Configuring firewall..."
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
ok "Firewall configured (SSH + 80 + 443)"

# ── 4. Deploy directory ───────────────────────────────────────────────────────
info "Creating deploy directory $DEPLOY_DIR..."
mkdir -p "$DEPLOY_DIR"
ok "Directory ready"

# ── 5. Provision SSL (first-time only) ────────────────────────────────────────
# nginx must not be running on 80 for standalone certbot
info "Provisioning SSL for $DOMAIN..."
docker run --rm \
  -p 80:80 \
  -v /root/bah/letsencrypt:/etc/letsencrypt \
  -v /root/bah/certbot-www:/var/www/certbot \
  certbot/certbot certonly \
    --standalone \
    --agree-tos \
    --no-eff-email \
    --email "$EMAIL" \
    -d "$DOMAIN" \
  && ok "SSL certificate issued for $DOMAIN" \
  || echo "⚠ SSL provisioning failed — check DNS first, then re-run"

# ── 6. SSL auto-renew cron ────────────────────────────────────────────────────
info "Adding certbot renewal cron..."
(crontab -l 2>/dev/null; echo "0 3 * * * docker compose -f $DEPLOY_DIR/docker-compose.yml run --rm certbot renew && docker compose -f $DEPLOY_DIR/docker-compose.yml exec nginx nginx -s reload") | crontab -
ok "SSL renewal cron set (daily 3am)"

echo ""
ok "=== VPS setup complete ==="
echo "  Next: push code to GitHub and let CI/CD deploy, or run:"
echo "  cd $DEPLOY_DIR && bash deploy/scripts/deploy.sh"
