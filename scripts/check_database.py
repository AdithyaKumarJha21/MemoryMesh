"""Non-destructive database connectivity and revision diagnostic."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sqlalchemy import inspect
from app.core.config import Settings
from app.db.session import create_engine_for, database_ready

settings = Settings(); engine = create_engine_for(settings)
print(f"Database reachable: {database_ready(engine)}")
if database_ready(engine): print("Tables:", ", ".join(inspect(engine).get_table_names()) or "(not migrated)")
