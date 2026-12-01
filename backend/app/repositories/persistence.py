from __future__ import annotations
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.records import Entity, Evidence, Memory, MemoryRelationship, Source
class EntityRepository:
    def __init__(self, session: Session): self.session = session
    def add(self, entity: Entity) -> Entity: self.session.add(entity); return entity
    def get(self, entity_id: str) -> Entity | None: return self.session.get(Entity, entity_id)
class SourceRepository:
    def __init__(self, session: Session): self.session = session
    def add(self, source: Source) -> Source: self.session.add(source); return source
class MemoryRepository:
    def __init__(self, session: Session): self.session = session
    def add(self, memory: Memory) -> Memory: self.session.add(memory); return memory
    def get(self, memory_id: str) -> Memory | None: return self.session.get(Memory, memory_id)
    def valid_at(self, moment: datetime, entity_id: str | None = None) -> list[Memory]:
        query = select(Memory).where((Memory.valid_from.is_(None)) | (Memory.valid_from <= moment), (Memory.valid_until.is_(None)) | (Memory.valid_until > moment))
        if entity_id: query = query.where(Memory.entity_id == entity_id)
        return list(self.session.scalars(query.order_by(Memory.valid_from, Memory.id)))
class EvidenceRepository:
    def __init__(self, session: Session): self.session = session
    def by_memory(self, memory_id: str) -> list[Evidence]: return list(self.session.scalars(select(Evidence).where(Evidence.memory_id == memory_id).order_by(Evidence.created_at)))
class RelationshipRepository:
    def __init__(self, session: Session): self.session = session
    def by_memory(self, memory_id: str) -> list[MemoryRelationship]: return list(self.session.scalars(select(MemoryRelationship).where((MemoryRelationship.source_memory_id == memory_id) | (MemoryRelationship.target_memory_id == memory_id)).order_by(MemoryRelationship.created_at)))
