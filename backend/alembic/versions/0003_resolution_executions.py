"""Frozen schema for 0003_resolution_executions.

Generated from the supplied current revision-specific model definitions.
No runtime ORM schema imports or table-existence guards.
"""
from alembic import op
import sqlalchemy as sa

revision = '0003_resolution_executions'
down_revision = '0002_ingestion_requests'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('resolution_executions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('execution_id', sa.String(length=128), nullable=False),
    sa.Column('payload_hash', sa.String(length=64), nullable=False),
    sa.Column('decision_id', sa.String(length=36), nullable=True),
    sa.Column('status', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.ForeignKeyConstraint(['decision_id'], ['resolution_decisions.id'], name=op.f('fk_resolution_executions_decision_id_resolution_decisions'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_resolution_executions')),
    sa.UniqueConstraint('execution_id', name=op.f('uq_resolution_executions_execution_id'))
    )

def downgrade() -> None:
    op.drop_table('resolution_executions')
