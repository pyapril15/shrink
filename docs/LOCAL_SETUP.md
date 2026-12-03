# Local SQLite and Docker setup

The local application uses SQLite and Redis only. No Supabase account, cloud
database, or deployment service is required. In Docker, SQLite is stored in the
named `sqlite-data` volume shared by the migration, API, and worker containers.

## Full local stack in Docker

1. Copy the environment template and replace the development secret:

   ```powershell
   Copy-Item .env.example .env
   ```

   Generate a local secret if needed:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   To enable the optional Gemini assistant, add a Gemini API key from
   [Google AI Studio](https://aistudio.google.com/apikey) to `GEMINI_API_KEY`
   in `.env`. The app works without it, but assistant requests return a setup
   message until the key is configured. Keep the key in `.env`; do not put it
   in frontend code or commit it.

2. Build and start the app:

   ```powershell
   docker compose up --build
   ```

   Compose applies Alembic migrations before starting the API and worker.
   The frontend is at `http://localhost:8080`; API docs are at
   `http://localhost:8080/docs`.

   Gemini receives the assistant prompt and recent conversation (including
   URLs typed into chat), selected short codes, and aggregate click/link
   metrics. The app does not add stored destination URLs, credentials, or
   account names/IDs to this context. Requests use `store=false`; still avoid
   entering sensitive information.

   Redis is exposed on `127.0.0.1:6380` for host-based development. If that
   port is already in use, set `REDIS_PORT` to another free port in the root
   `.env`; the containers continue using Redis on its internal port.

The SQLite file is `/data/shrink.db` in the containers. Docker persists it in
`sqlite-data`, so recreating containers does not remove application data.

This Compose setup is for local use and does not provide a public website URL.
Publishing an image to Docker Hub only shares the container image; public
access also requires an internet-accessible host, domain, HTTPS, and
production-ready configuration. Deployment is intentionally outside this
local-only setup.

## Run Python and frontend on the host

1. Create the root `.env` for Compose's Redis service:

   ```powershell
   Copy-Item .env.example .env
   # Add GEMINI_API_KEY to backend/.env to enable Gemini for host-run Python.
   ```

2. Start local Redis:

   ```powershell
   docker compose up -d redis
   ```

   If you change `REDIS_PORT`, set `REDIS_URL` in `backend/.env` to
   `redis://localhost:<REDIS_PORT>/0` to match.

3. In a backend terminal:

   ```powershell
   Set-Location backend
   Copy-Item .env.example .env
   uv sync
   uv run --env-file .env alembic upgrade head
   uv run --env-file .env alembic current
   uv run --env-file .env uvicorn app.main:app --reload
   ```

   SQLite defaults to `backend/shrink.db` when running from this directory.

4. In a second backend terminal, start the click worker:

   ```powershell
   Set-Location backend
   uv run --env-file .env python -m app.worker
   ```

5. In another terminal, start the frontend:

   ```powershell
   Set-Location frontend
   npm ci
   npm run dev
   ```

   Open `http://localhost:5173`; the API is at `http://localhost:8000/docs`.

The API and worker must run from the same backend directory so they use the
same SQLite file. The worker persists click events from the local Redis stream.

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
