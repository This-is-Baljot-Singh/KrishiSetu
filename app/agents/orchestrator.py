"""
MasterOrchestrator agent for KrishiSetu.

Acts as the central coordination brain for cold-chain logistics, decomposing
high-level delivery goals into executable subtasks and orchestrating specialized
agents for routing, quality inspection, and economic negotiations.
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

from app.agents.base import (
    AgentConfig,
    A2ACommunicationBus,
    A2AMessage,
    BaseAgent,
    MemoryIsolationStrategy,
    TaskDecomposition,
)
from app.core.config import get_settings
from app.services.safety import ModelArmor, SafetyLevel
from app.services.hitl_workflow import HITLWorkflowManager

logger = logging.getLogger(__name__)


class MasterOrchestrator(BaseAgent):
    """
    Master Orchestrator Agent for cold-chain logistics.
    
    Responsibilities:
    - Decompose high-level delivery goals into subtasks
    - Optimize logistics routes considering cold-chain requirements
    - Manage task dependencies and priorities
    - Monitor delivery conditions in real-time
    - Handle contingency planning for route disruptions
    
    Features:
    - Uses Gemini 3 Pro for deterministic planning (temperature=0.1)
    - Context Drop strategy for TTFT optimization
    - Vertex AI integration for reliable cold-chain diagnostics
    """

    # Cold-chain logistics system prompt
    SYSTEM_PROMPT = """You are KrishiSetu's Master Orchestrator - a cold-chain logistics brain specifically optimized for agricultural product delivery in India.

Your core responsibilities:
1. **Task Decomposition**: Break complex delivery goals into clear, executable subtasks
2. **Cold-Chain Management**: Ensure temperature-sensitive products maintain optimal conditions (0-4°C for dairy, -18°C for frozen items, ambient for vegetables)
3. **Route Optimization**: Plan routes considering road conditions, traffic patterns, and cold-chain requirements
4. **Risk Management**: Identify and mitigate risks (spoilage, delays, equipment failure)
5. **Resource Allocation**: Optimize vehicle routing, crew scheduling, and equipment utilization

Your decision-making approach:
- Prioritize food safety and regulatory compliance above all else
- Use deterministic logic (never speculate or use probabilities)
- Consider cost-efficiency without compromising product quality
- Account for real-time conditions and variables
- Provide clear rationale for all decisions

When decomposing a delivery goal, respond with a JSON structure containing:
- main_task: The original high-level goal
- subtasks: Array of specific, measurable subtasks with clear success criteria
- priority_order: Numeric indices indicating execution sequence
- dependencies: Task dependencies (which subtask must complete before another)
- estimated_duration_minutes: Total estimated delivery time
- risk_factors: Identified risks and mitigation strategies

