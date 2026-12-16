import os

# Paste your OpenAI (or Vocareum) API key between the quotes, or set the
# OPENAI_API_KEY environment variable instead (preferred, so the key never
# ends up committed to version control).
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Vocareum-issued OpenAI keys must be routed through this base URL instead of
# the default https://api.openai.com/v1. Leave this as-is for a Vocareum key;
# override with OPENAI_BASE_URL if you're using a direct OpenAI key.
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://openai.vocareum.com/v1")

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Optional PostgreSQL upgrade (stand-out suggestion). Leave STORAGE_BACKEND as
# "csv" to use the default data_storage/*.csv files out of the box. Set it to
# "postgres" and provide DATABASE_URL to switch to a real database.
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "csv")
DATABASE_URL = os.getenv("DATABASE_URL", "")

DATA_STORAGE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data_storage"
)
