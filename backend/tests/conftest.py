import os

import pytest
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.models import Membership, Room, User

load_dotenv()

TEST_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/chores_test",
)


@pytest.fixture(scope="session")
def alembic_config():
    # The tests delete all tables at the end, so never run them on the real database
    if not make_url(TEST_URL).database.endswith("_test"):
        pytest.exit("TEST_DATABASE_URL must point to a database ending in _test")
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", TEST_URL.replace("%", "%%"))
    return config


@pytest.fixture(scope="session")
def engine(alembic_config):
    command.upgrade(alembic_config, "head")  # tables come from the real migration
    engine = create_engine(TEST_URL)
    yield engine
    engine.dispose()
    command.downgrade(alembic_config, "base")


@pytest.fixture
def db(engine):
    """Every test runs in a transaction that is rolled back afterwards."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def data(db):
    """Room A: alice (manager) and bob (member). Room B: carol (manager)."""
    alice, bob, carol = (
        User(name=n, email=f"{n}@example.com", password_hash="test-hash")
        for n in ("alice", "bob", "carol")
    )
    room_a, room_b = Room(name="Room 101"), Room(name="Room 202")
    db.add_all(
        [
            Membership(user=alice, room=room_a, role="manager"),
            Membership(user=bob, room=room_a),
            Membership(user=carol, room=room_b, role="manager"),
        ]
    )
    db.commit()
    return {"alice": alice, "bob": bob, "carol": carol, "a": room_a, "b": room_b}
