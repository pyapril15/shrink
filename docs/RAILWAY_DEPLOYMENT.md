# Production deployment on Railway

This deployment uses three Railway services:

- **Backend**: FastAPI API and public short-link redirects.
- **Worker**: click-stream consumer using the same backend image.
- **Frontend**: React static site served by Nginx.

The database remains in Supabase PostgreSQL; Upstash Redis REST remains the
optional cache, rate limiter, and click queue. Local Docker continues to use
SQLite. Existing local SQLite data will **not** be migrated; the Supabase
database starts with a fresh schema.

## Before deploying

1. Rotate the Supabase database password and the Upstash token previously
   shared in chat. Do not send replacement credentials in chat or commit them.
2. In Supabase, use **Connect → Direct connection** for a persistent Railway
   backend. Build `DATABASE_URL` from the value Supabase provides, replace its
   password locally, URL-encode reserved password characters, and add
   `?sslmode=require`. The application selects the psycopg 3 driver for
   `postgresql://` URLs.
3. Supabase direct connections require IPv6 unless the project has its IPv4
   add-on. If Railway cannot connect to that endpoint, use Supabase's
   **Session pooler** connection string (port 5432) instead.
4. Create an empty Railway project, then add the services below from the same
   GitHub repository and production branch. Use the same Railway environment
   for all services.

## 1. Backend service

Create a GitHub service named `Backend`:

1. Set **Root Directory** to `/backend`; Railway will use `backend/Dockerfile`.
2. Generate a public domain. This is the API, OAuth callback, and short-link
   hostname.
3. Set **Healthcheck Path** to `/readyz`.
4. Set **Pre-deploy Command** to `alembic upgrade head`. This applies Alembic
   migrations before the new backend deployment receives traffic.
5. Add these variables in the Railway service's Variables tab:

| Variable | Value |
|---|---|
| `APP_ENV` | `production` |
| `DATABASE_URL` | Supabase PostgreSQL URL with a rotated password; keep it secret |
| `DATABASE_POOL_SIZE` | `5` |
| `DATABASE_MAX_OVERFLOW` | `5` |
| `PRODUCTION_SECRET_KEY` | A new random secret of at least 32 characters |
| `BASE_URL` | `https://<backend-domain>` |
| `FRONTEND_ORIGIN` | `https://<frontend-domain>` |
| `UPSTASH_REDIS_REST_URL` | Upstash REST URL |
| `UPSTASH_REDIS_REST_TOKEN` | Rotated Upstash token; keep it secret |
| `UPSTASH_REDIS_TIMEOUT_SECONDS` | `3` |
| `RATE_LIMIT_ENABLED` | `true` |

Set `APP_ENV=production`; this selects PostgreSQL and enforces production
secrets/HTTPS URLs. The app accepts Railway's `DATABASE_URL`, while Docker
Compose can use the separate `SUPABASE_DATABASE_URL` setting so the same `.env`
can retain both local and production database choices. The Dockerfile listens
on Railway's injected `PORT`. The health check verifies database readiness;
Redis being unavailable does not make the API unhealthy.

Generate a secret locally, then paste its output directly into Railway's
Variables tab (not into source control or chat):

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## 2. Worker service

Create another GitHub service named `Worker` from the same repository:

1. Set **Root Directory** to `/backend`.
2. Set **Start Command** to `python -m app.worker`.
3. Do not generate a public domain or configure a health check.
4. Set `APP_ENV=production` and reference the backend service's values for
   `DATABASE_URL`, `PRODUCTION_SECRET_KEY`, `BASE_URL`,
   `UPSTASH_REDIS_REST_URL`, and `UPSTASH_REDIS_REST_TOKEN` (Railway variable
   references such as `${{Backend.DATABASE_URL}}` avoid maintaining duplicate
   values). The worker needs `BASE_URL` because production configuration
   validates it even though the worker does not serve HTTP.

Start with one worker replica. Keep the worker and backend on the same database
and Upstash instance. The worker polls Upstash REST because the REST API does
not support blocking stream reads.

## 3. Frontend service

Create a GitHub service named `Frontend` from the same repository:

1. Set **Root Directory** to `/frontend`; Railway will use
   `frontend/Dockerfile`.
2. Generate a public domain. This is the address to share with users.
3. Set these variables:

| Variable | Value |
|---|---|
| `VITE_API_URL` | `https://<backend-domain>` |
| `API_ORIGIN` | `https://<backend-domain>` |
| `WS_API_ORIGIN` | `wss://<backend-domain>` |

`VITE_API_URL` is used at image build time. The other two values allow the
Nginx Content Security Policy to permit API and WebSocket requests to the
backend. If the backend domain changes, update all three and redeploy Frontend.

## Optional integrations

- **GitHub OAuth:** set `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` on
  Backend. In the GitHub OAuth app, set the callback URL to
  `https://<backend-domain>/api/v1/auth/github/callback`.
- **Gemini assistant:** set `GEMINI_API_KEY` on Backend. Keep it server-side.
- **Custom domains:** point the app domain at Frontend. The short-link domain
  remains Backend unless you intentionally change the routing architecture.

## Deploy and verify

Railway's GitHub integration builds and deploys each service when its watched
source changes. Deploy Backend first so its domain exists, then configure and
deploy Frontend. Set the migration pre-deploy command before the first Backend
deployment.

After all three services are healthy:

1. Open `https://<backend-domain>/readyz`; expect HTTP 200 and `database: up`.
2. Open `https://<frontend-domain>` and register a new account. Existing
   SQLite accounts are not copied.
3. Create a short link, open it, and verify its click count and live update.
4. Test OAuth only after its callback URL and variables are configured.
5. Check Railway deployment logs and Supabase/Upstash dashboards. Set a Railway
   usage budget/alerts; the Railway account screenshot shows a small remaining
   trial credit, and charges depend on runtime and resource usage.

Do not expose a database URL, password, JWT secret, OAuth secret, Gemini key, or
Upstash token in a frontend variable, screenshot, commit, or support message.

## References

- [Railway monorepo deployments](https://docs.railway.com/deployments/monorepo)
- [Railway health checks](https://docs.railway.com/deployments/healthchecks)
- [Railway pre-deploy commands](https://docs.railway.com/deployments/pre-deploy-command)
- [Railway variables](https://docs.railway.com/variables/reference)
- [Supabase PostgreSQL connection methods](https://supabase.com/docs/guides/database/connecting-to-postgres)
