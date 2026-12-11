#!/usr/bin/env bash
# Install on an Armbian STB that already runs aaPanel Nginx + a Cloudflare Tunnel. Run as root after copying the
# repo to /opt/asisten-spt. Re-runnable. Usage: bash stb_setup.sh spt.rizaldy.my.id
set -euo pipefail
HOST="${1:?hostname publik, mis. spt.rizaldy.my.id}"
APP=/opt/asisten-spt
WEB=/www/wwwroot/asisten-spt
VHOST=/www/server/panel/vhost/nginx
NGINX=/www/server/nginx/sbin/nginx
CF=/etc/cloudflared/config.yml

[ -d "$VHOST" ] && [ -x "$NGINX" ] || { echo "Nginx aaPanel tidak ditemukan di $VHOST / $NGINX"; exit 1; }
apt-get update -qq && apt-get install -y python3-venv sqlite3 curl >/dev/null
id asisten >/dev/null 2>&1 || useradd --system --home "$APP" --shell /usr/sbin/nologin asisten

# 1. API (127.0.0.1:8000)
cd "$APP/backend"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r ../deploy/requirements-stb.txt
[ -f .env ] || { cp .env.example .env; chmod 600 .env; }
for k in EMBED_BACKEND=hf HF_TOKEN=. LLM_API_KEY=. LLM_MODEL=.; do
  grep -q "^${k}" .env || { echo "Isi backend/.env dulu (EMBED_BACKEND=hf, HF_TOKEN, EMBED_URL, LLM_*, CORS_ORIGINS=https://$HOST, konfigurasi final)."; exit 1; }
done
.venv/bin/python scripts/seed.py
chown -R asisten: "$APP/storage"
chown asisten: .env && chmod 600 .env  # the service runs as asisten; a root-owned 600 .env crash-loops it
cp ../deploy/asisten-spt.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable -q asisten-spt && systemctl restart asisten-spt

# 2. Frontend via the existing aaPanel Nginx, local port 8088 only (no change to other sites)
mkdir -p "$WEB" && rm -rf "${WEB:?}"/* && cp -R "$APP/frontend/dist/." "$WEB/"
cp ../deploy/nginx-stb.conf "$VHOST/asisten-spt.conf"
"$NGINX" -t && "$NGINX" -s reload

# 3. Public hostname on the existing tunnel (rule inserted before the 404 catch-all; backup kept)
if ! grep -q "hostname: $HOST" "$CF"; then
  cp "$CF" "$CF.bak.$(date +%s)"
  python3 - "$CF" "$HOST" <<'PY'
import sys
p, host = sys.argv[1], sys.argv[2]
t = open(p).read()
rule = f"  - hostname: {host}\n    service: http://localhost:8088\n"
i = t.index("  - service: http_status:404")
open(p, "w").write(t[:i] + rule + t[i:])
PY
  cloudflared tunnel route dns "$(awk '/^tunnel:/{print $2}' "$CF")" "$HOST" || echo "Tambah CNAME $HOST manual di Cloudflare DNS jika perintah ini gagal."
  systemctl restart cloudflared
fi

for i in $(seq 1 30); do curl -fsS http://127.0.0.1:8088/api/health && echo && echo "OK: https://$HOST" && exit 0; sleep 2; done
echo "API belum sehat; cek: journalctl -u asisten-spt -n 50"; exit 1
