"""Enterprise Farmer Readiness Scoring & Decision Explainability Engine.

Features:
- Dual-mode execution: Strict (fail-fast) vs Quarantine (production fault-tolerant).
- Dynamic alias resolution and input normalization.
- Granular feature attribution (SHAP-like point contribution).
- Agronomic gap analysis and targeted intervention recommendations.
- Execution audit trails and summary reporting.
"""

from __future__ import annotations

import json
import logging
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from .config import (
    DEFAULT_WEIGHTS,
    DIMENSION_ALIASES,
    DIMENSION_MAPS,
    GAP_ACTION_RECOMMENDATIONS,
    load_weights_from_file,
    validate_weights,
)

logger = logging.getLogger("farmer_scoring.engine")
ROOT = Path(__file__).resolve().parents[1]


def _resolve_category(feature: str, val: Any) -> Tuple[Optional[str], Optional[float]]:
    """Resolve a raw category string to its canonical key and numerical score."""
    if val is None or pd.isna(val):
        return None, None
    raw = str(val).strip()
    if not raw:
        return None, None

    mapping = DIMENSION_MAPS[feature]
    # 1. Exact match in canonical keys
    if raw in mapping:
        return raw, mapping[raw]

    lower_map = {k.lower(): (k, v) for k, v in mapping.items()}
    lower_raw = raw.lower()
    if lower_raw in lower_map:
        return lower_map[lower_raw]

    # 2. Match in aliases
    aliases = {k.lower(): v for k, v in DIMENSION_ALIASES.get(feature, {}).items()}
    if lower_raw in aliases:
        canonical = aliases[lower_raw]
        if canonical in mapping:
            return canonical, mapping[canonical]
        if canonical.lower() in lower_map:
            return lower_map[canonical.lower()]

    # 3. Fuzzy match: replace hyphens/spaces with underscores
    slug = lower_raw.replace("-", "_").replace(" ", "_")
    if slug in lower_map:
        return lower_map[slug]
    if slug in aliases:
        canonical = aliases[slug]
        if canonical in mapping:
            return canonical, mapping[canonical]
        if canonical.lower() in lower_map:
            return lower_map[canonical.lower()]

    return None, None


