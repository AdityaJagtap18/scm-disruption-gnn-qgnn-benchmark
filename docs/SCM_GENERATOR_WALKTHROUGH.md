# SCM Dataset Generator — Seed-by-Seed Walkthrough

All values below are from `seed=42` (`scm_v1_normal_seed42`) unless marked otherwise, and were verified against the real generated files in `data/benchmark/`.

---

## 1. Regions (20)

Archetypes:

| Archetype | base_risk (μ) | spread (σ) |
|---|---|---|
| stable | 0.15 | 0.05 |
| moderate | 0.40 | 0.10 |
| volatile | 0.70 | 0.10 |

Formula: `x = clip(Normal(μ=base_risk, σ=spread), 0, 1)` for each of 5 risk dims; `transport_reliability = clip(Normal(1 − base_risk, σ), 0, 1)`.

Three real regions, traced and verified against `graph/nodes.csv`:

| Region | Archetype | geopolitical | disaster | infra | trade | cyber | transport_reliability |
|---|---|---|---|---|---|---|---|
| region_0 | stable (μ=0.15) | 0.098 | 0.188 | 0.197 | 0.052 | 0.085 | 0.856 |
| region_1 | volatile (μ=0.70) | 0.668 | 0.698 | 0.615 | 0.788 | 0.778 | 0.307 |
| region_2 | moderate (μ=0.40) | 0.447 | 0.314 | 0.437 | 0.304 | 0.488 | 0.595 |

**Induced correlation check** (2000 simulated regions): correlation(geopolitical_risk, cyber_risk) = **0.875** under the shared-archetype mechanism vs. **−0.015** if drawn with no shared cause at all — correlation emerges purely from sharing one archetype mean, not from any explicit cross-dimension formula.

---

## 2. Suppliers (300) — traced example: `supplier_0`

| # | Field | Rule | Draw | Result |
|---|---|---|---|---|
| 1 | region | Uniform{0..19} | idx 19 | region_19 |
| 2 | industry | Uniform{7 industries} | idx 4 | machinery |
| 3 | tier | Integer(1,4) | — | 2 |
| 4 | latent_health | clip(Normal(0.6, 0.15), 0, 1) | — | 0.6953 |
| 5 | financial_health | Beta(mean = latent_health + Normal(0,0.05)) | mean 0.684 | 0.4790 |
| 6 | reliability (pre-penalty) | same formula, fresh noise | mean 0.795 | 0.7050 |
| 7 | quality_score | same formula, fresh noise | mean 0.675 | 0.4704 |
| 8 | capacity | Lognormal(ln(1000) − 0.3·(tier−1), 0.5) | tier=2 | 684.33 |
| 9 | capacity_utilization | Beta(mean=0.55) | — | 0.4844 |
| 10 | reliability (final) | reliability − 0.15·max(0, util−0.8) | util=0.484 < 0.8 → penalty=0 | 0.7050 (unchanged) |
| 11 | lead_time_mean | Gamma(shape=4, scale=2.5) | — | 10.577 |
| 12 | lead_time_variability | lead_time_mean × Uniform(0.1,0.4) | ×0.331 | 3.497 |
| 13 | inventory_buffer | Gamma(shape=2, scale=capacity×0.05) | — | 112.39 |
| 14 | substitution_availability | Beta(mean=0.5) | — | 0.4285 |
| 15 | geopolitical_exposure | clip(region.geopolitical_risk + Normal(0,0.05)) | 0.4835 − 0.041 | 0.4424 |
| 16 | disaster_exposure | clip(region.natural_disaster_risk + Normal(0,0.05)) | 0.4357 + 0.042 | 0.4776 |
| 17 | cyber_exposure | clip(region.cyber_risk + Normal(0,0.05)) | 0.3360 − 0.045 | 0.2909 |
| 18 | criticality | Beta(mean=0.4) | — | 0.5341 |

---

## 3. Materials (100) — traced example: `material_0`

