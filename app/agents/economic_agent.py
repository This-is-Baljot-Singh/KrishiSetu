"""
EconomicNegotiator agent for KrishiSetu.

Handles pricing, market analysis, and profit margin calculations for
agricultural products using Mandi prices and market data.
"""

import json
import logging
from typing import Any, Dict, Optional

from app.agents.base import AgentConfig, A2ACommunicationBus, BaseAgent, MemoryIsolationStrategy

logger = logging.getLogger(__name__)

# HITL Thresholds
COST_INCREASE_THRESHOLD_PERCENT = 15  # Trigger approval if costs increase > 15%
MIN_APPROVAL_MARGIN_PERCENT = 5  # Minimum safe margin before approval


class EconomicNegotiator(BaseAgent):
    """
    Economic Negotiator Agent for pricing and profit optimization.
    
    Responsibilities:
    - Fetch and analyze Mandi (wholesale market) prices
    - Calculate optimal selling prices
    - Determine profit margins
    - Provide market recommendations
    - Handle dynamic pricing based on quality and demand
    
    Features:
    - Mandi price database (mocked)
    - Dynamic profit margin calculation
    - Market demand analysis
    - Price negotiation simulation
    - Cost-benefit analysis
    """
    
    SYSTEM_PROMPT = """You are KrishiSetu's Economic Negotiator - a market-aware agent specialized in agricultural pricing and profit optimization.

Your responsibilities:
1. **Price Analysis**: Determine optimal selling prices based on Mandi rates
2. **Profit Calculation**: Compute margins considering costs and quality
3. **Market Intelligence**: Analyze demand and seasonal trends
4. **Negotiation**: Suggest negotiation strategies for better prices
5. **Cost Optimization**: Recommend cost-saving measures

When analyzing pricing, consider:
- Current Mandi wholesale rates
- Product quality and grading
- Market demand and seasonal factors
- Transportation and handling costs
- Quality degradation during transit
- Buyer negotiation power
- Volume discounts

Provide pricing recommendations with:
- Minimum price (break-even)
- Optimal price (market rate)
- Premium price (for high quality)
- Profit margin percentages
- Risk assessment"""

    # Mock Mandi price database (Agricultural Commodity Prices)
    MOCK_MANDI_PRICES = {
        "tomatoes": {
            "min_price_per_kg": 8,
            "avg_price_per_kg": 15,
            "max_price_per_kg": 25,
            "grade_premium": {"A": 1.2, "B": 1.0, "C": 0.7},
            "seasonal_factor": 1.0,  # Varies by season
            "market": "Delhi APMC",
        },
        "potatoes": {
            "min_price_per_kg": 10,
            "avg_price_per_kg": 18,
            "max_price_per_kg": 30,
            "grade_premium": {"A": 1.15, "B": 1.0, "C": 0.8},
            "seasonal_factor": 0.9,
            "market": "Delhi APMC",
        },
        "onions": {
            "min_price_per_kg": 12,
            "avg_price_per_kg": 20,
            "max_price_per_kg": 35,
            "grade_premium": {"A": 1.1, "B": 1.0, "C": 0.75},
            "seasonal_factor": 1.1,
            "market": "Delhi APMC",
        },
        "dairy": {
            "min_price_per_litre": 25,
            "avg_price_per_litre": 40,
            "max_price_per_litre": 50,
            "grade_premium": {"A": 1.1, "B": 1.0, "C": 0.8},
            "seasonal_factor": 1.0,
            "market": "Delhi Dairy Hub",
        },
        "frozen_vegetables": {
            "min_price_per_kg": 30,
            "avg_price_per_kg": 55,
            "max_price_per_kg": 80,
            "grade_premium": {"A": 1.15, "B": 1.0, "C": 0.75},
            "seasonal_factor": 1.05,
            "market": "Bangalore Cold Chain Hub",
        },
    }

    # Cost structure for logistics
    COST_STRUCTURE = {
        "transportation_per_km": 10,  # ₹ per km
        "cold_storage_per_hour": 5,  # ₹ per hour
        "handling_and_packaging": 0.5,  # ₹ per kg
        "inspection_fee": 50,  # ₹ per shipment
        "documentation": 100,  # ₹ per shipment
    }

    def __init__(
        self,
        region: str = "us-central1",
        project_id: Optional[str] = None,
        a2a_bus: Optional[A2ACommunicationBus] = None,
    ) -> None:
        """
        Initialize the EconomicNegotiator.
        
        Args:
            region: GCP Region
            project_id: GCP Project ID
            a2a_bus: A2A Communication bus
        """
        config = AgentConfig(
            name="EconomicNegotiator",
            model="gemini-3-pro",
            temperature=0.1,
            max_tokens=2048,
            region=region,
            project_id=project_id,
            memory_isolation=MemoryIsolationStrategy.IMMEDIATE,
        )
        super().__init__(config, a2a_bus)
        self.logger.info("EconomicNegotiator initialized")

    def get_system_prompt(self) -> str:
        """Get system prompt for economic negotiation."""
        return self.SYSTEM_PROMPT

    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a pricing analysis request.
        
        Args:
            input_data: Contains {
                "product_type": "tomatoes|dairy|frozen_vegetables",
                "quantity": 500,  # in kg or litres
                "quality_score": 85,  # 0-100 from quality inspector
                "route_distance_km": 45.2,
                "storage_duration_hours": 2,
            }
            
        Returns:
            Pricing analysis with profit margins and recommendations
        """
        try:
            product_type = input_data.get("product_type", "unknown")
            quantity = input_data.get("quantity", 0)
            quality_score = input_data.get("quality_score", 100)
            route_distance = input_data.get("route_distance_km", 0)
            storage_hours = input_data.get("storage_duration_hours", 0)
            
            self.logger.info(
                f"Processing pricing analysis: {quantity}kg of {product_type} "
                f"(Quality: {quality_score})"
            )
            
            # Fetch Mandi prices
            mandi_data = self._fetch_mandi_prices(product_type)
            
            # Determine product grade based on quality
            grade = self._determine_grade(quality_score)
            
            # Calculate base costs
            costs = self._calculate_costs(
                product_type, quantity, route_distance, storage_hours
            )
            
            # Calculate prices with quality adjustment
            prices = self._calculate_prices(mandi_data, grade, quality_score)
            
            # Calculate profit margins
            margins = self._calculate_profit_margins(prices, costs, quantity)
            
            # Generate pricing recommendations
            recommendations = self._generate_recommendations(
                prices, margins, quality_score, product_type
            )
            
            result = {
                "status": "success",
                "analysis_id": f"econ-{product_type}-{quantity}",
                "product_type": product_type,
                "quantity": quantity,
                "unit": self._get_unit(product_type),
                "quality_assessment": {
                    "quality_score": quality_score,
                    "grade": grade,
                    "grade_premium_factor": mandi_data["grade_premium"].get(grade, 1.0),
                },
                "mandi_prices": {
                    "market": mandi_data["market"],
                    "base_min_price": mandi_data[f"min_price_per_{self._get_unit(product_type)}"],
                    "base_avg_price": mandi_data[f"avg_price_per_{self._get_unit(product_type)}"],
                    "base_max_price": mandi_data[f"max_price_per_{self._get_unit(product_type)}"],
                    "seasonal_factor": mandi_data["seasonal_factor"],
                },
                "calculated_prices": {
                    "minimum_price_per_unit": prices["min"],
                    "recommended_price_per_unit": prices["recommended"],
                    "premium_price_per_unit": prices["premium"],
                    "total_minimum_revenue": prices["min"] * quantity,
                    "total_recommended_revenue": prices["recommended"] * quantity,
                    "total_premium_revenue": prices["premium"] * quantity,
                },
                "cost_breakdown": costs,
                "profit_analysis": {
                    "total_cost": margins["total_cost"],
                    "profit_at_minimum": margins["profit_at_min"],
                    "profit_at_recommended": margins["profit_at_recommended"],
                    "profit_at_premium": margins["profit_at_premium"],
                    "margin_percentage_at_recommended": margins["margin_percentage"],
                    "roi_percentage": margins["roi"],
                },
                "recommendations": recommendations,
                "market_analysis": {
                    "demand_level": self._assess_demand(product_type),
                    "seasonal_trend": mandi_data["seasonal_factor"],
                    "competitive_insight": self._get_competitive_insight(product_type),
                    "negotiation_strategy": self._suggest_negotiation_strategy(
                        quality_score, margins["margin_percentage"]
                    ),
                },
            }
            
            self.add_to_memory(
                "user", f"Pricing request: {quantity}kg of {product_type}", include_in_context=True
            )
            self.add_to_memory(
                "assistant", json.dumps(result), include_in_context=False
            )
            
            self.logger.info(
                f"Pricing analysis complete: Recommended price ₹{prices['recommended']}/unit, "
                f"Margin: {margins['margin_percentage']:.1f}%"
            )
            
            return result
        
        except Exception as e:
            self.logger.error(f"Error processing pricing analysis: {str(e)}", exc_info=True)
            return {"status": "error", "error": str(e)}

    def _fetch_mandi_prices(self, product_type: str) -> Dict[str, Any]:
        """
        Fetch Mandi prices for product (mocked API).
        
        Args:
            product_type: Type of product
            
        Returns:
            Mandi price data
        """
        if product_type not in self.MOCK_MANDI_PRICES:
            # Return default prices for unknown products
            return {
                "min_price_per_kg": 10,
                "avg_price_per_kg": 20,
                "max_price_per_kg": 30,
                "grade_premium": {"A": 1.1, "B": 1.0, "C": 0.8},
                "seasonal_factor": 1.0,
                "market": "Generic APMC",
            }
        
        return self.MOCK_MANDI_PRICES[product_type]

    def _determine_grade(self, quality_score: int) -> str:
        """
        Determine product grade based on quality score.
        
        Args:
            quality_score: Quality score 0-100
            
        Returns:
            Grade: A, B, or C
        """
        if quality_score >= 85:
            return "A"
        elif quality_score >= 70:
            return "B"
        else:
            return "C"

    def _calculate_costs(
        self,
        product_type: str,
        quantity: float,
        distance_km: float,
        storage_hours: float,
    ) -> Dict[str, Any]:
        """
        Calculate total logistics costs.
        
        Args:
            product_type: Type of product
            quantity: Quantity in kg
            distance_km: Distance traveled
            storage_hours: Hours in cold storage
            
        Returns:
            Cost breakdown
        """
        transport_cost = distance_km * self.COST_STRUCTURE["transportation_per_km"]
        storage_cost = storage_hours * self.COST_STRUCTURE["cold_storage_per_hour"]
        handling_cost = quantity * self.COST_STRUCTURE["handling_and_packaging"]
        inspection_fee = self.COST_STRUCTURE["inspection_fee"]
        documentation = self.COST_STRUCTURE["documentation"]
        
        total_cost = (
            transport_cost + storage_cost + handling_cost + inspection_fee + documentation
        )
        
        return {
            "transportation": {"amount": transport_cost, "unit": "₹"},
            "cold_storage": {"amount": storage_cost, "unit": "₹"},
            "handling_and_packaging": {"amount": handling_cost, "unit": "₹"},
            "inspection_fee": {"amount": inspection_fee, "unit": "₹"},
            "documentation": {"amount": documentation, "unit": "₹"},
            "total_cost": total_cost,
            "cost_per_unit": total_cost / quantity if quantity > 0 else 0,
        }

    def _calculate_prices(
        self, mandi_data: Dict[str, Any], grade: str, quality_score: int
    ) -> Dict[str, float]:
        """
        Calculate selling prices with quality adjustment.
        
        Args:
            mandi_data: Mandi price data
            grade: Product grade (A, B, C)
            quality_score: Quality score
            
        Returns:
            Price calculations
        """
        grade_factor = mandi_data["grade_premium"].get(grade, 1.0)
        seasonal_factor = mandi_data["seasonal_factor"]
        
        # Quality-based additional adjustment
        quality_factor = 1.0 + (quality_score - 70) * 0.005
        
        min_price = (
            mandi_data[f"min_price_per_{self._get_unit(self._detect_unit_from_mandi(mandi_data))}"]
            * grade_factor
            * seasonal_factor
            * quality_factor
        )
        
        avg_price = (
            mandi_data[f"avg_price_per_{self._get_unit(self._detect_unit_from_mandi(mandi_data))}"]
            * grade_factor
            * seasonal_factor
            * quality_factor
        )
        
        max_price = (
            mandi_data[f"max_price_per_{self._get_unit(self._detect_unit_from_mandi(mandi_data))}"]
            * grade_factor
            * seasonal_factor
            * quality_factor
        )
        
        return {
            "min": round(min_price, 2),
            "recommended": round(avg_price, 2),
            "premium": round(max_price, 2),
        }

    def _calculate_profit_margins(
        self, prices: Dict[str, float], costs: Dict[str, Any], quantity: float
    ) -> Dict[str, Any]:
        """
        Calculate profit margins.
        
        Args:
            prices: Calculated prices
            costs: Cost breakdown
            quantity: Quantity
            
        Returns:
            Profit analysis
        """
        total_cost = costs["total_cost"]
        revenue_recommended = prices["recommended"] * quantity
        profit_at_recommended = revenue_recommended - total_cost
        margin_percentage = (profit_at_recommended / revenue_recommended * 100) if revenue_recommended > 0 else 0
        roi = (profit_at_recommended / total_cost * 100) if total_cost > 0 else 0
        
        return {
            "total_cost": round(total_cost, 2),
            "profit_at_min": round((prices["min"] * quantity) - total_cost, 2),
            "profit_at_recommended": round(profit_at_recommended, 2),
            "profit_at_premium": round((prices["premium"] * quantity) - total_cost, 2),
            "margin_percentage": round(margin_percentage, 2),
            "roi": round(roi, 2),
        }

    def _generate_recommendations(
        self,
        prices: Dict[str, float],
        margins: Dict[str, Any],
        quality_score: int,
        product_type: str,
    ) -> Dict[str, Any]:
        """Generate pricing recommendations."""
        return {
            "suggested_selling_price": prices["recommended"],
            "price_range": f"₹{prices['min']} - ₹{prices['premium']}",
            "recommendation": (
                "SELL_PREMIUM" if quality_score >= 85
                else "SELL_AT_MARKET_RATE" if quality_score >= 70
                else "SELL_WITH_DISCOUNT"
            ),
            "discount_suggestion": (
                0 if quality_score >= 85
                else 5 if quality_score >= 70
                else 15
            ),
            "profit_optimization": [
                f"Expected margin: {margins['margin_percentage']:.1f}%",
                f"Expected profit: ₹{margins['profit_at_recommended']}",
                "Negotiate with buyers for premium rate given high quality"
                if quality_score >= 85
                else "Target bulk buyers for volume discounts",
            ],
        }

    def _assess_demand(self, product_type: str) -> str:
        """Assess current market demand."""
        demand_levels = {
            "tomatoes": "high",
            "dairy": "very_high",
            "frozen_vegetables": "medium",
            "potatoes": "high",
            "onions": "medium",
        }
        return demand_levels.get(product_type, "medium")

    def _get_competitive_insight(self, product_type: str) -> str:
        """Get competitive market insights."""
        return (
            "High competition - focus on quality differentiation"
            if self._assess_demand(product_type) == "high"
            else "Limited competition - negotiate for better margins"
        )

    def _suggest_negotiation_strategy(self, quality_score: int, margin_percentage: float) -> str:
        """Suggest negotiation strategy."""
        if quality_score >= 85 and margin_percentage > 20:
            return "Emphasize premium quality to justify higher price"
        elif margin_percentage < 10:
            return "Bundle with other products to increase volume margins"
        else:
            return "Negotiate for volume discount if buyer commits to regular orders"

    def _get_unit(self, product_type: str) -> str:
        """Get unit of measurement for product."""
        if "dairy" in product_type:
            return "litre"
        return "kg"

    def _detect_unit_from_mandi(self, mandi_data: Dict[str, Any]) -> str:
        """Detect unit from mandi data."""
        if "litre" in str(mandi_data.keys()):
            return "litre"
        return "kg"
