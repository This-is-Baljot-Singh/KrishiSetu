"""
Human-in-the-Loop (HITL) approval workflow REST API.

Provides endpoints for managing high-stakes decision approvals,
including cost increase approvals and workflow control.
"""

import logging
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.services.hitl_workflow import (
    HITLWorkflowManager,
    ApprovalStatus,
    ApprovalRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/approval", tags=["approval"])

# Singleton HITL manager
_hitl_manager: Optional[HITLWorkflowManager] = None


def get_hitl_manager() -> HITLWorkflowManager:
    """Get or initialize the HITL manager singleton."""
    global _hitl_manager
    if _hitl_manager is None:
        _hitl_manager = HITLWorkflowManager()
        logger.info("Initialized HITL Workflow Manager")
    return _hitl_manager


# Pydantic Models for API
class ApprovalRequestModel(BaseModel):
    """Model for submitting an approval request."""

    orchestration_id: str = Field(..., description="ID of the orchestration workflow")
    agent_name: str = Field(..., description="Name of the requesting agent")
    decision_type: str = Field(..., description="Type of decision (e.g., high_cost_reroute)")
    decision_summary: str = Field(..., description="Human-readable summary")
    risk_level: str = Field(..., description="Risk level (low, medium, high, critical)")
    details: Dict = Field(..., description="Decision details")
    timeout_minutes: int = Field(
        default=30, description="Approval timeout in minutes"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "orchestration_id": "orch-abc123",
                "agent_name": "EconomicNegotiator",
                "decision_type": "high_cost_reroute",
                "decision_summary": "Proposed route has 15.2% higher costs due to heat corridor",
                "risk_level": "medium",
                "details": {
                    "original_costs": 1000,
                    "proposed_costs": 1152,
                    "cost_increase_percent": 15.2,
                    "reason": "Heat corridor avoidance",
                },
                "timeout_minutes": 30,
            }
        }


class ApprovalDecisionModel(BaseModel):
    """Model for approving a decision."""

    approval_id: str = Field(..., description="ID of the approval request")
    approver_id: str = Field(..., description="ID of the human approver")
    notes: str = Field(default="", description="Optional approval notes")

    class Config:
        json_schema_extra = {
            "example": {
                "approval_id": "approval-abc123xyz7",
                "approver_id": "operator-john-doe",
                "notes": "Approved - heat corridor avoidance is justified",
            }
        }


class RejectionModel(BaseModel):
    """Model for rejecting a decision."""

    approval_id: str = Field(..., description="ID of the approval request")
    approver_id: str = Field(..., description="ID of the human rejecter")
    rejection_reason: str = Field(..., description="Reason for rejection")

    class Config:
        json_schema_extra = {
            "example": {
                "approval_id": "approval-abc123xyz7",
                "approver_id": "operator-john-doe",
                "rejection_reason": "Cost increase exceeds acceptable threshold",
            }
        }


class EscalationModel(BaseModel):
    """Model for escalating a decision."""

    approval_id: str = Field(..., description="ID of the approval request")
    escalation_reason: str = Field(..., description="Reason for escalation")

    class Config:
        json_schema_extra = {
            "example": {
                "approval_id": "approval-abc123xyz7",
                "escalation_reason": "Involves special conditions - requires manager review",
            }
        }


class CostIncreaseApprovalModel(BaseModel):
    """Model for cost increase approval workflow."""

    orchestration_id: str = Field(..., description="Orchestration ID")
    original_costs: float = Field(..., description="Original cost estimate")
    proposed_costs: float = Field(..., description="Proposed new costs")
    reason: str = Field(..., description="Reason for increasing costs")
    recommended_action: str = Field(..., description="Recommended action")

    class Config:
        json_schema_extra = {
            "example": {
                "orchestration_id": "orch-abc123",
                "original_costs": 1000,
                "proposed_costs": 1152,
                "reason": "Heat corridor detected - alternate route required",
                "recommended_action": "Use temperature-optimized route with 15% higher cost",
            }
        }


# Endpoints


