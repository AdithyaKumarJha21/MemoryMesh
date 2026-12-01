"""Production ingestion-to-resolution orchestration.

This service composes the existing bounded services.  It does not turn model
output into authority: automatic approvals require a persisted, verified source
and a deterministic action-specific policy.  Every other proposal is retained
and a separate persisted DEFER_FOR_REVIEW proposal records the safe outcome.
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select

from app.models.enums import ResolutionAction, SourceType
from app.models.records import Evidence, ResolutionApproval, ResolutionDecision, ResolutionExecution, Source
from app.schemas.execution import ExecutionRequest, ExecutionStatus
from app.schemas.pipeline import CandidateReference, MemoryPipelineResult, PipelineStatus
from app.schemas.resolution import EvidenceKind, ResolutionProposal, TrustedAuthorization
from app.services.contradiction.integration import ConflictIntegrationService
from app.services.contradiction.engine import ContradictionEngine
from app.services.ingestion import IngestionService
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.executor import ResolutionExecutor
from app.services.resolution.planner import ResolutionPlanner
from app.services.resolution.proposal_builder import ProposalBuilder
from app.services.resolution.proposals import ProposalRepository
from app.services.semantic import EmbeddingService, HybridCandidateService
from app.services.temporal.engine import TemporalEngine


class MemoryPipeline:
    """Reusable, conservative production memory processing operation."""

    _POLICY_ACTIONS = {
        ResolutionAction.INSERT_NEW,
        ResolutionAction.COEXIST,
        ResolutionAction.REPLACE,
        ResolutionAction.MERGE_DUPLICATE,
    }

    def __init__(self, session, *, ingestion=None, embeddings=None, candidates=None,
                 contradiction=None, temporal=None, planner=None, builder=None,
                 executor=None):
        self.session = session
        self.ingestion = ingestion or IngestionService(session)
        self.embeddings = embeddings or EmbeddingService()
        self.candidates = candidates or HybridCandidateService()
        self.contradiction = contradiction or ContradictionEngine()
        self.temporal = temporal or TemporalEngine()
        self.planner = planner or ResolutionPlanner()
        self.builder = builder or ProposalBuilder(session)
        self.executor = executor or ResolutionExecutor(session)

    def _verified_evidence_ids(self, memory_id: str) -> list[str]:
        rows = self.session.execute(
            select(Evidence, Source).join(Source, Evidence.source_id == Source.id)
            .where(Evidence.memory_id == memory_id)
        ).all()
        return [evidence.id for evidence, source in rows if (
            source.source_type == SourceType.VERIFIED_RECORD
            and source.verification_status == "VERIFIED"
        )]

    @staticmethod
    def _planner_authorizations(memory_id, workspace_id, verified_ids):
        if not verified_ids:
            return []
        return [
            TrustedAuthorization(
                incoming_memory_id=memory_id,
                authorized_action=action,
                evidence_ids=verified_ids,
                kind=EvidenceKind.VERIFIED_EVIDENCE,
                trusted_actor="internal-policy-service",
                scope={"workspace_id": workspace_id},
                reason="Synthetic test fixtures aside, this requires a persisted VERIFIED_RECORD source.",
            )
            for action in (ResolutionAction.INSERT_NEW, ResolutionAction.COEXIST)
        ]

    def _persist_policy_approval(self, proposal, workspace_id, evidence_ids):
        """Create/reuse an internal approval only after durable proposal binding."""
        approval_id = f"policy:{proposal.proposal_id}"
        existing = self.session.scalar(
            select(ResolutionApproval).where(ResolutionApproval.approval_id == approval_id)
        )
        if existing:
            if existing.proposal_fingerprint != proposal.fingerprint():
                raise ValueError("policy approval identity conflicts with proposal fingerprint")
            return existing
        approval = ResolutionApproval(
            approval_id=approval_id,
            workspace_id=workspace_id,
            incoming_memory_id=proposal.incoming_memory_id,
            target_memory_ids=proposal.target_memory_ids,
            authorized_action=proposal.action.value,
            origin="INTERNAL_POLICY",
            trusted_actor="internal-policy-service",
            evidence_ids=evidence_ids,
            rationale="Deterministic policy action backed by persisted verified-record evidence.",
            proposal_fingerprint=proposal.fingerprint(),
            approval_state="APPROVED",
        )
        ApprovalProvider(self.session).create_policy(approval)
        self.session.commit()
        return approval

    @staticmethod
    def _execution_id(proposal):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"pipeline:{proposal.proposal_id}:{proposal.fingerprint()}"))

    def _deferred_proposal(self, planning, reason):
        return planning.model_copy(update={
            "action": ResolutionAction.DEFER_FOR_REVIEW,
            "reason_codes": [*planning.reason_codes, reason],
            "explanation": f"{planning.explanation} Execution deferred pending trusted review.",
            "requires_review": True,
        })

    def _completed_replay(self, memory_id):
        """Return an existing completed pipeline decision for an ingestion replay.

        A repeated idempotent ingestion must never rebuild a proposal from the
        lifecycle state that the first execution already changed.
        """
        decisions = self.session.scalars(
            select(ResolutionDecision).where(ResolutionDecision.incoming_memory_id == memory_id)
        )
        for decision in decisions:
            proposal_id = (decision.structured_decision_trace or {}).get("proposal_id")
            if not proposal_id:
                continue
            proposal = ProposalRepository(self.session).get(proposal_id)
            execution = self.session.scalar(
                select(ResolutionExecution).where(ResolutionExecution.decision_id == decision.id)
            )
            if proposal and execution and execution.status == "APPLIED":
                return proposal, decision, execution
        return None

    def continue_local_review(self, proposal_id: str, approval_id: str, execution_id: str | None = None):
        """Internal continuation after the local trusted-review flow created approval."""
        proposal = ProposalRepository(self.session).get(proposal_id)
        if proposal is None:
            raise ValueError("persisted proposal was not found")
        request = ExecutionRequest(
            execution_id=execution_id or self._execution_id(proposal),
            proposal_id=proposal.proposal_id,
            expected_proposal_fingerprint=proposal.fingerprint(),
            approval_id=approval_id,
        )
        return self.executor.execute(request)

    def process(self, statement: str, source_name: str, *, context: dict | None = None,
                idempotency_key: str | None = None, workspace_id: str = "default",
                structured: dict | None = None, reference_at: datetime | None = None) -> MemoryPipelineResult:
        reference_at = reference_at or datetime.now(UTC)
        memory, replayed, extracted = self.ingestion.ingest(
            statement, source_name, context=context, idempotency_key=idempotency_key,
            workspace_id=workspace_id, structured=structured,
        )
        if memory is None:
            return MemoryPipelineResult(
                ingestion_outcome="REVIEW_REQUIRED", processing_status=PipelineStatus.INGESTION_REVIEW_REQUIRED,
                authorization_outcome="NOT_APPLICABLE", reason_codes=["INGESTION_REVIEW_REQUIRED"],
                warnings=extracted.warnings, model_availability={"embedding": False, "nli": False},
            )

        if replayed:
            completed = self._completed_replay(memory.id)
            if completed:
                proposal, decision, _execution = completed
                deferred = proposal.action == ResolutionAction.DEFER_FOR_REVIEW
                return MemoryPipelineResult(
                    incoming_memory_id=memory.id, ingestion_outcome="INGESTED", replayed=True,
                    processing_status=PipelineStatus.DEFERRED_FOR_REVIEW if deferred else PipelineStatus.PROCESSED,
                    proposed_action=proposal.action, persisted_proposal_id=proposal.proposal_id,
                    execution_proposal_id=proposal.proposal_id,
                    authorization_outcome="REPLAYED_COMPLETED_EXECUTION",
                    executed_action=proposal.action, execution_status=ExecutionStatus.ALREADY_APPLIED.value,
                    decision_id=decision.id, affected_memory_ids=proposal.target_memory_ids,
                    review_required=deferred, reason_codes=["IDEMPOTENT_INGESTION_REPLAY"],
                    model_availability={"embedding": False, "nli": False},
                )

        warnings: list[str] = []
        try:
            analysis = ConflictIntegrationService(
                self.session, engine=self.contradiction, embeddings=self.embeddings,
                candidates=self.candidates,
            ).analyze(memory)
            warnings.extend(analysis.warnings)
            comparisons = analysis.comparisons
            conflict_ids = analysis.persisted_conflict_ids
            embedding_available = analysis.embedding_available
        except Exception as error:
            # Candidate/model analysis failure never grants authority.  Planning remains
            # conservative and preserves the ingested pending fact for review.
            comparisons, conflict_ids, embedding_available = [], [], False
            warnings.append(f"contradiction analysis unavailable: {error}")

        try:
            candidates = self.candidates.search(self.session, memory, top_k=25)
            candidate_memories = [self.session.get(type(memory), item.memory_id) for item in candidates]
            candidate_memories = [item for item in candidate_memories if item is not None]
        except Exception as error:
            candidates, candidate_memories = [], []
            warnings.append(f"candidate retrieval unavailable: {error}")

        assessments = []
        for candidate in candidate_memories:
            try:
                assessments.append(self.temporal.assess(candidate, memory, reference_at))
            except Exception as error:
                warnings.append(f"temporal assessment unavailable for {candidate.id}: {error}")

        verified_ids = self._verified_evidence_ids(memory.id)
        planning = self.planner.plan(
            memory, candidate_memories, comparisons, assessments, reference_at,
            source_verified=bool(verified_ids), candidates_complete=not any("candidate retrieval unavailable" in item for item in warnings),
            authorizations=self._planner_authorizations(memory.id, workspace_id, verified_ids),
        )
        proposal_row = self.builder.build_and_persist(planning)
        if proposal_row is None:
            return MemoryPipelineResult(
                incoming_memory_id=memory.id, ingestion_outcome="INGESTED", replayed=replayed,
                processing_status=PipelineStatus.SKIPPED_INCORPORATED, authorization_outcome="NOT_APPLICABLE",
                candidate_references=[CandidateReference(**item.__dict__) for item in candidates],
                contradiction_classifications=[item.classification.value for item in comparisons],
                temporal_assessments=[item.model_dump(mode="json") for item in assessments],
                conflict_ids=conflict_ids, review_required=False,
                reason_codes=["ALREADY_INCORPORATED"], warnings=warnings,
                model_availability={"embedding": embedding_available, "nli": not any("NLI_UNAVAILABLE" in item.reason_codes for item in comparisons)},
            )
        self.session.commit()
        proposal = ProposalRepository(self.session).get(proposal_row.proposal_id)

        execution_proposal = proposal
        approval_id = None
        authorization = "REVIEW_REQUIRED"
        if proposal.action in self._POLICY_ACTIONS and verified_ids:
            approval = self._persist_policy_approval(proposal, workspace_id, verified_ids)
            approval_id, authorization = approval.approval_id, "INTERNAL_POLICY_APPROVED"
        elif proposal.action != ResolutionAction.DEFER_FOR_REVIEW:
            deferred = self.builder.build_and_persist(self._deferred_proposal(planning, "TRUSTED_REVIEW_REQUIRED"))
            self.session.commit()
            execution_proposal = ProposalRepository(self.session).get(deferred.proposal_id)
            authorization = "DEFERRED_PENDING_TRUSTED_REVIEW"
        else:
            authorization = "DEFERRED_PENDING_TRUSTED_REVIEW"

        request = ExecutionRequest(
            execution_id=self._execution_id(execution_proposal), proposal_id=execution_proposal.proposal_id,
            expected_proposal_fingerprint=execution_proposal.fingerprint(), approval_id=approval_id,
        )
        try:
            executed = self.executor.execute(request)
        except Exception as error:
            warnings.append(f"execution failed: {error}")
            executed = None

        status = PipelineStatus.PROCESSED
        if executed is None or executed.status in {ExecutionStatus.FAILED, ExecutionStatus.PRECONDITION_FAILED, ExecutionStatus.UNAUTHORIZED}:
            status = PipelineStatus.EXECUTION_FAILED
        elif executed.status == ExecutionStatus.DEFERRED:
            status = PipelineStatus.DEFERRED_FOR_REVIEW
        return MemoryPipelineResult(
            incoming_memory_id=memory.id, ingestion_outcome="INGESTED", replayed=replayed,
            processing_status=status,
            candidate_references=[CandidateReference(**item.__dict__) for item in candidates],
            contradiction_classifications=[item.classification.value for item in comparisons],
            temporal_assessments=[item.model_dump(mode="json") for item in assessments],
            proposed_action=proposal.action, persisted_proposal_id=proposal.proposal_id,
            execution_proposal_id=execution_proposal.proposal_id, authorization_outcome=authorization,
            approval_id=approval_id,
            executed_action=execution_proposal.action if executed and executed.status in {ExecutionStatus.APPLIED, ExecutionStatus.DEFERRED, ExecutionStatus.ALREADY_APPLIED} else None,
            execution_status=executed.status.value if executed else ExecutionStatus.FAILED.value,
            decision_id=executed.decision_id if executed else None,
            affected_memory_ids=proposal.target_memory_ids, conflict_ids=conflict_ids,
            review_required=execution_proposal.action == ResolutionAction.DEFER_FOR_REVIEW,
            reason_codes=[*planning.reason_codes, *(executed.reason_codes if executed else ["EXECUTION_EXCEPTION"])],
            warnings=warnings + (executed.warnings if executed else []),
            model_availability={"embedding": embedding_available, "nli": not any("NLI_UNAVAILABLE" in item.reason_codes for item in comparisons)},
        )
