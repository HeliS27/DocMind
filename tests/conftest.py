"""
Shared test fixtures for the DocMind test suite.

Tests run against a dedicated throwaway SQLite database rather than the application's
docmind.db. This keeps the suite repeatable (a second run is not tripped up by users
created during the first) and prevents test data from polluting real case files.
"""
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.db import Base, get_db
from backend.main import app
import backend.models  # noqa: F401 — registers ORM models on Base.metadata

TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test_docmind.db")
TEST_DB_URL = f"sqlite:///{TEST_DB_PATH}"

test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def _override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True, scope="session")
def setup_database():
    """Build a clean test database for the session and tear it down afterwards."""
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)

    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = _override_get_db

    yield

    app.dependency_overrides.clear()
    test_engine.dispose()
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)
