from __future__ import annotations
from collections.abc import Generator
from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.engine import URL
from pathlib import Path
from sqlalchemy.orm import Session, sessionmaker
from app.core.config import Settings
def create_engine_for(settings: Settings) -> Engine:
    kwargs: dict = {"future": True, "pool_pre_ping": True}
    if settings.database_url.startswith("sqlite"): kwargs["connect_args"] = {"check_same_thread": False, "timeout": 5}
    url: str | URL = settings.database_url
    if settings.database_url == "sqlite:///./data/memorymesh.db":
        path = Path(__file__).resolve().parents[3] / "data" / "memorymesh.db"
        url = URL.create("sqlite", database=str(path))
    engine = create_engine(url, **kwargs)
    if settings.database_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def set_sqlite_pragmas(dbapi_connection, _):
            cursor = dbapi_connection.cursor(); cursor.execute("PRAGMA foreign_keys=ON"); cursor.execute("PRAGMA busy_timeout=5000")
            if not settings.database_url.endswith(":memory:"): cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()
    return engine
def make_session_factory(engine: Engine) -> sessionmaker[Session]: return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
def get_session(factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    session = factory()
    try: yield session
    except Exception: session.rollback(); raise
    finally: session.close()
def database_ready(engine: Engine) -> bool:
    try:
        with engine.connect() as connection: connection.execute(text("SELECT 1"))
        return True
    except Exception: return False

def database_schema_ready(engine: Engine) -> bool:
    try:
        with engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
            required = {"alembic_version", "entities", "sources", "memories", "evidence", "resolution_proposals"}
            return required.issubset(tables) and connection.execute(text("SELECT version_num FROM alembic_version")).scalar() is not None
    except Exception:
        return False
