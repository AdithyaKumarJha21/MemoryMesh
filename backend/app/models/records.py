from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import CheckConstraint, Enum, ForeignKey, Index, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UtcDateTime, utc_now
from app.models.enums import AuditEventType, ConflictStatus, MemoryStatus, RelationshipType, ResolutionAction, SourceType

UUID = String(36)
def uuid_value() -> str: return str(uuid.uuid4())

class Entity(TimestampMixin, Base):
    __tablename__ = "entities"
    __table_args__ = (UniqueConstraint("workspace_id", "entity_type", "normalized_name"),)
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    workspace_id: Mapped[str] = mapped_column(String(128), default="default", nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(256), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(256), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    memories: Mapped[list["Memory"]] = relationship(back_populates="entity")

class Source(TimestampMixin, Base):
    __tablename__ = "sources"
    __table_args__ = (CheckConstraint("declared_reliability IS NULL OR (declared_reliability >= 0 AND declared_reliability <= 1)", name="declared_reliability_range"),)
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType, native_enum=False, create_constraint=True), nullable=False)
    reference: Mapped[str | None] = mapped_column(String(1024))
    description: Mapped[str | None] = mapped_column(Text)
    declared_reliability: Mapped[float | None] = mapped_column(nullable=True)
    verification_status: Mapped[str] = mapped_column(String(64), default="UNKNOWN", nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    evidence: Mapped[list["Evidence"]] = relationship(back_populates="source")

class Memory(TimestampMixin, Base):
    __tablename__ = "memories"
    __table_args__ = (CheckConstraint("valid_until IS NULL OR valid_from IS NULL OR valid_until > valid_from", name="valid_interval"), CheckConstraint("confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)", name="confidence_range"), Index("ix_memories_scope_entity_predicate_status", "workspace_id", "entity_id", "predicate", "status"))
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    logical_fact_id: Mapped[str] = mapped_column(UUID, default=uuid_value, nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(ForeignKey("entities.id", ondelete="RESTRICT"), nullable=False)
    workspace_id: Mapped[str] = mapped_column(String(128), default="default", nullable=False)
    raw_statement: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_statement: Mapped[str | None] = mapped_column(Text)
    predicate: Mapped[str | None] = mapped_column(String(256))
    object_value: Mapped[str | None] = mapped_column(Text)
    object_type: Mapped[str | None] = mapped_column(String(128))
    context_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    context_key: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    status: Mapped[MemoryStatus] = mapped_column(Enum(MemoryStatus, native_enum=False, create_constraint=True), default=MemoryStatus.PENDING_VERIFICATION, nullable=False)
    valid_from: Mapped[datetime | None] = mapped_column(UtcDateTime())
    valid_until: Mapped[datetime | None] = mapped_column(UtcDateTime())
    source_event_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    reported_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    ingested_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)
    confidence_score: Mapped[float | None] = mapped_column(nullable=True)
    confidence_method: Mapped[str | None] = mapped_column(String(128))
    version: Mapped[int] = mapped_column(default=1, nullable=False)
    embedding_vector: Mapped[list[float] | None] = mapped_column(JSON)
    embedding_model: Mapped[str | None] = mapped_column(String(256))
    embedding_dimension: Mapped[int | None] = mapped_column(nullable=True)
    additional_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    entity: Mapped[Entity] = relationship(back_populates="memories")
    evidence: Mapped[list["Evidence"]] = relationship(back_populates="memory")
    versions: Mapped[list["MemoryVersion"]] = relationship(back_populates="memory")

class MemoryVersion(Base):
    __tablename__ = "memory_versions"
    __table_args__ = (UniqueConstraint("memory_id", "version"),)
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    version: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[MemoryStatus] = mapped_column(Enum(MemoryStatus, native_enum=False, create_constraint=True), nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)
    memory: Mapped[Memory] = relationship(back_populates="versions")

class Evidence(TimestampMixin, Base):
    __tablename__ = "evidence"
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False, index=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id", ondelete="RESTRICT"), nullable=False, index=True)
    evidence_text: Mapped[str | None] = mapped_column(Text)
    evidence_reference: Mapped[str | None] = mapped_column(String(1024))
    evidence_type: Mapped[str] = mapped_column(String(64), default="SUPPORTING", nullable=False)
    reported_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    observed_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    ingested_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)
    extraction_confidence: Mapped[float | None] = mapped_column(nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    memory: Mapped[Memory] = relationship(back_populates="evidence")
    source: Mapped[Source] = relationship(back_populates="evidence")

class MemoryRelationship(Base):
    __tablename__ = "memory_relationships"
    __table_args__ = (UniqueConstraint("source_memory_id", "target_memory_id", "relationship_type"), CheckConstraint("source_memory_id <> target_memory_id", name="different_endpoints"))
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    source_memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    target_memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    relationship_type: Mapped[RelationshipType] = mapped_column(Enum(RelationshipType, native_enum=False, create_constraint=True), nullable=False)
    relationship_origin: Mapped[str] = mapped_column(String(64), default="MANUAL", nullable=False)
    relationship_confidence: Mapped[float | None] = mapped_column(nullable=True)
    verification_status: Mapped[str] = mapped_column(String(64), default="UNVERIFIED", nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)

class ResolutionDecision(Base):
    __tablename__ = "resolution_decisions"
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    incoming_memory_id: Mapped[str | None] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"))
    resolution_action: Mapped[ResolutionAction] = mapped_column(Enum(ResolutionAction, native_enum=False, create_constraint=True), nullable=False)
    decision_reason: Mapped[str | None] = mapped_column(Text)
    policy_version: Mapped[str | None] = mapped_column(String(128))
    decision_confidence: Mapped[float | None] = mapped_column(nullable=True)
    confidence_method: Mapped[str | None] = mapped_column(String(128))
    structured_decision_trace: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    requires_human_review: Mapped[bool] = mapped_column(default=False, nullable=False)
    actor_type: Mapped[str] = mapped_column(String(64), default="SYSTEM", nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)

class DecisionAffectedMemory(Base):
    __tablename__ = "decision_affected_memories"
    __table_args__ = (UniqueConstraint("decision_id", "memory_id"),)
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    decision_id: Mapped[str] = mapped_column(ForeignKey("resolution_decisions.id", ondelete="RESTRICT"), nullable=False)
    memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    role: Mapped[str] = mapped_column(String(64), default="AFFECTED", nullable=False)

class Conflict(Base):
    __tablename__ = "conflicts"
    __table_args__ = (UniqueConstraint("memory_a_id", "memory_b_id", "conflict_status"), CheckConstraint("memory_a_id < memory_b_id", name="canonical_pair"))
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    memory_a_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    memory_b_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    conflict_type: Mapped[str] = mapped_column(String(128), nullable=False)
    conflict_status: Mapped[ConflictStatus] = mapped_column(Enum(ConflictStatus, native_enum=False, create_constraint=True), default=ConflictStatus.OPEN, nullable=False)
    detection_method: Mapped[str] = mapped_column(String(128), default="MANUAL_FIXTURE", nullable=False)
    detection_score: Mapped[float | None] = mapped_column(nullable=True)
    context_overlap: Mapped[bool | None] = mapped_column()
    temporal_overlap: Mapped[bool | None] = mapped_column()
    resolution_decision_id: Mapped[str | None] = mapped_column(ForeignKey("resolution_decisions.id", ondelete="RESTRICT"))
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(UtcDateTime())

class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    event_type: Mapped[AuditEventType] = mapped_column(Enum(AuditEventType, native_enum=False, create_constraint=True), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(128), nullable=False)
    entity_id: Mapped[str] = mapped_column(UUID, nullable=False)
    actor_type: Mapped[str] = mapped_column(String(64), default="SYSTEM", nullable=False)
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)
    correlation_id: Mapped[str | None] = mapped_column(String(128), index=True)
    previous_state: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    resulting_state: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

