import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.db import Base, get_db
from app.main import app
from app.models import Client


import os

TEST_DB_URL = os.environ.get(
    "SOUNDSRIGHT_TEST_DATABASE_URL",
    "postgresql://soundsright:soundsright@localhost:5433/soundsright_test",
)


@pytest.fixture(scope="session")
def test_engine():
    """Create a test database engine."""
    engine = create_engine(TEST_DB_URL, pool_pre_ping=True)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    """Yield a transactional session that rolls back after each test."""
    connection = test_engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection)()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def sample_client(db_session):
    """Create a sample client for testing."""
    client = Client(
        name="Test Client",
        slug="test-client",
        score_delta_threshold=3,
    )
    db_session.add(client)
    db_session.flush()
    return client


@pytest.fixture
def app_client(db_session):
    """FastAPI TestClient with DB dependency override."""

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
