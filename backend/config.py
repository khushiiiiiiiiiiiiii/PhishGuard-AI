"""Backend settings.

Owner: Member 2 (Backend Developer)
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"
DB_PATH = ROOT / "database" / "phishguard.db"
SCHEMA_PATH = ROOT / "database" / "schema.sql"

MAX_CONTENT_LENGTH = 256 * 1024      # reject request bodies bigger than 256 KB
RATE_LIMIT_MAX = 30                  # analyses allowed ...
RATE_LIMIT_WINDOW = 60               # ... per this many seconds, per client

# How the final risk score is built (documented in documentation/ARCHITECTURE.md)
WEIGHT_MODEL = 0.7
WEIGHT_RULES = 0.3
PHISHING_THRESHOLD = 50              # risk score at or above this => "phishing"
LEVELS = [(75, "critical"), (50, "high"), (25, "moderate"), (0, "low")]
