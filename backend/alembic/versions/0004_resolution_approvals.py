"""Frozen schema for 0004_resolution_approvals.

Generated from the supplied current revision-specific model definitions.
No runtime ORM schema imports or table-existence guards.
"""
from alembic import op
import sqlalchemy as sa

revision = '0004_resolution_approvals'
down_revision = '0003_resolution_executions'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('resolution_approvals',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('approval_id', sa.String(length=128), nullable=False),
    sa.Column('workspace_id', sa.String(length=128), nullable=False),
    sa.Column('incoming_memory_id', sa.String(length=36), nullable=False),
    sa.Column('target_memory_ids', sa.JSON(), nullable=False),
    sa.Column('authorized_action', sa.String(length=64), nullable=False),
    sa.Column('origin', sa.String(length=64), nullable=False),
    sa.Column('trusted_actor', sa.String(length=256), nullable=False),
    sa.Column('evidence_ids', sa.JSON(), nullable=False),
    sa.Column('rationale', sa.Text(), nullable=False),
    sa.Column('proposal_fingerprint', sa.String(length=64), nullable=False),
    sa.Column('approval_state', sa.String(length=32), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=False), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.ForeignKeyConstraint(['incoming_memory_id'], ['memories.id'], name=op.f('fk_resolution_approvals_incoming_memory_id_memories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_resolution_approvals')),
    sa.UniqueConstraint('approval_id', name=op.f('uq_resolution_approvals_approval_id'))
    )

def downgrade() -> None:
    op.drop_table('resolution_approvals')
