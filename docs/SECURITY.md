# Security design

## Threats and defences
| Threat | Defence | Where |
|---|---|---|
| Stolen password database | Argon2 salted hashes, never plain text | `core/security.py` |
| Password guessing | Rate limit 10 tries / 5 min / IP; identical error for unknown user and wrong password; constant-time check with a dummy hash | `api/limits.py`, `routers/auth.py` |
| Forged login tokens | HS256 signature with a 32+ char secret (app refuses weak keys in production); 60-minute expiry | `core/config.py`, `core/security.py` |
| Someone reading another user's data | Ownership check on every link route; 404 instead of 403 | `routers/links.py` |
| Privilege escalation | Role read from the database on every request; admin granted only through the CLI, never the API | `api/deps.py`, `cli.py` |
| Malicious targets: localhost, internal IPs, cloud metadata, `user:pass@` tricks, own-domain loops | URL validation | `services/validators.py` |
| Abuse and flooding | Per-IP / per-user rate limits (429 + Retry-After); input size limits | `api/limits.py`, `schemas.py` |
| Phishing links | Admins can disable instantly (cache invalidated); audit trail | `routers/admin.py` |
| SQL injection | SQLAlchemy parameterised queries only | everywhere |
| XSS | React escapes output; Content-Security-Policy; no `dangerouslySetInnerHTML` | `frontend/`, `nginx.conf.template` |
| Clickjacking, MIME sniffing | `X-Frame-Options: DENY`, `nosniff` | gateway |
| Login CSRF in OAuth | Random `state` stored in an httpOnly cookie and compared | `routers/oauth.py` |
| Token leakage in logs | Token in URL **fragment** after OAuth, first WebSocket message instead of query string | `routers/oauth.py`, `realtime.py` |
| Local data exposure | SQLite stays in a local file/volume; Upstash credentials are provided at runtime | `.gitignore`, `.env`, `docker-compose.yml` |
| Spoofed client IP | `X-Forwarded-For` overwritten by the gateway, trusted only when `TRUST_PROXY_HEADERS=true` | `nginx.conf.template`, `limits.py` |
| Container breakout impact | Non-root user in the backend image; slim images | `backend/Dockerfile` |
| Leaked secrets | Local `.env` files are git-ignored; nothing secret in images | `.gitignore` |

## Authentication and sessions
- **Password:** register/login return a JWT (60 min). Argon2 hashing.
- **GitHub OAuth 2.0:** authorization-code flow; the client secret stays on the server ([ADR 0012](adr/0012-github-oauth.md)).
- **Sessions:** stateless JWT in `localStorage` ([ADR 0003](adr/0003-jwt-in-localstorage.md)). Known weakness: readable by injected scripts. Mitigations: strict CSP, React escaping. Next step: httpOnly cookie + CSRF protection, refresh tokens.

## Authorization (RBAC)
| Capability | Visitor | Member | Admin |
|---|---|---|---|
| Follow links | yes | yes | yes |
| Create / delete own links, own stats, live feed | | yes | yes |
| Disable/enable any link, list users, read audit log | | | yes |
Roles: `user`, `admin` (column `users.role`). New accounts are `user`. Promotion: `uv run python -m app.cli promote <username>` (audited).

## Audit log
Table `audit_logs`: who (`actor_id`), what (`action`), which object (`target`), from where (`ip`), when. Written in the same transaction as the action.
Recorded: register, login, failed login, OAuth login, link create/delete, admin enable/disable, admin promote/demote.
Append-only by convention (no update/delete endpoints). For stricter guarantees, ship rows to write-once storage.

## Secrets
- Read only from environment variables (`core/config.py`); production **fails to start** with a missing/weak `PRODUCTION_SECRET_KEY`.
- Locations: local `.env` files (git-ignored). Never put secrets in frontend variables or source control.
- The Upstash token previously pasted in chat is exposed; revoke/rotate it before configuring `UPSTASH_REDIS_REST_TOKEN`.
- The REST token is sent only in the backend's HTTPS Authorization header; it is not passed to the frontend or written to logs.
- **Rotation:** changing `SECRET_KEY` invalidates all sessions (users log in again). Keep it local and regenerate it if it leaks.
- Never log secrets; the audit `detail` field stores usernames at most, never passwords or tokens.
- Do not store credentials in source control, logs, or frontend configuration.

## Encryption
- **In transit:** the development app uses localhost and a private Docker network.
- **At rest:** passwords are hashed. Protect the local SQLite file and Docker volume with the host's account permissions; the database file is ignored by Git.

## Data protection and privacy
Click analytics store coarse labels only (referrer host, device class, browser), **no IP addresses and no cookies** of visitors. The audit log stores IPs of *members and attackers*, so define a retention period (e.g. 90 days) before going public.
