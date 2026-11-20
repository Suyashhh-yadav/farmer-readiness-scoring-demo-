"""Configuration and scoring parameter specifications.

Defines dimension mappings, fuzzy alias dictionaries, weight validation,
segmentation cutoffs, and agronomic action recommendation rules.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict

# Core scoring mappings (canonical categories to 0-100 score)
DIMENSION_MAPS: Dict[str, Dict[str, float]] = {
    "crop_type": {
        "cereal": 70.0,
        "vegetable": 85.0,
        "pulse": 75.0,
        "cash_crop": 80.0,
        "mixed": 78.0,
    },
    "soil_condition": {
        "poor": 35.0,
        "moderate": 65.0,
        "good": 95.0,
    },
    "water_source": {
        "rainfed": 30.0,
        "seasonal_well": 55.0,
        "reliable_irrigation": 95.0,
        "community_source": 70.0,
    },
    "fertilizer_practice": {
        "dealer_advised": 35.0,
        "fixed_schedule": 55.0,
        "soil_test_based": 90.0,
        "integrated_nutrient": 100.0,
    },
    "annual_revenue_band_inr": {
        "below_1L": 25.0,
        "1L_to_3L": 50.0,
        "3L_to_6L": 75.0,
        "above_6L": 95.0,
    },
    "automation_level": {
        "none": 10.0,
        "basic_tools": 40.0,
        "mechanized": 75.0,
        "precision_enabled": 100.0,
    },
}

# Normalization aliases to gracefully resolve real-world input variations
DIMENSION_ALIASES: Dict[str, Dict[str, str]] = {
    "crop_type": {
        "cereals": "cereal", "grain": "cereal", "vegetables": "vegetable",
        "pulses": "pulse", "cashcrop": "cash_crop", "cash crop": "cash_crop",
        "mixed_crop": "mixed", "mixed farming": "mixed",
    },
    "soil_condition": {
        "degraded": "poor", "low": "poor", "medium": "moderate",
        "average": "moderate", "fertile": "good", "high": "good",
    },
    "water_source": {
        "rain-fed": "rainfed", "rain fed": "rainfed", "monsoon": "rainfed",
        "well": "seasonal_well", "seasonal well": "seasonal_well",
        "canal": "reliable_irrigation", "borewell": "reliable_irrigation",
        "irrigation": "reliable_irrigation", "reliable irrigation": "reliable_irrigation",
        "community": "community_source", "community source": "community_source",
    },
    "fertilizer_practice": {
        "dealer": "dealer_advised", "dealer advised": "dealer_advised",
        "routine": "fixed_schedule", "fixed schedule": "fixed_schedule",
        "soil test": "soil_test_based", "soil test based": "soil_test_based",
        "inm": "integrated_nutrient", "integrated": "integrated_nutrient",
        "integrated nutrient": "integrated_nutrient",
    },
    "annual_revenue_band_inr": {
        "<1l": "below_1L", "below 1l": "below_1L", "< 1l": "below_1L",
        "1l-3l": "1L_to_3L", "1l to 3l": "1L_to_3L", "1-3l": "1L_to_3L",
        "3l-6l": "3L_to_6L", "3l to 6l": "3L_to_6L", "3-6l": "3L_to_6L",
        ">6l": "above_6L", "above 6l": "above_6L", "> 6l": "above_6L",
    },
    "automation_level": {
        "manual": "none", "zero": "none", "basic": "basic_tools",
        "tools": "basic_tools", "tractor": "mechanized", "smart": "precision_enabled",
        "iot": "precision_enabled", "precision": "precision_enabled",
    },
}

# Action recommendations mapped to primary farm constraint
GAP_ACTION_RECOMMENDATIONS = {
    "water": "Deploy subsidized micro-drip irrigation & solar pumping advisory to stabilize water security.",
    "fertilizer": "Enroll in soil-health testing & precision nutrient scheduling to cut input costs and optimize yield.",
    "automation": "Connect with farmer-producer organizations (FPOs) for shared mechanized tools and IoT sensor kits.",
}

DEFAULT_WEIGHTS: Dict[str, float] = {
    "crop_type": 0.15,
    "soil_condition": 0.15,
    "water_source": 0.20,
    "fertilizer_practice": 0.15,
    "annual_revenue_band_inr": 0.15,
    "automation_level": 0.20,
}


def validate_weights(weights: Dict[str, Any]) -> Dict[str, float]:
    """Validate that weights match expected dimensions, are non-negative, and sum to 1.0."""
    expected_features = set(DIMENSION_MAPS.keys())
    if not isinstance(weights, dict) or set(weights.keys()) != expected_features:
        raise ValueError(f"Weights must contain exactly these features: {sorted(expected_features)}")
    
    try:
        numeric = {k: float(v) for k, v in weights.items()}
    except (TypeError, ValueError) as exc:
        raise ValueError("All scoring weights must be numeric.") from exc

    if any(not math.isfinite(v) or v < 0 for v in numeric.values()):
        raise ValueError("Scoring weights must be finite, non-negative numbers.")

    total = sum(numeric.values())
    if abs(total - 1.0) > 1e-6:
        raise ValueError("Scoring weights must sum to 1.0")

    return numeric


def load_weights_from_file(path: str | Path) -> Dict[str, float]:
    """Load and validate scoring weights from a JSON file."""
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Weight config file not found: {config_path}")
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    return validate_weights(raw)
