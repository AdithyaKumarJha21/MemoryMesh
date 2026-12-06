from __future__ import annotations

from sqlalchemy import select

from app.models.records import Conflict, Entity, Evidence, Memory, MemoryRelationship, Source
from app.schemas.api import GraphEdge, GraphNode, GraphResponse


class GraphService:
    def __init__(self, session): self.session = session

    def build(self, workspace_id="default", entity_id=None, memory_id=None):
        query = select(Memory).where(Memory.workspace_id == workspace_id)
        if entity_id: query = query.where(Memory.entity_id == entity_id)
        if memory_id: query = query.where(Memory.id == memory_id)
        memories = list(self.session.scalars(query.limit(500)))
        memory_ids = {item.id for item in memories}; entity_ids = {item.entity_id for item in memories}
        entities = list(self.session.scalars(select(Entity).where(Entity.id.in_(entity_ids)))) if entity_ids else []
        evidence = list(self.session.scalars(select(Evidence).where(Evidence.memory_id.in_(memory_ids)))) if memory_ids else []
        source_ids = {item.source_id for item in evidence}; sources = list(self.session.scalars(select(Source).where(Source.id.in_(source_ids)))) if source_ids else []
        relationships = list(self.session.scalars(select(MemoryRelationship).where((MemoryRelationship.source_memory_id.in_(memory_ids)) | (MemoryRelationship.target_memory_id.in_(memory_ids))))) if memory_ids else []
        conflicts = list(self.session.scalars(select(Conflict).where((Conflict.memory_a_id.in_(memory_ids)) | (Conflict.memory_b_id.in_(memory_ids))))) if memory_ids else []
        nodes = [GraphNode(id=item.id, label=item.canonical_name, type="entity", metadata={"workspace_id": item.workspace_id}) for item in entities]
        nodes += [GraphNode(id=item.id, label=item.raw_statement, type="memory", status=item.status.value, metadata={"valid_from": item.valid_from, "valid_until": item.valid_until, "context": item.context_json}) for item in memories]
        nodes += [GraphNode(id=item.id, label=item.name, type="source", metadata={"source_type": item.source_type.value, "verification_status": item.verification_status}) for item in sources]
        nodes += [GraphNode(id=f"conflict:{item.id}", label=item.conflict_type, type="conflict", status=item.conflict_status.value) for item in conflicts]
        edges = [GraphEdge(id=item.id, source=item.source_memory_id, target=item.target_memory_id, type=item.relationship_type.value, metadata=item.metadata_json) for item in relationships]
        edges += [GraphEdge(id=f"evidence:{item.id}", source=item.source_id, target=item.memory_id, type="EVIDENCES") for item in evidence]
        edges += [GraphEdge(id=f"entity:{item.id}", source=item.entity_id, target=item.id, type="DESCRIBES") for item in memories]
        edges += [GraphEdge(id=f"conflict:{item.id}", source=item.memory_a_id, target=item.memory_b_id, type="CONTRADICTS", metadata={"status": item.conflict_status.value}) for item in conflicts]
        return GraphResponse(nodes=nodes, edges=edges)

