# Deploy (SRS §15)

Target: VPS Ubuntu 22.04/24.04, 2 vCPU, RAM >= 4 GB. Paths below assume `/opt/asisten-spt`.

## 1. Backend
```bash
sudo apt install python3.12 python3.12-venv nginx certbot python3-certbot-nginx sqlite3
cd /opt/asisten-spt/backend && python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && chmod 600 .env     # fill LLM_MODEL, LLM_API_KEY, ADMIN_TOKEN, CORS_ORIGINS, final TOP_K / CHROMA_COLLECTION / SCORE_THRESHOLD
python scripts/seed.py                      # no --allow-todo in production
cd .. && python -m indexing.build_index --size 800     # uses the first run to download the embedding model (HF cache)
sudo cp deploy/asisten-spt.service /etc/systemd/system/ && sudo systemctl enable --now asisten-spt
curl http://127.0.0.1:8000/api/health
```
`CORS_ORIGINS` must be the public https origin. `ADMIN_TOKEN` empty = admin endpoint closed.

## 2. Frontend
```bash
cd frontend && npm ci && npm run build
sudo mkdir -p /var/www/asisten-spt && sudo cp -R dist /var/www/asisten-spt/
```

## 3. Nginx + HTTPS
```bash
sudo cp deploy/nginx.conf /etc/nginx/sites-available/asisten-spt   # set server_name first
sudo ln -s /etc/nginx/sites-available/asisten-spt /etc/nginx/sites-enabled/ && sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d <domain>
```

## 4. Backup
`crontab -e` -> `0 2 * * * /opt/asisten-spt/deploy/backup.sh`

## 5. Verification checklist (after deploy)
| Item | How |
|---|---|
| NF-06 uptime | monitor `https://<domain>/api/health` during the questionnaire |
| NF-07 admin token | `curl -i https://<domain>/api/admin/report` -> 401; with `X-Admin-Token` -> 200 |
| NF-07 rate limit | 21 quick `POST /api/chat` from one IP -> the 21st returns 429 |
| NF-07 HTTPS/headers | `curl -I https://<domain>/` shows `X-Content-Type-Options` and `Referrer-Policy` |
| BB-10 LLM timeout | set a wrong `LLM_API_KEY`, ask a question -> 503 `LLM_UNAVAILABLE`, restore the key |
| BB-11 reindex | add a document + `sumber.csv` row, rerun `build_index`, ask a question that quotes it |
| BB-12 phone | browser DevTools at 360 px, no horizontal scroll |

## STB / low-RAM host (Armbian 1 GB RAM, aaPanel Nginx, existing Cloudflare Tunnel)
The e5 model does not fit in 1 GB, so the STB embeds questions remotely with the same model (`EMBED_BACKEND=hf`):
either an own free HF Space (`deploy/hf-space/`, set `EMBED_URL`) or the paid HF Inference API (`EMBED_URL` empty).
The Chroma index is built on a bigger machine and copied. No torch on the STB.

1. HF Space (free): huggingface.co -> New Space, SDK Gradio (Docker Spaces are paid), CPU basic, Private; upload the 3 files in
   `deploy/hf-space/`; wait for "Running". `EMBED_URL=https://<user>-<space>.hf.space/gradio_api/call/embed`.
2. On the Mac (repo root):
   ```bash
   cd frontend && npm run build && cd ..
   rsync -av --exclude .venv --exclude node_modules --exclude __pycache__ --exclude 'data/sumber' --exclude '.env*' --exclude 'storage/app.db' --exclude 'storage/*.log' --exclude backups ./ root@<stb-ip>:/opt/asisten-spt/
   ```
3. On the STB: create `/opt/asisten-spt/backend/.env` from `.env.example` (`EMBED_BACKEND=hf`, `HF_TOKEN`,
   `EMBED_URL`, LLM keys, `CORS_ORIGINS=https://<host>`, final `TOP_K` / `CHROMA_COLLECTION` / `SCORE_THRESHOLD`), then
   `bash /opt/asisten-spt/deploy/stb_setup.sh <host>`. It adds a local-only site on 127.0.0.1:8088 to aaPanel Nginx
   (other sites untouched), the API as a systemd service, and `<host>` to the existing tunnel (config backup kept).
   `<host>` must be in a domain whose DNS is on Cloudflare.

### Frontend on cPanel, API on the STB (optional)
DNS stays on Cloudflare. Use single-level hostnames (Cloudflare free SSL does not cover `a.b.domain`).
1. API: `bash deploy/stb_setup.sh spt-api.<domain>`, with `CORS_ORIGINS=https://spt.<domain>` in `backend/.env`.
2. Frontend: `cd frontend && VITE_API_URL=https://spt-api.<domain> npm run build`, then upload the contents of
   `dist/` (including `.htaccess`) to the subdomain's document root in cPanel File Manager.
3. Cloudflare DNS: `spt` A record -> the cPanel server IP (cPanel -> General Information -> Shared IP), and add
   `spt.<domain>` in cPanel (Domains / Subdomains) so the server answers for it and can issue SSL (AutoSSL).

## Login admin (F-11)
- Buka `https://domain-lu/admin`, masuk dengan kata sandi = nilai `ADMIN_TOKEN` di `.env` server. Halaman ini tidak ditautkan di menu publik.
- Pakai `ADMIN_TOKEN` yang panjang dan acak (misalnya `openssl rand -hex 24`). Batas login 5 percobaan per menit per IP, tetapi kata sandi lemah tetap berbahaya.
- Mengganti `ADMIN_TOKEN` lalu me-restart layanan membatalkan semua sesi admin yang masih aktif.
- Tambahan ke checklist: salah sandi dan `ADMIN_TOKEN` kosong → 401; sesi 8 jam; percobaan login ke-6 dalam semenit → 429.
