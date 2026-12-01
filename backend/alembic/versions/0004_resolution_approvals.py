"""durable resolution approvals"""
from alembic import op
import sqlalchemy as sa
revision="0004_resolution_approvals";down_revision="0003_resolution_executions";branch_labels=None;depends_on=None
def upgrade(): op.create_table("resolution_approvals",sa.Column("id",sa.String(36),primary_key=True),sa.Column("approval_id",sa.String(128),nullable=False,unique=True),sa.Column("workspace_id",sa.String(128),nullable=False),sa.Column("incoming_memory_id",sa.String(36),sa.ForeignKey("memories.id",ondelete="RESTRICT"),nullable=False),sa.Column("target_memory_ids",sa.JSON(),nullable=False),sa.Column("authorized_action",sa.String(64),nullable=False),sa.Column("origin",sa.String(64),nullable=False),sa.Column("trusted_actor",sa.String(256),nullable=False),sa.Column("evidence_ids",sa.JSON(),nullable=False),sa.Column("rationale",sa.Text(),nullable=False),sa.Column("proposal_fingerprint",sa.String(64),nullable=False),sa.Column("approval_state",sa.String(32),nullable=False),sa.Column("revoked_at",sa.DateTime(timezone=True)),sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
def downgrade(): op.drop_table("resolution_approvals")
