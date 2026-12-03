# CI/CD Pipeline — GitHub Actions to Any VPS

Automated testing, building, and deployment to your VPS (Oracle Cloud, Google Cloud, AWS, Hetzner, or any Linux server).

## Pipeline overview

```mermaid
graph LR
  A[Push to main] --> B[Run tests]
  B --> C[Check migrations]
  C --> D[Build frontend]
  D --> E[Build Docker images<br/>amd64 + arm64]
  E --> F[Push to GHCR]
  F --> G[SSH to Oracle VM]
  G --> H[Pull & deploy]
  H --> I[Health check]
```

**Duration:** 4–6 minutes from push to live.

## What runs automatically

Every push or pull request triggers:

| Job | What it does | When it fails |
|---|---|---|
| **backend-tests** | `pytest -v` with uv | Test assertion fails, import error, syntax error |
| **migrations** | `alembic upgrade/downgrade/check` | Migration script broken, models drift from migrations |
| **frontend-build** | `npm ci && npm run build` | TypeScript error, build failure |

After all tests pass on **main branch only**:

| Job | What it does |
|---|---|
| **publish-images** | Build multi-arch images (amd64 + arm64) and push to GitHub Container Registry |
| **deploy** | SSH to Oracle VM and run `ops/deploy.sh` with new image tag |

## Setup: Enable automated deployment

By default, the pipeline **stops after publishing images**. To enable deployment to your VPS:

### 1. Prepare your server

Choose a hosting platform from [FREE_HOSTING.md](FREE_HOSTING.md):
- **Oracle Cloud:** Follow [ORACLE_SETUP.md](ORACLE_SETUP.md)
- **Google Cloud, AWS, Hetzner, or any VPS:** Follow the setup steps in [FREE_HOSTING.md](FREE_HOSTING.md)

All require:
- Ubuntu 20.04+ with Docker installed
- Repository cloned to `~/shrink`
- Bootstrap script run: `sudo DOMAIN=... IMAGE_PREFIX=... ./ops/bootstrap-oracle.sh`

### 2. Get SSH access from GitHub Actions

On your server:

```bash
# Generate a dedicated deploy key
ssh-keygen -t ed25519 -f ~/.ssh/github_deploy -N "" -C "github-actions-deploy"

# Add it to authorized_keys
cat ~/.ssh/github_deploy.pub >> ~/.ssh/authorized_keys

# Print the private key (you'll add this to GitHub secrets)
cat ~/.ssh/github_deploy

# Get the host key fingerprint
ssh-keyscan -H $(curl -s ifconfig.me) > /tmp/known_hosts
cat /tmp/known_hosts
```

Copy both outputs.

### 3. Configure GitHub secrets and variables

Go to your repo → **Settings** → **Secrets and variables** → **Actions**.

**Repository secrets** (click "New repository secret"):

| Name | Value |
|---|---|
| `DEPLOY_SSH_KEY` | Private key from `~/.ssh/github_deploy` (entire output including `-----BEGIN` and `-----END`) |
| `DEPLOY_KNOWN_HOSTS` | Output of `ssh-keyscan -H <your-ip>` |
| `DEPLOY_HOST` | Your server's public IP (e.g., `150.230.45.123`) |
| `DEPLOY_USER` | SSH user (e.g., `ubuntu` on Ubuntu, `opc` on Oracle Linux) |

**Repository variables** (click "Variables" tab → "New repository variable"):

| Name | Value |
|---|---|
| `DEPLOY_ENABLED` | `true` |
| `DEPLOY_PATH` | `/home/ubuntu/shrink` (or wherever you cloned the repo) |

### 4. Test the deployment

Push a small change to `main`:

```bash
git commit --allow-empty -m "Test CI/CD pipeline"
git push origin main
```

Go to **Actions** tab in GitHub. You should see:
1. ✅ backend-tests
2. ✅ migrations
3. ✅ frontend-build
4. ✅ publish-images
5. ✅ deploy (if `DEPLOY_ENABLED=true`)

The deploy job will:
- SSH to your Oracle VM
- Run `ops/deploy.sh` with the new image tag (`${{ github.sha }}`)
- Wait for health checks
- Exit 0 if successful

If the deploy job fails, check the logs in the Actions tab. Common issues:

| Error | Fix |
|---|---|
| `Permission denied (publickey)` | Verify `DEPLOY_SSH_KEY` matches the key in `~/.ssh/authorized_keys` |
| `Host key verification failed` | Regenerate `DEPLOY_KNOWN_HOSTS` with `ssh-keyscan` |
| `Connection refused` | Check Oracle Cloud Security List allows port 22 from GitHub's IPs |
| `ops/deploy.sh: not found` | Verify `DEPLOY_PATH` points to your cloned repo |

## How the deployment works

The `deploy` job in `.github/workflows/ci.yml` does this:

