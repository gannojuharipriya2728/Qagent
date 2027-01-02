import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from app.core.config import settings

import logging

logger = logging.getLogger("qagent.database")

# Ensure data directories exist (safely ignore in read-only serverless filesystems)
try:
    os.makedirs(settings.STORAGE_DIR, exist_ok=True)
    os.makedirs(settings.VECTOR_STORAGE_DIR, exist_ok=True)
    os.makedirs(settings.EXPORTS_DIR, exist_ok=True)
except OSError:
    pass

db_url = settings.ASYNC_DATABASE_URL
is_postgres = settings.IS_POSTGRES

engine_kwargs = {
    "echo": False,
    "future": True,
}

if is_postgres:
    # PostgreSQL configuration with SSL and connection pooling for Neon / Managed Postgres
    ssl_mode = settings.DB_SSL_MODE.lower().strip()
    connect_args = {
        "statement_cache_size": 0,  # Required for Neon / PgBouncer connection pooling
    }
    if ssl_mode in ["require", "true", "1"]:
        connect_args["ssl"] = "require"
    elif ssl_mode in ["disable", "false", "0", "off"]:
        pass
    else:
        connect_args["ssl"] = ssl_mode

    engine_kwargs["connect_args"] = connect_args

    if os.getenv("VERCEL"):
        from sqlalchemy.pool import NullPool
        engine_kwargs["poolclass"] = NullPool
    else:
        engine_kwargs["pool_size"] = settings.DB_POOL_SIZE
        engine_kwargs["max_overflow"] = settings.DB_MAX_OVERFLOW
        engine_kwargs["pool_pre_ping"] = True
        engine_kwargs["pool_recycle"] = 1800
else:
    # SQLite configuration for local development and test environments
    engine_kwargs["connect_args"] = {"check_same_thread": False}

safe_info = settings.SAFE_DATABASE_INFO
logger.info(
    f"Initializing database engine with driver={safe_info.get('driver')}, "
    f"host={safe_info.get('hostname')}:{safe_info.get('port')}, "
    f"database={safe_info.get('database')}, environment={settings.ENVIRONMENT}"
)

engine = create_async_engine(db_url, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

Base = declarative_base()

_tables_initialized = False


def _sync_missing_columns(sync_conn):
    """Safely adds any model columns missing from pre-existing tables (e.g. Neon upgrades)."""
    from sqlalchemy import inspect, text
    inspector = inspect(sync_conn)
    existing_tables = set(inspector.get_table_names())
    for table in Base.metadata.sorted_tables:
        if table.name not in existing_tables:
            continue
        existing_cols = {c["name"] for c in inspector.get_columns(table.name)}
        for col in table.columns:
            if col.name in existing_cols:
                continue
            col_type = col.type.compile(dialect=sync_conn.dialect)
            default_sql = ""
            if col.default is not None and isinstance(col.default.arg, (str, int, float, bool)):
                val = col.default.arg
                if isinstance(val, bool):
                    default_sql = f" DEFAULT {'TRUE' if val else 'FALSE'}"
                elif isinstance(val, str):
                    safe_val = val.replace("'", "''")
                    default_sql = f" DEFAULT '{safe_val}'"
                else:
                    default_sql = f" DEFAULT {val}"
            stmt = f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col_type}{default_sql}'
            sync_conn.execute(text(stmt))
            logger.info(f"Added missing column {table.name}.{col.name} ({col_type})")


async def get_db():
    global _tables_initialized
    if not _tables_initialized:
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
                await conn.run_sync(_sync_missing_columns)
        except Exception as e:
            logger.warning(f"Lazy table creation notice: {e}")
        finally:
            _tables_initialized = True

    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