| # | Field | Rule | Draw | Result |
|---|---|---|---|---|
| 1 | material_category | Uniform{7 categories} | idx 4 | machinery |
| 2 | criticality | Beta(2.5, 3.0) — independent | — | 0.4287 |
| 3 | substitutability | Beta(2,2) roll × (1 − 0.5·criticality) — **depends on #2** | raw 0.3524 × 0.7857 | 0.2769 |
| 4 | demand | Lognormal(ln 200, 0.6) — independent | — | 89.03 |
| 5 | unit_cost | Lognormal(ln 20, 0.8) — independent | — | 14.30 |
| 6 | safety_stock | demand × Uniform(0.1,0.3) — **depends on #4** | 89.03 × 0.2263 | 20.15 |
| 7 | inventory_level | safety_stock × Uniform(1.0,2.5) — **depends on #6** | 20.15 × 1.2131 | 24.44 |
| 8 | required_quantity_per_product | Gamma(2, 1.5) — independent | — | 5.21 |
| 9 | procurement_type | Uniform{MTS, OTS, None} | idx 0 | MTS |
| 10 | supplier_count | **not random** — counted from real graph edges after topology | — | 4 |
| 11 | concentration | **not random** — `1/supplier_count` | — | 0.25 |

**Criticality ↔ substitutability anti-correlation check** (100 materials): overall correlation = **−0.26**. Least-critical 5 materials avg substitutability = **0.437** (avg criticality 0.118); most-critical 5 avg substitutability = **0.245** (avg criticality 0.854). Any 2 individual materials can look non-monotonic (noise riding on the trend); the aggregate trend is what's designed-in.

---

## 4. Plants (50) — traced example: `plant_0`

| # | Field | Rule | Draw | Result |
|---|---|---|---|---|
| 1 | region | Uniform{0..19} — independent | idx 17 | region_17 (infra_risk=0.2554) |
| 2 | production_capacity | Lognormal(ln 2000, 0.5) — independent | — | 1348.52 |
| 3 | utilization | Beta(5,3) — independent | — | 0.6225 |
| 4 | operating_cost | production_capacity × Uniform(2,6) — **depends on #2** | ×2.753 | 3712.10 |
| 5 | inventory_capacity | production_capacity × Uniform(0.5,1.5) — **depends on #2** | ×1.278 | 1723.24 |
| 6 | resilience_score | Beta(4,2) − 0.3×region.infrastructure_risk — **depends on #1** | 0.2943 − 0.0766 | 0.2176 |
| 7 | downtime_cost | operating_cost × Uniform(0.5,2) — **depends on #4** | ×0.894 | 3316.72 |
| 8 | recovery_rate | Uniform(0.05,0.3) — independent | — | 0.1565 |

---

## 5. Products (200) — traced example: `product_0`

| # | Field | Rule | Draw | Result |
|---|---|---|---|---|
| 1 | category | Uniform{6 categories} — independent | idx 5 | software |
| 2 | demand | Lognormal(ln 150, 0.7) — independent | — | 114.50 |
| 3 | revenue_per_unit | Lognormal(ln 50, 0.9) — independent | — | 191.45 |
| 4 | margin | clip(Normal(0.25,0.15), −0.5, 0.9) — independent | — | 0.0061 |
| 5 | criticality | Beta(2,3) — independent | — | 0.1795 |
| 6 | substitution_score | Beta(2,2) — independent, **NOT linked to criticality** (unlike materials) | — | 0.1861 |
| 7 | backlog | Gamma(1.5, scale=demand×0.05) — **depends on #2** | scale=5.725 | 3.829 |
| 8 | material_dependency | placeholder 0.5 at creation, **overwritten after topology**: `clip(0.3×0.5 + 0.7×topology_signal)` | topology_signal ≈ 0.43 | 0.45 (final) |

---

## 6. Edges / Topology — traced example: Supplier→Material edges for `material_0`

| # | Decision | Rule | Draw | Result |
|---|---|---|---|---|
| 1 | single- vs multi-source | Bernoulli(p=0.3) | 0.981 ≥ 0.3 | multi-source |
| 2 | how many suppliers (k) | Integer(2,5) | — | k = 4 |
| 3 | candidate pool | Bernoulli(p=0.8): same-industry vs. all suppliers | 0.632 < 0.8 | same-industry (55 "machinery" suppliers) |
| 4 | which 4 suppliers | **preferential attachment**: P(pick i) ∝ (usage_i + 1) | — | supplier_48, supplier_55, supplier_139, supplier_226 |

**Cumulative preferential-attachment demo** (materials 0-9, shared `usage` dict):

| material | k | chosen suppliers |
|---|---|---|
| material_0 | 4 | supplier_48, 55, 139, 226 |
| material_1 | 1 | supplier_204 |
| material_2 | 5 | supplier_179, 219, 114, 117, 3 |
| material_3 | 5 | supplier_266, 25, 294, 45, 11 |
| material_4 | 5 | supplier_285, 246, 58, 45, 16 |
| material_5 | 4 | supplier_143, 164, 222, 92 |
| material_6 | 3 | supplier_210, 102, 12 |
| material_7 | 5 | supplier_194, 204, 43, 62, 294 |
| material_8 | 5 | supplier_203, 91, 170, 51, 3 |
| material_9 | 1 | supplier_186 |