```bash
ssh -i ~/.ssh/deploy_key "$SSH_USER@$HOST" \
  "cd '$APP_DIR' && IMAGE_TAG='${{ github.sha }}' ./ops/deploy.sh"
```

Then `ops/deploy.sh`:
1. Sets `IMAGE_TAG` env var (e.g., `a3f9c21`)
2. Runs `docker compose -f docker-compose.prod.yml pull` — downloads new images
3. Runs `docker compose up -d` — migrate job runs first, then backend/worker restart
4. Polls `http://localhost/readyz` for 60 seconds
5. Returns exit 0 if healthy, exit 1 if not

If unhealthy, the deploy job **fails** and the old containers keep running (safe rollback).

## Rolling back

Manual rollback to a previous commit:

```bash
# On your Oracle VM
cd ~/shrink
IMAGE_TAG=<previous-git-sha> ./ops/deploy.sh
```

Find previous SHAs in the Actions tab (each successful publish-images job shows the commit SHA in the logs).

Or roll back via GitHub Actions:

```bash
# On your dev machine
git revert HEAD              # creates a new commit that undoes the last one
git push origin main         # triggers CI/CD, deploys the reverted state
```

## Image tags

Every push to `main` builds **two tags**:

| Tag | Use |
|---|---|
| `latest` | Always points to the most recent build. Local dev uses this. |
| `<git-sha>` | Immutable. Production deployments pin this for rollback. |

Example:
```
ghcr.io/pyapril15/shrink/backend:latest
ghcr.io/pyapril15/shrink/backend:a3f9c21e8f7d...
```

## Multi-architecture builds

GitHub Actions uses QEMU to build **amd64** and **arm64** in one pass. Oracle Free Tier ARM VMs need `arm64`, but the same images work on x86 VPS or your laptop.

## Security notes

- **SSH key:** Dedicated key for GitHub Actions, not your personal key. Rotate it every 90 days.
- **Known hosts:** Pinned in secrets to prevent MITM attacks. Update if you recreate the VM.
- **Secrets:** Never logged. If a step prints `$DEPLOY_SSH_KEY`, GitHub redacts it in the logs.
- **Registry:** GitHub Container Registry (GHCR) is private by default. Make images public in **Settings** → **Packages** if you want unauthenticated pulls.

## Monitoring deployments

After a push:

1. **GitHub Actions tab** — see build logs
2. **Oracle VM logs:**
   ```bash
   ssh ubuntu@<your-ip>
   cd ~/shrink
   docker compose -f docker-compose.prod.yml logs -f backend
   ```
3. **Health check:**
   ```bash
   curl https://your-domain.com/readyz
   ```

## Manual deployment (bypass CI)

If GitHub Actions is down or you want to deploy a local change:

```bash
# On your Oracle VM
cd ~/shrink
git pull origin main
IMAGE_TAG=latest ./ops/deploy.sh
```

This pulls the `latest` tag (last successful CI build) and deploys it.

## Disabling automated deployment

Remove or comment out the `deploy` job in `.github/workflows/ci.yml`, or set `DEPLOY_ENABLED` variable to `false`.

## Deployment notifications (optional)

Add a notification step to `.github/workflows/ci.yml` after the `deploy` job:

```yaml
- name: Notify deployment
  if: success()
  run: |
    curl -X POST "${{ secrets.DISCORD_WEBHOOK }}" \
      -H "Content-Type: application/json" \
      -d '{"content": "🚀 Deployed ${{ github.sha }} to production"}'
```

Supports Discord, Slack, Telegram, email (via SendGrid API), etc.

## Cost

**$0** — Oracle Free Tier + GitHub Actions free tier (2,000 minutes/month for private repos).

## Troubleshooting

### "No space left on device" on Oracle VM

```bash
# Clean old Docker images
docker image prune -a -f

# Check disk usage
df -h
docker system df
```

Oracle Free Tier gives 100 GB boot volume (you can add a free 100 GB block volume if needed).

### Build times too long

The `backend-tests` job usually finishes in ~40s. If it's slower:
- Check if `uv.lock` is out of sync (the `uv sync --locked` will fail)
- GitHub's ARM runners are slower than x86; consider building on x86 and deploying to ARM (Docker supports cross-platform)

### Deploy job times out

The health check waits 60 seconds. If not ready:
- Database migration taking too long → check migration scripts
- Backend crash loop → check `docker compose logs backend`
- Redis not available → check `docker compose logs redis`

## Related docs

- [FREE_HOSTING.md](FREE_HOSTING.md) — Compare free hosting platforms
- [DEPLOYMENT.md](DEPLOYMENT.md) — General deployment guide (Kubernetes, VPS)
- [ORACLE_SETUP.md](ORACLE_SETUP.md) — Oracle Cloud manual setup steps
- [RUNBOOK.md](RUNBOOK.md) — Incident response, backup/restore

---

**Next:** Choose a hosting platform in [FREE_HOSTING.md](FREE_HOSTING.md), then return here to enable CI/CD.
