from __future__ import annotations
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from hashlib import sha256
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.enums import AuditEventType, MemoryStatus, SourceType
from app.models.records import AuditEvent, Entity, Evidence, IngestionRequest, Memory, MemoryVersion, Source

DATE = r"(?:(\d{4}-\d{2}-\d{2})|([A-Z][a-z]+ \d{1,2}, \d{4}))"
ENV = re.compile(r"\bin\s+(production|development|staging|testing)\b", re.I)
RUNTIME = re.compile(r"^\s*([\w][\w .-]*?)\s+(uses|runs|migrated to|upgraded to|will use)\s+([A-Za-z][\w-]*\s+(?:version\s+)?\d+(?:\.\d+)+)(.*)$", re.I)

@dataclass
class ExtractedFact:
    statement: str; entity_name: str | None = None; entity_type: str = "system"; predicate: str | None = None; object_value: str | None = None; context: dict = field(default_factory=dict); valid_from: datetime | None = None; valid_until: datetime | None = None; intent: str = "UNKNOWN"; polarity: str = "POSITIVE"; quality: str = "UNSUPPORTED"; warnings: list[str] = field(default_factory=list); requires_review: bool = True

def normalized(value: str) -> str: return " ".join(value.strip().casefold().split())
def parse_date(value: str) -> datetime:
    try: return datetime.fromisoformat(value).replace(tzinfo=UTC)
    except ValueError: return datetime.strptime(value, "%B %d, %Y").replace(tzinfo=UTC)

def normalize_datetime(value: datetime | str | None) -> datetime | None:
    if value is None or isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return parse_date(value)
    raise TypeError("structured validity boundaries must be datetimes or ISO date strings")

class RuleBasedFactExtractor:
    def preview(self, statement: str, context_hint: dict | None = None) -> ExtractedFact:
        result = ExtractedFact(statement=statement)
        if not statement.strip(): result.warnings.append("Statement is empty"); return result
        if "does not" in statement.casefold() or "n't " in statement.casefold(): result.polarity="NEGATIVE"; result.warnings.append("Negated claims require review"); return result
        match = RUNTIME.match(statement.rstrip("."))
        if not match: result.warnings.append("Unsupported deterministic pattern"); return result
        entity, verb, value, suffix = match.groups(); result.entity_name=entity.strip(); result.predicate="runtime_version"; result.object_value=value.replace(" version ", " "); result.quality="COMPLETE"; result.requires_review=False
        result.intent = "MIGRATION" if "migrated" in verb.lower() else "UPGRADE" if "upgraded" in verb.lower() else "FUTURE_CHANGE" if "will" in verb.lower() else "ASSERTION"
        found = ENV.search(suffix)
        if found: result.context["environment"] = found.group(1).casefold()
        if context_hint:
            if found and context_hint.get("environment") and context_hint["environment"].casefold() != result.context["environment"]: result.warnings.append("Context hint conflicts with statement"); result.requires_review=True; result.quality="AMBIGUOUS"
            else: result.context.update(context_hint)
        date = re.search(r"(?:on|starting)\s+" + DATE, suffix, re.I)
        if date:
            result.valid_from=parse_date(date.group(1) or date.group(2))
        return result

class IngestionService:
    def __init__(self, session: Session, failure_hook=None): self.session=session; self.extractor=RuleBasedFactExtractor(); self.failure_hook=failure_hook
    def preview(self, statement: str, context: dict | None=None) -> ExtractedFact: return self.extractor.preview(statement, context)
    def ingest(self, statement: str, source_name: str, *, context: dict | None=None, idempotency_key: str | None=None, workspace_id: str="default", structured: dict | None=None) -> tuple[Memory | None, bool, ExtractedFact]:
        fact=self.preview(statement, context)
        if structured:
            fact=ExtractedFact(statement=statement,entity_name=structured["entity_name"].strip(),entity_type=structured.get("entity_type","system"),predicate=structured["predicate"].strip(),object_value=str(structured["object_value"]),context=structured.get("context",{}),valid_from=normalize_datetime(structured.get("valid_from")),valid_until=normalize_datetime(structured.get("valid_until")),intent=structured.get("intent", "ASSERTION"),quality="COMPLETE",requires_review=False)
        payload_hash=sha256(repr((statement,source_name,workspace_id,fact.entity_name,fact.predicate,fact.object_value,sorted(fact.context.items()),fact.valid_from,fact.valid_until,(structured or {}).get("valid_from_boundary"),(structured or {}).get("valid_until_boundary"))).encode()).hexdigest()
        if idempotency_key:
            request=self.session.scalar(select(IngestionRequest).where(IngestionRequest.workspace_id==workspace_id,IngestionRequest.idempotency_key==idempotency_key))
            if request:
                if request.payload_hash != payload_hash: raise ValueError("idempotency key reused with a different payload")
                return self.session.get(Memory,request.memory_id), True, fact
        if fact.requires_review or not fact.entity_name or not fact.predicate or not fact.object_value: return None, False, fact
        key=normalized(fact.entity_name); entity=self.session.scalar(select(Entity).where(Entity.workspace_id==workspace_id,Entity.entity_type==fact.entity_type,Entity.normalized_name==key))
        if not entity: entity=Entity(workspace_id=workspace_id,canonical_name=fact.entity_name.strip(),normalized_name=key,entity_type=fact.entity_type); self.session.add(entity); self.session.flush()
        source=self.session.scalar(select(Source).where(Source.name==source_name))
        if not source: source=Source(name=source_name,source_type=SourceType.USER_INPUT); self.session.add(source); self.session.flush()
        context_key="|".join(f"{k}={v}" for k,v in sorted(fact.context.items()))
        boundary={"valid_from_boundary": structured.get("valid_from_boundary", "KNOWN" if fact.valid_from else "UNKNOWN"), "valid_until_boundary": structured.get("valid_until_boundary", "KNOWN" if fact.valid_until else "UNKNOWN")} if structured else {"valid_from_boundary":"KNOWN" if fact.valid_from else "UNKNOWN","valid_until_boundary":"UNKNOWN"}
        memory=Memory(entity_id=entity.id,workspace_id=workspace_id,raw_statement=statement,normalized_statement=normalized(statement),predicate=fact.predicate,object_value=fact.object_value,context_json=fact.context,context_key=context_key,status=MemoryStatus.PENDING_VERIFICATION,valid_from=fact.valid_from,valid_until=fact.valid_until,additional_metadata={"change_intent":fact.intent,"extraction_quality":fact.quality,**boundary} )
        try:
            self.session.add(memory); self.session.flush(); self.session.add_all([Evidence(memory_id=memory.id,source_id=source.id,evidence_text=statement),MemoryVersion(memory_id=memory.id,version=1,status=MemoryStatus.PENDING_VERIFICATION,snapshot={"raw_statement":statement}),AuditEvent(event_type=AuditEventType.MEMORY_CREATED,entity_type="memory",entity_id=memory.id,action="INGEST_PENDING")]);
            if idempotency_key: self.session.add(IngestionRequest(workspace_id=workspace_id,idempotency_key=idempotency_key,payload_hash=payload_hash,memory_id=memory.id))
            if self.failure_hook: self.failure_hook()
            self.session.commit(); return memory,False,fact
        except Exception:
            self.session.rollback(); raise
