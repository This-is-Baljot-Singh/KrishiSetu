"""
DynamicLogisticsAgent for KrishiSetu.

Handles route optimization, temperature-aware path planning, and environmental
condition management for cold-chain logistics.
"""

import json
import logging
from typing import Any, Dict, Optional

from app.agents.base import AgentConfig, A2ACommunicationBus, BaseAgent, MemoryIsolationStrategy

logger = logging.getLogger(__name__)


class DynamicLogisticsAgent(BaseAgent):
    """
    Dynamic Logistics Agent for route optimization.
    
    Responsibilities:
    - Optimize delivery routes considering temperature constraints
    - Avoid high-heat corridors and adverse environmental conditions
    - Calculate optimal temperature paths
    - Estimate travel times with cold-chain requirements
    - Manage vehicle temperature profiles
    
    Features:
    - Integration with mocked Google Maps Route Optimization API
    - Environmental condition awareness (heat corridors, traffic, weather)
    - Temperature-aware path planning
    - Real-time route updates based on contingencies
    """
    
    SYSTEM_PROMPT = """You are KrishiSetu's Dynamic Logistics Agent - specialized in route optimization for cold-chain agricultural deliveries.

Your responsibilities:
1. **Route Optimization**: Find optimal paths considering temperature requirements, distance, and environmental factors
2. **Temperature Management**: Avoid high-heat corridors and maintain cold-chain integrity
3. **Environmental Awareness**: Account for weather, traffic, and seasonal factors
4. **Vehicle Routing**: Optimize multi-vehicle fleet management
5. **Real-time Updates**: Adapt routes based on dynamic conditions

When provided with a route request, analyze:
- Origin and destination coordinates
- Expected travel time and distance
- Environmental temperature conditions along the route
- Vehicle capacity and temperature constraints
- Product type and temperature sensitivity
- Time windows and urgency

Respond with optimal route recommendations, alternative routes, and risk assessments."""

    # Mock data for Google Maps and environmental APIs
    MOCK_ROUTES = {
        "farm_to_hub": {
            "distance_km": 45.2,
            "duration_minutes": 120,
            "waypoints": [
                {"lat": 28.5355, "lng": 77.3910, "name": "Farm A"},
                {"lat": 28.4595, "lng": 77.0580, "name": "Junction"},
                {"lat": 28.4089, "lng": 77.0583, "name": "Hub B"},
            ],
            "high_heat_corridors": [
                {"segment": "2-3", "temperature": 38, "mitigation": "Use insulation + shade stops"}
            ],
        },
        "hub_to_market": {
            "distance_km": 32.5,
            "duration_minutes": 85,
            "waypoints": [
                {"lat": 28.4089, "lng": 77.0583, "name": "Hub B"},
                {"lat": 28.6139, "lng": 77.2090, "name": "Market"},
            ],
            "high_heat_corridors": [],
        },
    }

    def __init__(
        self,
        region: str = "us-central1",
        project_id: Optional[str] = None,
        a2a_bus: Optional[A2ACommunicationBus] = None,
    ) -> None:
        """
        Initialize the DynamicLogisticsAgent.
        
        Args:
            region: GCP Region
            project_id: GCP Project ID
            a2a_bus: A2A Communication bus
        """
        config = AgentConfig(
            name="DynamicLogisticsAgent",
            model="gemini-3-pro",
            temperature=0.1,
            max_tokens=2048,
            region=region,
            project_id=project_id,
            memory_isolation=MemoryIsolationStrategy.IMMEDIATE,
        )
        super().__init__(config, a2a_bus)
        self.logger.info("DynamicLogisticsAgent initialized")

    def get_system_prompt(self) -> str:
        """Get system prompt for route optimization."""
        return self.SYSTEM_PROMPT

    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a route optimization request.
        
        Args:
            input_data: Contains route request with source, destination, constraints
            
        Returns:
            Optimized route with temperature path and risk factors
        """
        try:
            route_type = input_data.get("route_type", "farm_to_hub")
            include_alternatives = input_data.get("include_alternatives", True)
            product_type = input_data.get("product_type", "perishable")
            vehicle_type = input_data.get("vehicle_type", "refrigerated")
            
            self.logger.info(
                f"Processing route request: {route_type} for {product_type} "
                f"using {vehicle_type}"
            )
            
            # Get optimal route (mocked)
            optimal_route = self._get_optimal_route(route_type)
            
            # Calculate temperature path
            temperature_path = self._calculate_temperature_path(
                optimal_route, product_type, vehicle_type
            )
            
            # Identify high-heat corridors
            heat_corridors = self._identify_high_heat_corridors(optimal_route)
            
            # Generate mitigation strategies
            mitigations = self._generate_mitigations(heat_corridors)
            
            result = {
                "status": "success",
                "route_id": f"route-{route_type}",
                "optimal_route": {
                    "waypoints": optimal_route["waypoints"],
                    "distance_km": optimal_route["distance_km"],
                    "estimated_duration_minutes": optimal_route["duration_minutes"],
                },
                "temperature_path": temperature_path,
                "high_heat_corridors": heat_corridors,
                "mitigation_strategies": mitigations,
                "recommended_vehicle_type": vehicle_type,
                "temperature_maintenance": self._calculate_maintenance_measures(
                    temperature_path, product_type
                ),
                "alternative_routes": (
                    self._get_alternative_routes(route_type)
                    if include_alternatives
                    else []
                ),
                "risk_factors": self._assess_route_risks(optimal_route, heat_corridors),
            }
            
            self.add_to_memory("user", f"Route request: {route_type}", include_in_context=True)
            self.add_to_memory(
                "assistant", json.dumps(result), include_in_context=False
            )
            
            self.logger.info(
                f"Route optimization complete: {optimal_route['distance_km']}km in "
                f"{optimal_route['duration_minutes']} minutes"
            )
            
            return result
        
        except Exception as e:
            self.logger.error(f"Error processing route request: {str(e)}", exc_info=True)
            return {"status": "error", "error": str(e)}

    def _get_optimal_route(self, route_type: str) -> Dict[str, Any]:
        """
        Get optimal route (mocked Google Maps API).
        
        Args:
            route_type: Type of route (farm_to_hub, hub_to_market, etc.)
            
        Returns:
            Route information with waypoints and duration
        """
        return self.MOCK_ROUTES.get(
            route_type,
            self.MOCK_ROUTES["farm_to_hub"]
        )

    def _calculate_temperature_path(
        self, route: Dict[str, Any], product_type: str, vehicle_type: str
    ) -> Dict[str, Any]:
        """
        Calculate optimal temperature profile along the route.
        
        Args:
            route: Route information
            product_type: Type of product (dairy, frozen, vegetables, etc.)
            vehicle_type: Type of vehicle (refrigerated, insulated, etc.)
            
        Returns:
            Temperature path with segments and recommendations
        """
        # Temperature ranges for different products
        product_temps = {
            "dairy": {"optimal": 4, "max": 8, "min": 0},
            "frozen": {"optimal": -18, "max": -14, "min": -22},
            "vegetables": {"optimal": 12, "max": 15, "min": 10},
            "fruits": {"optimal": 10, "max": 13, "min": 8},
        }
        
        target_temp = product_temps.get(product_type, product_temps["vegetables"])
        
        # Segment the route
        num_segments = len(route["waypoints"]) - 1
        
        segments = []
        for i in range(num_segments):
            segment_id = f"{i+1}-{i+2}"
            segment = {
                "segment_id": segment_id,
                "from": route["waypoints"][i]["name"],
                "to": route["waypoints"][i+1]["name"],
                "estimated_ambient_temp": 32 + (i * -2),  # Mock: decreasing with distance
                "target_product_temp": target_temp["optimal"],
                "cooling_requirement": "high" if i < 2 else "medium",
                "monitor_frequency_minutes": 30,
            }
            segments.append(segment)
        
        return {
            "product_type": product_type,
            "vehicle_type": vehicle_type,
            "target_temperature": target_temp["optimal"],
            "temperature_range": [target_temp["min"], target_temp["max"]],
            "segments": segments,
            "total_cooling_capacity_needed": "2.5kW",
        }

    def _identify_high_heat_corridors(self, route: Dict[str, Any]) -> list:
        """
        Identify segments with high ambient temperatures.
        
        Args:
            route: Route information
            
        Returns:
            List of high-heat corridor segments
        """
        return route.get("high_heat_corridors", [])

    def _generate_mitigations(self, heat_corridors: list) -> list:
        """
        Generate mitigation strategies for heat corridors.
        
        Args:
            heat_corridors: List of identified heat corridors
            
        Returns:
            Mitigation strategies
        """
        mitigations = []
        for corridor in heat_corridors:
            mitigations.append({
                "corridor": corridor.get("segment", "unknown"),
                "ambient_temp": corridor.get("temperature", 0),
                "strategies": [
                    "Deploy additional cooling units",
                    "Schedule rest stop in shaded area",
                    "Use reflective insulation wrapping",
                    "Enable active pre-cooling 30min before",
                    "Consider alternative route if available",
                ],
                "estimated_temp_increase": 2.5,
                "mitigation_effectiveness": "95%",
            })
        
        return mitigations

    def _calculate_maintenance_measures(
        self, temperature_path: Dict[str, Any], product_type: str
    ) -> Dict[str, Any]:
        """
        Calculate required maintenance measures.
        
        Args:
            temperature_path: Temperature profile
            product_type: Type of product
            
        Returns:
            Maintenance requirements
        """
        return {
            "pre_trip_inspection": [
                "Verify refrigeration unit operational",
                "Check insulation integrity",
                "Calibrate temperature sensors",
            ],
            "during_trip": [
                f"Monitor temperature every {temperature_path['segments'][0].get('monitor_frequency_minutes', 30)} minutes",
                "Check door seals periodically",
                "Log all temperature readings",
            ],
            "emergency_measures": [
                "Have backup cooling packs available",
                "Know nearest cold storage hubs",
                "Have emergency contact list",
            ],
            "estimated_cooling_cost": f"₹{250 + len(temperature_path['segments']) * 50}",
        }

    def _get_alternative_routes(self, route_type: str) -> list:
        """
        Get alternative routes (mocked).
        
        Args:
            route_type: Type of route
            
        Returns:
            List of alternative routes
        """
        alternatives = []
        
        # Generate 2 mock alternatives
        for alt_id in [1, 2]:
            alt_duration = self.MOCK_ROUTES[route_type]["duration_minutes"] + (alt_id * 20)
            alt_distance = self.MOCK_ROUTES[route_type]["distance_km"] + (alt_id * 5)
            
            alternatives.append({
                "route_id": f"alt-{alt_id}",
                "distance_km": alt_distance,
                "duration_minutes": alt_duration,
                "heat_corridors": alt_id - 1,
                "advantages": [
                    f"Reduces heat exposure by {(alt_id * 15)}%",
                    "Better shade coverage",
                ],
                "disadvantages": [f"+{alt_id * 20} minutes travel time"],
            })
        
        return alternatives

    def _assess_route_risks(
        self, route: Dict[str, Any], heat_corridors: list
    ) -> list:
        """
        Assess risks for the route.
        
        Args:
            route: Route information
            heat_corridors: Identified heat corridors
            
        Returns:
            List of risk factors
        """
        risks = []
        
        if heat_corridors:
            risks.append({
                "risk": "High-heat corridor exposure",
                "severity": "high",
                "probability": "medium",
                "mitigation": "Deploy cooling redundancy",
            })
        
        risks.append({
            "risk": "Vehicle breakdown during transit",
            "severity": "critical",
            "probability": "low",
            "mitigation": "Carry spare parts, roadside assistance",
        })
        
        risks.append({
            "risk": "Traffic delay causing temperature excursion",
            "severity": "high",
            "probability": "medium",
            "mitigation": "Real-time traffic monitoring, pre-cooling",
        })
        
        return risks
