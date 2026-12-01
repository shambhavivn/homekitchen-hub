import os
import subprocess
import sys

TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://hub:hub@localhost:5433/hub_test",
)
assert TEST_DB_URL.rsplit("/", 1)[-1].endswith("test"), (
    "Refusing to run tests on a database whose name does not end in 'test'"
)
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ.setdefault("REDIS_URL", "redis://localhost:6379")
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-ci-only-32chars!")

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import text

from app.core.db import engine
from app.main import app

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="session", autouse=True)
def migrate_database():
    """Build the schema with the real Alembic migrations, so they get tested too."""
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest_asyncio.fixture(autouse=True)
async def clean_database(migrate_database):
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE TABLE wallet_transactions, wallets, deliveries, "
                "rider_profiles, order_events, order_items, orders, slot_dishes, "
                "slots, dishes, chef_profiles, users RESTART IDENTITY CASCADE"
            )
        )
    yield


@pytest_asyncio.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
