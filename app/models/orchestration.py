"""
Data models and schemas for the orchestration API.

Includes request/response models for cold-chain logistics decomposition.
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DeliveryConstraints(BaseModel):
    """Constraints for a delivery task."""

    temperature_range: Optional[str] = Field(
        default="4-8°C", description="Required temperature range (e.g., '4-8°C')"
    )
    deadline: Optional[str] = Field(
        default=None, description="Expected delivery deadline (ISO 8601)"
    )
    max_humidity: Optional[float] = Field(
        default=None, description="Maximum allowable humidity percentage"
    )
    product_type: Optional[str] = Field(
        default=None, description="Type of product (dairy, frozen, produce, etc.)"
    )
    regulatory_standards: Optional[List[str]] = Field(
        default=None, description="Required compliance standards"
    )


class AvailableResources(BaseModel):
    """Available resources for the delivery."""

    vehicles: int = Field(default=1, description="Number of refrigerated vehicles")
    crew_size: int = Field(default=2, description="Number of crew members available")
    available_hubs: Optional[List[str]] = Field(
        default=None, description="List of available hub IDs/names"
    )
    backup_vehicles: int = Field(
        default=0, description="Number of backup vehicles available"
    )


class DeliveryGoalRequest(BaseModel):
    """Request model for orchestration endpoint."""

    goal: str = Field(
        ..., description="High-level delivery goal (e.g., 'Deliver 5 tons of tomatoes from Farm A to Hub B')"
    )
    source_location: Optional[str] = Field(
        default=None, description="Source location ID or name"
    )
    destination_location: Optional[str] = Field(
        default=None, description="Destination location ID or name"
    )
    product_quantity: Optional[float] = Field(
        default=None, description="Product quantity in tons"
    )
    constraints: Optional[DeliveryConstraints] = Field(
        default_factory=DeliveryConstraints, description="Delivery constraints"
    )
    resources: Optional[AvailableResources] = Field(
        default_factory=AvailableResources, description="Available resources"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "goal": "Deliver 5 tons of fresh tomatoes from Farmer Cooperative, Belgaum to Regional Distribution Hub, Bangalore",
                "source_location": "belgaum_coop_01",
                "destination_location": "bangalore_hub_01",
                "product_quantity": 5.0,
                "constraints": {
                    "temperature_range": "4-8°C",
                    "deadline": "2024-12-25T18:00:00Z",
                    "product_type": "produce",
                    "regulatory_standards": ["FSSAI", "Cold Chain Guidelines"],
                },
                "resources": {
                    "vehicles": 2,
                    "crew_size": 4,
                    "backup_vehicles": 1,
                },
            }
        }


class SubTask(BaseModel):
    """Represents a single subtask in the decomposition."""

    id: int = Field(..., description="Task ID")
    task: str = Field(..., description="Task name")
    description: str = Field(..., description="Detailed task description")
    duration_minutes: int = Field(..., description="Estimated duration in minutes")
    responsible_team: str = Field(..., description="Team responsible for this task")
    success_criteria: List[str] = Field(..., description="Success criteria for the task")


class RiskFactor(BaseModel):
    """Represents an identified risk and mitigation strategy."""

    risk: str = Field(..., description="Risk description")
    mitigation: str = Field(..., description="Mitigation strategy")
    severity: str = Field(..., description="Risk severity (low, medium, high)")


class TaskDecompositionResponse(BaseModel):
    """Complete task decomposition response."""

    main_task: str = Field(..., description="Original high-level task")
    subtasks: List[SubTask] = Field(..., description="Decomposed subtasks")
    priority_order: List[int] = Field(..., description="Execution order (task IDs)")
    dependencies: Dict[int, List[int]] = Field(
        default_factory=dict, description="Task dependencies"
    )
    estimated_duration_minutes: int = Field(
        ..., description="Total estimated duration"
    )
    risk_factors: Optional[List[RiskFactor]] = Field(
        default=None, description="Identified risks and mitigations"
    )


class OrchestrationResponse(BaseModel):
    """Response model for orchestration endpoint."""

    status: str = Field(..., description="Success or error status")
    orchestration_id: str = Field(
        ..., description="Unique ID for this orchestration task"
    )
    decomposition: Optional[TaskDecompositionResponse] = Field(
        default=None, description="Task decomposition"
    )
    model_used: str = Field(default="gemini-3-pro", description="AI model used")
    temperature: float = Field(
        default=0.1, description="Model temperature (determinism)"
    )
    memory_isolation: str = Field(
        default="immediate", description="Memory isolation strategy"
    )
    error: Optional[str] = Field(default=None, description="Error message if failed")

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "status": "success",
                "orchestration_id": "orch_a1b2c3d4e5f6",
                "decomposition": {
                    "main_task": "Deliver 5 tons of tomatoes...",
                    "subtasks": [
                        {
                            "id": 1,
                            "task": "Vehicle inspection",
                            "description": "Pre-trip cold chain verification",
                            "duration_minutes": 30,
                            "responsible_team": "mechanics",
                            "success_criteria": ["Temperature set", "No leaks"],
                        }
                    ],
                    "priority_order": [1, 2, 3, 4, 5],
                    "estimated_duration_minutes": 360,
                },
                "model_used": "gemini-3-pro",
                "temperature": 0.1,
                "memory_isolation": "immediate",
            }
        }


class ContingencyEvent(BaseModel):
    """Model for reporting contingency events."""

    orchestration_id: str = Field(..., description="ID of affected orchestration")
    event_type: str = Field(
        ..., description="Type of contingency (temperature_excursion, vehicle_breakdown, etc.)"
    )
    severity: str = Field(default="medium", description="Event severity")
    details: Dict[str, Any] = Field(default_factory=dict, description="Event details")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )


class ContingencyResponse(BaseModel):
    """Response model for contingency handling."""

    status: str = Field(..., description="Handling status")
    orchestration_id: str = Field(..., description="Affected orchestration ID")
    action: str = Field(..., description="Action taken")
    severity: str = Field(..., description="Event severity level")
    updated_plan: Optional[Dict[str, Any]] = Field(
        default=None, description="Updated task plan if available"
    )
