import os
import sys
import asyncio
from logging.config import fileConfig
from typing import Any

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config


BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../..")
)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.core.config import settings
from src.db.database import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def do_run_migrations(connection: Any) -> None:
    """Konfiguriše i izvršava migracije unutar aktivne transakcije baze podataka."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Pokreće asinkrone migracije za bazu podataka u 'online' režimu."""
    configuration = config.get_section(config.config_ini_section) or {}

    db_url = os.environ.get("DATABASE_URL", settings.DATABASE_URL)
    configuration["sqlalchemy.url"] = db_url

    print(f"🚀 Alembic koristi bazu na putanji: {db_url}")

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async def run_async() -> None:
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)

    asyncio.run(run_async())


run_migrations_online()