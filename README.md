# Enterprise Farmer Readiness Scoring & Decision Engine

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Architecture: Clean Pipeline](https://img.shields.io/badge/architecture-Clean%20Pipeline-green.svg)](#architecture)
[![Explainable AI (XAI)](https://img.shields.io/badge/explainability-feature%20attribution-blueviolet.svg)](#explainability--decision-guardrails)
[![Tests: 14/14 Passed](https://img.shields.io/badge/tests-14%2F14%20passed-success.svg)](#test-suite--quality-engineering)

A production-grade agricultural data analytics and segmentation engine designed to assess farm readiness for smart-farming solutions. Built as a sanitized, reproducible Python methodology demo inspired by work at Navy Blue Energy Labs, it features dual-mode execution (Strict vs. Quarantine), mathematical explainability (point contribution decomposition), targeted agronomic action recommendations, and statistically realistic synthetic data generation.

> **Data & Scope Disclosure:** `data/synthetic_farmers.csv` is 100% synthetic (400 fictional farm records). No employer farmer PII or field data is included.

---

## 🎯 Business Problem & Findings (Synthetic Demo Output)

- **Problem:** Field/sales teams needed a transparent way to score farmer readiness for precision-agriculture adoption and identify the primary gap (water, fertilizer, or automation) to pitch per farmer.
- **Method:** Deterministic weighted scoring rubric (`0–100` Readiness Index) across 6 variables (`water_source` 20%, `automation_level` 20%, `crop_type` 15%, `soil_condition` 15%, `fertilizer_practice` 15%, `annual_revenue_band_inr` 15%) with threshold segmentation (`<40` Resistant, `40–69.9` Undecided, `>=70` High readiness).
- **Synthetic Benchmark Findings (400 synthetic records, `outputs/segment_summary.csv`):** Average readiness `59.9`; `109` High readiness (`27.3%`), `260` Undecided (`65.0%`), `31` Resistant (`7.8%`); top priority gaps: `automation` (`220`), `water` (`106`), `fertilizer` (`74`). *(Impact on live conversion: **NOT MEASURED**.)*

---

## 🏛️ Architecture & System Design

```
               ┌──────────────────────────────┐
               │    Raw Farmer CSV / API      │
               └──────────────┬───────────────┘
                              │
                              ▼
               ┌──────────────────────────────┐
               │  Input Validation & Cleaning │
               │  - Whitespace & Casing Normal│
               │  - Fuzzy Alias Resolution    │
               └──────────────┬───────────────┘
                              │
               ┌──────────────┴───────────────┐
               │ Valid Rows?                  │
        [Strict: Fail Fast]             [Quarantine: Route Bad]
               │                              │
               ▼                              ▼
 ┌──────────────────────────────┐ ┌───────────────────────────┐
 │   Dimension Scoring Engine   │ │   Quarantined CSV / Log   │
 │   - 6 Weighted Dimensions    │ └───────────────────────────┘
 └─────────────┬────────────────┘
               │
               ▼
 ┌──────────────────────────────┐
 │ Mathematical Attribution     │
 │ - Point Contribution         │
 │ - 0-100 Readiness Index      │
 │ - Gap Decomposition          │
 └─────────────┬────────────────┘
               │
               ▼
 ┌──────────────────────────────┐
 │ Segment & Advisory Engine    │
 │ - Resistant / Undecided /    │
 │   High Readiness             │
 │ - Action Recommendations     │
 └─────────────┬────────────────┘
               │
               ▼
 ┌────────────────────────────────────────────────────────────┐
 │ Outputs: Detailed Scores, Segment Summary, Audit Manifest  │
 └────────────────────────────────────────────────────────────┘
```

---

## 📐 Scoring Dimensions & Configurable Weights

| Dimension | Default Weight | Canonical Values & Scores |
|---|---:|---|
| **Water Source** | 20% | `reliable_irrigation` (95), `community_source` (70), `seasonal_well` (55), `rainfed` (30) |
| **Automation Level** | 20% | `precision_enabled` (100), `mechanized` (75), `basic_tools` (40), `none` (10) |
| **Crop Type** | 15% | `vegetable` (85), `cash_crop` (80), `mixed` (78), `pulse` (75), `cereal` (70) |
| **Soil Condition** | 15% | `good` (95), `moderate` (65), `poor` (35) |
| **Fertilizer Practice** | 15% | `integrated_nutrient` (100), `soil_test_based` (90), `fixed_schedule` (55), `dealer_advised` (35) |
| **Annual Revenue Band (INR)**| 15% | `above_6L` (95), `3L_to_6L` (75), `1L_to_3L` (50), `below_1L` (25) |

---

## 🔬 Explainable AI (XAI) & Agronomic Action Mapping

Unlike black-box models, every scored record includes **exact feature attribution**:
$$\text{Readiness Index} = \sum (\text{Dimension Score}_i \times \text{Weight}_i)$$

For each farmer, the engine identifies the **priority constraint (priority gap)** and generates a concrete agronomic intervention:
- **Water Priority Gap:** *"Deploy subsidized micro-drip irrigation & solar pumping advisory to stabilize water security."*
- **Fertilizer Priority Gap:** *"Enroll in soil-health testing & precision nutrient scheduling to cut input costs and optimize yield."*
- **Automation Priority Gap:** *"Connect with farmer-producer organizations (FPOs) for shared mechanized tools and IoT sensor kits."*

---

## 🛡️ Robustness & Fault Tolerance

1. **Fuzzy Alias Normalization:** Standardizes inputs like `" rain-fed "` $\rightarrow$ `rainfed`, `"fertile"` $\rightarrow$ `good`, `"1l to 3l"` $\rightarrow$ `1L_to_3L`.
2. **Dual Execution Modes:**
   - `Mode.STRICT` (default): Fails immediately on invalid data for strict pipeline integrity.
   - `Mode.QUARANTINE`: Filters out malformed records into a quarantine audit dataset while allowing valid records to proceed.
3. **Audit Manifests:** Every execution outputs a cryptographically reproducible audit manifest with execution timestamps, record counts, segment breakdowns, and configuration hashes.

---

## 🧪 Test Suite & Quality Engineering

The test suite covers 14 test scenarios:
- **Mathematical Integrity:** Verifies feature contributions sum exactly to the final readiness index.
- **Boundary Verification:** Checks exact cutoff thresholds (39.9, 40.0, 69.9, 70.0).
- **Synonym & Alias Resolution:** Verifies mixed case, hyphens, and synonyms are mapped accurately.
- **Quarantine Mode Resilience:** Tests pipeline survival with corrupted rows.
- **Scale Benchmark:** Benchmarks 1,000+ records in under 0.5 seconds.
- **Statistical Reproducibility:** Verifies synthetic generator seed determinism.

Run test suite:
```bash
pytest -v
```

---

## 🚀 Usage

### 1. Generate Correlated Synthetic Dataset
```bash
python -m src.generate_data --n 400 --seed 42 --output data/synthetic_farmers.csv
```

### 2. Execute Scoring Pipeline
```bash
python -m src.score_farmers
```

Generated artifacts in `outputs/`:
- `farmer_readiness_scores.csv` — Feature scores, contributions, gaps, and recommendations.
- `segment_summary.csv` — Aggregated segment distribution and average metrics.
- `audit_manifest.json` — Execution metadata, timestamp, and segment counts.
