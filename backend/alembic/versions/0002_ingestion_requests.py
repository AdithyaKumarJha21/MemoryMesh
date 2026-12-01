"""Frozen schema for 0002_ingestion_requests.

Generated from the supplied current revision-specific model definitions.
No runtime ORM schema imports or table-existence guards.
"""
from alembic import op
import sqlalchemy as sa

revision = '0002_ingestion_requests'
down_revision = '0001_persistence_foundation'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('ingestion_requests',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('workspace_id', sa.String(length=128), nullable=False),
    sa.Column('idempotency_key', sa.String(length=128), nullable=False),
    sa.Column('payload_hash', sa.String(length=64), nullable=False),
    sa.Column('memory_id', sa.String(length=36), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.ForeignKeyConstraint(['memory_id'], ['memories.id'], name=op.f('fk_ingestion_requests_memory_id_memories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ingestion_requests')),
    sa.UniqueConstraint('workspace_id', 'idempotency_key', name=op.f('uq_ingestion_requests_workspace_id'))
    )

def downgrade() -> None:
    op.drop_table('ingestion_requests')