@router.post("/request")
async def create_approval_request(request: ApprovalRequestModel) -> Dict:
    """
    Submit a decision for human approval.

    This endpoint creates a new approval request that will be reviewed by a human operator.
    The approval has a configurable timeout after which it expires.

    **Request Details**:
    - `orchestration_id`: Unique identifier for the orchestration workflow
    - `agent_name`: Name of the agent requesting approval
    - `decision_type`: Type of decision (e.g., "high_cost_reroute", "quality_hold", "emergency_reroute")
    - `risk_level`: Security classification (low, medium, high, critical)
    - `details`: Detailed decision parameters as JSON

    **Response**: Returns the created approval request with unique approval_id
    """
    try:
        hitl = get_hitl_manager()
        approval = await hitl.request_approval(
            orchestration_id=request.orchestration_id,
            agent_name=request.agent_name,
            decision_type=request.decision_type,
            decision_summary=request.decision_summary,
            risk_level=request.risk_level,
            details=request.details,
            timeout_minutes=request.timeout_minutes,
        )

        logger.info(
            f"Approval request created: {approval.approval_id} "
            f"({request.decision_type})"
        )

        return {
            "status": "success",
            "approval": approval.to_dict(),
            "message": "Approval request submitted. Awaiting human review.",
        }
    except Exception as e:
        logger.error(f"Error creating approval request: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/approve")
async def approve_decision(decision: ApprovalDecisionModel) -> Dict:
    """
    Approve a pending decision.

    This endpoint approves a decision request, allowing the orchestration to resume
    and any paused tasks to continue execution.

    **Parameters**:
    - `approval_id`: ID of the pending approval
    - `approver_id`: Identifier of the human operator approving
    - `notes`: Optional approval notes for audit trail

    **Response**: Returns approval confirmation with resumed tasks list
    """
    try:
        hitl = get_hitl_manager()
        result = await hitl.approve_decision(
            approval_id=decision.approval_id,
            approver_id=decision.approver_id,
            notes=decision.notes,
        )

        logger.info(
            f"Decision approved: {decision.approval_id} "
            f"by {decision.approver_id}"
        )

        return result
    except ValueError as e:
        logger.warning(f"Approval error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error approving decision: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reject")
async def reject_decision(rejection: RejectionModel) -> Dict:
    """
    Reject a pending decision.

    This endpoint rejects a decision request, causing the orchestration to halt
    and any paused tasks to be cancelled.

    **Parameters**:
    - `approval_id`: ID of the pending approval
    - `approver_id`: Identifier of the human operator rejecting
    - `rejection_reason`: Reason for the rejection

    **Response**: Returns rejection confirmation with cancelled tasks list
    """
    try:
        hitl = get_hitl_manager()
        result = await hitl.reject_decision(
            approval_id=rejection.approval_id,
            approver_id=rejection.approver_id,
            rejection_reason=rejection.rejection_reason,
        )

        logger.warning(
            f"Decision rejected: {rejection.approval_id} "
            f"by {rejection.approver_id}"
        )

        return result
    except ValueError as e:
        logger.warning(f"Rejection error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error rejecting decision: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/escalate")
async def escalate_decision(escalation: EscalationModel) -> Dict:
    """
    Escalate a pending decision to higher authority.

    This endpoint escalates an approval request for review by higher-level management
    or specialized personnel. The timeout is extended for escalated decisions.

    **Parameters**:
    - `approval_id`: ID of the pending approval
    - `escalation_reason`: Reason for escalation

    **Response**: Returns escalation confirmation with extended expiration time
    """
    try:
        hitl = get_hitl_manager()
        result = await hitl.escalate_decision(
            approval_id=escalation.approval_id,
            escalation_reason=escalation.escalation_reason,
        )

        logger.warning(
            f"Decision escalated: {escalation.approval_id} "
            f"({escalation.escalation_reason})"
        )

        return result
    except ValueError as e:
        logger.warning(f"Escalation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error escalating decision: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pending")
async def get_pending_approvals(
    risk_level: Optional[str] = Query(
        None, description="Filter by risk level (low, medium, high, critical)"
    )
) -> Dict:
    """
    Get all pending approvals.

    Retrieves a list of all approval requests awaiting human decision.
    Can be filtered by risk level.

    **Query Parameters**:
    - `risk_level`: Optional filter by risk level

    **Response**: List of pending approval requests with status
    """
    try:
        hitl = get_hitl_manager()
        approvals = await hitl.get_pending_approvals(risk_level=risk_level)

        return {
            "status": "success",
            "count": len(approvals),
            "pending_approvals": [a.to_dict() for a in approvals],
        }
    except Exception as e:
        logger.error(f"Error getting pending approvals: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{approval_id}")
