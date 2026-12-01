import os

# ---------- databases ----------
# sqlite for tests/quick runs; PostgreSQL everywhere else.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./shortener.db")
# read replica
READ_DATABASE_URL = os.getenv("READ_DATABASE_URL") or DATABASE_URL

# mentioned frontend url in origins to get access.
FRONTEND_ORIGINS = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
