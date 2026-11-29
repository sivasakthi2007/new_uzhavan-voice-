"""Shared pytest configuration ensuring one isolated SQLite test DB across all test modules."""
import os
import sys
from pathlib import Path
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "data" / "test_suite_uzhavan360.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["DEMO_AUTH_ENABLED"] = "true"
os.environ["DEMO_DATA_AUTO_SEED"] = "true"
os.environ["NLP_PROVIDER"] = "demo_rule_fallback"
os.environ["NLP_BASE_URL"] = ""


@pytest.fixture(autouse=True)
def reset_rate_limiter_between_tests():
    """Keep production rate limiting active while isolating per-test client request budgets."""
    from app.core.security import _rate_buckets

    _rate_buckets.clear()
    yield
    _rate_buckets.clear()
