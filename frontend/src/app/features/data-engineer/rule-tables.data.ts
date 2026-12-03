/**
 * Detailed tabular documentation for the Rule Explorer's detail panel,
 * transcribed from `docs/SCM_GENERATOR_WALKTHROUGH.md` (seed-traced real
 * examples, verified by that document's own author against real files
 * under `data/benchmark/`) and cross-checked against real `src/scm_dataset`
 * function/file names (see backend `RuleNodeCatalog.java` and
 * `docs/platform-implementation/DATA_ENGINEER_EXPLAINABILITY.md`).
 *
 * This is presentation data for documentation already fetched from the
 * backend's RuleNode catalog (source files, functions, formulas) — these
 * tables do not introduce new generation logic or claims, they restructure
 * the same walkthrough content into the table shapes the walkthrough
 * itself uses, keyed by the backend RuleNode id they document.
 */

export interface TableSection {
  title: string;
  caption?: string;
  columns: string[];
  rows: string[][];
  note?: string;
}

const SEED42 = 'Actual generated example — seed 42 (scm_v1_normal_seed42)';
const SEED43 = 'Actual generated example — seed 43 (scm_v1_black_swan_seed43)';
const FORMULA_ILLUSTRATION = 'Formula-derived illustration, not a stored field';

export const RULE_TABLES: Record<string, TableSection[]> = {
  'region-generation': [
    {
      title: 'Table 1 — Region Archetypes',
      columns: ['Archetype', 'Base Risk Mean (μ)', 'Spread (σ)'],
      rows: [
        ['Stable', '0.15', '0.05'],
        ['Moderate', '0.40', '0.10'],
        ['Volatile', '0.70', '0.10'],
      ],
    },
    {
      title: 'Table 2 — Region Attribute Generation',
      columns: ['Attribute', 'Generation Rule', 'Distribution', 'Parameters', 'Constraint'],
      rows: [
        ['Geopolitical Risk', 'Sample around archetype mean', 'Normal', 'μ = base_risk, σ = spread', 'Clip 0–1'],
        ['Natural Disaster Risk', 'Sample around archetype mean', 'Normal', 'μ = base_risk, σ = spread', 'Clip 0–1'],
        ['Infrastructure Risk', 'Sample around archetype mean', 'Normal', 'μ = base_risk, σ = spread', 'Clip 0–1'],
        ['Trade Risk', 'Sample around archetype mean', 'Normal', 'μ = base_risk, σ = spread', 'Clip 0–1'],
        ['Cyber Risk', 'Sample around archetype mean', 'Normal', 'μ = base_risk, σ = spread', 'Clip 0–1'],
        ['Transport Reliability', 'Inverse of base risk plus noise', 'Normal', 'μ = 1 − base_risk, σ = spread', 'Clip 0–1'],
      ],
    },
    {
      title: 'Table 3 — Actual Generated Examples',
      caption: SEED42,
      columns: ['Region', 'Archetype', 'Geopolitical', 'Disaster', 'Infrastructure', 'Trade', 'Cyber', 'Transport Reliability'],
      rows: [
        ['region_0', 'Stable', '0.098', '0.188', '0.197', '0.052', '0.085', '0.856'],
        ['region_1', 'Volatile', '0.668', '0.698', '0.615', '0.788', '0.778', '0.307'],
        ['region_2', 'Moderate', '0.447', '0.314', '0.437', '0.304', '0.488', '0.595'],
      ],
      note: 'Induced correlation: all 5 risk dimensions share the same archetype mean (not an explicit cross-dimension formula), which alone induces corr(geopolitical_risk, cyber_risk) ≈ 0.875 over 2000 simulated regions, vs. ≈ −0.015 if each dimension were drawn independently.',
    },
  ],

  'supplier-generation': [
    {
      title: 'Supplier Attribute Generation (18 attributes)',
      caption: SEED42 + ' — supplier_0',
      columns: ['#', 'Attribute', 'Generation Rule', 'Distribution / Formula', 'Parameters', 'Dependencies', 'Actual Example'],
      rows: [
        ['1', 'Region', 'Random assignment', 'Uniform{0..19}', '20 regions', 'Independent', 'idx 19 → region_19'],
        ['2', 'Industry', 'Random assignment', 'Uniform{7 industries}', '7 categories', 'Independent', 'idx 4 → machinery'],
        ['3', 'Tier', 'Random assignment', 'Integer(1,4)', 'range 1–4', 'Independent', '2'],
        ['4', 'Latent health', 'Underlying quality factor', 'clip(Normal(0.6, 0.15), 0, 1)', 'μ=0.6, σ=0.15', 'Independent', '0.6953'],
        ['5', 'Financial health', 'Beta draw around latent health', 'Beta(mean=latent_health + Normal(0,0.05))', 'mean 0.684', 'Dependent — latent_health', '0.4790'],
        ['6', 'Reliability (pre-penalty)', 'Beta draw, same shape, fresh noise', 'Beta(mean=latent_health + Normal(0,0.05))', 'mean 0.795', 'Dependent — latent_health', '0.7050'],
        ['7', 'Quality score', 'Beta draw, same shape, fresh noise', 'Beta(mean=latent_health + Normal(0,0.05))', 'mean 0.675', 'Dependent — latent_health', '0.4704'],
        ['8', 'Capacity', 'Size scales down with tier', 'Lognormal(ln(1000) − 0.3×(tier−1), 0.5)', 'tier=2', 'Dependent — tier', '684.33'],
        ['9', 'Capacity utilization', 'Random draw', 'Beta(mean=0.55)', 'mean 0.55', 'Independent', '0.4844'],
        ['10', 'Reliability (final)', 'Penalize reliability if over-utilized', 'reliability − 0.15×max(0, utilization−0.8)', 'penalty threshold 0.8', 'Dependent — reliability(pre), capacity_utilization', 'util=0.484<0.8 → penalty=0 → unchanged 0.7050'],
        ['11', 'Lead-time mean', 'Random draw', 'Gamma(shape=4, scale=2.5)', 'shape=4, scale=2.5', 'Independent', '10.577'],
        ['12', 'Lead-time variability', 'Scales with mean lead time', 'lead_time_mean × Uniform(0.1,0.4)', '×0.331', 'Dependent — lead_time_mean', '3.497'],
        ['13', 'Inventory buffer', 'Scales with capacity', 'Gamma(shape=2, scale=capacity×0.05)', 'capacity-scaled', 'Dependent — capacity', '112.39'],
        ['14', 'Substitution availability', 'Random draw', 'Beta(mean=0.5)', 'mean 0.5', 'Independent', '0.4285'],
        ['15', 'Geopolitical exposure', 'Inherits region risk plus noise', 'clip(region.geopolitical_risk + Normal(0,0.05))', 'σ=0.05', 'Dependent — region', '0.4835 − 0.041 → 0.4424'],
        ['16', 'Disaster exposure', 'Inherits region risk plus noise', 'clip(region.natural_disaster_risk + Normal(0,0.05))', 'σ=0.05', 'Dependent — region', '0.4357 + 0.042 → 0.4776'],
        ['17', 'Cyber exposure', 'Inherits region risk plus noise', 'clip(region.cyber_risk + Normal(0,0.05))', 'σ=0.05', 'Dependent — region', '0.3360 − 0.045 → 0.2909'],
        ['18', 'Criticality', 'Random draw', 'Beta(mean=0.4)', 'mean 0.4', 'Independent', '0.5341'],
      ],
      note: 'Rows marked "Dependent" are calculated FROM another attribute already generated for this same supplier or its region — they are not independent random draws. Rows 15–17 are the mechanism by which supplier-level risk exposure inherits from region-level risk.',
    },
  ],

  'material-generation': [
    {
      title: 'Material Attribute Generation (11 attributes)',
      caption: SEED42 + ' — material_0',
      columns: ['#', 'Attribute', 'Generation Rule', 'Distribution / Formula', 'Dependencies', 'Actual Example'],
      rows: [
        ['1', 'Material category', 'Random assignment', 'Uniform{7 categories}', 'Independent', 'idx 4 → machinery'],
        ['2', 'Criticality', 'Random draw', 'Beta(2.5, 3.0)', 'Independent', '0.4287'],
        ['3', 'Substitutability', 'Beta draw reduced by criticality', 'substitutability = Beta(2,2) draw × (1 − 0.5 × criticality)', 'Dependent — criticality', 'raw 0.3524 × 0.7857 → 0.2769'],
        ['4', 'Demand', 'Random draw', 'Lognormal(ln 200, 0.6)', 'Independent', '89.03'],
        ['5', 'Unit cost', 'Random draw', 'Lognormal(ln 20, 0.8)', 'Independent', '14.30'],
        ['6', 'Safety stock', 'Scales with demand', 'demand × Uniform(0.1,0.3)', 'Dependent — demand', '89.03 × 0.2263 → 20.15'],
        ['7', 'Inventory level', 'Scales with safety stock', 'safety_stock × Uniform(1.0,2.5)', 'Dependent — safety_stock', '20.15 × 1.2131 → 24.44'],
        ['8', 'Required quantity per product', 'Random draw', 'Gamma(2, 1.5)', 'Independent', '5.21'],
        ['9', 'Procurement type', 'Random assignment', 'Uniform{MTS, OTS, None}', 'Independent', 'idx 0 → MTS'],
        ['10', 'Supplier count', 'Counted, not generated', 'Counted from real graph edges AFTER topology construction', 'Dependent — edge generation', '4'],
        ['11', 'Concentration', 'Derived, not generated', '1 / supplier_count', 'Dependent — supplier_count', '0.25'],
      ],
      note: 'Rows 10–11 are NOT randomly generated: they are computed by counting the real edges the topology step actually created for this material, after all supplier-material assignment is finished.',
    },
    {
      title: 'Aggregate Check — Criticality ↔ Substitutability Anti-Correlation',
      caption: FORMULA_ILLUSTRATION + ' (over all 100 materials, seed 42)',
      columns: ['Group', 'Avg Criticality', 'Avg Substitutability'],
      rows: [
        ['Least-critical 5 materials', '0.118', '0.437'],
        ['Most-critical 5 materials', '0.854', '0.245'],
      ],
      note: 'Overall correlation ≈ −0.26. Any 2 individual materials can look non-monotonic (noise riding on the trend); the aggregate trend is what is designed-in by the substitutability formula above.',
    },
  ],

  'plant-generation': [
    {
      title: 'Plant Attribute Generation (8 attributes)',
      caption: SEED42 + ' — plant_0',
      columns: ['#', 'Attribute', 'Generation Rule', 'Distribution / Formula', 'Dependencies', 'Actual Example'],
      rows: [
        ['1', 'Region', 'Random assignment', 'Uniform{0..19}', 'Independent', 'idx 17 → region_17 (infrastructure_risk=0.2554)'],
        ['2', 'Production capacity', 'Random draw', 'Lognormal(ln 2000, 0.5)', 'Independent', '1348.52'],
        ['3', 'Utilization', 'Random draw', 'Beta(5,3)', 'Independent', '0.6225'],
        ['4', 'Operating cost', 'Scales with capacity', 'production_capacity × Uniform(2,6)', 'Dependent — production_capacity', '×2.753 → 3712.10'],
        ['5', 'Inventory capacity', 'Scales with capacity', 'production_capacity × Uniform(0.5,1.5)', 'Dependent — production_capacity', '×1.278 → 1723.24'],
        ['6', 'Resilience score', 'Reduced by regional infrastructure risk', 'Beta(4,2) − 0.3×region.infrastructure_risk', 'Dependent — region', '0.2943 − 0.0766 → 0.2176'],
        ['7', 'Downtime cost', 'Scales with operating cost', 'operating_cost × Uniform(0.5,2)', 'Dependent — operating_cost', '×0.894 → 3316.72'],
        ['8', 'Recovery rate', 'Random draw', 'Uniform(0.05,0.3)', 'Independent', '0.1565'],
      ],
    },
  ],

  'product-generation': [
    {
      title: 'Product Attribute Generation (8 attributes)',
      caption: SEED42 + ' — product_0',
      columns: ['#', 'Attribute', 'Generation Rule', 'Distribution / Formula', 'Dependencies', 'Actual Example'],
      rows: [
        ['1', 'Category', 'Random assignment', 'Uniform{6 categories}', 'Independent', 'idx 5 → software'],
        ['2', 'Demand', 'Random draw', 'Lognormal(ln 150, 0.7)', 'Independent', '114.50'],
        ['3', 'Revenue per unit', 'Random draw', 'Lognormal(ln 50, 0.9)', 'Independent', '191.45'],
        ['4', 'Margin', 'Random draw', 'clip(Normal(0.25,0.15), −0.5, 0.9)', 'Independent', '0.0061'],
        ['5', 'Criticality', 'Random draw', 'Beta(2,3)', 'Independent', '0.1795'],
        ['6', 'Substitution score', 'Random draw — NOT linked to criticality (unlike materials)', 'Beta(2,2)', 'Independent', '0.1861'],
        ['7', 'Backlog', 'Scales with demand', 'Gamma(1.5, scale=demand×0.05)', 'Dependent — demand', 'scale=5.725 → 3.829'],
        ['8', 'Material dependency', 'Placeholder, then recalculated', '(1) at creation: placeholder 0.5.  (2) AFTER topology: clip(0.3×0.5 + 0.7×topology_signal)', 'Dependent — topology construction', 'topology_signal≈0.43 → final 0.45'],
      ],
      note: 'material_dependency is generated TWICE: a fixed 0.5 placeholder when the product is first created, then overwritten once the real supplier→material→plant→product topology exists. The 0.5 placeholder is never the value seen in a finished dataset.',
    },
  ],

  'edge-single-multi-decision': [
    {
      title: 'Supplier → Material Edge Assignment',
      caption: SEED42 + ' — material_0 (4 decisions in sequence)',
      columns: ['#', 'Decision', 'Rule', 'Distribution / Formula', 'Parameters', 'Example Result'],
      rows: [
        ['1', 'Single- vs. multi-source', 'Bernoulli draw', 'Bernoulli(p = p_single_source_material)', 'p=0.3', 'draw 0.981 ≥ 0.3 → multi-source'],
        ['2', 'Supplier count (k)', 'Random integer', 'Integer(multi_source_min, multi_source_max)', '2–5', 'k = 4'],
        ['3', 'Candidate pool', 'Industry restriction', 'Bernoulli(p = same_industry_bias)', 'p=0.8', 'draw 0.632 < 0.8 → same-industry pool (55 "machinery" suppliers)'],
        ['4', 'Supplier selection', 'Preferential attachment', 'P(pick i) ∝ (usage_i + 1)', 'shared usage counter', 'supplier_48, supplier_55, supplier_139, supplier_226'],
      ],
    },
    {
      title: 'Preferential Attachment — Cumulative Hub Effect',
      caption: SEED42 + ' — materials 0-9, shared usage counter',
      columns: ['Material', 'k', 'Chosen Suppliers'],
      rows: [
        ['material_0', '4', 'supplier_48, 55, 139, 226'],
        ['material_1', '1', 'supplier_204'],
        ['material_2', '5', 'supplier_179, 219, 114, 117, 3'],
        ['material_3', '5', 'supplier_266, 25, 294, 45, 11'],
        ['material_4', '5', 'supplier_285, 246, 58, 45, 16'],
        ['material_5', '4', 'supplier_143, 164, 222, 92'],
        ['material_6', '3', 'supplier_210, 102, 12'],
        ['material_7', '5', 'supplier_194, 204, 43, 62, 294'],
        ['material_8', '5', 'supplier_203, 91, 170, 51, 3'],
        ['material_9', '1', 'supplier_186'],
      ],
      note: 'After only 10 materials, suppliers 204, 3, 294, 45 were each already picked twice — giving them 3× the lottery weight of a never-used supplier for every subsequent material. Measured over the full dataset: topology_report.json gini=0.301, top_decile_share=0.243 (seed 43).',
    },
  ],

  'material-plant-edges': [
    {
      title: 'Material → Plant Weight Calculation',
      columns: ['Component', 'Formula', 'Explanation'],
      rows: [
        ['Usage counter', 'usage_i (shared across BOM assignment)', 'Same preferential-attachment counter used for supplier-material edges, continued for plant assignment'],
        ['Weight', 'weight = (usage + 1) × (criticality + 0.1)', 'Unlike the supplier-material mechanism, this adds a static multiplicative bias toward more-critical materials on top of the usage-based lottery weight'],
      ],
      note: 'Distinct mechanism from supplier→material: material→plant combines the SAME usage-counter lottery with an additional criticality-based static weight — it is not simply "the same preferential attachment applied again."',
    },
    {
      title: 'Configuration',
      columns: ['Parameter', 'Config Path', 'Default'],
      rows: [
        ['materials_per_plant_min', 'topology.materials_per_plant_min', '5'],
        ['materials_per_plant_max', 'topology.materials_per_plant_max', '20'],
      ],
    },
  ],

  'orphan-material-repair': [
    {
      title: 'Orphan Material Repair',
      columns: ['Step', 'Rule'],
      rows: [
        ['Trigger', 'After the normal BOM-size sampling (material-plant-edges) completes'],
        ['Check', 'Any material with zero plant connections is identified'],
        ['Repair', 'Each orphaned material is force-connected to at least one plant'],
      ],
      note: 'Validation-report check that confirms this worked (seed 43): materials_with_no_supplier=0, materials_with_no_plant=0.',
    },
  ],

  'procurement-generation': [
    {
      title: 'Procurement Order Generation (10 steps)',
      caption: SEED42 + ' — procurement_0',
      columns: ['#', 'Field', 'Rule', 'Formula', 'Dependencies', 'Actual Example'],
      rows: [
        ['1', '(Supplier, Material) pair', 'Random selection over real edges', 'Uniform over real existing edges that also connect onward to a plant', 'Dependent — edge generation', '(supplier_92, material_96), one of 276 valid edges'],
        ['2', 'Plant', 'Random selection over real connections', "Uniform over that material's real connected plants", 'Dependent — #1', 'plant_38'],
        ['3', 'Order quantity', 'Random draw', 'Gamma(2, scale = material.required_qty × 10)', 'Dependent — material', '77.42'],
        ['4', 'Order value', 'Derived from quantity and cost', 'quantity × unit_cost × Uniform(0.9,1.1)', 'Dependent — #1, #3', '$4,321.47'],
        ['5', 'Order frequency', 'Random draw', 'Gamma(2, 2)', 'Independent', '5.79'],
        ['6', 'Promised lead time', 'Inherited from supplier', 'supplier.lead_time_mean + Normal(0, variability×0.5)', 'Dependent — supplier', '10.72'],
        ['7', 'Actual lead time (slip)', 'Reliability-linked delay', 'expected_slip=(1−supplier.reliability)×promised×0.3; slip~Normal(expected_slip, variability×0.3)', 'Dependent — supplier, #6', 'slip 1.17 → actual 11.89'],
        ['8', 'Urgency', 'Inherited from material', 'clip(material.criticality + Normal(0,0.1))', 'Dependent — material', '0.1717'],
        ['9', 'Priority', 'Inherited from material, separate noise', 'clip(material.criticality + Normal(0,0.1))', 'Dependent — material', '0.3317'],
        ['10', 'Contract duration', 'Random draw', 'Gamma(3, 90)', 'Independent', '223.40'],
      ],
      note: 'Rows 8 and 9 use the SAME base formula (material.criticality + noise) but independent noise draws — urgency and priority are correlated but not identical.',
    },
  ],

  'events-root': [
    {
      title: 'Event Type Comparison',
      columns: ['Event Type', 'Target', 'Capacity Reduction Weight', 'Lead-Time Increase Weight', 'Duration Distribution'],
      rows: [
        ['Supplier Failure', '1 random supplier', '1.0 (dominant)', '0.5', 'Gamma(2, 1.5 × severity)'],
        ['Natural Disaster', '1 region → suppliers AND plants', '1.0 (dominant)', '0.7', 'Gamma(2.5, 2 × severity)'],
        ['Geopolitical', '1 region → suppliers only', '0.6 (small)', '1.0 (dominant)', 'Gamma(2.5, 2 × severity), slow recovery'],
        ['Cyberattack', '1–2 suppliers', '0.5', '0.6', 'Gamma(1.5, 1 × severity), fast recovery'],
        ['Logistics', '1 region → suppliers only', '0.15 (tiny)', '1.0 (dominant)', 'Gamma(2, 1.5 × severity)'],
      ],
    },
  ],

  'severity-intensity-mapping': [
    {
      title: 'Severity → Base Intensity Mapping',
      columns: ['Severity', '1', '2', '3', '4', '5'],
      rows: [['Intensity', '0.15', '0.35', '0.55', '0.75', '0.95']],
    },
  ],

  'logistics-event': [
    {
      title: 'Traced Example — event_0 (Logistics, Severity 2)',
      caption: SEED43 + ' — start_time=11',
      columns: ['Field', 'Formula', 'Real Value', 'Verification'],
      rows: [
        ['capacity_reduction_fraction', 'clip(intensity×0.15×Uniform(0.7,1.3))', '0.0552', 'implied multiplier 1.051 ∈ [0.7,1.3] ✓'],
        ['lead_time_increase_fraction', 'max(0, intensity×1.0×Uniform(0.9,1.3))', '0.3452', 'implied multiplier 0.986 ∈ [0.9,1.3] ✓'],
        ['recovery_delay', 'round(severity×0.2)', '0', 'round(0.4)=0 ✓'],
        ['recovery_periods', 'round(duration×Uniform(0.8,1.8))', '3', 'implied multiplier 1.5 ∈ [0.8,1.8] ✓'],
      ],
    },
  ],

  'recovery-decay-model': [
    {
      title: 'Recovery / Intensity Profile',
      caption: SEED43 + ' — event_0 (start=11, duration=2, recovery_delay=0, recovery_periods=3)',
      columns: ['Week', 'Intensity', 'Capacity Multiplier', 'Lead-Time Multiplier'],
      rows: [
        ['10', '0.000', '×1.000', '×1.000'],
        ['11', '1.000', '×0.945', '×1.345'],
        ['12', '1.000', '×0.945', '×1.345'],
        ['13', '1.000', '×0.945', '×1.345'],
        ['14', '0.667', '×0.963', '×1.230'],
        ['15', '0.333', '×0.982', '×1.115'],
        ['16', '0.000', '×1.000', '×1.000'],
      ],
      note: 'With recovery_delay=0, the acute window is effectively duration+1 weeks: the first recovery week (week 13) still shows full intensity 1.0 before the ramp-down begins at week 14 — confirmed here, not a bug.',
    },
  ],

  'simulation-root': [
    {
      title: 'The 7-Step Weekly Loop',
      columns: ['Step', 'Simulation Operation', 'Rule / Calculation', 'Inputs', 'Output'],
      rows: [
        ['1', 'Check events', 'Identify new disruption events', 'Event schedule', 'Active events'],
        ['2', 'Record demand', 'Use pre-scheduled demand (not re-rolled)', 'Demand schedule', 'Current demand'],
        ['3', 'Apply deliveries', 'Add arriving deliveries to inventory BEFORE production', 'Orders and delivery schedule', 'Updated inventory'],
        ['4', 'Calculate production', 'Apply minimum material availability and capacity constraints', 'Capacity, inventory, material requirements, demand and backlog', 'Production'],
        ['5', 'Consume materials', 'Deduct materials actually used', 'Production and BOM requirements', 'Remaining inventory'],
        ['6', 'Update backlog', 'backlog = max(0, backlog + demand − produced)', 'Previous backlog, demand and production', 'Updated backlog'],
        ['7', 'Reorder and fulfillment', 'Apply order-up-to reorder policy; suppliers fulfill proportionally if over capacity; delivery scheduled after lead_time + reliability-linked slip', 'Inventory, thresholds, supplier capacity and lead time', 'New orders and scheduled deliveries'],
      ],
    },
    {
      title: 'Traced Simulation — plant_0 / material_24 / product_2, Weeks 0-8',
      caption: SEED42 + '-style trace',
      columns: ['t', 'Demand (product_2)', 'Production', 'Backlog Entering', 'Inventory (material_24)', 'Order Placed?', 'Delivery Arrives?'],
      rows: [
        ['0', '134.95', '134.95', '0', '16347.92', '–', '–'],
        ['1', '176.59', '176.59', '0', '12908.10', '–', '–'],
        ['2', '97.87', '97.87', '0', '9091.04', '–', '–'],
        ['3', '191.84', '191.84', '0', '6881.62', 'ordered 8568.05', '–'],
        ['4', '219.21', '219.21', '0', '12992.13', '–', 'arrives: +8568.05'],
        ['5', '105.76', '95.95', '0', '8568.05', '–', '–'],
        ['6', '211.05', '0.0', '9.81', '8568.05 (unchanged)', 'ordered 11981.56', '–'],
        ['7', '108.28', '285.59', '220.86', '3582.27', '–', '–'],
        ['8', '50.06', '54.46', '43.55', '12902.12', '–', 'arrives: +11981.56'],
      ],
    },
    {
      title: 'Root-Cause Table — Week 6 Production Crash',
      columns: ['Finding', 'Detail'],
      rows: [
        ['Symptom', 'plant_0 production crashed to 0.0 in week 6, even though material_24 (same plant) still had 8568.05 units in stock'],
        ['Root cause', 'material_60 (a DIFFERENT material needed by the same plant) hit exactly 0.0 inventory at week 6'],
        ['Mechanism', 'compute_plant_production takes the MINIMUM ratio across every material the plant needs — one exhausted input halts output for every product that plant makes'],
      ],
    },
  ],

  'labels-root': [
    {
      title: 'Per-Period Label Formulas',
      columns: ['Label', 'Formula', 'Inputs', 'Threshold / Condition', 'Meaning'],
      rows: [
        ['supplier_disrupted', 'Event affected-supplier membership', 'Event schedule', 'Active event window', 'Supplier disruption (pure lookup)'],
        ['supplier_risk_score', '1 − quantity_fulfilled / quantity_ordered', 'Order and fulfillment', 'Continuous; None if no order that week', 'Fulfillment shortfall'],
        ['material_shortage', 'inventory < reorder_threshold', 'Inventory and threshold', 'Derived (plant, material) reorder threshold', 'Material shortage'],
        ['material_risk_score', 'clip(1 − inventory/threshold, 0, 1)', 'Inventory and threshold', '0–1 continuous', 'Material risk'],
        ['plant_disruption', 'production_loss_fraction > 0.1', 'Actual vs. expected production (min(capacity, demand+backlog))', '0.1 (PLANT_DISRUPTION_THRESHOLD, hardcoded)', 'Plant disruption'],
        ['product_shortage', '(demand − production) > 0', 'Demand and production', 'Positive shortage', 'Product shortage'],
        ['revenue_impact', '(demand − production) × revenue_per_unit', 'Demand, production, revenue', 'Unmet demand, priced', 'Revenue impact'],
      ],
      note: 'All randomness is already baked into the upstream simulation result — labels are explicitly never copied from static input risk/criticality attributes, so a model cannot read a label off an input feature.',
    },
    {
      title: 'Real Cascade Traced End to End — plant_0 / material_60 / product_2, Weeks 4-7',
      caption: 'Formula-derived illustration continuing the simulation-stage trace above',
      columns: ['t', 'material_60 shortage', 'material_60 risk_score', 'plant_0 loss_fraction', 'plant_0 disrupted?', 'product_2 shortage', 'product_2 revenue_impact'],
      rows: [
        ['4', '1', '0.408', '—', '—', '—', '—'],
        ['5', '1', '0.9999', '0.0928', '0 (below 0.1 threshold)', '1', '$1,094'],
        ['6', '1', '1.0000', '0.99999', '1', '1', '$23,537'],
        ['7', '1', '0.516', '0.0', '0', '0', '$0'],
      ],
      note: 'Week 5 nuance: real production loss of 122 units occurred but plant_disruption=0 — only crossing the 10% loss-fraction threshold counts as "disrupted." This is a deliberate judgment call in the label definition, not a bug: week 6\'s loss_fraction reaches ~1.0 and crosses the threshold, which is why product_2\'s revenue_impact is 20x larger that week.',
    },
    {
      title: 'event_impact (the one label that is NOT per-period)',
      columns: ['Component', 'Meaning'],
      rows: [
        ['cascade_severity', 'Mean plant-level loss fraction across all plants reachable from the event during its active window'],
        ['total_affected_nodes', 'Count across the full downstream reach: suppliers → materials → plants → products'],
        ['time_to_impact', 'Weeks until a purely-downstream plant (not directly hit) first shows disruption — isolates propagation delay from direct impact'],
        ['recovery_time', 'Last week any affected plant/product still shows disruption'],
      ],
      note: 'Documented limitation: no counterfactual re-simulation isolates one event\'s effect from concurrent events or ordinary demand noise — this is an acknowledged approximation, not an exact causal measurement.',
    },
    {
      title: 'supplier_disrupted Example',
      caption: SEED43 + ' — supplier_19, one of event_0\'s 14 affected suppliers (active window weeks 11-15)',
      columns: ['t', '9', '10', '11', '12', '13', '14', '15', '16'],
      rows: [['supplier_disrupted', '0', '0', '1', '1', '1', '1', '1', '0']],
      note: 'The flag turns on exactly at the event\'s start and off exactly at the end of its active window — pure membership lookup, no simulation consequence needed.',
    },
  ],

  'validation-constraints': [
    {
      title: 'Constraints Report — "Did the physics hold?"',
      caption: SEED43 + ' — re-checks the exported CSVs directly',
      columns: ['Check', 'Purpose', 'Condition', 'Actual Result', 'Status', 'Example Violation'],
      rows: [
        ['negative_inventory', 'Catch impossible negative stock', 'any inventory < 0', '[] (0 violations)', 'PASS', '"plant_12/material_7 at t=44: inventory=-3.2000 < 0"'],
        ['production_within_capacity', "Catch output exceeding a plant's stated capacity", 'any weekly production total > production_capacity', '[] (0 violations)', 'PASS', 'not observed in this dataset'],
        ['deliveries_follow_orders', 'Catch deliveries with no matching order', 'delivery record with no earlier procurement order', '[] (0 violations)', 'PASS', 'not observed in this dataset'],
        ['event_references_valid', 'Catch broken entity references', 'event naming a nonexistent supplier/plant/region ID', '[] (0 violations)', 'PASS', 'not observed in this dataset'],
      ],
    },
  ],

  'validation-topology': [
    {
      title: 'Topology Report — "Does the graph\'s shape look designed, not random?"',
      caption: SEED43,
      columns: ['Metric', 'What It Measures', 'Actual Result', 'Interpretation'],
      rows: [
        ['gini (supplier concentration)', '0=equal use, 1=one supplier gets everything', '0.301', 'Moderate concentration, consistent with preferential attachment'],
        ['top_decile_share', 'Share of edges held by top 10% most-used suppliers', '0.243', 'Top 10% hold 24.3% of all supplier-material edges'],
        ['multi_source_rate', 'Fraction of materials multi-sourced', '0.68', 'Consistent with configured p_single_source_material=0.3'],
        ['materials_with_no_supplier / no_plant', 'Orphan check', '0 / 0', 'Orphan-repair step worked'],
        ['largest_component_fraction', 'Graph connectivity', '1.0', 'Whole graph is one connected piece'],
        ['nist_comparison.difference', 'Synthetic vs. real NIST sample', '0.476 (synthetic 0.68 vs. NIST 0.20)', 'Explicitly flagged "illustrative only, not statistically powered" — NIST sample is only 56 rows'],
      ],
    },
  ],

  'validation-statistical': [
    {
      title: 'Statistical Report — "Does the real-calibrated attribute look real?"',
      caption: 'Region risk only — the sole field with both a real source (WGI/INFORM) and a synthetic generator to compare',
      columns: ['Metric', 'Real Mean', 'Synthetic Mean', 'KS Statistic', 'Wasserstein Distance'],
      rows: [['geopolitical_risk', '0.512', '0.437', '0.309', '0.094']],
      note: 'Compares real WGI/INFORM data against the DEFAULT, uncalibrated archetype generator (Mode A). A large gap here is EXPECTED, not a failure — it is the documented reason the real-calibrated Mode B (real_data.use_real_region_calibration=true) exists.',
    },
  ],

  'validation-events': [
    {
      title: 'Event Validation Report — "Does the event engine behave sensibly, in general?"',
      caption: 'Generates 100 fresh synthetic test events on the fly — does NOT read this dataset\'s own recorded events',
      columns: ['Check', 'Purpose', 'Actual Result', 'Status'],
      rows: [
        ['severity_monotonicity', 'Mean capacity reduction should increase with severity (100 draws per level)', 'severity 1 = 0.152 vs. severity 5 = 0.945', 'PASS — clearly monotonic'],
        ["geographic_isolation", "A Natural Disaster's affected entities should sit in its targeted region (50 draws)", '0 violations', 'PASS'],
        ['single_source_concentration', 'Every material with exactly 1 supplier should have concentration exactly 1.0', '32 single-source materials, 0 violations', 'PASS'],
      ],
    },
  ],
};
