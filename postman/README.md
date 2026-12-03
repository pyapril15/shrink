# Postman collection: test every endpoint

`Shrink.postman_collection.json` holds **75 requests** with assertions that cover all 20 REST routes
(success cases, validation errors, auth failures, ownership, admin rules, the click pipeline).
Requests chain through variables: Setup saves tokens, later requests reuse them. Nothing to type by hand.

| File | Purpose |
|---|---|
| `Shrink.postman_collection.json` | The collection |
| `local.postman_environment.json` | API run with `uvicorn` on `http://localhost:8000` (STEPS Part B) |
| `docker.postman_environment.json` | Full Docker stack through the gateway on `http://localhost:8080` (STEPS Part C) |
| `production.postman_environment.json` | Your live site: edit `baseUrl` to your domain |
| `ws-live-test.mjs` | Tiny Node script for the WebSocket endpoint (collections can't store WebSockets) |

## 1. Prepare the API
- Start the API **and the worker** (STEPS Steps 5 to 7), or the Docker stack (Step 14). The analytics checks need the worker.
- **Turn rate limits off while testing**: the collection registers several users from one IP, which a real limit would block.
  Local: add `RATE_LIMIT_ENABLED=false` to `backend/.env`, restart the API. Docker: put `RATE_LIMIT_ENABLED=false` in the root `.env`, `docker compose up -d`.
  (Set it back to `true` afterwards. Folder 07 below tests the limiter itself.)

## 2. Import and run in Postman
1. **Import** both `Shrink.postman_collection.json` and `local.postman_environment.json` (or `docker...`).
2. Top-right, choose the environment.
3. Collection menu (`...`) > **Run collection** > **Run**. Folders run top to bottom.

**Expected result:** all green. A few tests *adapt*, so they pass either way:
- **Admin tests** expect `200` if the admin account was promoted, else `403` (which proves RBAC works). To see the full admin flow, promote once and run the collection again:
  ```
  cd backend
  uv run --env-file .env python -m app.cli promote pm_admin
  ```
  Docker: `docker compose exec backend python -m app.cli promote pm_admin`
- **GitHub OAuth** tests accept 404 (not configured) or 302 (configured).
- **`/metrics`** accepts 200 (direct to the API) or 404 (behind the gateway, which blocks it on purpose).

## 3. What each folder tests
| Folder | Covers |
|---|---|
| 00 Health, metrics and API docs | `/livez`, `/readyz`, `/health`, `/metrics`, `/openapi.json` |
| 01 Setup | creates two users + the admin account, saves tokens, detects admin role |
| 02 Authentication | register (taken / too short / bad characters / weak password), login (ok / wrong / unknown looks identical), `/me` (ok / no token / garbage token), providers, GitHub login + forged callback state |
| 03 Links | shorten (success, not logged in, 8 rejected URL types: localhost, 127.0.0.1, cloud metadata, private IP, `user:pass@`, own domain, ftp, garbage), list, pagination limits, isolation between users, stats ownership (404 not 403), delete by a non-owner |
| 04 Redirects and analytics | 307 + Location, referrer/iPhone visit, unknown/junk/very long codes, click counts, analytics ranges and limits, ownership |
| 05 Admin and RBAC | 401/403 for non-admins, users list, audit log (+ filter), disable (410 on redirect) and enable, unknown link |
| 06 Delete and cleanup | owner delete (204), redirect now 404 (cache invalidated), delete again, audit entry |
| 07 Optional: rate limiting | 12 bad logins, expects 429 + `Retry-After`. Off unless `runRateLimitTest=true` |

## 4. Variables
Environment (you may edit): `baseUrl`, `password`, `adminUsername`, `adminPassword`, `targetUrl`, `runRateLimitTest`.
Filled automatically (collection variables, see the *Variables* tab after a run): `username`, `otherUsername`, `token`, `otherToken`, `adminToken`, `adminReady`, `githubEnabled`, `code`, `wrongLoginDetail`.
Usernames are regenerated on every run, so repeated runs never clash.

## 5. Run from the command line (Newman)
Same tests, no app, ideal for CI.
```
npm install -g newman
newman run postman/Shrink.postman_collection.json -e postman/local.postman_environment.json
```
Useful variations:
```
# JUnit report for a CI system
newman run postman/Shrink.postman_collection.json -e postman/docker.postman_environment.json \
  --reporters cli,junit --reporter-junit-export postman/results.xml

# only one folder (name must match exactly)
newman run postman/Shrink.postman_collection.json -e postman/local.postman_environment.json \
  --folder "03 Links" --folder "01 Setup: create test users"

# the rate-limit test (set RATE_LIMIT_ENABLED=true on the server first; wait 5 min afterwards)
newman run postman/Shrink.postman_collection.json -e postman/local.postman_environment.json \
  --folder "01 Setup: create test users" --folder "07 Optional: rate limiting (off by default)" \
  --env-var runRateLimitTest=true

# smoke-test the live site after a deploy (needs rate limits on, so run only the read-only folders)
newman run postman/Shrink.postman_collection.json -e postman/production.postman_environment.json \
  --folder "00 Health, metrics and API docs"
```
Running folders out of order breaks variable chaining: always include **01 Setup** before folders 03 to 06.

## 6. The WebSocket endpoint (`/api/v1/ws/links/{code}`)
Postman collection files cannot contain WebSocket requests, so test it one of two ways.
First get a token and a code: run folders **01** and the first request of **03**, then open the collection's **Variables** tab and copy `token` and `code`.

**In Postman:** New > **WebSocket** > URL `ws://localhost:8000/api/v1/ws/links/<code>` > Connect > send `{"token": "<token>"}`.
You should receive `{"type":"ready"}`. Now open the short link in a browser: a `{"type":"click",...}` message arrives.
Also try a wrong token: the server closes with code **4401**; someone else's link: **4404**.

**With Node 22+:**
```
node postman/ws-live-test.mjs http://localhost:8000 <token> <code>
```
(Behind the gateway use `http://localhost:8080`.)

## 7. Troubleshooting
| Symptom | Cause and fix |
|---|---|
| Many `429` failures, console says "Got 429" | Rate limits are on. See step 1. |
| Register main user fails with connection error | API not running or wrong environment selected |
| Analytics tests fail but redirects pass | The worker isn't running: events wait in the queue. Start it (STEPS Step 7) |
| `Check admin role` warns "NOT an admin" | Expected until you promote the account (step 2) |
| Admin tests all expect 403 after promoting | Re-run **01 Setup**: the admin token must be fetched again after promotion |
| `/metrics` test shows 404 on `:8080` | Correct: the gateway blocks it. Use the local environment for metrics |
| Postman changes the `User-Agent` | Fine: the test only needs the iPhone request to record a "Mobile" device |
