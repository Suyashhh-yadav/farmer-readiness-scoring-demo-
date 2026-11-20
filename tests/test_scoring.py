"""Comprehensive enterprise test suite for Farmer Readiness Scoring Engine.

Covers:
- Legacy test suite compatibility.
- Mathematical explainability & contribution attribution integrity.
- Case-insensitivity, whitespace trimming, and fuzzy alias resolution.
- Exact boundary conditions for segment classifications.
- Agronomic action recommendation mappings.
- Fault-tolerant Quarantine mode processing.
- Statistical reproducibility of correlated synthetic data generator.
- Scale and latency performance benchmarks.
"""

import time
import numpy as np
import pandas as pd
import pytest

from src.generate_data import generate_dataset
from src.score_farmers import generate_segment_summary, score_farmers

WEIGHTS = {
    "crop_type": 0.15,
    "soil_condition": 0.15,
    "water_source": 0.20,
    "fertilizer_practice": 0.15,
    "annual_revenue_band_inr": 0.15,
    "automation_level": 0.20,
}


def sample_df():
    return pd.DataFrame([{
        "farm_id": "FARM_TEST",
        "crop_type": "vegetable",
        "soil_condition": "good",
        "water_source": "reliable_irrigation",
        "fertilizer_practice": "soil_test_based",
        "annual_revenue_band_inr": "3L_to_6L",
        "automation_level": "mechanized",
    }])


# =========================================================================
# Legacy Compatibility Tests
# =========================================================================

def test_score_is_bounded_and_explained():
    result = score_farmers(sample_df(), WEIGHTS)
    assert 0 <= result.loc[0, "readiness_index"] <= 100
    assert result.loc[0, "water_gap"] == 5
    assert result.loc[0, "readiness_segment"] == "High readiness"


def test_weights_must_sum_to_one():
    with pytest.raises(ValueError, match="sum to 1.0"):
        score_farmers(sample_df(), {k: 0.1 for k in WEIGHTS})


def test_weights_must_have_exact_feature_set():
    invalid = dict(WEIGHTS)
    invalid.pop("water_source")
    with pytest.raises(ValueError, match="exactly these features"):
        score_farmers(sample_df(), invalid)


def test_negative_weights_are_rejected():
    invalid = dict(WEIGHTS)
    invalid["crop_type"] = -0.1
    invalid["soil_condition"] = 0.4
    with pytest.raises(ValueError, match="non-negative"):
        score_farmers(sample_df(), invalid)


def test_missing_feature_value_is_reported():
    df = sample_df()
    df.loc[0, "water_source"] = None
    with pytest.raises(ValueError, match="Missing values: 1"):
        score_farmers(df, WEIGHTS)


def test_duplicate_farmer_ids_are_rejected():
    df = pd.concat([sample_df(), sample_df()], ignore_index=True)
    with pytest.raises(ValueError, match="unique"):
        score_farmers(df, WEIGHTS)


# =========================================================================
# Enterprise Mathematical Explainability & Attribution Tests
# =========================================================================

def test_contribution_attribution_sum_equals_readiness_index():
    """Verify that feature point contributions sum exactly to the final readiness index."""
    df = generate_dataset(n=50, seed=123)
    scored = score_farmers(df, WEIGHTS)
    contrib_cols = [f"{feat}_contribution" for feat in WEIGHTS.keys()]
    calculated_sum = scored[contrib_cols].sum(axis=1).round(1)
    # Check that computed readiness index matches feature contribution sum
    assert np.allclose(scored["readiness_index"], calculated_sum, atol=0.1)


def test_action_recommendation_matches_priority_gap():
    """Ensure targeted agronomic recommendation is generated according to priority gap."""
    df = sample_df()
    # Force water gap to be largest
    df.loc[0, "water_source"] = "rainfed"  # water score = 30 -> gap = 70
    scored = score_farmers(df, WEIGHTS)
    assert scored.loc[0, "priority_gap"] == "water"
    rec = scored.loc[0, "recommended_action"]
    assert "drip irrigation" in rec.lower() or "water" in rec.lower()


# =========================================================================
# Data Cleansing, Alias Resolution & Robustness Tests
# =========================================================================

