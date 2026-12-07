import os

# Set test environment variables before importing app modules
os.environ["DATABASE_URL"] = "sqlite:///./test_uptimecore.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-32-bytes-long!"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"

from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app
import app.redis_client as redis_module

SQLALCHEMY_TEST_URL = "sqlite:///./test_uptimecore.db"

test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def mock_redis(monkeypatch):
    fake_redis = MagicMock()
    fake_redis.get.return_value = None
    fake_redis.incr.return_value = 1
    monkeypatch.setattr(redis_module, "redis_client", fake_redis)


@pytest.fixture(autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client():
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()