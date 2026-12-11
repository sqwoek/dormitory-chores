from alembic import context
from sqlalchemy import create_engine, pool

from app import models  # noqa: F401  (registers all tables)
from app.database import DATABASE_URL, Base

# Tests pass their own URL; otherwise DATABASE_URL from .env is used
url = context.config.get_main_option("sqlalchemy.url") or DATABASE_URL
engine = create_engine(url, poolclass=pool.NullPool)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
