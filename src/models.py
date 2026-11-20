"""Domain models and schemas for the Farmer Readiness Scoring Engine.

Defines strongly typed, immutable dataclasses for farm records, component scores,
explainability breakdowns, gap recommendations, and audit trails.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class FarmerInputRecord:
    """Raw farm input record prior to scoring."""
    farm_id: str
    crop_type: str
    soil_condition: str
    water_source: str
    fertilizer_practice: str
    annual_revenue_band_inr: str
    automation_level: str


@dataclass(frozen=True)
class ScoringBreakdown:
    """Granular explainability breakdown for a scored farm."""
    readiness_index: float
    readiness_segment: str
    priority_gap: str
    recommended_action: str
    dimension_scores: Dict[str, float]
    dimension_contributions: Dict[str, float]
    gap_indicators: Dict[str, float]


@dataclass(frozen=True)
class QuarantineRecord:
    """Record that failed validation and was routed to quarantine."""
    farm_id: str
    raw_record: Dict[str, Any]
    failure_reason: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass(frozen=True)
class AuditManifest:
    """Execution audit metadata for compliance, reproducibility, and tracking."""
    algorithm_version: str
    execution_timestamp: str
    total_records_processed: int
    valid_records_count: int
    quarantined_records_count: int
    weights_used: Dict[str, float]
    average_readiness_index: float
    segment_distribution: Dict[str, int]