After only 10 materials, suppliers **204, 3, 294, 45** were each already picked twice — giving them 3× the lottery weight of a never-used supplier for all subsequent materials.

Material→Plant edges reuse the same mechanism plus a static bias: weight = `(usage+1) × (criticality+0.1)`.

---

## 7. Procurement Orders (2000) — traced example: `procurement_0`

| # | Field | Rule | Result |
|---|---|---|---|
| 1 | (supplier, material) pair | Uniform over **276 real existing edges** that also connect onward to a plant | (supplier_92, material_96) |
| 2 | plant | Uniform over that material's real connected plants | plant_38 |
| 3 | order_quantity | Gamma(2, scale = material.required_qty × 10) | 77.42 |
| 4 | order_value | quantity × unit_cost × Uniform(0.9,1.1) — **depends on #1, #3** | $4,321.47 |
| 5 | order_frequency | Gamma(2, 2) — independent | 5.79 |
| 6 | promised_lead_time | supplier.lead_time_mean + Normal(0, variability×0.5) — **inherited from supplier** | 10.72 |
| 7 | slip → actual_lead_time | expected_slip = (1 − supplier.reliability)×promised×0.3; slip ~ Normal(expected_slip, variability×0.3) | slip 1.17 → actual 11.89 |
| 8 | urgency | clip(material.criticality + Normal(0,0.1)) — **inherited from material** | 0.1717 |
| 9 | priority | clip(material.criticality + Normal(0,0.1)) — separate noise | 0.3317 |
| 10 | contract_duration | Gamma(3, 90) — independent | 223.40 |

---

## 8. Events — per-type rulebook + traced example

**Severity → base intensity:**

| severity | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| intensity | 0.15 | 0.35 | 0.55 | 0.75 | 0.95 |

**Per-type channel weighting:**

| Event type | Target | capacity_reduction weight | lead_time_increase weight | duration scale |
|---|---|---|---|---|
| supplier_failure | 1 random supplier | ×1.0 (dominant) | ×0.5 | Gamma(2, 1.5×severity) |
| natural_disaster | 1 region → suppliers + **plants** | ×1.0 (dominant) | ×0.7 | Gamma(2.5, 2×severity) |
| geopolitical | 1 region → suppliers only | ×0.6 (small) | ×1.0 (dominant) | Gamma(2.5, 2×severity), slow recovery |
| cyberattack | 1-2 suppliers | ×0.5 | ×0.6 | Gamma(1.5, 1×severity), fast recovery |
| logistics | 1 region → suppliers only | ×0.15 (tiny) | ×1.0 (dominant) | Gamma(2, 1.5×severity) |

**Traced & verified example** — `event_0` from `scm_v1_black_swan_seed43` (logistics, severity 2, start_time=11):

| Field | Formula | Real value | Verification |
|---|---|---|---|
| capacity_reduction_fraction | clip(intensity×0.15×Uniform(0.7,1.3)) | 0.0552 | implied multiplier 1.051 ∈ [0.7,1.3] ✓ |
| lead_time_increase_fraction | max(0, intensity×1.0×Uniform(0.9,1.3)) | 0.3452 | implied multiplier 0.986 ∈ [0.9,1.3] ✓ |
| recovery_delay | round(severity×0.2) | 0 | round(0.4)=0 ✓ |
| recovery_periods | round(duration×Uniform(0.8,1.8)) | 3 | implied multiplier 1.5 ∈ [0.8,1.8] ✓ |

**Recovery/intensity profile for this event** (start=11, duration=2, recovery_delay=0, recovery_periods=3):

| Week | intensity | capacity multiplier | lead-time multiplier |
|---|---|---|---|
| 10 | 0.000 | ×1.000 | ×1.000 |
| 11 | 1.000 | ×0.945 | ×1.345 |
| 12 | 1.000 | ×0.945 | ×1.345 |
| 13 | 1.000 | ×0.945 | ×1.345 |
| 14 | 0.667 | ×0.963 | ×1.230 |
| 15 | 0.333 | ×0.982 | ×1.115 |
| 16 | 0.000 | ×1.000 | ×1.000 |

(Note: with `recovery_delay=0`, the acute window is effectively `duration + 1` weeks — the first recovery week still returns intensity 1.0 before the ramp-down begins.)

---

