# SAES Public Multi-User Web Production Deployment

This deployment profile runs SAES as a single-origin, anonymous multi-user web service behind Nginx using [`docker-compose.web.yml`](../../docker-compose.web.yml), **without modifying** local development, Desktop (Tauri v2), PyPI, or the standard [`docker-compose.yml`](../../docker-compose.yml) workflow.

## Architecture

- **Single origin via Nginx (`web`)**:
  - `/` serves the static `saes-ui` SPA built with `VITE_SAES_API_URL=/api` and `VITE_SAES_AI_URL=/ai`.
  - `/api/*` reverse-proxies to `saes:8060` (not exposed directly to the host).
  - `/ai/*` reverse-proxies to `saes-ai:8070` with unbuffered NDJSON streaming (`proxy_buffering off`), or returns a clean disabled capability payload when the `ai` profile is omitted.
- **Anonymous session isolation (`SAES_MULTIUSER_MODE=true`)**:
  - On first API request, `saes` (or `saes-ai`) mints an `HttpOnly; SameSite=Lax` cookie (`saes_session`) containing an HMAC-SHA256 signed UUIDv4 shared by both backends via `SAES_SESSION_SECRET`.
  - Built-in benchmark datasets shipped inside `saes` are exposed as shared **read-only** datasets (`readonly: true`).
  - Uploaded datasets and Pareto front studies are isolated per session under `/data/datasets/sessions/<uuid4>/` and purged automatically after `SAES_SESSION_TTL_HOURS` of inactivity.

---

## Quickstart

### 1. Create `.env.web`

```bash
cp deploy/web/.env.web.example .env.web
```

Generate and set a strong `SAES_SESSION_SECRET`:

```bash
openssl rand -hex 32
```

When deploying behind HTTPS (Cloudflare, Traefik, Caddy, ALB, or host Nginx with TLS), set:

```env
SAES_COOKIE_SECURE=true
SAES_CORS_ORIGINS=https://saes.yourdomain.org
```

### 2. Variant A — Without Chatbot (Core Workbench Only)

No LLM credentials or `saes-ai` container are required. Nginx serves a clean disabled capability status on `/ai/api/v1/chat/status`, so `saes-ui` hides the assistant drawer and triggers with zero console errors:

```bash
docker compose -f docker-compose.web.yml --env-file .env.web up -d --build
# or: make docker-web-up
```

### 3. Variant B — With Managed Server-Configured Chatbot

Configure the provider, model, and corresponding secret in `.env.web` (example using OpenAI):

```env
SAES_AI_PROVIDER=openai
SAES_AI_MODEL=gpt-4o-mini
OPENAI_API_KEY=sk-...
```

*(Supported `SAES_AI_PROVIDER` values: `openai`, `anthropic`, `gemini`, `local`.)*

Start the stack with the `ai` profile:

```bash
docker compose -f docker-compose.web.yml --env-file .env.web --profile ai up -d --build
# or: make docker-web-ai-up
```

In managed web mode:
- Users cannot override `provider`, `model`, `base_url`, or `api_key`, and local-machine endpoints (`/ollama/start`, `/ollama/pull`, `/probe`) are disabled (`403`).
- `saes-ui` displays the assistant drawer cleanly and hides API-key / provider configuration controls.
- If `saes-ai` is started with `--profile ai` **without** LLM credentials (or with `SAES_AI_ENABLED=false`), it starts cleanly without failing, reports `enabled: false` on `/ai/api/v1/chat/status`, rejects `/ai/api/v1/chat*` with `503`, and `saes-ui` hides the chatbot.

### Stop the stack

```bash
docker compose -f docker-compose.web.yml --profile ai down
# or: make docker-web-down
```

---

## Environment Variables Reference

| Variable | Default | Scope | Description |
|---|---|---|---|
| `SAES_SESSION_SECRET` | *(required)* | `saes`, `saes-ai` | Shared HMAC-SHA256 signing secret for `saes_session` cookies |
| `SAES_WEB_PORT` | `8080` | `web` | Host HTTP port mapped to Nginx `:80` |
| `SAES_COOKIE_SECURE` | `false` | `saes`, `saes-ai` | Set `true` when served over HTTPS |
| `SAES_COOKIE_SAMESITE` | `lax` | `saes`, `saes-ai` | Cookie `SameSite` attribute (`lax`, `strict`, `none`) |
| `SAES_MAX_UPLOAD_MB` | `20` | `saes`, `saes-ai` | Max uploaded CSV/body size in MB (`413` on overflow) |
| `SAES_MAX_DATASETS_PER_SESSION` | `20` | `saes`, `saes-ai` | Max user datasets stored per anonymous session |
| `SAES_SESSION_TTL_HOURS` | `24` | `saes` | Inactivity TTL before automatic session directory cleanup |
| `SAES_CLEANUP_INTERVAL_MINUTES` | `30` | `saes` | Background cleanup sweep interval |
| `SAES_NGINX_MAX_BODY_SIZE` | `22m` | `web` | Nginx `client_max_body_size` (keep slightly above `SAES_MAX_UPLOAD_MB`) |
| `SAES_NGINX_READ_TIMEOUT` | `180s` | `web` | Nginx proxy read/send timeout for heavy statistical runs |
| `SAES_NGINX_API_RATE` | `30r/s` | `web` | Per-IP Nginx rate limit for `/api/` |
| `SAES_NGINX_AI_RATE` | `5r/s` | `web` | Per-IP Nginx rate limit for `/ai/` |
| `SAES_RATE_LIMIT_RPM` | `120` | `saes` | Application-level per-IP requests/min limit (`0` disables) |
| `SAES_AI_RATE_LIMIT_RPM` | `30` | `saes-ai` | Application-level per-IP requests/min limit for AI endpoints |
| `SAES_WORKERS` | `2` | `saes` | Uvicorn worker processes for `saes` |
| `SAES_AI_WORKERS` | `1` | `saes-ai` | Uvicorn worker processes for `saes-ai` |
| `SAES_BLAS_THREADS` | `1` | `saes`, `saes-ai` | Caps `OMP`/`OPENBLAS`/`MKL`/`NUMEXPR` threads per worker to avoid CPU contention |
| `SAES_CPU_LIMIT` / `SAES_MEM_LIMIT` | `2.0` / `2G` | `saes` | Container CPU and RAM limits |
| `SAES_AI_CPU_LIMIT` / `SAES_AI_MEM_LIMIT` | `1.0` / `1G` | `saes-ai` | Container CPU and RAM limits for `saes-ai` |
| `SAES_AI_ENABLED` | *(auto)* | `saes-ai` | Set `false` to force-disable chatbot even when keys exist |
| `SAES_AI_PROVIDER` | *(empty)* | `saes-ai` | Managed provider: `openai`, `anthropic`, `gemini`, or `local` |
| `SAES_AI_MODEL` | *(empty)* | `saes-ai` | Managed model identifier (e.g. `gpt-4o-mini`, `claude-sonnet-4-20250514`, `gemini-2.5-flash`) |
| `SAES_AI_BASE_URL` | *(empty)* | `saes-ai` | Optional custom endpoint for Ollama or OpenAI-compatible gateways |
