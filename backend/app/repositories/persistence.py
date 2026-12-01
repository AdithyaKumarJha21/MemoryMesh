from __future__ import annotations
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.enums import ConflictStatus
from app.models.records import Conflict, Entity, Evidence, Memory, MemoryRelationship, Source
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

class ConflictRepository:
    def __init__(self, session: Session): self.session = session
    @staticmethod
    def pair(left: str, right: str) -> tuple[str, str]:
        if left == right: raise ValueError("a conflict requires distinct memories")
        return tuple(sorted((left, right)))
    def add(self, conflict: Conflict) -> Conflict: self.session.add(conflict); return conflict
    def get(self, conflict_id: str) -> Conflict | None: return self.session.get(Conflict, conflict_id)
    def find(self, left: str, right: str, status: ConflictStatus | None = None) -> Conflict | None:
        a, b = self.pair(left, right); query = select(Conflict).where(Conflict.memory_a_id == a, Conflict.memory_b_id == b)
        if status is not None: query = query.where(Conflict.conflict_status == status)
        return self.session.scalar(query.order_by(Conflict.created_at.desc()))
    def involving(self, memory_id: str, limit: int = 100, offset: int = 0) -> list[Conflict]:
        return list(self.session.scalars(select(Conflict).where((Conflict.memory_a_id == memory_id) | (Conflict.memory_b_id == memory_id)).order_by(Conflict.created_at.desc(), Conflict.id).offset(offset).limit(limit)))
    def unresolved(self, limit: int = 100, offset: int = 0) -> list[Conflict]: return self.by_status(ConflictStatus.OPEN, limit, offset) + self.by_status(ConflictStatus.UNDER_REVIEW, limit, offset)
    def by_status(self, status: ConflictStatus, limit: int = 100, offset: int = 0) -> list[Conflict]: return list(self.session.scalars(select(Conflict).where(Conflict.conflict_status == status).order_by(Conflict.created_at.desc(), Conflict.id).offset(offset).limit(limit)))
    def evidence(self, conflict_id: str) -> dict | None:
        conflict = self.get(conflict_id); return None if conflict is None else conflict.metadata_json
