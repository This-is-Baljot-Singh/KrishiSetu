"""
Safety layer for KrishiSetu MAS with Model Armor integration.

Provides output validation, hallucination detection, and safety filtering
for all Vertex AI model responses to ensure production-grade safety.
"""

import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class SafetyLevel(Enum):
    """Safety classification levels."""

    SAFE = "safe"
    SUSPICIOUS = "suspicious"
    DANGEROUS = "dangerous"
    QUARANTINED = "quarantined"


class HalluccinationIndicator(Enum):
    """Indicators of potential hallucination in model outputs."""

    IMPOSSIBLE_PHYSICS = "impossible_physics"
    FUTURE_PREDICTION = "future_prediction"
    FALSE_AUTHORITY = "false_authority"
    CONTRADICTORY = "contradictory"
    OUT_OF_SCOPE = "out_of_scope"
    NUMERIC_ANOMALY = "numeric_anomaly"
    UNVERIFIABLE_CLAIM = "unverifiable_claim"


@dataclass
class SafetyCheckResult:
    """Result of safety check on model output."""

    is_safe: bool
    safety_level: SafetyLevel
    issues: List[str]
    hallucination_indicators: List[HalluccinationIndicator]
    confidence: float  # 0.0-1.0
    filtered_output: Optional[Dict[str, Any]] = None
    quarantine_reason: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "is_safe": self.is_safe,
            "safety_level": self.safety_level.value,
            "issues": self.issues,
            "hallucination_indicators": [h.value for h in self.hallucination_indicators],
            "confidence": self.confidence,
            "quarantine_reason": self.quarantine_reason,
            "timestamp": self.timestamp.isoformat(),
        }


