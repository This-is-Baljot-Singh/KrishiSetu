"""
Agent coordination API endpoints for KrishiSetu.

Provides REST endpoints for multi-agent orchestration, A2A communication,
and coordinated delivery workflows.
"""

import logging
import uuid
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, status

from app.agents import (
    A2ACommunicationBus,
    DynamicLogisticsAgent,
    EconomicNegotiator,
    MasterOrchestrator,
    MultimodalQualityInspector,
)
from app.models.agent_communication import (
    A2ACoordinationRequest,
    A2ACoordinationResponse,
    DeliveryWorkflowRequest,
    DeliveryWorkflowResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/agents", tags=["agent-coordination"])

# Global A2A Communication Bus
_a2a_bus: Any = None
_agents_initialized = False


def get_a2a_bus() -> A2ACommunicationBus:
    """Get or initialize A2A communication bus."""
    global _a2a_bus
    if _a2a_bus is None:
        _a2a_bus = A2ACommunicationBus()
    return _a2a_bus


async def initialize_agents() -> Dict[str, Any]:
    """Initialize all agents and register handlers."""
    global _agents_initialized
    if _agents_initialized:
        return {"status": "agents_already_initialized"}
    
    bus = get_a2a_bus()
    
    # Create agent instances
    master_orch = MasterOrchestrator(a2a_bus=bus)
    logistics_agent = DynamicLogisticsAgent(a2a_bus=bus)
    quality_inspector = MultimodalQualityInspector(a2a_bus=bus)
    economic_agent = EconomicNegotiator(a2a_bus=bus)
    
    # Register agents
    bus.register_agent(master_orch)
    bus.register_agent(logistics_agent)
    bus.register_agent(quality_inspector)
    bus.register_agent(economic_agent)
    
    # Register message handlers
    bus.register_handler(
        "DynamicLogisticsAgent",
        "route_request",
        logistics_agent.process,
    )
    bus.register_handler(
        "MultimodalQualityInspector",
        "quality_check",
        quality_inspector.process,
    )
    bus.register_handler(
        "EconomicNegotiator",
        "pricing_request",
        economic_agent.process,
    )
    
    _agents_initialized = True
    logger.info("All agents initialized and registered")
    
    return {
        "status": "success",
        "agents_initialized": [
            master_orch.config.name,
            logistics_agent.config.name,
            quality_inspector.config.name,
            economic_agent.config.name,
        ],
    }


@router.post("/initialize", response_model=Dict[str, Any])
async def initialize_agent_system():
    """
    Initialize the agent system and A2A communication bus.
    
    Returns:
        Initialization status and agent list
    """
    try:
        result = await initialize_agents()
        return result
    except Exception as e:
        logger.error(f"Error initializing agents: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/coordinate", response_model=A2ACoordinationResponse)
async def coordinate_agents(request: A2ACoordinationRequest):
    """
    Send a message from one agent to another via A2A communication.
    
    Args:
        request: Coordination request with source, target, message type
        
    Returns:
        Response from target agent
    """
    try:
        await initialize_agents()
        bus = get_a2a_bus()
        
        logger.info(
            f"Coordinating agents: {request.source_agent} → {request.target_agent} "
            f"({request.message_type})"
        )
        
        # Get source agent
        if request.source_agent not in bus.agents:
            raise ValueError(f"Source agent {request.source_agent} not found")
        
        source_agent = bus.agents[request.source_agent]
        
        # Send message
        response = await source_agent.send_a2a_message(
            target_agent=request.target_agent,
            message_type=request.message_type,
            payload=request.payload,
            correlation_id=request.correlation_id or str(uuid.uuid4()),
        )
        
        return A2ACoordinationResponse(
            status="success",
            coordination_id=request.correlation_id or str(uuid.uuid4()),
            source_agent=request.source_agent,
            target_agent=request.target_agent,
            message_type=request.message_type,
            response=response,
        )
    
    except Exception as e:
        logger.error(f"Error coordinating agents: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/orchestrate/delivery", response_model=DeliveryWorkflowResponse)
async def orchestrate_delivery_workflow(request: DeliveryWorkflowRequest):
    """
    Orchestrate a complete delivery workflow using multi-agent coordination.
    
    This endpoint demonstrates Agent-to-Agent (A2A) communication:
    1. MasterOrchestrator → DynamicLogisticsAgent (route optimization)
    2. Wait for route response
    3. Route response → MultimodalQualityInspector (quality check)
    4. Quality response → EconomicNegotiator (pricing analysis)
    5. Synthesize all responses into unified action plan
    
    Args:
        request: Delivery workflow request
        
    Returns:
        Complete workflow orchestration result
    """
    try:
        await initialize_agents()
        bus = get_a2a_bus()
        
        logger.info(f"Orchestrating delivery workflow for batch {request.batch_id}")
        
        # Get MasterOrchestrator
        master_orch = bus.agents.get("MasterOrchestrator")
        if not master_orch:
            raise ValueError("MasterOrchestrator not found")
        
        # Execute orchestration workflow
        workflow_result = await master_orch.orchestrate_delivery_workflow(
            {
                "batch_id": request.batch_id,
                "product_type": request.product_type,
                "quantity": request.quantity,
            }
        )
        
        if workflow_result.get("status") == "error":
            raise Exception(workflow_result.get("error", "Unknown error"))
        
        return DeliveryWorkflowResponse(
            status="success",
            orchestration_id=workflow_result["orchestration_id"],
            workflow_phases=workflow_result["workflow_phases"],
            integrated_recommendations=workflow_result["integrated_recommendations"],
            full_responses=workflow_result["full_responses"],
        )
    
    except Exception as e:
        logger.error(f"Error orchestrating delivery workflow: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/status")
async def get_agent_system_status():
    """
    Get the current status of agent system and A2A communication bus.
    
    Returns:
        System status, agents, and message queue
    """
    try:
        await initialize_agents()
        bus = get_a2a_bus()
        
        return {
            "status": "operational",
            "agents_registered": list(bus.agents.keys()),
            "message_queue_length": len(bus.message_queue),
            "message_handlers": list(bus.message_handlers.keys()),
            "recent_messages": [
                {
                    "source": msg.source_agent,
                    "target": msg.target_agent,
                    "type": msg.message_type,
                    "status": msg.status,
                    "timestamp": msg.timestamp.isoformat(),
                }
                for msg in bus.message_queue[-10:]  # Last 10 messages
            ],
        }
    
    except Exception as e:
        logger.error(f"Error getting agent system status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/test-workflow")
async def test_a2a_workflow():
    """
    Test the A2A workflow with sample data.
    
    Returns:
        Test workflow results
    """
    try:
        test_request = DeliveryWorkflowRequest(
            batch_id="test-batch-001",
            product_type="tomatoes",
            quantity=500,
        )
        
        return await orchestrate_delivery_workflow(test_request)
    
    except Exception as e:
        logger.error(f"Error in test A2A workflow: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