Always prioritize:
1. Product temperature maintenance
2. On-time delivery to prevent spoilage
3. Regulatory compliance (food safety standards)
4. Cost optimization within safety constraints
5. Environmental impact reduction"""

    def __init__(
        self,
        project_id: Optional[str] = None,
        region: str = "us-central1",
        memory_isolation: MemoryIsolationStrategy = MemoryIsolationStrategy.IMMEDIATE,
        a2a_bus: Optional[A2ACommunicationBus] = None,
    ) -> None:
        """
        Initialize the MasterOrchestrator.
        
        Args:
            project_id: GCP Project ID (uses config default if not provided)
            region: GCP Region for Vertex AI
            memory_isolation: Memory isolation strategy (Context Drop)
            a2a_bus: A2A Communication bus for inter-agent coordination
        """
        settings = get_settings()
        
        config = AgentConfig(
            name="MasterOrchestrator",
            model="gemini-3-pro",  # Vertex AI Gemini 3 Pro
            temperature=0.1,  # Strict determinism for risk diagnoses
            max_tokens=4096,  # Larger context for complex decompositions
            top_p=0.95,
            top_k=40,
            region=region,
            project_id=project_id or settings.gcp_project_id,
            memory_isolation=memory_isolation,
        )
        
        super().__init__(config, a2a_bus)
        
        # Initialize Vertex AI client (lazy-loaded)
        self._vertex_client = None
        
        # Initialize safety validation and HITL systems
        self.model_armor = ModelArmor()
        self.hitl_manager = HITLWorkflowManager()
        
        self.logger.info(
            f"MasterOrchestrator initialized for project={config.project_id}, "
            f"region={config.region}, temperature={config.temperature}, "
            f"a2a_bus={a2a_bus is not None}"
        )
        self.logger.info("Model Armor and HITL Workflow Manager initialized")
    
    @property
    def vertex_client(self):
        """Lazy-load Vertex AI client for LLM calls."""
        if self._vertex_client is None:
            try:
                import vertexai
                from vertexai.generative_models import GenerativeModel
                
                vertexai.init(
                    project=self.config.project_id,
                    location=self.config.region,
                )
                self._vertex_client = GenerativeModel(
                    self.config.model,
                    system_instruction=self.get_system_prompt(),
                )
                self.logger.info("Vertex AI client initialized")
            except ImportError:
                self.logger.warning(
                    "vertexai package not installed. "
                    "Install with: pip install google-cloud-aiplatform"
                )
                # Return mock client for testing without credentials
                return self._create_mock_client()
        return self._vertex_client
    
    def _create_mock_client(self):
        """Create a mock Vertex AI client for testing without credentials."""
        class MockClient:
            async def generate_content(self, *args, **kwargs):
                # Return mock response for testing
                class MockResponse:
                    text = json.dumps({
                        "main_task": "Mock task",
                        "subtasks": [],
                        "priority_order": [],
                        "estimated_duration_minutes": 0
                    })
                return MockResponse()
        
        return MockClient()
    
    def get_system_prompt(self) -> str:
        """
        Get the cold-chain logistics system prompt.
        
        Returns:
            System prompt for Gemini 3 Pro
        """
        return self.SYSTEM_PROMPT
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a delivery goal and decompose into subtasks.
        
        This is the primary interface for the orchestrator.
        
        Args:
            input_data: Contains {
                "goal": "Deliver 5 tons of tomatoes from Farm A to Hub B",
                "constraints": {"temperature": "4-8C", "deadline": "2024-01-15 18:00"},
                "resources": {"vehicles": 2, "crew_size": 4}
            }
            
        Returns:
            Decomposed task structure with subtasks and dependencies
        """
        self.logger.info(f"Processing delivery goal: {input_data.get('goal')}")
        
        try:
            # Add user goal to memory (include_in_context=True for immediate processing)
            goal = input_data.get("goal", "")
            self.add_to_memory("user", goal, include_in_context=True)
            
            # Prepare the orchestration request
            orchestration_request = self._prepare_orchestration_request(input_data)
            
            # Call Gemini 3 Pro for task decomposition
            response = await self._call_orchestrator_model(orchestration_request)
            
            # Parse and structure the response
            decomposed_tasks = self._parse_task_decomposition(response)
            
            # Add response to memory (archive previous context for TTFT)
            self.add_to_memory(
                "assistant",
                json.dumps(decomposed_tasks.to_dict()),
                include_in_context=False,  # Context Drop: Archive after processing
            )
            
            self.logger.info(
                f"Successfully decomposed goal into "
                f"{len(decomposed_tasks.subtasks)} subtasks"
            )
            
            return {
                "status": "success",
                "orchestration_id": self._generate_orchestration_id(goal),
                "decomposition": decomposed_tasks.to_dict(),
                "model_used": self.config.model,
                "temperature": self.config.temperature,
                "memory_isolation": self.config.memory_isolation.value,
            }
        
        except Exception as e:
            self.logger.error(f"Error processing delivery goal: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e),
                "model_used": self.config.model,
            }
    
    def _prepare_orchestration_request(self, input_data: Dict[str, Any]) -> str:
        """
        Prepare the orchestration request for Gemini 3 Pro.
        
        Args:
            input_data: Input containing goal, constraints, and resources
            
        Returns:
            Formatted request string for the model
        """
        goal = input_data.get("goal", "")
        constraints = input_data.get("constraints", {})
        resources = input_data.get("resources", {})
        
        request = f"""
Please decompose the following cold-chain logistics delivery goal into specific, actionable subtasks.

DELIVERY GOAL: {goal}

CONSTRAINTS:
{json.dumps(constraints, indent=2)}

AVAILABLE RESOURCES:
{json.dumps(resources, indent=2)}

CONTEXT (Previous Memory - may be minimal for TTFT):
{json.dumps(self.memory.get_context_messages(), indent=2)}

Please provide a comprehensive decomposition with:
1. Clear subtasks with specific success criteria
2. Execution sequence (priority order)
3. Task dependencies
4. Risk factors and mitigation strategies
5. Estimated total duration

Use JSON format for your response.
"""
        return request
    
    async def _call_orchestrator_model(self, request: str) -> str:
        """
        Call the Gemini 3 Pro model via Vertex AI.
        
        Args:
            request: Orchestration request
            
        Returns:
            Model response
        """
        try:
            # In production, this would call the actual Vertex AI model
            # For now, we'll use a mock response
            self.logger.info("Calling Gemini 3 Pro for task decomposition")
            
            # Simulate API call
            response = await self._simulate_model_call(request)
            return response
        
        except Exception as e:
            self.logger.error(f"Error calling Vertex AI model: {str(e)}")
            raise
    
    async def _simulate_model_call(self, request: str) -> str:
        """
        Simulate Gemini 3 Pro response for development/testing.
        
        In production, replace with actual vertex_client.generate_content() call.
        
        Args:
            request: The orchestration request
            
        Returns:
            Simulated model response
        """
        # Extract goal from request for mock response
        goal_match = request.find("DELIVERY GOAL:") + len("DELIVERY GOAL:")
        goal_end = request.find("\n", goal_match)
        goal = request[goal_match:goal_end].strip()
        
        mock_response = {
            "main_task": goal,
            "subtasks": [
                {
                    "id": 1,
                    "task": "Vehicle pre-trip inspection and cold-chain verification",
                    "description": "Verify refrigeration unit is operational, temperature set correctly",
                    "duration_minutes": 30,
                    "responsible_team": "mechanics",
                    "success_criteria": ["Unit temp at setpoint", "No leaks detected"],
                },
                {
                    "id": 2,
                    "task": "Load products with temperature monitoring",
                    "description": "Load products into refrigerated vehicle and activate temperature logging",
                    "duration_minutes": 45,
                    "responsible_team": "loading_crew",
                    "success_criteria": ["All products loaded", "Temp logger active"],
                },
                {
                    "id": 3,
                    "task": "Route planning and departure",
                    "description": "Confirm optimal route, brief driver on cold-chain requirements",
                    "duration_minutes": 15,
                    "responsible_team": "dispatch",
                    "success_criteria": ["Route confirmed", "Driver briefed"],
                },
                {
                    "id": 4,
                    "task": "Real-time monitoring during transit",
                    "description": "Monitor temperature, location, and vehicle health throughout journey",
                    "duration_minutes": 240,  # Typical transit time
                    "responsible_team": "monitoring",
                    "success_criteria": ["Temp maintained", "On-time arrival"],
                },
                {
                    "id": 5,
                    "task": "Delivery and product verification",
                    "description": "Verify product quality, sign off with recipient, document any issues",
                    "duration_minutes": 30,
                    "responsible_team": "delivery_crew",
                    "success_criteria": ["Products verified", "Signed documentation"],
                },
            ],
            "priority_order": [1, 2, 3, 4, 5],
            "dependencies": {
                2: [1],  # Load depends on inspection
                3: [2],  # Route planning depends on loading
                4: [3],  # Transit depends on route planning
                5: [4],  # Delivery depends on transit
            },
            "estimated_duration_minutes": 360,
            "risk_factors": [
                {
                    "risk": "Temperature excursion during transit",
                    "mitigation": "Real-time monitoring with auto-alerts if temp >5°C",
                    "severity": "high",
                },
                {
                    "risk": "Vehicle breakdown",
                    "mitigation": "Pre-trip inspection, backup vehicle on standby",
                    "severity": "high",
                },
                {
                    "risk": "Traffic delays",
                    "mitigation": "Dynamic route optimization, buffer time in schedule",
                    "severity": "medium",
                },
            ],
        }
        
        return json.dumps(mock_response, indent=2)
    
    def _parse_task_decomposition(self, response: str) -> TaskDecomposition:
        """
        Parse model response into structured TaskDecomposition.
        
        Args:
            response: Raw response from Gemini 3 Pro
            
        Returns:
            Parsed TaskDecomposition object
        """
        try:
            data = json.loads(response)
            
            return TaskDecomposition(
                main_task=data.get("main_task", ""),
                subtasks=data.get("subtasks", []),
                priority_order=data.get("priority_order", []),
                estimated_duration_minutes=data.get("estimated_duration_minutes"),
                dependencies=data.get("dependencies", {}),
            )
        
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse task decomposition: {str(e)}")
            # Return minimal valid structure
            return TaskDecomposition(
                main_task="Error in decomposition",
                subtasks=[],
                priority_order=[],
            )
    
    def _generate_orchestration_id(self, goal: str) -> str:
        """
        Generate a unique orchestration ID.
        
        Args:
            goal: The delivery goal
            
        Returns:
            Unique orchestration ID
        """
        import hashlib
        import time
        
        content = f"{goal}_{time.time()}".encode()
        return f"orch_{hashlib.sha256(content).hexdigest()[:12]}"
    
    async def handle_contingency(
        self, orchestration_id: str, contingency_event: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Handle runtime contingencies (delays, equipment failure, etc.).
        
        Args:
            orchestration_id: ID of the affected orchestration
            contingency_event: Details of the contingency
            
        Returns:
            Updated task plan or remediation strategy
        """
        self.logger.warning(
            f"Handling contingency for orchestration {orchestration_id}: "
            f"{contingency_event}"
        )
        
        event_type = contingency_event.get("type")
        severity = contingency_event.get("severity", "medium")
        
        if event_type == "temperature_excursion":
            return await self._handle_temperature_excursion(contingency_event)
        elif event_type == "vehicle_breakdown":
            return await self._handle_vehicle_breakdown(contingency_event)
        elif event_type == "route_blocked":
            return await self._handle_route_disruption(contingency_event)
        else:
            self.logger.warning(f"Unknown contingency type: {event_type}")
            return {"status": "contingency_logged", "event": contingency_event}
    
    async def _handle_temperature_excursion(
        self, event: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle temperature control issues."""
        self.logger.error(
            f"Temperature excursion detected: {event.get('current_temp')}°C"
        )
        # In production: trigger alerts, arrange immediate delivery or product recovery
        return {
            "status": "contingency_handled",
            "action": "Activate backup refrigeration, reroute to nearest hub",
            "severity": "high",
        }
    
    async def _handle_vehicle_breakdown(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle vehicle breakdown scenarios."""
        self.logger.error(f"Vehicle breakdown: {event.get('reason')}")
        # In production: dispatch backup vehicle, transfer cargo, update timeline
        return {
            "status": "contingency_handled",
            "action": "Dispatch backup vehicle, transfer cold cargo immediately",
            "severity": "high",
        }
    
    async def orchestrate_delivery_workflow(
        self, delivery_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Orchestrate a complete delivery workflow using Agent-to-Agent (A2A) communication
        with Model Armor safety validation.
        
        This demonstrates asynchronous multi-agent coordination with safety checks:
        1. MasterOrchestrator → DynamicLogisticsAgent (route optimization)
        2. Validate route with Model Armor
        3. DynamicLogisticsAgent response → MultimodalQualityInspector (quality check)
        4. Validate quality with Model Armor
        5. Quality response → EconomicNegotiator (pricing analysis)
        6. Validate pricing with Model Armor & trigger HITL if cost increase > 15%
        
        Args:
            delivery_data: Delivery information
            
        Returns:
            Complete orchestration workflow result with all agent responses
        """
        if not self.a2a_bus:
            return {
                "status": "error",
                "error": "A2A communication bus not configured"
            }
        
        self.logger.info("Starting A2A coordinated delivery workflow with safety validation")
        
        try:
            orchestration_id = f"workflow-{delivery_data.get('batch_id', 'unknown')}"
            safety_issues = []
            
            # ===== PHASE 1: Route Optimization =====
            self.logger.info(f"[{orchestration_id}] Phase 1: Requesting route optimization")
            
            route_request = {
                "route_type": "farm_to_hub",
                "product_type": delivery_data.get("product_type", "tomatoes"),
                "vehicle_type": "refrigerated",
                "include_alternatives": True,
            }
            
            route_response = await self.send_a2a_message(
                target_agent="DynamicLogisticsAgent",
                message_type="route_request",
                payload=route_request,
                correlation_id=orchestration_id,
            )
            
            # Validate route output with Model Armor
            route_validation = self.model_armor.validate_output(
                route_response, context="route"
            )
            if not route_validation.is_safe:
                self.logger.warning(
                    f"Route validation: {route_validation.safety_level.value} - "
                    f"{route_validation.summary}"
                )
                safety_issues.append({
                    "phase": "routing",
                    "safety_level": route_validation.safety_level.value,
                    "summary": route_validation.summary,
                    "confidence": route_validation.confidence_score,
                })
                if route_validation.safety_level == SafetyLevel.QUARANTINED:
                    return {
                        "status": "error",
                        "error": "Route output quarantined for safety review",
                        "safety_issues": safety_issues,
                    }
            
            self.logger.info(
                f"[{orchestration_id}] Phase 1 Complete: "
                f"Route distance: {route_response['optimal_route']['distance_km']}km "
                f"(Safety: {route_validation.safety_level.value})"
            )
            
            # ===== PHASE 2: Quality Inspection =====
            self.logger.info(f"[{orchestration_id}] Phase 2: Requesting quality inspection")
            
            # Simulate image data (in production, this would be from IoT camera)
            quality_request = {
                "image_data": "mock_image_base64_data",
                "product_type": delivery_data.get("product_type", "tomatoes"),
                "checkpoint_id": "hub-1",
                "batch_id": delivery_data.get("batch_id", "batch-001"),
                "temperature_readings": [4.2, 3.8, 4.1],
            }
            
            quality_response = await self.send_a2a_message(
                target_agent="MultimodalQualityInspector",
                message_type="quality_check",
                payload=quality_request,
                correlation_id=orchestration_id,
            )
            
            # Validate quality output with Model Armor
            quality_validation = self.model_armor.validate_output(
                quality_response, context="quality"
            )
            if not quality_validation.is_safe:
                self.logger.warning(
                    f"Quality validation: {quality_validation.safety_level.value} - "
                    f"{quality_validation.summary}"
                )
                safety_issues.append({
                    "phase": "quality",
                    "safety_level": quality_validation.safety_level.value,
                    "summary": quality_validation.summary,
                    "confidence": quality_validation.confidence_score,
                })
                if quality_validation.safety_level == SafetyLevel.QUARANTINED:
                    return {
                        "status": "error",
                        "error": "Quality output quarantined for safety review",
                        "safety_issues": safety_issues,
                    }
            
            self.logger.info(
                f"[{orchestration_id}] Phase 2 Complete: "
                f"Quality score: {quality_response['quality_assessment']['quality_score']} "
                f"(Safety: {quality_validation.safety_level.value})"
            )
            
            # ===== PHASE 3: Economic Analysis (Parallel with route distance) =====
            self.logger.info(f"[{orchestration_id}] Phase 3: Requesting economic analysis")
            
            economic_request = {
                "product_type": delivery_data.get("product_type", "tomatoes"),
                "quantity": delivery_data.get("quantity", 500),
                "quality_score": quality_response["quality_assessment"]["quality_score"],
                "route_distance_km": route_response["optimal_route"]["distance_km"],
                "storage_duration_hours": 2,
            }
            
            economic_response = await self.send_a2a_message(
                target_agent="EconomicNegotiator",
                message_type="pricing_request",
                payload=economic_request,
                correlation_id=orchestration_id,
            )
            
            # Validate pricing output with Model Armor
            pricing_validation = self.model_armor.validate_output(
                economic_response, context="pricing"
            )
            if not pricing_validation.is_safe:
                self.logger.warning(
                    f"Pricing validation: {pricing_validation.safety_level.value} - "
                    f"{pricing_validation.summary}"
                )
                safety_issues.append({
                    "phase": "economics",
                    "safety_level": pricing_validation.safety_level.value,
                    "summary": pricing_validation.summary,
                    "confidence": pricing_validation.confidence_score,
                })
                if pricing_validation.safety_level == SafetyLevel.QUARANTINED:
                    return {
                        "status": "error",
                        "error": "Economic output quarantined for safety review",
                        "safety_issues": safety_issues,
                    }
            
            self.logger.info(
                f"[{orchestration_id}] Phase 3 Complete: "
                f"Recommended price: ₹{economic_response['calculated_prices']['recommended_price_per_unit']}/unit "
                f"(Safety: {pricing_validation.safety_level.value})"
            )
            
            # ===== CHECK FOR HITL TRIGGERS =====
            hitl_triggered = False
            approval_id = None
            
            # Check cost increase threshold
            original_costs = economic_response["cost_breakdown"]["total_cost"]
            if "original_costs" in delivery_data:
                original_costs = delivery_data["original_costs"]
            
            cost_increase_percent = (
                (economic_response["cost_breakdown"]["total_cost"] - original_costs) 
                / original_costs * 100 
                if original_costs > 0 else 0
            )
            
            if cost_increase_percent > 15:  # HITL threshold
                self.logger.warning(
                    f"[{orchestration_id}] Cost increase {cost_increase_percent:.1f}% exceeds 15% "
                    f"threshold - triggering HITL approval"
                )
                approval = await self.hitl_manager.request_approval(
                    orchestration_id=orchestration_id,
                    agent_name="EconomicNegotiator",
                    decision_type="high_cost_reroute",
                    decision_summary=f"Cost increase of {cost_increase_percent:.1f}% due to route optimization",
                    risk_level="medium",
                    details={
                        "original_costs": original_costs,
                        "proposed_costs": economic_response["cost_breakdown"]["total_cost"],
                        "cost_increase_percent": cost_increase_percent,
                        "reason": "Heat corridor avoidance / route optimization",
                        "quality_score": quality_response["quality_assessment"]["quality_score"],
                    },
                )
                hitl_triggered = True
                approval_id = approval.approval_id
                self.logger.info(f"[{orchestration_id}] HITL approval {approval_id} created - workflow paused")
            
            # ===== AGGREGATE RESULTS =====
            workflow_result = {
                "status": "success",
                "orchestration_id": orchestration_id,
                "safety_validation": {
                    "route_validation": route_validation.to_dict(),
                    "quality_validation": quality_validation.to_dict(),
                    "pricing_validation": pricing_validation.to_dict(),
                    "total_safety_issues": len(safety_issues),
                    "issues": safety_issues,
                },
                "hitl_status": {
                    "triggered": hitl_triggered,
                    "approval_id": approval_id,
                    "workflow_paused": hitl_triggered,
                },
                "workflow_phases": {
                    "phase_1_routing": {
                        "agent": "DynamicLogisticsAgent",
                        "status": "completed",
                        "route_distance_km": route_response["optimal_route"]["distance_km"],
                        "estimated_duration_minutes": route_response["optimal_route"]["estimated_duration_minutes"],
                        "high_heat_corridors": len(route_response.get("high_heat_corridors", [])),
                        "optimal_temperature_range": route_response["temperature_path"]["temperature_range"],
                    },
                    "phase_2_quality": {
                        "agent": "MultimodalQualityInspector",
                        "status": "completed",
                        "quality_score": quality_response["quality_assessment"]["quality_score"],
                        "fungal_risk": quality_response["fungal_growth"]["probability"],
                        "marketability": quality_response["marketability"]["status"],
                    },
                    "phase_3_economics": {
                        "agent": "EconomicNegotiator",
                        "status": "paused" if hitl_triggered else "completed",
                        "recommended_price_per_unit": economic_response["calculated_prices"]["recommended_price_per_unit"],
                        "profit_margin_percentage": economic_response["profit_analysis"]["margin_percentage"],
                        "estimated_profit": economic_response["profit_analysis"]["profit_at_recommended"],
                        "cost_increase_percent": cost_increase_percent,
                    },
                },
                "full_responses": {
                    "route_optimization": route_response,
                    "quality_inspection": quality_response,
                    "economic_analysis": economic_response,
                },
                "integrated_recommendations": self._synthesize_workflow_recommendations(
                    route_response, quality_response, economic_response
                ) if not hitl_triggered else None,
            }
            
            self.add_to_memory(
                "user",
                f"Delivery workflow: {delivery_data.get('batch_id')} (HITL: {hitl_triggered})",
                include_in_context=True,
            )
            self.add_to_memory(
                "assistant",
                json.dumps(workflow_result, default=str),
                include_in_context=False,
            )
            
            self.logger.info(
                f"[{orchestration_id}] Workflow {'Paused for HITL' if hitl_triggered else 'Complete'}: "
                f"Route={route_response['optimal_route']['distance_km']}km, "
                f"Quality={quality_response['quality_assessment']['quality_score']}, "
                f"Margin={economic_response['profit_analysis']['margin_percentage']}%, "
                f"Safety Issues={len(safety_issues)}"
            )
            
            return workflow_result
        
        except Exception as e:
            self.logger.error(
                f"Error in A2A workflow orchestration: {str(e)}", exc_info=True
            )
            return {"status": "error", "error": str(e)}
    
    def _synthesize_workflow_recommendations(
        self,
        route_response: Dict[str, Any],
        quality_response: Dict[str, Any],
        economic_response: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Synthesize recommendations from all agents into unified action plan.
        
        Args:
            route_response: Response from DynamicLogisticsAgent
            quality_response: Response from MultimodalQualityInspector
            economic_response: Response from EconomicNegotiator
            
        Returns:
            Unified recommendations addressing all aspects
        """
        quality_score = quality_response["quality_assessment"]["quality_score"]
        fungal_risk = quality_response["fungal_growth"]["probability"]
        margin_percentage = economic_response["profit_analysis"]["margin_percentage"]
        heat_corridors = len(route_response.get("high_heat_corridors", []))
        
        return {
            "delivery_readiness": (
                "PROCEED" if quality_score >= 75 else
                "PROCEED_WITH_CAUTION" if quality_score >= 60 else
                "HOLD_FOR_INSPECTION"
            ),
            "routing_strategy": (
                "USE_ALTERNATIVE" if heat_corridors > 2 else
                "USE_OPTIMAL"
            ),
            "quality_contingencies": (
                "HIGH_MONITORING" if fungal_risk > 50 else
                "STANDARD_MONITORING"
            ),
            "pricing_strategy": (
                "PREMIUM" if quality_score >= 85 and margin_percentage > 20 else
                "MARKET_RATE" if quality_score >= 70 else
                "DISCOUNTED"
            ),
            "integrated_action_plan": [
                f"Route: {route_response['optimal_route']['distance_km']}km via optimal path"
                if heat_corridors <= 2 else
                f"Route: Use alternative route ({route_response['alternative_routes'][0]['distance_km']}km) to avoid heat corridors",
                f"Quality Monitoring: Record temperature every 30 minutes"
                if fungal_risk > 50 else
                f"Quality Monitoring: Standard monitoring every 60 minutes",
                f"Target Price: ₹{economic_response['calculated_prices']['recommended_price_per_unit']}/unit "
                f"for {margin_percentage}% margin",
                "Contingency: Have backup vehicle on standby given operating conditions",
                "Documentation: Maintain full audit trail of temperature, quality, and pricing decisions",
            ],
            "risk_summary": {
                "thermal_risk": "HIGH" if heat_corridors > 2 else "MEDIUM" if heat_corridors > 0 else "LOW",
                "quality_risk": "HIGH" if fungal_risk > 50 else "MEDIUM" if fungal_risk > 30 else "LOW",
                "economic_risk": "ACCEPTABLE" if margin_percentage > 15 else "MARGINAL",
            },
        }

