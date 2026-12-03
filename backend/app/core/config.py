"""
Application settings — read from environment variables only. No secrets in code.
"""
import os


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


# -- environment
APP_ENV = os.getenv("APP_ENV", "development")
IS_PRODUCTION = APP_ENV == "production"

# -- database
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./shrink.db")
# Optional read replica for analytics queries. Falls back to the primary.
READ_DATABASE_URL = os.getenv("READ_DATABASE_URL") or DATABASE_URL

# -- redis
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CACHE_TTL_SECONDS = 3600
NEGATIVE_TTL_SECONDS = 60  # cache "code doesn't exist" briefly to stop hammering
REDIS_RETRY_AFTER_SECONDS = 10

# -- security
_DEV_SECRET = "dev-only-change-me"
SECRET_KEY = os.getenv("SECRET_KEY", _DEV_SECRET)
if IS_PRODUCTION and (SECRET_KEY == _DEV_SECRET or len(SECRET_KEY) < 32):
    raise RuntimeError("SECRET_KEY must be a random string of 32+ characters in production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# -- public URLs
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000").rstrip("/")
FRONTEND_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
    if o.strip()
]
FRONTEND_URL = FRONTEND_ORIGINS[0]
COOKIE_SECURE = BASE_URL.startswith("https://")

# -- GitHub OAuth (optional — disabled when either value is missing)
GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET", "")

# -- Gemini assistant (disabled when no API key is configured)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
ASSISTANT_LIMIT = (10, 60)

# -- rate limits: (max requests, window seconds)
RATE_LIMIT_ENABLED = _bool("RATE_LIMIT_ENABLED", True)
LOGIN_LIMIT = (10, 300)  # 10 attempts / 5 min / IP
REGISTER_LIMIT = (10, 3600)  # 10 sign-ups / hour / IP
SHORTEN_LIMIT = (30, 60)  # 30 shortens / min / user
REDIRECT_LIMIT = (300, 60)  # 300 redirects / min / IP
# Only enable when a trusted reverse proxy overwrites X-Forwarded-For.
TRUST_PROXY_HEADERS = _bool("TRUST_PROXY_HEADERS", False)

# -- click event stream (Redis Streams)
CLICK_STREAM = "clicks:stream"
CLICK_DEAD_STREAM = "clicks:dead"
CLICK_GROUP = "click-workers"
STREAM_MAXLEN = 100_000
WORKER_BATCH_SIZE = 100
WORKER_BLOCK_MS = 2000
WORKER_RECLAIM_IDLE_MS = 60_000
WORKER_MAX_DELIVERIES = 5
WORKER_METRICS_PORT = int(os.getenv("WORKER_METRICS_PORT", "9101"))

# -- logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_JSON = _bool("LOG_JSON", IS_PRODUCTION)
