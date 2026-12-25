import os
from collections.abc import Generator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import Settings


@pytest.fixture(scope="session")
def db_engine():
    if os.getenv("RUN_DB_TESTS") != "1":
        pytest.skip("Database integration tests are disabled")

    settings = Settings()

    if settings.environment != "testing":
        pytest.fail("Database tests require ENVIRONMENT=testing")

    if settings.postgres_db != "edupath_test":
        pytest.fail("Database tests must use edupath_test")

    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )

    try:
        with engine.connect() as connection:
            database = connection.execute(text("SELECT current_database()")).scalar_one()

            if database != "edupath_test":
                pytest.fail("Connected to an unexpected database")

        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session(db_engine) -> Generator[Session, None, None]:
    with db_engine.connect() as connection:
        transaction = connection.begin()

        try:
            with Session(
                bind=connection,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session
        finally:
            transaction.rollback()
