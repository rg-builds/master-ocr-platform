# Deploying MasterOCR on a single VM

Architecture: one Ubuntu VM runs three containers via Docker Compose — `backend`
(FastAPI), `frontend` (Next.js), and `nginx` (reverse proxy on port 80, the only
port exposed to the internet). nginx serves the frontend and forwards API paths
to the backend on the same origin, so the browser only ever talks to one host.

Tested locally end-to-end (`docker compose up`) before writing this guide:
frontend, backend, and nginx routing all confirmed working, including a live
extraction call through the full stack.

## 1. Provision a VM

Any Ubuntu 22.04/24.04 VM works — EC2, Lightsail, DigitalOcean Droplet, etc.
A `t3.small` / 2 GB RAM is enough; the backend does light image processing, not
heavy compute (the actual OCR runs on Bedrock).

Open inbound:
- **22** (SSH) from your IP
- **80** (HTTP) from anywhere
- **443** (HTTPS) from anywhere, once you add TLS (see step 6)

If you're on AWS: since the backend already calls Bedrock, attach an **IAM
instance role** with `bedrock:InvokeModel` permission instead of putting
`AWS_BEARER_TOKEN_BEDROCK` on the box — the app already prefers the default AWS
credential chain when no bearer token is set (see `.env.example`). That way no
long-lived secret ever lands on the instance.

## 2. Install Docker

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
```

Log out and back in (or `newgrp docker`) so your shell picks up the group change.

## 3. Get the code onto the VM

```bash
git clone <your-repo-url> master-ocr-platform
cd master-ocr-platform
```

(Or `scp` the directory over if it's not pushed anywhere yet.)

## 4. Configure production environment

```bash
cp .env.example .env
```

Edit `.env` and set, at minimum:

```bash
# Vision model (OpenAI by default; see "Vision model provider" below).
OPENAI_API_KEY=<your OpenAI project key>

# Required in production — without this the API generates a random key on
# every restart and only logs it once.
MASTER_OCR_API_KEYS=<generate a real key, e.g. `openssl rand -hex 24`>

# Same-origin in prod, so this is just your public host(s).
MASTER_OCR_CORS_ORIGINS=https://your-domain
```

## 5. Build and start

```bash
docker compose up -d --build
docker compose ps
curl http://localhost/health
```

You should see `{"status":"ok",...}`. Visit `http://<vm-ip>/` in a browser to
confirm the frontend loads, and `http://<vm-ip>/examples` to confirm the
example gallery renders (it fetches from the backend server-side, via the
`API_INTERNAL_BASE_URL` wired up in `docker-compose.yml`).

## 6. Put a domain + HTTPS in front (recommended)

The live site uses a free DuckDNS name, `accountimate.duckdns.org`. Any domain
works: point its DNS `A` record at the VM's IP (an Elastic IP on AWS, so it
never changes) and open port 443.

How it fits together:
- `docker-compose.tls.yml` is a server-only override. It swaps nginx onto
  `deploy/nginx-tls.conf` (HTTPS on 443; port 80 redirects to
  `https://$SITE_DOMAIN` and answers Let's Encrypt challenges) and mounts
  `/etc/letsencrypt` and `/var/www/certbot` from the host.
- certbot runs on the host (Ubuntu's package), in webroot mode, with
  `--cert-name masterocr` so the certificate path doesn't depend on the domain.
  Its systemd timer renews automatically; `deploy/certbot-reload-nginx.sh`
  reloads nginx afterwards.
- Routing lives in `deploy/nginx-routes.conf`, shared by both configs.

First-time setup on the VM:

```bash
sudo apt-get install -y certbot
sudo mkdir -p /var/www/certbot

# In .env:
#   COMPOSE_FILE=docker-compose.yml:docker-compose.tls.yml
#   SITE_DOMAIN=your.domain
#   NEXT_PUBLIC_SITE_URL=https://your.domain
#   MASTER_OCR_CORS_ORIGINS=https://your.domain

# nginx won't start on 443 without a certificate, so start it on a throwaway
# self-signed one, get the real one through the webroot, then reload.
sudo mkdir -p /etc/letsencrypt/live/masterocr
sudo openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=bootstrap \
  -keyout /etc/letsencrypt/live/masterocr/privkey.pem \
  -out /etc/letsencrypt/live/masterocr/fullchain.pem
docker compose up -d --build --force-recreate nginx
sudo rm -rf /etc/letsencrypt/live/masterocr
sudo certbot certonly --webroot -w /var/www/certbot -d your.domain \
  --cert-name masterocr --register-unsafely-without-email --agree-tos -n
docker compose exec nginx nginx -s reload

# Reload nginx after every renewal, then check renewal works.
sudo install -m 755 deploy/certbot-reload-nginx.sh /etc/letsencrypt/renewal-hooks/deploy/
sudo certbot renew --dry-run
```

To move to a new domain later: point its DNS at the VM, change `SITE_DOMAIN`,
`NEXT_PUBLIC_SITE_URL` and `MASTER_OCR_CORS_ORIGINS` in `.env`, run the
`certbot certonly` line again with the new `-d` (add `--expand` to keep the old
name too), and `docker compose up -d --build --force-recreate`.

## 7. Day-2 operations

```bash
# logs
docker compose logs -f backend
docker compose logs -f nginx

# redeploy after a code change
git pull
docker compose up -d --build

# restart without rebuilding
docker compose restart

# stop everything
docker compose down
```

## Known gotchas already fixed in this repo

- `.dockerignore` used to exclude `examples/`, but `routes/examples_routes.py`
  imports `examples.gallery` at runtime — the backend container would crash on
  startup. Fixed by removing `examples` from `.dockerignore`.
- `/demo` and `/examples` are served by **both** the backend (JSON) and the
  frontend (a page) at the exact same path. `deploy/nginx.conf` disambiguates
  by the `Accept` header — see the comment there.
- The example gallery page (`frontend/src/app/examples/page.tsx`) fetches data
  server-side, inside the Next.js container, where a same-origin relative URL
  can't resolve (there's no browser to be "same origin" against). Fixed via
  `API_INTERNAL_BASE_URL=http://backend:8000`, set in `docker-compose.yml` and
  read by `frontend/src/lib/api.ts` only for server-side fetches.

## Vision model provider

The backend calls OpenAI (`gpt-6-luna`) by default; set `OPENAI_API_KEY` in
`.env`. Use a dedicated OpenAI project key with a monthly spend limit, since the
public demo endpoint spends from it (it is rate limited per client address).

To go back to Bedrock, set `MASTER_OCR_PROVIDER=bedrock` (and optionally
`MASTER_OCR_MODEL`); the IAM instance role described in step 1 then supplies the
credentials. A new AWS account may have Bedrock quotas of 0, which shows up as
`ValidationException: Operation not allowed` until AWS raises them.
