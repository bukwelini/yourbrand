import os

from app.core.config import settings

DEVELOPMENT_DATABASE_URL = settings.database_url
TEST_DATABASE_URL = settings.test_database_url

if TEST_DATABASE_URL != "sqlite://":
    raise RuntimeError(
        "Automated tests require TEST_DATABASE_URL=sqlite:// (in-memory SQLite)."
    )
if DEVELOPMENT_DATABASE_URL == TEST_DATABASE_URL:
    raise RuntimeError(
        "Development and test database URLs must be different."
    )

settings.database_url = TEST_DATABASE_URL
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
