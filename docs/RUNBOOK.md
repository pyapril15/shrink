# Runbook: operating the system

## Everyday commands (production server, in `/opt/shrink`)
```
docker compose -f docker-compose.prod.yml ps                    # what is running
docker compose -f docker-compose.prod.yml logs -f backend       # follow API logs
docker compose -f docker-compose.prod.yml logs --tail=100 worker
./ops/deploy.sh                                                  # deploy latest
IMAGE_TAG=<sha> ./ops/deploy.sh                                  # roll back/forward to a build
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <user>
```
(Alias it: `alias dc='docker compose -f docker-compose.prod.yml'`.)

## Backups
- **Database** is the only irreplaceable data. Redis holds caches, counters and a queue (losing it loses at most a few seconds of unprocessed clicks).
- **What:** `ops/backup.sh` writes a gzipped `pg_dump` to `backups/`, refuses empty files, deletes files older than 14 days.
- **When:** daily from cron: `15 3 * * * cd /opt/shrink && ./ops/backup.sh >> backups/backup.log 2>&1`.
- **Off-site:** copy `backups/` away from the server (another provider, S3/Backblaze with `rclone`). Encrypt before upload (`age` or `gpg`).
- **Targets:** **RPO** (max data loss) = 24 h with daily dumps; tighten with hourly dumps or managed point-in-time recovery. **RTO** (time to restore) = about 15 minutes for this size.
- **Drill (quarterly):** restore the latest backup into a scratch environment and log in. Untested backups don't count.

## Disaster recovery: server lost
1. New server, install Docker (STEPS Step 19), clone the repo, create `.env` (same `SECRET_KEY` keeps users logged in; same `POSTGRES_PASSWORD` or set a new one before first start).
2. Point DNS at the new IP.
3. `docker compose -f docker-compose.prod.yml up -d db` then `./ops/restore.sh <latest backup>`.
4. `./ops/deploy.sh`. Verify `/readyz`, log in, open a link.

## Incident playbooks
**Site down (UptimeRobot / `ApiInstanceDown`)**
1. `docker compose -f docker-compose.prod.yml ps`. Anything restarting or exited?
2. `logs caddy` (certificate/DNS?), `logs web`, `logs backend` (last 100 lines).
3. `curl -s localhost` from the server through `web`; `exec web wget -qO- http://127.0.0.1/readyz`.
4. If the last deploy caused it: roll back with `IMAGE_TAG=<previous sha> ./ops/deploy.sh`.

**`/readyz` returns 503**: the database is unreachable. `ps` and `logs db`, check disk space (`df -h`), then `docker compose ... restart db`. Cached redirects keep working meanwhile.

**Clicks not appearing / `ClickBacklogGrowing` / `WorkerDown`**
1. `logs worker`: is it crashing or retrying?
2. Queue size: `docker compose ... exec redis redis-cli XLEN clicks:stream`; pending: `XPENDING clicks:stream click-workers`.
3. Restart: `docker compose ... restart worker`. Events are not lost: they are re-delivered. Scale up: `docker compose ... up -d --scale worker=3`.

**`ClicksDeadLettered`**: events failed 5 times. Inspect: `redis-cli XRANGE clicks:dead - + COUNT 5`. Usually a bug or bad data. After fixing, replay by re-adding them with `XADD clicks:stream * field value ...` (the idempotent worker makes replays safe), then `XTRIM clicks:dead MAXLEN 0`.

**Redis down**: the app keeps working (slower; analytics written directly; rate limits per process). `restart redis`. Check `LowCacheHitRate` recovers.

**Abuse report (phishing link)**: log in as admin → Admin → *Moderate a link* → Disable (takes effect immediately). The audit log records who did it.

**Suspected compromise**: rotate `SECRET_KEY` (everyone is logged out), rotate the database password, review the audit log (`auth.login_failed` bursts, unexpected `admin.*`), check `last` / `auth.log` on the server.

**Disk full**: `df -h`, `docker system df`. Logs rotate; backups are pruned; `docker image prune -f`; `docker volume ls` for surprises.

## Routine maintenance
| Task | How often |
|---|---|
| Restore drill | quarterly |
| OS security updates (`apt upgrade`) | monthly (or unattended-upgrades) |
| Dependency updates (`uv lock --upgrade`, `npm update`) + CI | monthly |
| Review audit log and alert noise | monthly |
| Check backup size/age | weekly (the backup log) |
| Prune old audit logs (retention policy) | per policy, e.g. 90 days |
