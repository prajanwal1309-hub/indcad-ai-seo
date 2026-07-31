"""
Shared pytest fixtures.

Tests run against an in-memory SQLite database (not PostgreSQL) purely for
speed and zero external dependencies; the ORM models use only
cross-dialect-portable SQLAlchemy types, so this is a faithful enough stand-in
for unit/API-level tests. Integration testing against real Postgres should
be done via docker-compose in CI.
"""
import os

os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("ADMIN_API_KEY", "test-admin-key")
os.environ.setdefault("SCHEDULER_ENABLED", "false")
os.environ.setdefault("GSC_ENABLED", "false")
os.environ.setdefault("GA4_ENABLED", "false")
# NOTE: DATABASE_URL is intentionally left at its default (PostgreSQL) value.
# SQLAlchemy's create_engine() is lazy - it never opens a connection until a
# query actually runs - so this is safe even without a live Postgres server.
# Each test instead gets its own isolated in-memory SQLite engine via the
# db_session fixture below, wired in through a get_db dependency override
# (see the client fixture), so the app's default engine is never touched.
# Overriding DATABASE_URL to SQLite here would break at import time instead:
# the default engine is created with pool_size/max_overflow, which are
# QueuePool-only kwargs that SQLite's default pool implementation rejects.

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.models import *  # noqa: F401,F403  (populate Base.metadata)


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    from main import app

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def api_key_headers():
    return {"X-API-Key": "test-admin-key"}
