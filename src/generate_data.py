"""Enterprise Synthetic Data Generator for Agricultural Analytics.

Generates statistically coherent, multivariately correlated farm profiles
mirroring realistic agronomic relationships (revenue-automation-irrigation coupling).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import pandas as pd

DEFAULT_SEED = 42
DEFAULT_N = 400


def generate_dataset(n: int = DEFAULT_N, seed: int = DEFAULT_SEED) -> pd.DataFrame:
    """Generate realistic synthetic farm dataset with agronomic correlations.
    
    Args:
        n: Number of records to generate.
        seed: Random seed for deterministic reproducibility.
        
    Returns:
        pd.DataFrame containing synthetic farm records.
    """
    rng = np.random.default_rng(seed)

    # Revenue band is the anchor variable reflecting commercial scale
    revenue_bands = ["below_1L", "1L_to_3L", "3L_to_6L", "above_6L"]
    rev_probs = [0.28, 0.38, 0.22, 0.12]
    rev_assignments = rng.choice(revenue_bands, size=n, p=rev_probs)

    crops = ["cereal", "vegetable", "pulse", "cash_crop", "mixed"]
    soils = ["poor", "moderate", "good"]
    water_sources = ["rainfed", "seasonal_well", "reliable_irrigation", "community_source"]
    fertilizers = ["dealer_advised", "fixed_schedule", "soil_test_based", "integrated_nutrient"]
    automations = ["none", "basic_tools", "mechanized", "precision_enabled"]

    crop_list = []
    soil_list = []
    water_list = []
    fert_list = []
    auto_list = []

    for rev in rev_assignments:
        # Correlated conditional probabilities based on commercial scale
        if rev == "below_1L":
            # Subsistence: higher rainfed, lower automation, cereal/pulse focus
            soil = rng.choice(soils, p=[0.40, 0.45, 0.15])
            crop = rng.choice(crops, p=[0.45, 0.10, 0.25, 0.05, 0.15])
            water = rng.choice(water_sources, p=[0.55, 0.25, 0.10, 0.10])
            fert = rng.choice(fertilizers, p=[0.50, 0.30, 0.15, 0.05])
            auto = rng.choice(automations, p=[0.65, 0.25, 0.10, 0.00])
        elif rev == "1L_to_3L":
            # Developing: mixed practices
            soil = rng.choice(soils, p=[0.25, 0.50, 0.25])
            crop = rng.choice(crops, p=[0.35, 0.20, 0.20, 0.10, 0.15])
            water = rng.choice(water_sources, p=[0.35, 0.30, 0.20, 0.15])
            fert = rng.choice(fertilizers, p=[0.35, 0.35, 0.20, 0.10])
            auto = rng.choice(automations, p=[0.40, 0.35, 0.20, 0.05])
        elif rev == "3L_to_6L":
            # Progressive: higher irrigation and mechanization
            soil = rng.choice(soils, p=[0.15, 0.50, 0.35])
            crop = rng.choice(crops, p=[0.25, 0.25, 0.15, 0.20, 0.15])
            water = rng.choice(water_sources, p=[0.15, 0.25, 0.45, 0.15])
            fert = rng.choice(fertilizers, p=[0.15, 0.25, 0.35, 0.25])
            auto = rng.choice(automations, p=[0.15, 0.30, 0.45, 0.10])
        else:  # above_6L
            # Commercial: high automation, reliable irrigation, cash/horticulture crops
            soil = rng.choice(soils, p=[0.05, 0.45, 0.50])
            crop = rng.choice(crops, p=[0.15, 0.30, 0.10, 0.35, 0.10])
            water = rng.choice(water_sources, p=[0.05, 0.15, 0.70, 0.10])
            fert = rng.choice(fertilizers, p=[0.05, 0.15, 0.45, 0.35])
            auto = rng.choice(automations, p=[0.05, 0.15, 0.50, 0.30])

        soil_list.append(soil)
        crop_list.append(crop)
        water_list.append(water)
        fert_list.append(fert)
        auto_list.append(auto)

    df = pd.DataFrame({
        "farm_id": [f"FARM_{i:04d}" for i in range(1, n + 1)],
        "crop_type": crop_list,
        "soil_condition": soil_list,
        "water_source": water_list,
        "fertilizer_practice": fert_list,
        "annual_revenue_band_inr": rev_assignments,
        "automation_level": auto_list,
    })
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic farm dataset.")
    parser.add_argument("--n", type=int, default=DEFAULT_N, help="Number of records to generate")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Random generator seed")
    parser.add_argument("--output", type=str, default="data/synthetic_farmers.csv", help="Target output CSV path")
    args = parser.parse_args()

    out_file = Path(args.output)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    df = generate_dataset(n=args.n, seed=args.seed)
    df.to_csv(out_file, index=False)
    print(f"Generated {len(df)} correlated synthetic farm records at {out_file}")


if __name__ == "__main__":
    main()
