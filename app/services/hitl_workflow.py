"""
Human-in-the-Loop (HITL) workflow management for high-stakes decisions.

Implements pause/resume pattern for decisions requiring human approval,
with timeout and escalation handling.
"""

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)


class ApprovalStatus(Enum):
    """Status of approval workflow."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    ESCALATED = "escalated"


@dataclass
class ApprovalRequest:
    """Request for human approval of a high-stakes decision."""

    approval_id: str
    orchestration_id: str
    agent_name: str
    decision_type: str
    decision_summary: str
    risk_level: str  # low, medium, high, critical
    details: Dict[str, Any]
    timestamp_created: datetime
    timestamp_expires: datetime
    status: ApprovalStatus = ApprovalStatus.PENDING
    approval_timestamp: Optional[datetime] = None
    approver_id: Optional[str] = None
    approval_notes: Optional[str] = None
    escalation_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "approval_id": self.approval_id,
            "orchestration_id": self.orchestration_id,
            "agent_name": self.agent_name,
            "decision_type": self.decision_type,
            "decision_summary": self.decision_summary,
            "risk_level": self.risk_level,
            "details": self.details,
            "status": self.status.value,
            "timestamp_created": self.timestamp_created.isoformat(),
            "timestamp_expires": self.timestamp_expires.isoformat(),
            "approval_timestamp": (
                self.approval_timestamp.isoformat()
                if self.approval_timestamp
                else None
            ),
            "approver_id": self.approver_id,
            "approval_notes": self.approval_notes,
            "time_pending_seconds": (
                datetime.utcnow() - self.timestamp_created
            ).total_seconds(),
        }

    def is_expired(self) -> bool:
        """Check if approval request has expired."""
        return datetime.utcnow() > self.timestamp_expires

    def time_remaining_seconds(self) -> float:
        """Get remaining time before expiration."""
        return (self.timestamp_expires - datetime.utcnow()).total_seconds()


@dataclass
class PausedTask:
    """Represents a paused task waiting for approval."""

    task_id: str
    orchestration_id: str
    agent_name: str
    approval_id: str
    task_detail: Dict[str, Any]
    pause_timestamp: datetime
    resume_callback: Optional[Callable] = None

    async def resume(self) -> None:
        """Resume the paused task."""
        if self.resume_callback:
            await self.resume_callback()
            logger.info(f"Resumed task: {self.task_id}")


class HITLWorkflowManager:
    """
    Human-in-the-Loop workflow manager for high-stakes decisions.

    Manages approval workflows, pause/resume, escalation, and audit trails.
    """

    # Configuration
    DEFAULT_APPROVAL_TIMEOUT_MINUTES = 30
    MAX_RETRIES = 3
    ESCALATION_TIMEOUT_MINUTES = 60

    def __init__(self):
        """Initialize HITL workflow manager."""
        self.logger = logging.getLogger(f"{__name__}.HITLWorkflowManager")
        self.pending_approvals: Dict[str, ApprovalRequest] = {}
        self.paused_tasks: Dict[str, PausedTask] = {}
        self.approval_history: list = []
        self.audit_log: list = []
        self.logger.info("HITL Workflow Manager initialized")

    async def request_approval(
        self,
        orchestration_id: str,
        agent_name: str,
        decision_type: str,
        decision_summary: str,
        risk_level: str,
        details: Dict[str, Any],
        timeout_minutes: int = DEFAULT_APPROVAL_TIMEOUT_MINUTES,
    ) -> ApprovalRequest:
        """
        Submit a decision for human approval.

        Args:
            orchestration_id: ID of the orchestration workflow
            agent_name: Name of the agent requesting approval
            decision_type: Type of decision (e.g., "high_cost_reroute")
            decision_summary: Human-readable summary
            risk_level: Risk classification (low, medium, high, critical)
            details: Detailed decision parameters
            timeout_minutes: Minutes until approval expires

        Returns:
            ApprovalRequest object with unique ID
        """
        approval_id = f"approval-{uuid.uuid4().hex[:12]}"
        now = datetime.utcnow()
        expires = now + timedelta(minutes=timeout_minutes)

        approval = ApprovalRequest(
            approval_id=approval_id,
            orchestration_id=orchestration_id,
            agent_name=agent_name,
            decision_type=decision_type,
            decision_summary=decision_summary,
            risk_level=risk_level,
            details=details,
            timestamp_created=now,
            timestamp_expires=expires,
        )

        self.pending_approvals[approval_id] = approval
        self._audit_log("APPROVAL_REQUESTED", approval_id, approval.to_dict())

        self.logger.info(
            f"Approval requested: {decision_type} ({risk_level}) "
            f"[{approval_id}] for orchestration {orchestration_id}"
        )

        return approval

    async def pause_task(
        self,
        orchestration_id: str,
        agent_name: str,
        approval_id: str,
        task_detail: Dict[str, Any],
        resume_callback: Optional[Callable] = None,
    ) -> PausedTask:
        """
        Pause a task pending human approval.

        Args:
            orchestration_id: ID of the orchestration
            agent_name: Name of the agent whose task is paused
            approval_id: ID of the approval request
            task_detail: Details of the paused task
            resume_callback: Async callback to resume the task

        Returns:
            PausedTask object
        """
        task_id = f"task-{uuid.uuid4().hex[:12]}"
        now = datetime.utcnow()

        paused_task = PausedTask(
            task_id=task_id,
            orchestration_id=orchestration_id,
            agent_name=agent_name,
            approval_id=approval_id,
            task_detail=task_detail,
            pause_timestamp=now,
            resume_callback=resume_callback,
        )

        self.paused_tasks[task_id] = paused_task
        self._audit_log("TASK_PAUSED", task_id, paused_task.__dict__)

        self.logger.info(
            f"Task paused: {task_id} "
            f"[orchestration: {orchestration_id}] "
            f"[approval: {approval_id}]"
        )

        return paused_task

    async def approve_decision(
        self,
        approval_id: str,
        approver_id: str,
        notes: str = "",
    ) -> Dict[str, Any]:
        """
        Approve a pending decision.

        Args:
            approval_id: ID of the approval request
            approver_id: ID of the human approver
            notes: Optional approval notes

        Returns:
            Result with approval details and paused tasks to resume
        """
        if approval_id not in self.pending_approvals:
            raise ValueError(f"Approval not found: {approval_id}")

        approval = self.pending_approvals[approval_id]

        if approval.status != ApprovalStatus.PENDING:
            raise ValueError(
                f"Approval is not pending. Status: {approval.status.value}"
            )

        if approval.is_expired():
            approval.status = ApprovalStatus.EXPIRED
            self._audit_log("APPROVAL_EXPIRED", approval_id, approval.to_dict())
            raise ValueError(f"Approval has expired: {approval_id}")

        now = datetime.utcnow()
        approval.status = ApprovalStatus.APPROVED
        approval.approval_timestamp = now
        approval.approver_id = approver_id
        approval.approval_notes = notes

        self.approval_history.append(approval)
        self._audit_log("DECISION_APPROVED", approval_id, approval.to_dict())

        # Find paused tasks for this approval
        tasks_to_resume = [
            task for task in self.paused_tasks.values()
            if task.approval_id == approval_id
        ]

        self.logger.info(
            f"Approved: {approval_id} "
            f"[approver: {approver_id}] "
            f"[resuming {len(tasks_to_resume)} tasks]"
        )

        return {
            "status": "success",
            "approval_id": approval_id,
            "approval": approval.to_dict(),
            "tasks_to_resume": [task.task_id for task in tasks_to_resume],
            "approver_id": approver_id,
            "timestamp": now.isoformat(),
        }

    async def reject_decision(
        self,
        approval_id: str,
        approver_id: str,
        rejection_reason: str,
    ) -> Dict[str, Any]:
        """
        Reject a pending decision.

        Args:
            approval_id: ID of the approval request
            approver_id: ID of the human rejecter
            rejection_reason: Reason for rejection

        Returns:
            Result with rejection details
        """
        if approval_id not in self.pending_approvals:
            raise ValueError(f"Approval not found: {approval_id}")

        approval = self.pending_approvals[approval_id]

        if approval.status != ApprovalStatus.PENDING:
            raise ValueError(
                f"Approval is not pending. Status: {approval.status.value}"
            )

        if approval.is_expired():
            approval.status = ApprovalStatus.EXPIRED
            return {
                "status": "error",
                "error": "Approval has expired",
            }

        now = datetime.utcnow()
        approval.status = ApprovalStatus.REJECTED
        approval.approval_timestamp = now
        approval.approver_id = approver_id
        approval.approval_notes = rejection_reason

        self.approval_history.append(approval)
        self._audit_log("DECISION_REJECTED", approval_id, approval.to_dict())

        # Remove paused tasks for this approval
        tasks_to_cancel = [
            task_id for task_id, task in self.paused_tasks.items()
            if task.approval_id == approval_id
        ]
        for task_id in tasks_to_cancel:
            del self.paused_tasks[task_id]

        self.logger.warning(
            f"Rejected: {approval_id} "
            f"[approver: {approver_id}] "
            f"[reason: {rejection_reason}] "
            f"[cancelled {len(tasks_to_cancel)} tasks]"
        )

        return {
            "status": "success",
            "approval_id": approval_id,
            "approval": approval.to_dict(),
            "tasks_cancelled": tasks_to_cancel,
            "rejector_id": approver_id,
            "rejection_reason": rejection_reason,
            "timestamp": now.isoformat(),
        }

    async def escalate_decision(
        self,
        approval_id: str,
        escalation_reason: str,
    ) -> Dict[str, Any]:
        """
        Escalate a pending decision to higher authority.

        Args:
            approval_id: ID of the approval request
            escalation_reason: Reason for escalation

        Returns:
            Escalation result
        """
        if approval_id not in self.pending_approvals:
            raise ValueError(f"Approval not found: {approval_id}")

        approval = self.pending_approvals[approval_id]

        if approval.status != ApprovalStatus.PENDING:
            raise ValueError(
                f"Approval is not pending. Status: {approval.status.value}"
            )

        approval.status = ApprovalStatus.ESCALATED
        approval.escalation_reason = escalation_reason

        # Extend timeout for escalation
        approval.timestamp_expires = datetime.utcnow() + timedelta(
            minutes=self.ESCALATION_TIMEOUT_MINUTES
        )

        self._audit_log("DECISION_ESCALATED", approval_id, approval.to_dict())

        self.logger.warning(
            f"Escalated: {approval_id} "
            f"[reason: {escalation_reason}]"
        )

        return {
            "status": "success",
            "approval_id": approval_id,
            "approval": approval.to_dict(),
            "escalation_reason": escalation_reason,
            "new_expiration": approval.timestamp_expires.isoformat(),
        }

    async def get_approval_status(self, approval_id: str) -> Optional[ApprovalRequest]:
        """Get status of an approval request."""
        if approval_id in self.pending_approvals:
            approval = self.pending_approvals[approval_id]
            if approval.is_expired():
                approval.status = ApprovalStatus.EXPIRED
            return approval
        return None

    async def get_pending_approvals(
        self, risk_level: Optional[str] = None
    ) -> List[ApprovalRequest]:
        """Get all pending approvals, optionally filtered by risk level."""
        pending = [
            approval for approval in self.pending_approvals.values()
            if approval.status == ApprovalStatus.PENDING
        ]

        # Mark expired items
        for approval in pending:
            if approval.is_expired():
                approval.status = ApprovalStatus.EXPIRED

        # Filter by risk level
        if risk_level:
            pending = [a for a in pending if a.risk_level == risk_level]

        return pending

    async def get_paused_tasks(
        self, orchestration_id: Optional[str] = None
    ) -> List[PausedTask]:
        """Get paused tasks, optionally filtered by orchestration ID."""
        tasks = list(self.paused_tasks.values())
        if orchestration_id:
            tasks = [t for t in tasks if t.orchestration_id == orchestration_id]
        return tasks

    async def resume_paused_task(self, task_id: str) -> Dict[str, Any]:
        """Resume a specific paused task."""
        if task_id not in self.paused_tasks:
            raise ValueError(f"Task not found: {task_id}")

        task = self.paused_tasks[task_id]
        await task.resume()

        # Remove from paused tasks
        del self.paused_tasks[task_id]

        self._audit_log("TASK_RESUMED", task_id, task.__dict__)

        return {
            "status": "success",
            "task_id": task_id,
            "orchestration_id": task.orchestration_id,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _audit_log(self, event_type: str, entity_id: str, details: Dict[str, Any]):
        """Log audit trail entry."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "entity_id": entity_id,
            "details": details,
        }
        self.audit_log.append(log_entry)

    def get_audit_log(self, limit: int = 100) -> list:
        """Get audit trail entries."""
        return self.audit_log[-limit:]

    def get_approval_statistics(self) -> Dict[str, Any]:
        """Get statistics on approval workflows."""
        total_approvals = len(self.approval_history) + len(self.pending_approvals)
        approved = sum(
            1 for a in self.approval_history if a.status == ApprovalStatus.APPROVED
        )
        rejected = sum(
            1 for a in self.approval_history if a.status == ApprovalStatus.REJECTED
        )
        pending = len(self.pending_approvals)
        escalated = sum(
            1 for a in self.pending_approvals.values()
            if a.status == ApprovalStatus.ESCALATED
        )

        return {
            "total": total_approvals,
            "approved": approved,
            "rejected": rejected,
            "pending": pending,
            "escalated": escalated,
            "approval_rate": approved / total_approvals * 100 if total_approvals > 0 else 0,
            "rejection_rate": rejected / total_approvals * 100 if total_approvals > 0 else 0,
        }
