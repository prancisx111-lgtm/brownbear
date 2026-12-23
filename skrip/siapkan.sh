#!/bin/bash
# Siapkan mesin baru (Ubuntu/Debian 64-bit, misalnya sandbox E2B). Aman dijalankan berulang.
# Semua alat dipasang di ~/.local tanpa sudo. Pakai: skrip/siapkan.sh
set -euo pipefail
cd "$(dirname "$0")/.."
BIN=$HOME/.local/bin
NODE=$HOME/.local/node
mkdir -p "$BIN"
export PATH="$NODE/bin:$BIN:$PATH"

MAU=$(cat .nvmrc)
if [ "$(node -v 2>/dev/null | sed -E 's/v([0-9]+).*/\1/')" != "$MAU" ]; then
  echo "> memasang Node $MAU"
  V=$(curl -fsSL "https://nodejs.org/dist/latest-v$MAU.x/SHASUMS256.txt" | grep -o "node-v[0-9.]*-linux-x64.tar.gz" | head -1)
  rm -rf "$NODE" && mkdir -p "$NODE"
  curl -fsSL "https://nodejs.org/dist/latest-v$MAU.x/$V" | tar -xz -C "$NODE" --strip-components=1
fi
if ! command -v cloudflared >/dev/null; then
  echo "> memasang cloudflared"
  curl -fsSL -o "$BIN/cloudflared" https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
  chmod +x "$BIN/cloudflared"
fi
echo "> memasang paket game"
npm ci --no-audit --no-fund
grep -qs 'brownbear-path' ~/.bashrc || echo 'export PATH="$HOME/.local/node/bin:$HOME/.local/bin:$PATH" # brownbear-path' >>~/.bashrc

echo
echo "Node        $(node -v)"
echo "cloudflared $(cloudflared --version | awk '{print $3}')"
echo "Siap. Buka terminal baru, lalu jalankan: npm run dev"
