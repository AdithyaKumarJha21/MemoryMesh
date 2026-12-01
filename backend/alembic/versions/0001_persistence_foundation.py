"""Frozen schema for 0001_persistence_foundation.

Generated from the supplied historical Batch 03 model definitions.
No runtime ORM schema imports or table-existence guards.
"""
from alembic import op
import sqlalchemy as sa

revision = '0001_persistence_foundation'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('audit_events',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('event_type', sa.Enum('ENTITY_CREATED', 'SOURCE_CREATED', 'MEMORY_CREATED', 'EVIDENCE_ATTACHED', 'RELATIONSHIP_CREATED', 'CONFLICT_RECORDED', 'DECISION_RECORDED', name='auditeventtype', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('entity_type', sa.String(length=128), nullable=False),
    sa.Column('entity_id', sa.String(length=36), nullable=False),
    sa.Column('actor_type', sa.String(length=64), nullable=False),
    sa.Column('action', sa.String(length=128), nullable=False),
    sa.Column('event_timestamp', sa.DateTime(timezone=False), nullable=False),
    sa.Column('correlation_id', sa.String(length=128), nullable=True),
    sa.Column('previous_state', sa.JSON(), nullable=True),
    sa.Column('resulting_state', sa.JSON(), nullable=True),
    sa.Column('metadata_json', sa.JSON(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_events'))
    )
    op.create_index(op.f('ix_audit_events_correlation_id'), 'audit_events', ['correlation_id'], unique=False)
    op.create_table('entities',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('workspace_id', sa.String(length=128), nullable=False),
    sa.Column('canonical_name', sa.String(length=256), nullable=False),
    sa.Column('normalized_name', sa.String(length=256), nullable=False),
    sa.Column('entity_type', sa.String(length=128), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('metadata_json', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=False), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_entities')),
    sa.UniqueConstraint('workspace_id', 'entity_type', 'normalized_name', name=op.f('uq_entities_workspace_id'))
    )
    op.create_table('sources',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('name', sa.String(length=256), nullable=False),
    sa.Column('source_type', sa.Enum('USER_INPUT', 'DOCUMENT', 'SYSTEM_LOG', 'API', 'VERIFIED_RECORD', 'MANUAL_REVIEW', 'OTHER', name='sourcetype', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('reference', sa.String(length=1024), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('declared_reliability', sa.Float(), nullable=True),
    sa.Column('verification_status', sa.String(length=64), nullable=False),
    sa.Column('metadata_json', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=False), nullable=False),
    sa.CheckConstraint('declared_reliability IS NULL OR (declared_reliability >= 0 AND declared_reliability <= 1)', name=op.f('ck_sources_declared_reliability_range')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sources'))
    )
    op.create_table('memories',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('logical_fact_id', sa.String(length=36), nullable=False),
    sa.Column('entity_id', sa.String(length=36), nullable=False),
    sa.Column('workspace_id', sa.String(length=128), nullable=False),
    sa.Column('raw_statement', sa.Text(), nullable=False),
    sa.Column('normalized_statement', sa.Text(), nullable=True),
    sa.Column('predicate', sa.String(length=256), nullable=True),
    sa.Column('object_value', sa.Text(), nullable=True),
    sa.Column('object_type', sa.String(length=128), nullable=True),
    sa.Column('context_json', sa.JSON(), nullable=False),
    sa.Column('context_key', sa.String(length=512), nullable=False),
    sa.Column('status', sa.Enum('ACTIVE', 'SUPERSEDED', 'PENDING_VERIFICATION', 'DISPUTED', 'REJECTED', 'SCHEDULED', 'EXPIRED', name='memorystatus', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('valid_from', sa.DateTime(timezone=False), nullable=True),
    sa.Column('valid_until', sa.DateTime(timezone=False), nullable=True),
    sa.Column('source_event_at', sa.DateTime(timezone=False), nullable=True),
    sa.Column('reported_at', sa.DateTime(timezone=False), nullable=True),
    sa.Column('ingested_at', sa.DateTime(timezone=False), nullable=False),
    sa.Column('confidence_score', sa.Float(), nullable=True),
    sa.Column('confidence_method', sa.String(length=128), nullable=True),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('embedding_vector', sa.JSON(), nullable=True),
    sa.Column('embedding_model', sa.String(length=256), nullable=True),
    sa.Column('embedding_dimension', sa.Integer(), nullable=True),
    sa.Column('additional_metadata', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=False), nullable=False),
    sa.CheckConstraint('confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)', name=op.f('ck_memories_confidence_range')),
    sa.CheckConstraint('valid_until IS NULL OR valid_from IS NULL OR valid_until > valid_from', name=op.f('ck_memories_valid_interval')),
    sa.ForeignKeyConstraint(['entity_id'], ['entities.id'], name=op.f('fk_memories_entity_id_entities'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_memories'))
    )
    op.create_index(op.f('ix_memories_logical_fact_id'), 'memories', ['logical_fact_id'], unique=False)
    op.create_index('ix_memories_scope_entity_predicate_status', 'memories', ['workspace_id', 'entity_id', 'predicate', 'status'], unique=False)
    op.create_table('evidence',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('memory_id', sa.String(length=36), nullable=False),
    sa.Column('source_id', sa.String(length=36), nullable=False),
    sa.Column('evidence_text', sa.Text(), nullable=True),
    sa.Column('evidence_reference', sa.String(length=1024), nullable=True),
    sa.Column('evidence_type', sa.String(length=64), nullable=False),
    sa.Column('reported_at', sa.DateTime(timezone=False), nullable=True),
    sa.Column('observed_at', sa.DateTime(timezone=False), nullable=True),
    sa.Column('ingested_at', sa.DateTime(timezone=False), nullable=False),
    sa.Column('extraction_confidence', sa.Float(), nullable=True),
    sa.Column('metadata_json', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=False), nullable=False),
    sa.ForeignKeyConstraint(['memory_id'], ['memories.id'], name=op.f('fk_evidence_memory_id_memories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], name=op.f('fk_evidence_source_id_sources'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_evidence'))
    )
    op.create_index(op.f('ix_evidence_memory_id'), 'evidence', ['memory_id'], unique=False)
    op.create_index(op.f('ix_evidence_source_id'), 'evidence', ['source_id'], unique=False)
    op.create_table('memory_relationships',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('source_memory_id', sa.String(length=36), nullable=False),
    sa.Column('target_memory_id', sa.String(length=36), nullable=False),
    sa.Column('relationship_type', sa.Enum('SUPERSEDES', 'CONTRADICTS', 'SUPPORTS', 'DERIVED_FROM', 'DEPENDS_ON', 'RELATED_TO', 'REFINES', name='relationshiptype', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('relationship_origin', sa.String(length=64), nullable=False),
    sa.Column('relationship_confidence', sa.Float(), nullable=True),
    sa.Column('verification_status', sa.String(length=64), nullable=False),
    sa.Column('metadata_json', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.CheckConstraint('source_memory_id <> target_memory_id', name=op.f('ck_memory_relationships_different_endpoints')),
    sa.ForeignKeyConstraint(['source_memory_id'], ['memories.id'], name=op.f('fk_memory_relationships_source_memory_id_memories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['target_memory_id'], ['memories.id'], name=op.f('fk_memory_relationships_target_memory_id_memories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_memory_relationships')),
    sa.UniqueConstraint('source_memory_id', 'target_memory_id', 'relationship_type', name=op.f('uq_memory_relationships_source_memory_id'))
    )
    op.create_table('memory_versions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('memory_id', sa.String(length=36), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('status', sa.Enum('ACTIVE', 'SUPERSEDED', 'PENDING_VERIFICATION', 'DISPUTED', 'REJECTED', 'SCHEDULED', 'EXPIRED', name='memorystatus', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('snapshot', sa.JSON(), nullable=False),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.ForeignKeyConstraint(['memory_id'], ['memories.id'], name=op.f('fk_memory_versions_memory_id_memories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_memory_versions')),
    sa.UniqueConstraint('memory_id', 'version', name=op.f('uq_memory_versions_memory_id'))
    )
    op.create_table('resolution_decisions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('incoming_memory_id', sa.String(length=36), nullable=True),
    sa.Column('resolution_action', sa.Enum('INSERT_NEW', 'REPLACE', 'MODIFY', 'COEXIST', 'REJECT', 'MERGE_DUPLICATE', 'DEFER_FOR_REVIEW', name='resolutionaction', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('decision_reason', sa.Text(), nullable=True),
    sa.Column('policy_version', sa.String(length=128), nullable=True),
    sa.Column('decision_confidence', sa.Float(), nullable=True),
    sa.Column('confidence_method', sa.String(length=128), nullable=True),
    sa.Column('structured_decision_trace', sa.JSON(), nullable=False),
    sa.Column('requires_human_review', sa.Boolean(), nullable=False),
    sa.Column('actor_type', sa.String(length=64), nullable=False),
    sa.Column('metadata_json', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.ForeignKeyConstraint(['incoming_memory_id'], ['memories.id'], name=op.f('fk_resolution_decisions_incoming_memory_id_memories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_resolution_decisions'))
    )
    op.create_table('conflicts',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('memory_a_id', sa.String(length=36), nullable=False),
    sa.Column('memory_b_id', sa.String(length=36), nullable=False),
    sa.Column('conflict_type', sa.String(length=128), nullable=False),
    sa.Column('conflict_status', sa.Enum('OPEN', 'UNDER_REVIEW', 'RESOLVED', 'DISMISSED', name='conflictstatus', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('detection_method', sa.String(length=128), nullable=False),
    sa.Column('detection_score', sa.Float(), nullable=True),
    sa.Column('context_overlap', sa.Boolean(), nullable=True),
    sa.Column('temporal_overlap', sa.Boolean(), nullable=True),
    sa.Column('resolution_decision_id', sa.String(length=36), nullable=True),
    sa.Column('metadata_json', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=False), nullable=False),
    sa.Column('resolved_at', sa.DateTime(timezone=False), nullable=True),
    sa.CheckConstraint('memory_a_id < memory_b_id', name=op.f('ck_conflicts_canonical_pair')),
    sa.ForeignKeyConstraint(['memory_a_id'], ['memories.id'], name=op.f('fk_conflicts_memory_a_id_memories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['memory_b_id'], ['memories.id'], name=op.f('fk_conflicts_memory_b_id_memories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['resolution_decision_id'], ['resolution_decisions.id'], name=op.f('fk_conflicts_resolution_decision_id_resolution_decisions'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_conflicts')),
    sa.UniqueConstraint('memory_a_id', 'memory_b_id', 'conflict_status', name=op.f('uq_conflicts_memory_a_id'))
    )
    op.create_table('decision_affected_memories',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('decision_id', sa.String(length=36), nullable=False),
    sa.Column('memory_id', sa.String(length=36), nullable=False),
    sa.Column('role', sa.String(length=64), nullable=False),
    sa.ForeignKeyConstraint(['decision_id'], ['resolution_decisions.id'], name=op.f('fk_decision_affected_memories_decision_id_resolution_decisions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['memory_id'], ['memories.id'], name=op.f('fk_decision_affected_memories_memory_id_memories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_decision_affected_memories')),
    sa.UniqueConstraint('decision_id', 'memory_id', name=op.f('uq_decision_affected_memories_decision_id'))
    )

def downgrade() -> None:
    op.drop_table('decision_affected_memories')
    op.drop_table('conflicts')
    op.drop_table('resolution_decisions')
    op.drop_table('memory_versions')
    op.drop_table('memory_relationships')
    op.drop_index(op.f('ix_evidence_source_id'), table_name='evidence')
    op.drop_index(op.f('ix_evidence_memory_id'), table_name='evidence')
    op.drop_table('evidence')
    op.drop_index('ix_memories_scope_entity_predicate_status', table_name='memories')
    op.drop_index(op.f('ix_memories_logical_fact_id'), table_name='memories')
    op.drop_table('memories')
    op.drop_table('sources')
    op.drop_table('entities')
    op.drop_index(op.f('ix_audit_events_correlation_id'), table_name='audit_events')
    op.drop_table('audit_events')
