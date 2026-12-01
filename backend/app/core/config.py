import os

# mentioned frontend url in origins to get access.
FRONTEND_ORIGINS = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