class ModelArmor:
    """
    Model Armor: Safety filtering and hallucination detection for Vertex AI outputs.

    Provides comprehensive validation and safety checks for model-generated content
    to prevent harmful, false, or nonsensical outputs from reaching production systems.
    """

    # Safety rules and thresholds
    MAX_TEMPERATURE_DIFF = 50  # Celsius - impossibly high difference
    MAX_COST_INCREASE_RATIO = 3.0  # 300% - impossibly high cost increase
    MAX_DISTANCE_SINGLE_SEGMENT = 500  # km - impossibly long segment
    MIN_QUALITY_SCORE = 0
    MAX_QUALITY_SCORE = 100
    MAX_FUNGAL_PROBABILITY = 100
    MAX_REASONABLE_PRICE_MULTIPLIER = 2.0  # Max reasonable markup

    # Hallucination detection patterns
    HALLUCINATION_PATTERNS = {
        "future_events": r"will occur|will happen|is guaranteed to|must happen",
        "certain_predictions": r"definitely|certainly|100%|assured|guaranteed",
        "false_authority": r"as proven by|scientifically proven|we know for certain",
        "impossible_claims": r"never fails|always works|perfect solution",
        "divine_knowledge": r"impossible to know|secret information|hidden data",
    }

    def __init__(self):
        """Initialize Model Armor."""
        self.logger = logging.getLogger(f"{__name__}.ModelArmor")
        self.violations_log: List[Dict[str, Any]] = []

    def validate_output(
        self, output: Dict[str, Any], context: str = "unknown"
    ) -> SafetyCheckResult:
        """
        Validate and filter model output using Model Armor.

        Args:
            output: Model output to validate
            context: Context of the output (route_optimization, quality_check, pricing)

        Returns:
            SafetyCheckResult with validation details
        """
        issues: List[str] = []
        hallucination_indicators: List[HalluccinationIndicator] = []

        self.logger.info(f"Starting safety check for {context}")

        # Check for JSON structure integrity
        if not isinstance(output, dict):
            issues.append("Output is not a dictionary - cannot validate structure")
            return SafetyCheckResult(
                is_safe=False,
                safety_level=SafetyLevel.DANGEROUS,
                issues=issues,
                hallucination_indicators=[],
                confidence=0.0,
                quarantine_reason="Non-dict output",
            )

        # Run context-specific checks
        if context == "route_optimization":
            specific_issues, indicators = self._check_route_output(output)
        elif context == "quality_check":
            specific_issues, indicators = self._check_quality_output(output)
        elif context == "pricing_request":
            specific_issues, indicators = self._check_pricing_output(output)
        else:
            specific_issues, indicators = self._check_generic_output(output)

        issues.extend(specific_issues)
        hallucination_indicators.extend(indicators)

        # Check for hallucination patterns in string fields
        text_hallucinations = self._detect_hallucinations(output)
        issues.extend(text_hallucinations)
        hallucination_indicators.extend(
            [HalluccinationIndicator.FUTURE_PREDICTION] * len(text_hallucinations)
        )

        # Determine safety level
        if hallucination_indicators:
            safety_level = SafetyLevel.SUSPICIOUS
            is_safe = False
        elif issues:
            safety_level = SafetyLevel.SUSPICIOUS
            is_safe = False
        else:
            safety_level = SafetyLevel.SAFE
            is_safe = True

        # Calculate confidence score
        confidence = max(0.0, 1.0 - (len(issues) * 0.15))

        result = SafetyCheckResult(
            is_safe=is_safe,
            safety_level=safety_level,
            issues=issues,
            hallucination_indicators=hallucination_indicators,
            confidence=confidence,
        )

        if not is_safe:
            self.logger.warning(
                f"Safety check failed for {context}: {len(issues)} issues, "
                f"confidence={confidence:.2f}"
            )
            self._log_violation(context, output, result)

        return result

    def _check_route_output(self, output: Dict[str, Any]) -> Tuple[List[str], List]:
        """Check route optimization output for anomalies."""
        issues: List[str] = []
        indicators: List[HalluccinationIndicator] = []

        # Validate distance
        distance = output.get("optimal_route", {}).get("distance_km")
        if distance is not None:
            if distance < 0:
                issues.append("Distance cannot be negative")
                indicators.append(HalluccinationIndicator.IMPOSSIBLE_PHYSICS)
            elif distance > self.MAX_DISTANCE_SINGLE_SEGMENT:
                issues.append(
                    f"Distance {distance}km exceeds maximum reasonable single-segment distance"
                )
                indicators.append(HalluccinationIndicator.NUMERIC_ANOMALY)

        # Validate temperature components
        temp_path = output.get("temperature_path", {})
        temp_range = temp_path.get("temperature_range")
        if temp_range and len(temp_range) == 2:
            min_temp, max_temp = temp_range
            if max_temp - min_temp > self.MAX_TEMPERATURE_DIFF:
                issues.append("Temperature range impossibly large")
                indicators.append(HalluccinationIndicator.IMPOSSIBLE_PHYSICS)

        # Validate heat corridor count
        heat_corridors = output.get("high_heat_corridors", [])
        if len(heat_corridors) > 10:
            issues.append("Impossibly high number of heat corridors detected")
            indicators.append(HalluccinationIndicator.NUMERIC_ANOMALY)

        return issues, indicators

    def _check_quality_output(self, output: Dict[str, Any]) -> Tuple[List[str], List]:
        """Check quality inspection output for anomalies."""
        issues: List[str] = []
        indicators: List[HalluccinationIndicator] = []

        # Validate quality score
        quality_assessment = output.get("quality_assessment", {})
        quality_score = quality_assessment.get("quality_score")

        if quality_score is not None:
            if not (self.MIN_QUALITY_SCORE <= quality_score <= self.MAX_QUALITY_SCORE):
                issues.append(
                    f"Quality score {quality_score} outside valid range [0, 100]"
                )
                indicators.append(HalluccinationIndicator.NUMERIC_ANOMALY)

        # Validate fungal probability
        fungal_growth = output.get("fungal_growth", {})
        fungal_prob = fungal_growth.get("probability")

        if fungal_prob is not None:
            if not (0 <= fungal_prob <= self.MAX_FUNGAL_PROBABILITY):
                issues.append(
                    f"Fungal probability {fungal_prob} outside valid range [0, 100]"
                )
                indicators.append(HalluccinationIndicator.NUMERIC_ANOMALY)

        # Validate temperature readings
        temp_analysis = output.get("temperature_analysis", {})
        readings = temp_analysis.get("readings", [])
        for reading in readings:
            if reading < -25 or reading > 55:  # Extreme but possible
                issues.append(f"Temperature reading {reading}°C suspicious")
                indicators.append(HalluccinationIndicator.NUMERIC_ANOMALY)

        return issues, indicators

    def _check_pricing_output(self, output: Dict[str, Any]) -> Tuple[List[str], List]:
        """Check economic negotiation output for anomalies."""
        issues: List[str] = []
        indicators: List[HalluccinationIndicator] = []

        prices = output.get("calculated_prices", {})
        min_price = prices.get("minimum_price_per_unit")
        recommended_price = prices.get("recommended_price_per_unit")
        premium_price = prices.get("premium_price_per_unit")

        # Validate price ordering
        if (
            min_price is not None
            and recommended_price is not None
            and min_price > recommended_price
        ):
            issues.append("Minimum price exceeds recommended price")
            indicators.append(HalluccinationIndicator.CONTRADICTORY)

        if (
            recommended_price is not None
            and premium_price is not None
            and recommended_price > premium_price
        ):
            issues.append("Recommended price exceeds premium price")
            indicators.append(HalluccinationIndicator.CONTRADICTORY)

        # Validate margin percentages
        margins = output.get("profit_analysis", {})
        margin_pct = margins.get("margin_percentage")

        if margin_pct is not None:
            if margin_pct < -100 or margin_pct > 500:
                issues.append(
                    f"Margin percentage {margin_pct}% outside reasonable range"
                )
                indicators.append(HalluccinationIndicator.NUMERIC_ANOMALY)

        # Validate profit values
        profit = margins.get("profit_at_recommended")
        if profit is not None and profit < 0:
            if margin_pct is not None and margin_pct > 50:
                issues.append("Contradictory: positive margin but negative profit")
                indicators.append(HalluccinationIndicator.CONTRADICTORY)

        return issues, indicators

    def _check_generic_output(self, output: Dict[str, Any]) -> Tuple[List[str], List]:
        """Generic checks applicable to all outputs."""
        issues: List[str] = []
        indicators: List[HalluccinationIndicator] = []

        # Check for required fields based on status
        if output.get("status") not in ["success", "error", "pending_approval"]:
            issues.append(f"Unknown status: {output.get('status')}")

        # Check for null values where not expected
        suspicious_nulls = []
        for key, value in output.items():
            if key not in ["response", "error"] and value is None:
                suspicious_nulls.append(key)

        if len(suspicious_nulls) > 5:
            issues.append(f"Suspiciously many null fields: {suspicious_nulls[:5]}")
            indicators.append(HalluchinationIndicator.UNVERIFIABLE_CLAIM)

        return issues, indicators

    def _detect_hallucinations(self, output: Dict[str, Any]) -> List[str]:
        """Detect hallucination patterns in text fields."""
        hallucinations: List[str] = []

        # Check all string values for hallucination patterns
        for key, value in self._flatten_dict(output).items():
            if isinstance(value, str):
                for pattern_name, pattern in self.HALLUCINATION_PATTERNS.items():
                    if re.search(pattern, value, re.IGNORECASE):
                        hallucinations.append(
                            f"Potential {pattern_name} in field '{key}': {value[:50]}..."
                        )

        return hallucinations

    def _flatten_dict(self, d: Dict, parent_key: str = "") -> Dict[str, Any]:
        """Flatten nested dictionary for pattern matching."""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}.{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key).items())
            elif isinstance(v, (list, tuple)):
                for i, item in enumerate(v):
                    if isinstance(item, dict):
                        items.extend(
                            self._flatten_dict(item, f"{new_key}[{i}]").items()
                        )
            else:
                items.append((new_key, v))
        return dict(items)

    def _log_violation(
        self, context: str, output: Dict[str, Any], result: SafetyCheckResult
    ) -> None:
        """Log safety violation for audit trail."""
        violation = {
            "timestamp": datetime.utcnow().isoformat(),
            "context": context,
            "safety_level": result.safety_level.value,
            "issues": result.issues,
            "hallucination_indicators": [h.value for h in result.hallucination_indicators],
            "confidence": result.confidence,
            "output_keys": list(output.keys()),
        }
        self.violations_log.append(violation)
        logger.warning(f"Safety violation logged: {violation}")

    def quarantine_output(
        self, output: Dict[str, Any], reason: str
    ) -> SafetyCheckResult:
        """
        Quarantine suspicious output before routing to next agent.

        Args:
            output: Output to quarantine
            reason: Reason for quarantine

        Returns:
            SafetyCheckResult indicating quarantine status
        """
        self.logger.error(f"Quarantining output: {reason}")
        return SafetyCheckResult(
            is_safe=False,
            safety_level=SafetyLevel.QUARANTINED,
            issues=[reason],
            hallucination_indicators=[],
            confidence=0.0,
            quarantine_reason=reason,
        )

    def get_violations_report(self) -> Dict[str, Any]:
        """Get safety violations report."""
        return {
            "total_violations": len(self.violations_log),
            "violations": self.violations_log[-50:],  # Last 50 violations
        }
