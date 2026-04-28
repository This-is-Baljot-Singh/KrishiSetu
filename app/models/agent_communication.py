"""
Data models for Agent-to-Agent communication and multi-agent orchestration.
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class A2ACoordinationRequest(BaseModel):
    """Request for Agent-to-Agent coordination."""

    source_agent: str = Field(
        ..., description="Name of the source agent"
    )
    target_agent: str = Field(
        ..., description="Name of the target agent"
    )
    message_type: str = Field(
        ..., description="Type of message (e.g., route_request, quality_check)"
    )
    payload: Dict[str, Any] = Field(
        ..., description="Message payload"
    )
    correlation_id: Optional[str] = Field(
        None, description="Optional correlation ID for tracking"
    )


class A2ACoordinationResponse(BaseModel):
    """Response from Agent-to-Agent communication."""

    status: str = Field(..., description="Status of coordination (success/error)")
    coordination_id: str = Field(..., description="Unique coordination ID")
    source_agent: str = Field(..., description="Source agent name")
    target_agent: str = Field(..., description="Target agent name")
    message_type: str = Field(..., description="Type of message")
    response: Dict[str, Any] = Field(..., description="Response from target agent")


class DeliveryWorkflowRequest(BaseModel):
    """Request for delivery workflow orchestration."""

    batch_id: str = Field(..., description="Unique batch identifier")
    product_type: str = Field(
        ..., description="Type of product (tomatoes, dairy, frozen_vegetables, etc.)"
    )
    quantity: int = Field(..., description="Quantity in kg or litres")


class WorkflowPhase(BaseModel):
    """Individual phase of the workflow."""

    agent: str = Field(..., description="Agent responsible for this phase")
    status: str = Field(..., description="Phase status (completed, pending, failed)")
    route_distance_km: Optional[float] = Field(None, description="Route distance in km")
    estimated_duration_minutes: Optional[int] = Field(None, description="Duration in minutes")
    high_heat_corridors: Optional[int] = Field(None, description="Number of high-heat corridors")
    optimal_temperature_range: Optional[List[int]] = Field(None, description="Optimal temperature range")
    quality_score: Optional[int] = Field(None, description="Product quality score 0-100")
    fungal_risk: Optional[int] = Field(None, description="Fungal growth probability 0-100")
    marketability: Optional[str] = Field(None, description="Marketability status")
    recommended_price_per_unit: Optional[float] = Field(None, description="Recommended price per unit")
    profit_margin_percentage: Optional[float] = Field(None, description="Profit margin percentage")
    estimated_profit: Optional[float] = Field(None, description="Estimated profit in rupees")


class RiskSummary(BaseModel):
    """Risk assessment summary."""
    
    thermal_risk: str = Field(..., description="Thermal risk level (LOW, MEDIUM, HIGH)")
    quality_risk: str = Field(..., description="Quality risk level (LOW, MEDIUM, HIGH)")
    economic_risk: str = Field(..., description="Economic risk level")


class IntegratedRecommendations(BaseModel):
    """Integrated recommendations from all agents."""
    
    delivery_readiness: str = Field(..., description="Delivery readiness status")
    routing_strategy: str = Field(..., description="Recommended routing strategy")
    quality_contingencies: str = Field(..., description="Quality monitoring strategy")
    pricing_strategy: str = Field(..., description="Pricing strategy (PREMIUM, MARKET_RATE, DISCOUNTED)")
    integrated_action_plan: List[str] = Field(..., description="Unified action plan items")
    risk_summary: RiskSummary = Field(..., description="Risk assessment")


class DeliveryWorkflowResponse(BaseModel):
    """Response for delivery workflow orchestration."""

    status: str = Field(..., description="Workflow status (success/error)")
    orchestration_id: str = Field(..., description="Unique orchestration ID")
    workflow_phases: Dict[str, Any] = Field(
        ..., description="Results from each workflow phase"
    )
    integrated_recommendations: IntegratedRecommendations = Field(
        ..., description="Integrated recommendations from all agents"
    )
    full_responses: Dict[str, Any] = Field(
        ..., description="Complete responses from all agents"
    )


class RouteOptimizationResponse(BaseModel):
    """Response from route optimization agent."""
    
    status: str
    route_id: str
    optimal_route: Dict[str, Any]
    temperature_path: Dict[str, Any]
    high_heat_corridors: List[Dict[str, Any]]
    mitigation_strategies: List[Dict[str, Any]]
    recommended_vehicle_type: str
    temperature_maintenance: Dict[str, Any]
    alternative_routes: List[Dict[str, Any]]
    risk_factors: List[Dict[str, Any]]


class QualityAssessmentResponse(BaseModel):
    """Response from quality inspection agent."""
    
    status: str
    inspection_id: str
    batch_id: str
    checkpoint_id: str
    product_type: str
    quality_assessment: Dict[str, Any]
    fungal_growth: Dict[str, Any]
    temperature_analysis: Dict[str, Any]
    marketability: Dict[str, Any]
    recommendations: Dict[str, Any]
    alerts: List[Dict[str, Any]]


class PricingAnalysisResponse(BaseModel):
    """Response from economic negotiation agent."""
    
    status: str
    analysis_id: str
    product_type: str
    quantity: int
    unit: str
    quality_assessment: Dict[str, Any]
    mandi_prices: Dict[str, Any]
    calculated_prices: Dict[str, Any]
    cost_breakdown: Dict[str, Any]
    profit_analysis: Dict[str, Any]
    recommendations: Dict[str, Any]
    market_analysis: Dict[str, Any]