## 9. Weekly Operations Simulation — real trace: `plant_0` / `material_24` / `product_2`, weeks 0-10

| t | demand (product_2) | production | backlog *entering* | inventory (material_24) | order placed? | delivery arrives? |
|---|---|---|---|---|---|---|
| 0 | 134.95 | 134.95 | 0 | 16347.92 | – | – |
| 1 | 176.59 | 176.59 | 0 | 12908.10 | – | – |
| 2 | 97.87 | 97.87 | 0 | 9091.04 | – | – |
| 3 | 191.84 | 191.84 | 0 | 6881.62 | ordered 8568.05 | – |
| 4 | 219.21 | 219.21 | 0 | 12992.13 | – | arrives: +8568.05 |
| 5 | 105.76 | 95.95 | 0 | 8568.05 | – | – |
| 6 | 211.05 | **0.0** | **9.81** | 8568.05 (unchanged) | ordered 11981.56 | – |
| 7 | 108.28 | 285.59 | **220.86** | 3582.27 | – | – |
| 8 | 50.06 | 54.46 | 43.55 | 12902.12 | – | arrives: +11981.56 |

**Root cause of the week-6 production crash:** `material_60` (a different material needed by the same plant) hit exactly **0.0** inventory at week 6. `compute_plant_production` takes the **minimum ratio across every material the plant needs** — one exhausted input halts output for every product that plant makes, regardless of how well-stocked everything else is.