class IngestionRequest(Base):
    __tablename__ = "ingestion_requests"
    __table_args__ = (UniqueConstraint("workspace_id", "idempotency_key"),)
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    workspace_id: Mapped[str] = mapped_column(String(128), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)

class ResolutionExecution(Base):
    __tablename__ = "resolution_executions"
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    execution_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    decision_id: Mapped[str | None] = mapped_column(ForeignKey("resolution_decisions.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)

class ResolutionApproval(Base):
    __tablename__ = "resolution_approvals"
    id: Mapped[str] = mapped_column(UUID, primary_key=True, default=uuid_value)
    approval_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    workspace_id: Mapped[str] = mapped_column(String(128), nullable=False)
    incoming_memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    target_memory_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    authorized_action: Mapped[str] = mapped_column(String(64), nullable=False)
    origin: Mapped[str] = mapped_column(String(64), nullable=False)
    trusted_actor: Mapped[str] = mapped_column(String(256), nullable=False)
    evidence_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    proposal_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    approval_state: Mapped[str] = mapped_column(String(32), default="APPROVED", nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)

class ResolutionProposal(Base):
    __tablename__ = "resolution_proposals"
    __table_args__ = (Index("ix_resolution_proposals_workspace", "workspace_id"),)
    proposal_id: Mapped[str] = mapped_column(UUID, primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(128), nullable=False)
    incoming_memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id", ondelete="RESTRICT"), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now, nullable=False)

