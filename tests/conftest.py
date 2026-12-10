import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from database import engine, get_db
from main import app


@pytest.fixture()
def db_session():
    """
    Provide a PostgreSQL session wrapped in an outer transaction + savepoint.
    Any commit() inside application CRUD only commits the inner savepoint,
    and the outer transaction rolls back after each test to keep real DB data intact.
    """
    connection = engine.connect()
    outer_tx = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_tx.rollback()
        connection.close()


@pytest.fixture()
def client(db_session: Session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
