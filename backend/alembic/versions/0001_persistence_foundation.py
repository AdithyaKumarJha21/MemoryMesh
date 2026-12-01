"""Create the Batch 03 persistence foundation.

Revision ID: 0001_persistence_foundation
Revises:
"""
from alembic import op
from app.db.base import Base
import app.models  # noqa: F401

revision = "0001_persistence_foundation"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())

def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