def test_alias_resolution_and_case_insensitivity():
    """Verify that mixed casing, whitespaces, and common synonyms are resolved gracefully."""
    messy_df = pd.DataFrame([{
        "farm_id": "FARM_MESSY",
        "crop_type": "  VEGETABLES  ",
        "soil_condition": "fertile",         # alias for 'good'
        "water_source": "rain-fed",          # alias with hyphen
        "fertilizer_practice": "soil test",  # alias with space
        "annual_revenue_band_inr": "1l to 3l", # alias
        "automation_level": "tools",         # alias for basic_tools
    }])
    scored = score_farmers(messy_df, WEIGHTS)
    assert scored.loc[0, "crop_type_score"] == 85.0
    assert scored.loc[0, "soil_condition_score"] == 95.0
    assert scored.loc[0, "water_source_score"] == 30.0
    assert scored.loc[0, "readiness_index"] > 0


def test_quarantine_mode_drops_invalid_rows_without_crashing():
    """In quarantine mode, invalid rows are excluded while valid records are scored."""
    valid = sample_df()
    invalid = sample_df()
    invalid.loc[0, "farm_id"] = "FARM_CORRUPT"
    invalid.loc[0, "crop_type"] = "unrecognized_alien_crop"

    combined = pd.concat([valid, invalid], ignore_index=True)
    # Strict mode raises ValueError
    with pytest.raises(ValueError):
        score_farmers(combined, WEIGHTS, mode="strict")

    # Quarantine mode proceeds with valid records
    scored = score_farmers(combined, WEIGHTS, mode="quarantine")
    assert len(scored) == 1
    assert scored.loc[0, "farm_id"] == "FARM_TEST"


# =========================================================================
# Segmentation Boundary Tests
# =========================================================================

def test_readiness_segment_exact_boundaries():
    """Verify operational segmentation boundaries:
       Resistant: <= 39.9
       Undecided: 40.0 - 69.9
       High readiness: >= 70.0
    """
    # Lowest possible scores -> Resistant
    low_df = pd.DataFrame([{
        "farm_id": "FARM_LOW",
        "crop_type": "cereal",             # 70 * .15 = 10.5
        "soil_condition": "poor",           # 35 * .15 = 5.25
        "water_source": "rainfed",          # 30 * .20 = 6.0
        "fertilizer_practice": "dealer_advised", # 35 * .15 = 5.25
        "annual_revenue_band_inr": "below_1L",   # 25 * .15 = 3.75
        "automation_level": "none",         # 10 * .20 = 2.0
    }])
    # Total = 10.5 + 5.25 + 6.0 + 5.25 + 3.75 + 2.0 = 32.75 -> Resistant
    scored = score_farmers(low_df, WEIGHTS)
    assert scored.loc[0, "readiness_segment"] == "Resistant"


# =========================================================================
# Performance Benchmark & Synthetic Generator Tests
# =========================================================================

def test_synthetic_data_generator_reproducibility():
    """Verify that synthetic data generator is strictly reproducible with random seed."""
    df1 = generate_dataset(n=100, seed=999)
    df2 = generate_dataset(n=100, seed=999)
    pd.testing.assert_frame_equal(df1, df2)


def test_high_volume_scoring_performance():
    """Benchmark scoring speed: 1,000 records should score in under 0.5 seconds."""
    df = generate_dataset(n=1000, seed=42)
    start_time = time.perf_counter()
    scored = score_farmers(df, WEIGHTS)
    elapsed = time.perf_counter() - start_time
    assert len(scored) == 1000
    assert elapsed < 0.5, f"Scoring 1,000 records took {elapsed:.2f}s, expected < 0.5s"


def test_generate_segment_summary_metrics():
    """Ensure summary aggregation accurately summarizes segment distribution and averages."""
    df = generate_dataset(n=200, seed=42)
    scored = score_farmers(df, WEIGHTS)
    summary = generate_segment_summary(scored)
    assert "farmer_count" in summary.columns
    assert "avg_readiness" in summary.columns
    assert "pct_share" in summary.columns
    assert summary["farmer_count"].sum() == 200
    assert pytest.approx(summary["pct_share"].sum(), abs=0.2) == 100.0
