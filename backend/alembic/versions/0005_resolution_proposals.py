"""Frozen schema for 0005_resolution_proposals.

Generated from the supplied current revision-specific model definitions.
No runtime ORM schema imports or table-existence guards.
"""
from alembic import op
import sqlalchemy as sa

revision = '0005_resolution_proposals'
down_revision = '0004_resolution_approvals'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('resolution_proposals',
    sa.Column('proposal_id', sa.String(length=36), nullable=False),
    sa.Column('workspace_id', sa.String(length=128), nullable=False),
    sa.Column('incoming_memory_id', sa.String(length=36), nullable=False),
    sa.Column('action', sa.String(length=64), nullable=False),
    sa.Column('payload_json', sa.JSON(), nullable=False),
    sa.Column('fingerprint', sa.String(length=64), nullable=False),
    sa.Column('policy_version', sa.String(length=128), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.ForeignKeyConstraint(['incoming_memory_id'], ['memories.id'], name=op.f('fk_resolution_proposals_incoming_memory_id_memories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('proposal_id', name=op.f('pk_resolution_proposals'))
    )
    op.create_index('ix_resolution_proposals_workspace', 'resolution_proposals', ['workspace_id'], unique=False)

def downgrade() -> None:
    op.drop_index('ix_resolution_proposals_workspace', table_name='resolution_proposals')
    op.drop_table('resolution_proposals')