async def get_approval_status(approval_id: str) -> Dict:
    """
    Get status of a specific approval request.

    **Path Parameters**:
    - `approval_id`: ID of the approval request

    **Response**: Current status and details of the approval
    """
    try:
        hitl = get_hitl_manager()
        approval = await hitl.get_approval_status(approval_id)

        if not approval:
            raise HTTPException(
                status_code=404,
                detail=f"Approval not found: {approval_id}",
            )

        return {
            "status": "success",
            "approval": approval.to_dict(),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting approval status {approval_id}: {str(e)}", exc_info=True
        )
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/paused-tasks/list")
async def get_paused_tasks(
    orchestration_id: Optional[str] = Query(
        None, description="Filter by orchestration ID"
    )
) -> Dict:
    """
    Get all paused tasks awaiting approval.

    Retrieves tasks that are currently paused pending human approval.
    Can be filtered by orchestration ID.

    **Query Parameters**:
    - `orchestration_id`: Optional filter by orchestration ID

    **Response**: List of paused tasks
    """
    try:
        hitl = get_hitl_manager()
        tasks = await hitl.get_paused_tasks(orchestration_id=orchestration_id)

        return {
            "status": "success",
            "count": len(tasks),
            "paused_tasks": [
                {
                    "task_id": t.task_id,
                    "orchestration_id": t.orchestration_id,
                    "agent_name": t.agent_name,
                    "approval_id": t.approval_id,
                    "pause_timestamp": t.pause_timestamp.isoformat(),
                }
                for t in tasks
            ],
        }
    except Exception as e:
        logger.error(f"Error getting paused tasks: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/paused-tasks/{task_id}/resume")
async def resume_paused_task(task_id: str) -> Dict:
    """
    Resume a specific paused task.

    This endpoint resumes a task that was previously paused pending approval.

    **Path Parameters**:
    - `task_id`: ID of the task to resume

    **Response**: Confirmation of task resumption
    """
    try:
        hitl = get_hitl_manager()
        result = await hitl.resume_paused_task(task_id)

        logger.info(f"Manually resumed task: {task_id}")

        return result
    except ValueError as e:
        logger.warning(f"Resume error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error resuming task {task_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cost-increase/approve")
async def approve_cost_increase(request: CostIncreaseApprovalModel) -> Dict:
    """
    Approve a high-cost reroute decision.

    Specialized endpoint for approving cost increase scenarios where route changes
    result in higher transportation costs.

    **Request Parameters**:
    - `orchestration_id`: ID of the workflow affected
    - `original_costs`: Original estimated costs
    - `proposed_costs`: New proposed costs
    - `reason`: Why costs increased
    - `recommended_action`: What action to take

    **Response**: Approval confirmation allowing workflow to resume
    """
    try:
        hitl = get_hitl_manager()

        cost_increase_percent = (
            (request.proposed_costs - request.original_costs)
            / request.original_costs
            * 100
        )

        # Create approval request for cost increase
        approval = await hitl.request_approval(
            orchestration_id=request.orchestration_id,
            agent_name="EconomicNegotiator",
            decision_type="high_cost_reroute",
            decision_summary=f"Cost increase of {cost_increase_percent:.1f}% due to {request.reason}",
            risk_level="medium",
            details={
                "original_costs": request.original_costs,
                "proposed_costs": request.proposed_costs,
                "cost_increase_percent": cost_increase_percent,
                "reason": request.reason,
                "recommended_action": request.recommended_action,
            },
        )

        logger.info(
            f"Cost increase approval requested: {cost_increase_percent:.1f}% "
            f"[{approval.approval_id}]"
        )

        return {
            "status": "success",
            "approval_id": approval.approval_id,
            "cost_increase_percent": cost_increase_percent,
            "message": "Cost increase pending human approval",
        }
    except Exception as e:
        logger.error(f"Error creating cost increase approval: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/statistics")
async def get_approval_statistics() -> Dict:
    """
    Get approval workflow statistics.

    Returns aggregate statistics on approval workflows including approval rates
    and decision breakdowns.

    **Response**: Approval workflow metrics and trends
    """
    try:
        hitl = get_hitl_manager()
        stats = hitl.get_approval_statistics()

        return {
            "status": "success",
            "statistics": stats,
        }
    except Exception as e:
        logger.error(f"Error getting approval statistics: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/audit-log")
async def get_audit_log(limit: int = Query(100, description="Number of entries to return")) -> Dict:
    """
    Get HITL audit log.

    Returns audit trail of all approval-related events for compliance and debugging.

    **Query Parameters**:
    - `limit`: Maximum number of log entries to return (default: 100)

    **Response**: List of audit log entries
    """
    try:
        hitl = get_hitl_manager()
        audit_log = hitl.get_audit_log(limit=limit)

        return {
            "status": "success",
            "count": len(audit_log),
            "audit_log": audit_log,
        }
    except Exception as e:
        logger.error(f"Error getting audit log: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
