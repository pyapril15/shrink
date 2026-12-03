# Local SQLite and Docker setup

The application uses a local SQLite database and optionally Upstash Redis REST
for caching, rate limits, and queued click processing. No cloud database or
deployment service is required. When Upstash is not configured, the API writes
clicks directly to SQLite and uses local fallback behavior.

## Full local stack in Docker

1. Copy the environment template and replace the development secret:

   ```powershell
   Copy-Item .env.example .env
   ```

   Generate a local secret if needed:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Rotate the Upstash token previously pasted into chat. Put the new REST URL
   and token in `.env` as `UPSTASH_REDIS_REST_URL` and
   `UPSTASH_REDIS_REST_TOKEN`; never commit them. Set both or leave both blank.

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

The SQLite file is `/data/shrink.db` in the containers. Docker persists it in
`sqlite-data`, so recreating containers does not remove application data.

This Compose setup is for local use and does not provide a public website URL.
Publishing an image to Docker Hub only shares the container image; public
access also requires an internet-accessible host, domain, HTTPS, and
production-ready configuration. Deployment is intentionally outside this
local-only setup.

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
