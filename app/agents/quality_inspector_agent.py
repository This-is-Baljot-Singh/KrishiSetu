"""
MultimodalQualityInspector agent for KrishiSetu.

Handles product quality assessment using multimodal AI (Gemini 2.5 Flash)
for visual inspection of products at transit checkpoints.
"""

import base64
import json
import logging
from typing import Any, Dict, Optional

from app.agents.base import AgentConfig, A2ACommunicationBus, BaseAgent, MemoryIsolationStrategy

logger = logging.getLogger(__name__)


class MultimodalQualityInspector(BaseAgent):
    """
    Multimodal Quality Inspector Agent using Gemini 2.5 Flash.
    
    Responsibilities:
    - Analyze product images at transit checkpoints
    - Detect quality degradation (fungal growth, discoloration, etc.)
    - Calculate quality scores and risk probabilities
    - Issue quality alerts and remediation recommendations
    - Maintain quality compliance records
    
    Features:
    - Vision-enabled Gemini 2.5 Flash model for real-time analysis
    - Detection of fungal growth, moisture damage, packaging integrity
    - Quality scoring system (0-100)
    - Risk probability calculations
    - Audit trail for quality checks
    """
    
    SYSTEM_PROMPT = """You are KrishiSetu's MultimodalQualityInspector - a vision-enabled agent specialized in agricultural product quality assessment.

Your responsibilities:
1. **Visual Inspection**: Analyze images of agricultural products at transit checkpoints
2. **Quality Scoring**: Provide numeric quality scores (0-100, where 100 is perfect)
3. **Defect Detection**: Identify fungal growth, moisture damage, bruising, discoloration
4. **Risk Assessment**: Calculate probability of continued deterioration
5. **Remediation**: Suggest corrective actions for quality issues

When analyzing a product image, assess:
- Visual appearance (color, texture, surface condition)
- Signs of fungal growth or mold
- Packaging integrity and seal condition
- Temperature-induced damage indicators
- Overall freshness indicators
- Marketability status

Respond with a JSON quality report including:
- product_quality_score (0-100)
- fungal_growth_probability (0-100)
- damage_assessment (minor, moderate, severe, critical)
- recommended_actions
- marketability_status (sellable, discounted, waste)"""

    # Mock quality assessment data
    MOCK_QUALITY_DATA = {
        "tomatoes": {
            "baseline_quality": 95,
            "fungal_growth_probability": 5,
            "typical_defects": ["bruising", "discoloration"],
            "shelf_life_hours": 48,
        },
        "dairy": {
            "baseline_quality": 98,
            "fungal_growth_probability": 2,
            "typical_defects": ["package_damage", "leakage"],
            "shelf_life_hours": 168,
        },
        "frozen": {
            "baseline_quality": 97,
            "fungal_growth_probability": 1,
            "typical_defects": ["frost_buildup", "discoloration"],
            "shelf_life_hours": 720,
        },
    }

    def __init__(
        self,
        region: str = "us-central1",
        project_id: Optional[str] = None,
        a2a_bus: Optional[A2ACommunicationBus] = None,
    ) -> None:
        """
        Initialize the MultimodalQualityInspector.
        
        Args:
            region: GCP Region
            project_id: GCP Project ID
            a2a_bus: A2A Communication bus
        """
        config = AgentConfig(
            name="MultimodalQualityInspector",
            model="gemini-2.5-flash",  # Lightweight multimodal model
            temperature=0.1,
            max_tokens=1024,  # Smaller context for image analysis
            region=region,
            project_id=project_id,
            memory_isolation=MemoryIsolationStrategy.IMMEDIATE,
        )
        super().__init__(config, a2a_bus)
        self.logger.info("MultimodalQualityInspector initialized with Gemini 2.5 Flash")

    def get_system_prompt(self) -> str:
        """Get system prompt for quality inspection."""
        return self.SYSTEM_PROMPT

    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a quality inspection request on product image.
        
        Args:
            input_data: Contains {
                "image_data": "base64_encoded_image or image_path",
                "product_type": "tomatoes|dairy|frozen",
                "checkpoint_id": "hub-1|market-1",
                "batch_id": "batch-123",
                "temperature_readings": [4.2, 3.8, 4.1],
            }
            
        Returns:
            Quality assessment with score and recommendations
        """
        try:
            image_data = input_data.get("image_data", "")
            product_type = input_data.get("product_type", "unknown")
            checkpoint_id = input_data.get("checkpoint_id", "unknown")
            batch_id = input_data.get("batch_id", "batch-unknown")
            temperature_readings = input_data.get("temperature_readings", [])
            
            self.logger.info(
                f"Processing quality inspection: Batch {batch_id} at {checkpoint_id}"
            )
            
            # Analyze image (mocked)
            quality_analysis = self._analyze_product_image(
                image_data, product_type, temperature_readings
            )
            
            # Generate quality score
            quality_score = self._calculate_quality_score(
                product_type, quality_analysis
            )
            
            # Assess fungal growth risk
            fungal_risk = self._assess_fungal_growth_risk(
                quality_analysis, product_type, temperature_readings
            )
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                quality_score, fungal_risk, product_type
            )
            
            result = {
                "status": "success",
                "inspection_id": f"inspect-{batch_id}-{checkpoint_id}",
                "batch_id": batch_id,
                "checkpoint_id": checkpoint_id,
                "product_type": product_type,
                "quality_assessment": {
                    "quality_score": quality_score,
                    "score_range": "0-100",
                    "quality_level": self._get_quality_level(quality_score),
                    "damage_assessment": quality_analysis.get("damage_assessment", "minor"),
                    "visual_indicators": quality_analysis.get("visual_indicators", []),
                },
                "fungal_growth": {
                    "probability": fungal_risk["probability"],
                    "risk_level": fungal_risk["risk_level"],
                    "detected_indicators": fungal_risk["indicators"],
                },
                "temperature_analysis": {
                    "readings": temperature_readings,
                    "average_temp": (
                        sum(temperature_readings) / len(temperature_readings)
                        if temperature_readings
                        else None
                    ),
                    "temperature_compliance": (
                        "compliant"
                        if self._check_temperature_compliance(product_type, temperature_readings)
                        else "non_compliant"
                    ),
                },
                "marketability": {
                    "status": self._get_marketability_status(quality_score, fungal_risk),
                    "recommended_action": recommendations["immediate_action"],
                    "estimated_shelf_life_hours": self._estimate_shelf_life(
                        product_type, quality_score, temperature_readings
                    ),
                },
                "recommendations": recommendations,
                "alerts": self._generate_alerts(quality_score, fungal_risk),
            }
            
            self.add_to_memory(
                "user", f"Quality check: {product_type} at {checkpoint_id}", include_in_context=True
            )
            self.add_to_memory(
                "assistant", json.dumps(result), include_in_context=False
            )
            
            self.logger.info(
                f"Quality inspection complete: Score={quality_score}, "
                f"Fungal Risk={fungal_risk['probability']}%"
            )
            
            return result
        
        except Exception as e:
            self.logger.error(f"Error processing quality inspection: {str(e)}", exc_info=True)
            return {"status": "error", "error": str(e)}

    def _analyze_product_image(
        self, image_data: str, product_type: str, temperature_readings: list
    ) -> Dict[str, Any]:
        """
        Analyze product image (mocked Gemini 2.5 Flash vision).
        
        Args:
            image_data: Base64 encoded image or path
            product_type: Type of product
            temperature_readings: Recent temperature readings
            
        Returns:
            Image analysis results
        """
        # Mock analysis based on product type
        if product_type == "tomatoes":
            return {
                "damage_assessment": "minor",
                "visual_indicators": [
                    "slight_bruising_on_10_percent",
                    "good_color",
                    "no_mold_visible",
                ],
                "color_uniformity": 0.92,
                "surface_condition": "good",
            }
        elif product_type == "dairy":
            return {
                "damage_assessment": "minimal",
                "visual_indicators": [
                    "package_intact",
                    "seal_secure",
                    "no_leakage",
                ],
                "packaging_integrity": 0.99,
                "label_condition": "excellent",
            }
        elif product_type == "frozen":
            return {
                "damage_assessment": "minimal",
                "visual_indicators": [
                    "proper_frost_coating",
                    "no_ice_crystals",
                    "packaging_secure",
                ],
                "frost_coverage": 0.95,
                "package_condition": "excellent",
            }
        
        return {
            "damage_assessment": "unknown",
            "visual_indicators": [],
        }

    def _calculate_quality_score(
        self, product_type: str, analysis: Dict[str, Any]
    ) -> int:
        """
        Calculate quality score (0-100).
        
        Args:
            product_type: Type of product
            analysis: Image analysis results
            
        Returns:
            Quality score 0-100
        """
        baseline = self.MOCK_QUALITY_DATA.get(product_type, {}).get(
            "baseline_quality", 90
        )
        
        # Adjust based on damage assessment
        damage_adjustment = {
            "minimal": 0,
            "minor": -8,
            "moderate": -20,
            "severe": -40,
            "critical": -60,
        }
        
        adjustment = damage_adjustment.get(
            analysis.get("damage_assessment", "minor"), -5
        )
        
        score = max(0, min(100, baseline + adjustment))
        return int(score)

    def _assess_fungal_growth_risk(
        self, analysis: Dict[str, Any], product_type: str, temperature_readings: list
    ) -> Dict[str, Any]:
        """
        Assess probability of fungal growth.
        
        Args:
            analysis: Image analysis results
            product_type: Type of product
            temperature_readings: Temperature readings
            
        Returns:
            Fungal growth risk assessment
        """
        baseline_prob = self.MOCK_QUALITY_DATA.get(product_type, {}).get(
            "fungal_growth_probability", 10
        )
        
        # Increase risk if temperatures are outside range
        temp_risk_increase = 0
        if temperature_readings:
            avg_temp = sum(temperature_readings) / len(temperature_readings)
            if avg_temp > 10:  # Above preferred range increases fungal risk
                temp_risk_increase = (avg_temp - 10) * 2
        
        # Check for visible mold
        mold_detected = any(
            "mold" in indicator.lower() or "fungal" in indicator.lower()
            for indicator in analysis.get("visual_indicators", [])
        )
        
        probability = min(
            100, baseline_prob + temp_risk_increase + (15 if mold_detected else 0)
        )
        
        return {
            "probability": int(probability),
            "risk_level": (
                "critical" if probability > 70
                else "high" if probability > 50
                else "medium" if probability > 30
                else "low"
            ),
            "indicators": [
                "temperature_excursion" if temp_risk_increase > 0 else None,
                "visible_mold" if mold_detected else None,
                "humidity_exposure",
            ],
        }

    def _check_temperature_compliance(
        self, product_type: str, temperature_readings: list
    ) -> bool:
        """
        Check if temperature readings comply with product requirements.
        
        Args:
            product_type: Type of product
            temperature_readings: Temperature readings
            
        Returns:
            True if compliant, False otherwise
        """
        if not temperature_readings:
            return True
        
        ranges = {
            "dairy": (2, 8),
            "frozen": (-22, -14),
            "vegetables": (8, 15),
            "tomatoes": (10, 15),
        }
        
        min_temp, max_temp = ranges.get(product_type, (0, 25))
        
        return all(min_temp <= t <= max_temp for t in temperature_readings)

    def _get_quality_level(self, score: int) -> str:
        """Get quality level from score."""
        if score >= 90:
            return "excellent"
        elif score >= 75:
            return "good"
        elif score >= 60:
            return "acceptable"
        elif score >= 40:
            return "degraded"
        else:
            return "critical"

    def _get_marketability_status(
        self, quality_score: int, fungal_risk: Dict[str, Any]
    ) -> str:
        """Determine marketability status."""
        if fungal_risk["risk_level"] == "critical":
            return "waste"
        elif quality_score < 40:
            return "waste"
        elif quality_score < 60:
            return "discounted"
        elif quality_score < 75:
            return "sellable_with_inspection"
        else:
            return "sellable_premium"

    def _estimate_shelf_life(
        self, product_type: str, quality_score: int, temperature_readings: list
    ) -> int:
        """Estimate remaining shelf life in hours."""
        baseline = self.MOCK_QUALITY_DATA.get(product_type, {}).get(
            "shelf_life_hours", 48
        )
        
        # Reduce based on quality
        quality_reduction = (100 - quality_score) * 0.3
        
        # Reduce based on temperature excursions
        temp_reduction = 0
        if temperature_readings and temperature_readings[-1] > 15:
            temp_reduction = (temperature_readings[-1] - 15) * 5
        
        shelf_life = max(0, baseline - quality_reduction - temp_reduction)
        return int(shelf_life)

    def _generate_recommendations(
        self, quality_score: int, fungal_risk: Dict[str, Any], product_type: str
    ) -> Dict[str, Any]:
        """Generate recommendations based on assessment."""
        immediate_action = (
            "QUARANTINE_IMMEDIATELY"
            if quality_score < 40
            else "EXPEDITE_DELIVERY"
            if quality_score >= 85
            else "PROCEED_WITH_CAUTION"
        )
        
        return {
            "immediate_action": immediate_action,
            "monitoring_interval_minutes": 30 if fungal_risk["risk_level"] in ["high", "critical"] else 60,
            "storage_recommendations": [
                "Maintain optimal cold-chain",
                f"Monitor every {30 if fungal_risk['risk_level'] in ['high', 'critical'] else 60} minutes",
                "Ensure packaging integrity",
            ],
            "contingency_actions": [
                "Redirect to secondary market if quality degrades",
                "Initiate discount protocol if marketed",
                "Document for quality review",
            ],
        }

    def _generate_alerts(
        self, quality_score: int, fungal_risk: Dict[str, Any]
    ) -> list:
        """Generate alerts if needed."""
        alerts = []
        
        if fungal_risk["probability"] > 70:
            alerts.append({
                "severity": "critical",
                "message": "High fungal growth risk detected",
                "action": "Increase cooling, check humidity",
            })
        
        if quality_score < 50:
            alerts.append({
                "severity": "high",
                "message": "Product quality severely degraded",
                "action": "Consider removal from shipment",
            })
        
        return alerts
