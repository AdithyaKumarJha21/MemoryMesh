"""Add durable request idempotency."""
from alembic import op
import sqlalchemy as sa
revision="0002_ingestion_requests"; down_revision="0001_persistence_foundation"; branch_labels=None; depends_on=None
def upgrade():
 if "ingestion_requests" not in sa.inspect(op.get_bind()).get_table_names():
  op.create_table("ingestion_requests",sa.Column("id",sa.String(36),primary_key=True),sa.Column("workspace_id",sa.String(128),nullable=False),sa.Column("idempotency_key",sa.String(128),nullable=False),sa.Column("payload_hash",sa.String(64),nullable=False),sa.Column("memory_id",sa.String(36),sa.ForeignKey("memories.id",ondelete="RESTRICT"),nullable=False),sa.Column("created_at",sa.DateTime(),nullable=False),sa.UniqueConstraint("workspace_id","idempotency_key"))
def downgrade(): op.drop_table("ingestion_requests")
