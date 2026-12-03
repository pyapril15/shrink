# Development and production environment setup

Set `APP_ENV` in the root `.env` to choose the database and application mode.
`development` uses the Docker SQLite volume; `production` uses Supabase
PostgreSQL. Compose passes the selected environment to the API, migration job,
and worker. The frontend remains behind the same Nginx gateway in both modes.
Upstash Redis REST is optional in development and production.

## Docker Compose

1. Copy the root environment template:

   ```powershell
   Copy-Item .env.example .env
   ```

   For development, keep `APP_ENV=development`; SQLite is selected
   automatically. Before selecting production, configure `SUPABASE_DATABASE_URL`
   with the real Supabase password, `PRODUCTION_SECRET_KEY`, `PRODUCTION_BASE_URL`,
   and `PRODUCTION_FRONTEND_ORIGIN`. URL-encode reserved characters in the
   database password. Never commit `.env` or paste credentials into chat.

   Generate the production key locally:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Then change only `APP_ENV` to `production` when you want to test the Docker
   stack against Supabase. Set `APP_ENV` back to `development` to return to the
   persistent local SQLite volume; no Compose or source changes are needed.

   Rotate the Upstash token previously pasted into chat. Put the replacement
   REST URL and token in `.env` as `UPSTASH_REDIS_REST_URL` and
   `UPSTASH_REDIS_REST_TOKEN`; never commit them. Set both or leave both blank.

   To enable the optional Gemini assistant, add a Gemini API key from
   [Google AI Studio](https://aistudio.google.com/apikey) to `GEMINI_API_KEY`
   in `.env`. The app works without it, but assistant requests return a setup
   message until the key is configured. Keep the key in `.env`; do not put it
   in frontend code or commit it.

2. Build and start or switch modes with:

   ```powershell
   docker compose up --build
   ```

   Compose applies Alembic migrations to the selected database before starting
   the API and worker.
   The frontend is at `http://localhost:8080`; API docs are at
   `http://localhost:8080/docs`.

   Gemini receives the assistant prompt and recent conversation (including
   URLs typed into chat), selected short codes, and aggregate click/link
   metrics. The app does not add stored destination URLs, credentials, or
   account names/IDs to this context. Requests use `store=false`; still avoid
   entering sensitive information.

In development, SQLite is `/data/shrink.db` in the containers. Docker persists
it in `sqlite-data`, so recreating containers does not remove application
data. In production, the same containers use the configured Supabase
PostgreSQL database instead.

For a public Railway deployment, configure its service variables and domains
using [the Railway deployment guide](RAILWAY_DEPLOYMENT.md). Publishing an
image to Docker Hub only shares the container image; it does not host a public
website.

## Run Python and frontend on the host

1. Copy the backend environment template:

   ```powershell
   Set-Location backend
   Copy-Item .env.example .env
   ```

2. From the backend directory, run the API and migrations:

   ```powershell
   uv sync
   uv run --env-file .env alembic upgrade head
   uv run --env-file .env alembic current
   uv run --env-file .env uvicorn app.main:app --reload
   ```

   SQLite defaults to `backend/shrink.db` when running from this directory.

3. If both Upstash variables are configured, start the click worker in a
   second terminal from the backend directory:

   ```powershell
   uv run --env-file .env python -m app.worker
   ```

4. In another terminal, start the frontend:

   ```powershell
   Set-Location frontend
   npm ci
   npm run dev
   ```

   Open `http://localhost:5173`; the API is at `http://localhost:8000/docs`.

The API and worker must run from the same backend directory so they use the
same SQLite file. The worker polls the Upstash stream; it is unnecessary when
Upstash is not configured.

## Tests and admin commands

Run backend tests from `backend`:

```powershell
uv run pytest -v
```

Promote or demote a local user:

```powershell
uv run python -m app.cli promote <username>
uv run python -m app.cli demote <username>
```

Tests use a temporary SQLite database and do not modify the development file.