def score_farmers(
    df: pd.DataFrame,
    weights: Optional[Dict[str, Any]] = None,
    mode: str = "strict"
) -> pd.DataFrame:
    """Calculate multi-dimensional farm readiness index and explainability metrics.
    
    Args:
        df: Input DataFrame containing farm records.
        weights: Dictionary of feature weights (must sum to 1.0).
        mode: 'strict' to raise ValueError on invalid rows, or 'quarantine' to drop/route invalid rows.
        
    Returns:
        pd.DataFrame containing enriched readiness scores, contributions, gaps, and recommendations.
    """
    if weights is None:
        weights = DEFAULT_WEIGHTS
    numeric_weights = validate_weights(weights)

    if df.empty:
        raise ValueError("At least one farmer record is required.")

    required_cols = ["farm_id", *DIMENSION_MAPS.keys()]
    missing = sorted(set(required_cols) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if df["farm_id"].isna().any() or df["farm_id"].astype(str).str.strip().eq("").any():
        raise ValueError("farm_id must be populated for every record.")

    if df["farm_id"].duplicated().any():
        raise ValueError("farm_id values must be unique.")

    out = df.copy()
    invalid_mask = pd.Series(False, index=out.index)
    error_reasons = pd.Series("", index=out.index)

    # 1. Score each dimension with normalization and alias resolution
    for feature in DIMENSION_MAPS.keys():
        score_col = f"{feature}_score"
        contrib_col = f"{feature}_contribution"
        scores = []
        weight = numeric_weights[feature]

        for idx, val in out[feature].items():
            canonical, score = _resolve_category(feature, val)
            if score is None:
                invalid_mask.at[idx] = True
                curr_reason = error_reasons.at[idx]
                token_desc = f"'{val}'" if val is not None and not pd.isna(val) else "missing"
                new_reason = f"Unmapped value in {feature}: {token_desc}."
                error_reasons.at[idx] = f"{curr_reason} {new_reason}".strip()
                scores.append(None)
            else:
                scores.append(score)

        out[score_col] = pd.to_numeric(pd.Series(scores, index=out.index), errors="coerce")
        out[contrib_col] = (out[score_col] * weight).round(2)

    # 2. Error handling based on mode
    if invalid_mask.any():
        if mode == "strict":
            first_bad_idx = invalid_mask[invalid_mask].index[0]
            # Find the specific feature that caused the error for legacy error message compatibility
            for feature in DIMENSION_MAPS.keys():
                col = f"{feature}_score"
                if out[col].isna().any():
                    invalid = out.loc[out[col].isna(), feature]
                    bad = invalid.dropna().astype(str).unique().tolist()
                    missing_count = int(invalid.isna().sum())
                    details = f" Unmapped values: {bad}." if bad else ""
                    if missing_count:
                        details += f" Missing values: {missing_count}."
                    raise ValueError(f"Invalid or missing values in {feature}.{details}")
        else:
            logger.warning(f"Quarantining {invalid_mask.sum()} invalid farmer records.")
            out = out[~invalid_mask].copy()
            if out.empty:
                raise ValueError("All records in batch were invalid and quarantined.")

    # 3. Compute Composite Readiness Index (0-100)
    contrib_cols = [f"{feat}_contribution" for feat in numeric_weights.keys()]
    out["readiness_index"] = out[contrib_cols].sum(axis=1).round(1)

    # 4. Compute Gap Indicators & Priority Gap
    out["water_gap"] = (100.0 - out["water_source_score"]).round(1)
    out["fertilizer_gap"] = (100.0 - out["fertilizer_practice_score"]).round(1)
    out["automation_gap"] = (100.0 - out["automation_level_score"]).round(1)

    gap_df = out[["water_gap", "fertilizer_gap", "automation_gap"]]
    out["priority_gap"] = gap_df.idxmax(axis=1).str.replace("_gap", "", regex=False)

    # 5. Targeted agronomic action recommendations
    out["recommended_action"] = out["priority_gap"].map(GAP_ACTION_RECOMMENDATIONS)

    # 6. Operational Readiness Segmentation
    out["readiness_segment"] = pd.cut(
        out["readiness_index"],
        bins=[-0.01, 39.9, 69.9, 100.0],
        labels=["Resistant", "Undecided", "High readiness"]
    ).astype(str)

    return out


def generate_segment_summary(scored_df: pd.DataFrame) -> pd.DataFrame:
    """Generate high-level aggregated operational segment summary."""
    summary = scored_df.groupby("readiness_segment", observed=False).agg(
        farmer_count=("farm_id", "count"),
        avg_readiness=("readiness_index", "mean"),
        avg_water_gap=("water_gap", "mean"),
        avg_fertilizer_gap=("fertilizer_gap", "mean"),
        avg_automation_gap=("automation_gap", "mean"),
    ).reset_index()

    for col in ["avg_readiness", "avg_water_gap", "avg_fertilizer_gap", "avg_automation_gap"]:
        summary[col] = summary[col].round(1)

    # Calculate percentage share
    total = summary["farmer_count"].sum()
    summary["pct_share"] = ((summary["farmer_count"] / total) * 100).round(1)
    return summary


def main() -> None:
    data_path = ROOT / "data" / "synthetic_farmers.csv"
    if not data_path.exists():
        raise FileNotFoundError("Run `python -m src.generate_data` first.")

    weights = load_weights_from_file(ROOT / "config" / "scoring_weights.json")
    df = pd.read_csv(data_path)
    scored = score_farmers(df, weights)

    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)

    # 1. Export detailed individual scores
    scored.to_csv(out_dir / "farmer_readiness_scores.csv", index=False)

    # 2. Export segment summary
    summary = generate_segment_summary(scored)
    summary.to_csv(out_dir / "segment_summary.csv", index=False)

    # 3. Export audit manifest
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_farmers_scored": len(scored),
        "average_readiness_index": round(float(scored["readiness_index"].mean()), 1),
        "weights": weights,
        "segment_counts": scored["readiness_segment"].value_counts().to_dict(),
        "priority_gap_counts": scored["priority_gap"].value_counts().to_dict(),
    }
    (out_dir / "audit_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print("=== SEGMENT SUMMARY ===")
    print(summary.to_string(index=False))
    print(f"\nArtifacts successfully written to {out_dir}")


if __name__ == "__main__":
    main()
