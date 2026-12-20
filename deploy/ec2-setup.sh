#!/usr/bin/env bash
# First deployment on a fresh Ubuntu EC2 instance. Run it on the instance:
#   curl -fsSL https://raw.githubusercontent.com/yaan-a/nslkdd-intrusion-detection/main/deploy/ec2-setup.sh | bash
# Safe to run again: it updates the code and keeps the existing .env and data.
set -euo pipefail

REPO=https://github.com/yaan-a/nslkdd-intrusion-detection.git
BRANCH="${BRANCH:-main}"
APP="$HOME/nslkdd-intrusion-detection"

# In a function, so bash reads the whole script before running it.
main() {

export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a
echo "== Docker Engine and the Compose plugin"
sudo -E apt-get update -qq
sudo -E apt-get install -y -qq docker.io docker-compose-v2 docker-buildx git curl openssl
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"

if ! swapon --show | grep -q /swapfile; then
  echo "== 3 GB swap (the Angular build needs more memory than a micro instance has)"
  sudo fallocate -l 3G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile >/dev/null
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

echo "== Application code ($BRANCH)"
if [ -d "$APP/.git" ]; then
  git -C "$APP" fetch --depth 1 origin "$BRANCH"
  git -C "$APP" checkout -q -f -B "$BRANCH" FETCH_HEAD
else
  git clone --depth 1 --branch "$BRANCH" "$REPO" "$APP"
fi
cd "$APP"

if [ ! -f .env ]; then
  echo "== .env with a random database password"
  # The site uses port 80. The PHP port stays on localhost: nginx forwards /api to it.
  sed -e "s/^DB_PASSWORD=.*/DB_PASSWORD=$(openssl rand -hex 24)/" \
      -e 's/^FRONTEND_PORT=.*/FRONTEND_PORT=80/' \
      -e 's/^BACKEND_PORT=.*/BACKEND_PORT=127.0.0.1:8080/' .env.example > .env
  chmod 600 .env
fi

echo "== Build and start"
start=$(date +%s)
# One image at a time keeps memory use low.
for service in ml-service backend-php frontend; do sudo docker compose build "$service"; done
sudo docker compose up -d --wait --wait-timeout 600
echo "Deployed in $(( $(date +%s) - start )) s"
sudo docker compose ps
bash scripts/smoke_test.sh http://localhost

}

main
