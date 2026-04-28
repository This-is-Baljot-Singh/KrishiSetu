"""
FastAPI endpoints for orchestration service.

Provides REST API for task decomposition and contingency handling via the MasterOrchestrator.
"""

import logging

from fastapi import APIRouter, HTTPException, status

from app.agents.orchestrator import MasterOrchestrator
from app.models.orchestration import (
    ContingencyEvent,
    ContingencyResponse,
    DeliveryGoalRequest,
    OrchestrationResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/orchestration", tags=["orchestration"])

# Global orchestrator instance
_orchestrator: MasterOrchestrator = None


def get_orchestrator() -> MasterOrchestrator:
    """Get or create the MasterOrchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = MasterOrchestrator()
        logger.info("MasterOrchestrator instance created")
    return _orchestrator


@router.post(
    "/decompose",
    response_model=OrchestrationResponse,
    status_code=status.HTTP_200_OK,
    summary="Decompose delivery goal into subtasks",
    description="Uses MasterOrchestrator (Gemini 3 Pro, temp=0.1) to decompose a high-level delivery goal into executable subtasks with dependencies and risk factors.",
)
async def decompose_delivery_goal(
    request: DeliveryGoalRequest,
) -> OrchestrationResponse:
    """
    Decompose a delivery goal into manageable subtasks.
    
    The orchestrator will:
    1. Break down the goal into specific, measurable subtasks
    2. Identify task dependencies and execution order
    3. Assess risks and suggest mitigations
    4. Estimate total delivery time
    5. Optimize for cold-chain requirements
    
    Uses Context Drop strategy for TTFT optimization by only including
    necessary, immediate data in processing.
    
    Args:
        request: DeliveryGoalRequest with goal, constraints, and resources
        
    Returns:
        OrchestrationResponse with decomposed task structure
        
    Raises:
        HTTPException: If orchestration fails
    """
    try:
        logger.info(
            f"Decomposing delivery goal: {request.goal[:100]}... "
            f"[Resources: {request.resources.vehicles} vehicles, "
            f"{request.resources.crew_size} crew]"
        )
        
        orchestrator = get_orchestrator()
        
        # Convert request to input data
        input_data = {
            "goal": request.goal,
            "source": request.source_location,
            "destination": request.destination_location,
            "quantity": request.product_quantity,
            "constraints": request.constraints.dict(exclude_none=True),
            "resources": request.resources.dict(exclude_none=True),
            "metadata": request.metadata,
        }
        
        # Process through orchestrator
        result = await orchestrator.process(input_data)
        
        if result.get("status") == "error":
            logger.error(f"Orchestration failed: {result.get('error')}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Orchestration failed: {result.get('error')}",
            )
        
        # Convert result to response model
        decomposition = result.get("decomposition")
        
        return OrchestrationResponse(
            status="success",
            orchestration_id=result.get("orchestration_id"),
            decomposition=decomposition,
            model_used=result.get("model_used", "gemini-3-pro"),
            temperature=result.get("temperature", 0.1),
            memory_isolation=result.get("memory_isolation", "immediate"),
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in decompose_delivery_goal: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}",
        )


@router.post(
    "/contingency",
    response_model=ContingencyResponse,
    status_code=status.HTTP_200_OK,
    summary="Handle runtime contingencies",
    description="Report and handle runtime contingencies (temperature excursion, vehicle breakdown, route disruption, etc.). The orchestrator will provide remediation actions.",
)
async def handle_contingency(
    event: ContingencyEvent,
) -> ContingencyResponse:
    """
    Handle contingency events during delivery execution.
    
    Supported event types:
    - temperature_excursion: Product temperature out of acceptable range
    - vehicle_breakdown: Vehicle malfunction or equipment failure
    - route_blocked: Route unavailable or severely congested
    - delivery_delay: Unexpected delays in delivery timeline
    
    Args:
        event: ContingencyEvent with orchestration_id, event_type, and details
        
    Returns:
        ContingencyResponse with remediation actions
        
    Raises:
        HTTPException: If contingency handling fails
    """
    try:
        logger.warning(
            f"Contingency event reported: orchestration={event.orchestration_id}, "
            f"type={event.event_type}, severity={event.severity}"
        )
        
        orchestrator = get_orchestrator()
        
        # Handle the contingency
        result = await orchestrator.handle_contingency(
            event.orchestration_id,
            {
                "type": event.event_type,
                "severity": event.severity,
                **event.details,
            },
        )
        
        return ContingencyResponse(
            status=result.get("status", "contingency_logged"),
            orchestration_id=event.orchestration_id,
            action=result.get("action", "Contingency logged for manual review"),
            severity=event.severity,
            updated_plan=result.get("updated_plan"),
        )
    
    except Exception as e:
        logger.error(f"Error handling contingency: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to handle contingency: {str(e)}",
        )


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Check orchestration service health",
    description="Verify orchestration service is operational and Vertex AI connection is available.",
)
async def orchestration_health() -> dict:
    """
    Health check for orchestration service.
    
    Returns:
        Dictionary with service status and component health
    """
    try:
        orchestrator = get_orchestrator()
        
        return {
            "status": "healthy",
            "service": "MasterOrchestrator",
            "model": orchestrator.config.model,
            "temperature": orchestrator.config.temperature,
            "memory_isolation": orchestrator.config.memory_isolation.value,
            "region": orchestrator.config.region,
            "project_id": orchestrator.config.project_id,
        }
    
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Orchestration service unavailable: {str(e)}",
        )


@router.post(
    "/test",
    status_code=status.HTTP_200_OK,
    summary="Test orchestration with sample goal",
    description="Test the orchestration system with a predefined sample delivery goal.",
)
async def test_orchestration() -> dict:
    """
    Test the orchestration system with a sample delivery goal.
    
    Useful for testing without providing a full request.
    
    Returns:
        Test result with sample orchestration
    """
    try:
        sample_request = DeliveryGoalRequest(
            goal="Deliver 5 tons of fresh tomatoes from Belgaum Farmer Cooperative to Bangalore Regional Hub",
            source_location="belgaum_farm_01",
            destination_location="bangalore_hub_01",
            product_quantity=5.0,
            constraints={
                "temperature_range": "4-8°C",
                "product_type": "produce",
            },
            resources={
                "vehicles": 2,
                "crew_size": 4,
            },
        )
        
        logger.info("Running orchestration test with sample delivery goal")
        
        return await decompose_delivery_goal(sample_request)
    
    except Exception as e:
        logger.error(f"Test orchestration failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Test failed: {str(e)}",
        )