**The 7-step weekly loop** (`simulation/engine.py::run_simulation`):
1. Check for new disruption events this week.
2. Record this week's demand (pre-scheduled, not re-rolled here).
3. Apply arriving deliveries to inventory (before production).
4. Each plant produces, bounded by min(capacity, every material's inventory/requirement ratio, demand+backlog).
5. Consume materials actually used.
6. Update backlog: `backlog = max(0, backlog + demand − produced)`.
7. Check reorder thresholds; place orders (order-up-to policy); suppliers fulfill proportionally if over capacity; delivery scheduled after lead_time + reliability-linked slip.

---

## 10. Ground-Truth Labels — not random, a deterministic read-out of the simulation

Labels generate nothing new; they compare what the simulation actually produced against a reference (expected output, or a safety threshold) and threshold into a 0/1 flag. All randomness is already baked into the simulation `result` upstream — labels are explicitly never copied from static input risk/criticality attributes (so a model can't cheat by reading a label off an input feature).

**The 4 per-period label types:**

| Label | Formula | What it compares |
|---|---|---|
| `supplier_disrupted` | `1` iff an active event's `affected_suppliers` list includes this supplier this week — pure lookup, no threshold | event window membership |
| `supplier_risk_score` | `1 − quantity_fulfilled/quantity_ordered` for weeks with an order; `None` otherwise | realized fulfillment shortfall |
| `material_shortage` | `inventory < reorder_threshold` (derived (plant,material) threshold from the simulation) | inventory vs. threshold |
| `material_risk_score` | `clip(1 − inventory/threshold, 0, 1)` | same, continuous |
| `plant_disruption` | `production_loss_fraction > 0.1` (`PLANT_DISRUPTION_THRESHOLD`) | actual production vs. `min(capacity, demand+backlog)` |
| `product_shortage` | `(demand − production) > 0` | demand vs. actual production |
| `revenue_impact` | `(demand − production) × revenue_per_unit` | unmet demand, priced |

**Real cascade, traced end to end** — `plant_0` / `material_60` / `product_2`, weeks 4-7 (continuing the simulation-stage example above, where material_60 hit 0 inventory at plant_0 in week 6):

| t | material_60 shortage | material_60 risk_score | plant_0 loss_fraction | plant_0 disrupted? | product_2 shortage | product_2 revenue_impact |
|---|---|---|---|---|---|---|
| 4 | 1 | 0.408 | — | — | — | — |
| 5 | 1 | 0.9999 | 0.0928 | 0 (below 0.1 threshold) | 1 | $1,094 |
| 6 | 1 | 1.0000 | 0.99999 | 1 | 1 | $23,537 |
| 7 | 1 | 0.516 | 0.0 | 0 | 0 | 0 |

Material_60 was flagged short at week 4 — two weeks before the plant actually stopped producing. By week 6 its risk score hit exactly 1.0 (fully depleted), which is the same week `plant_0`'s `production_loss_fraction` hit ~1.0 and `plant_disruption` tripped to 1, which is why `product_2` shows a shortage at both week 5 (partial, small revenue hit) and week 6 (total, 20x bigger hit). One material running dry visibly propagates through 3 independently-computed label tables.

**Nuance:** week 5 had real production loss (122 units) but `plant_disruption=0` — only crossing the 10% threshold counts as "disrupted," a deliberate judgment call in the label definition, not a bug.

**`supplier_disrupted` example** (needs an actual event — `scm_v1_normal_seed42` has zero, since events are disabled there). From `scm_v1_black_swan_seed43`, `supplier_19` (one of `event_0`'s 14 affected suppliers; event active window = weeks 11-15 inclusive):

| t | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|
| supplier_disrupted | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 0 |

The flag turns on exactly at the event's start and off exactly at the end of its active window (`start + duration + recovery_delay + recovery_periods`) — pure membership lookup, no simulation consequence needed.

**The one label that isn't per-period: `event_impact`.** Computed per event, not per (entity, week): `cascade_severity` (mean plant-level loss fraction across all plants reachable from the event during its active window), `total_affected_nodes` (count across the full downstream reach: suppliers → materials → plants → products), `time_to_impact` (weeks until a *purely downstream* plant — not directly hit — first shows disruption, isolating propagation delay from direct impact), `recovery_time` (last week any affected plant/product still shows disruption). Documented limitation: no counterfactual re-simulation isolates one event's effect from concurrent events or ordinary demand noise, so this is an acknowledged approximation.

---

## 11. Dataset Validation (`scripts/validate_dataset.py`) — a separate, read-only diagnostic

Not part of the generation pipeline itself — a standalone script run manually against an already-finished dataset. Writes 4 independent JSON reports under `<dataset>/validation/`. All real values below are from the actual `scm_v1_black_swan_seed43/validation/*.json` files.

### (A) `constraints_report.json` — "did the physics hold?" (re-checks the exported CSVs directly)

| Check | What it looks for | Real result |
|---|---|---|
| `negative_inventory` | any `inventory < 0` | `[]` (0 violations) |
| `production_within_capacity` | any plant's weekly production total `> production_capacity` | `[]` |
| `deliveries_follow_orders` | any delivery with no matching earlier procurement order | `[]` |
| `event_references_valid` | any event naming a nonexistent supplier/plant/region ID | `[]` |

A *failing* `negative_inventory` entry would read like: `"plant_12/material_7 at t=44: inventory=-3.2000 < 0"`.

### (B) `topology_report.json` — "does the graph's shape look designed, not random?" — formal version of the preferential-attachment hub effect traced in §6

| Metric | Real value | Meaning |
|---|---|---|
| `gini` (supplier concentration) | 0.301 | 0=equal use, 1=one supplier gets everything |
| `top_decile_share` | 0.243 | top 10% most-used suppliers hold 24.3% of all supplier-material edges |
| `multi_source_rate` | 0.68 | consistent with `p_single_source_material=0.3` |
| `materials_with_no_supplier` / `no_plant` | 0 / 0 | orphan-repair step worked |
| `largest_component_fraction` | 1.0 | whole graph is one connected piece |
| `nist_comparison.difference` | 0.476 | synthetic (0.68) vs. NIST's tiny 56-row real sample (0.20) — explicitly flagged "illustrative only, not statistically powered" |

### (C) `statistical_report.json` — "does the one real-calibrated attribute actually look real?" (region_risk only — the sole field with both a real source and a synthetic generator to compare)

Example row: `geopolitical_risk: real_mean=0.512, synthetic_mean=0.437, KS=0.309, Wasserstein=0.094`. Compares real WGI/INFORM data against the **default, uncalibrated** archetype generator (Mode A) — a large gap here is expected, not a failure; it's the reason the real-calibrated mode (Mode B) exists.

### (D) `event_validation_report.json` — "does the event *engine* behave sensibly, in general?" (generates 100 fresh synthetic test events on the fly — does not read this dataset's own events)

| Check | Real result |
|---|---|
| `severity_monotonicity`: mean capacity reduction, severity 1 vs. 5, over 100 fresh draws each | 0.152 vs. 0.945 — severity 5 clearly exceeds severity 1 ✓ |
| `geographic_isolation`: do a Natural Disaster's affected entities actually sit in its targeted region? (50 draws) | 0 violations |
| `single_source_concentration`: for every material with exactly 1 supplier, is `concentration` exactly 1.0? | 32 single-source materials, 0 violations |

**Final gate:** `main()` collects every violation across all 4 reports; if any exist, `sys.exit(1)`. For `scm_v1_black_swan_seed43`, every check passed.
