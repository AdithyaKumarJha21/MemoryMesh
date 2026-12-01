"""resolution execution identity

Revision ID: 0003_resolution_executions
Revises: 0002_ingestion_requests
"""
from alembic import op
import sqlalchemy as sa
revision="0003_resolution_executions";down_revision="0002_ingestion_requests";branch_labels=None;depends_on=None
def upgrade(): op.create_table("resolution_executions",sa.Column("id",sa.String(36),primary_key=True),sa.Column("execution_id",sa.String(128),nullable=False,unique=True),sa.Column("payload_hash",sa.String(64),nullable=False),sa.Column("decision_id",sa.String(36),sa.ForeignKey("resolution_decisions.id",ondelete="RESTRICT")),sa.Column("status",sa.String(32),nullable=False),sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
def downgrade(): op.drop_table("resolution_executions")
