package com.scmplatform.app.explainability;

import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Hierarchical Rule Explorer tree (see RuleNode for sourcing rules). This
 * deepens the flat GenerationRuleCatalog with the per-attribute/per-formula
 * detail requested for the Data Engineer Explainability Layer: three region
 * archetypes, five risk dimensions, every documented node/edge/event/
 * simulation/label/validation rule, each grounded in
 * `docs/SCM_GENERATOR_WALKTHROUGH.md` seed-traced examples plus the real
 * `src/scm_dataset/` source. See `DATA_ENGINEER_EXPLAINABILITY.md` for the
 * full discrepancy report and disclosed verification limits.
 */
@Component
public class RuleNodeCatalog {

    private static RuleNode n(String id, String parentId, String name, String category, String description,
                               String formula, Map<String, String> parameters, Map<String, String> defaults,
                               List<String> dependsOn, List<String> exampleValues, String sourceFile,
                               String sourceFunction, boolean configurable, String notes) {
        return new RuleNode(id, parentId, name, category, description, formula, parameters, defaults, dependsOn,
                exampleValues, sourceFile, sourceFunction, configurable, notes);
    }

    private final List<RuleNode> nodes = buildNodes();

    public List<RuleNode> all() {
        return nodes;
    }

    private static List<RuleNode> buildNodes() {
        List<RuleNode> r = new ArrayList<>();

        // ===================== A. NODE GENERATION =====================

        r.add(n("region-generation", null, "Region Generation", "node_generation",
                "Creates 20 Region nodes from 3 risk archetypes, each with 5 independent risk dimensions plus a transport-reliability figure anti-correlated with risk.",
                null, Map.of("num_regions", "network.regions"), Map.of("network.regions", "20"),
                List.of(), List.of(), "src/scm_dataset/generator/regions.py", "generate_regions", true, null));

        r.add(n("region-archetypes", "region-generation", "Three Archetypes", "node_generation",
                "Each region is assigned one of 3 archetypes, which sets the mean (μ) and spread (σ) that every one of its 5 risk dimensions is drawn from.",
                "x = clip(Normal(μ=base_risk, σ=spread), 0, 1)",
                Map.of(), Map.of(),
                List.of(),
                List.of("stable: μ=0.15, σ=0.05", "moderate: μ=0.40, σ=0.10", "volatile: μ=0.70, σ=0.10",
                        "region_0 = stable, region_1 = volatile, region_2 = moderate (seed 42)"),
                "src/scm_dataset/generator/regions.py", "_generate_synthetic_regions", false, null));

        r.add(n("region-risk-dimensions", "region-generation", "Five Risk Dimensions", "node_generation",
                "Every region gets 5 independently-sampled risk scores, each using the SAME archetype mean/spread but separate Normal draws — this shared mean, not an explicit cross-formula, is what induces their correlation.",
                "x = clip(Normal(μ=base_risk, σ=spread), 0, 1)", Map.of(), Map.of(),
                List.of("region-archetypes"),
                List.of("geopolitical_risk, natural_disaster_risk, infrastructure_risk, trade_risk, cyber_risk",
                        "region_0 (stable): geo=0.098, disaster=0.188, infra=0.197, trade=0.052, cyber=0.085",
                        "region_1 (volatile): geo=0.668, disaster=0.698, infra=0.615, trade=0.788, cyber=0.778",
                        "region_2 (moderate): geo=0.447, disaster=0.314, infra=0.437, trade=0.304, cyber=0.488"),
                "src/scm_dataset/generator/regions.py", "_generate_synthetic_regions", false, null));

        r.add(n("region-transport-reliability", "region-generation", "Transport Reliability", "node_generation",
                "A separate figure, anti-correlated with the region's archetype risk by construction (drawn from 1 − base_risk rather than base_risk).",
                "transport_reliability = clip(Normal(μ=1 − base_risk, σ=spread), 0, 1)", Map.of(), Map.of(),
                List.of("region-archetypes"),
                List.of("region_0 (stable, base_risk=0.15): transport_reliability=0.856",
                        "region_1 (volatile, base_risk=0.70): transport_reliability=0.307",
                        "region_2 (moderate, base_risk=0.40): transport_reliability=0.595"),
                "src/scm_dataset/generator/regions.py", "_generate_synthetic_regions", false, null));

        r.add(n("region-correlation", "region-generation", "Induced Cross-Dimension Correlation", "node_generation",
                "Sharing one archetype mean across all 5 risk dimensions (rather than drawing each from an unrelated distribution) induces strong correlation between them, with no explicit cross-dimension formula.",
                "corr(geopolitical_risk, cyber_risk) ≈ 0.875 under shared archetype vs. ≈ −0.015 with independent draws",
                Map.of(), Map.of(), List.of("region-risk-dimensions"),
                List.of("Measured over 2000 simulated regions (seed 42 methodology), not a per-dataset guarantee"),
                "src/scm_dataset/generator/regions.py", "_generate_synthetic_regions", false,
                "Walkthrough-only analysis (not a stored field) — presented as a documented property of the mechanism, not a per-run recorded statistic."));

        r.add(n("supplier-generation", null, "Supplier Generation", "node_generation",
                "Creates 300 Supplier nodes, each assigned a region and 17 further dependent/independent attributes.",
                null, Map.of("num_suppliers", "network.suppliers"), Map.of("network.suppliers", "300"),
                List.of("region-generation"), List.of(),
                "src/scm_dataset/generator/suppliers.py", "generate_suppliers", true, null));
        addSupplierAttrs(r);

        r.add(n("material-generation", null, "Material Generation", "node_generation",
                "Creates 100 Material nodes with 11 attributes; supplier_count/concentration are derived AFTER topology, not sampled here.",
                null, Map.of("num_materials", "network.materials"), Map.of("network.materials", "100"),
                List.of(), List.of(),
                "src/scm_dataset/generator/materials.py", "generate_materials", true, null));
        addMaterialAttrs(r);

        r.add(n("plant-generation", null, "Plant Generation", "node_generation",
                "Creates 50 Plant nodes, each assigned a region and 7 further attributes.",
                null, Map.of("num_plants", "network.plants"), Map.of("network.plants", "50"),
                List.of("region-generation"), List.of(),
                "src/scm_dataset/generator/plants.py", "generate_plants", true, null));
        addPlantAttrs(r);

        r.add(n("product-generation", null, "Product Generation", "node_generation",
                "Creates 200 Product nodes with 7 attributes sampled at creation; material_dependency is a placeholder overwritten after topology construction.",
                null, Map.of("num_products", "network.products"), Map.of("network.products", "200"),
                List.of(), List.of(),
                "src/scm_dataset/generator/products.py", "generate_products", true, null));
        addProductAttrs(r);

        r.add(n("procurement-generation", null, "Procurement Order Generation", "node_generation",
                "Creates 2000 Procurement order nodes, each sampled over REAL existing supplier→material→plant edges (not independent of topology).",
                null, Map.of("num_orders", "network.procurement_orders"), Map.of("network.procurement_orders", "2000"),
                List.of("supplier-material-edges", "material-plant-edges"), List.of(),
                "src/scm_dataset/generator/procurement.py", "generate_procurement_orders", true, null));
        addProcurementAttrs(r);

        // ===================== B. EDGE / RELATIONSHIP GENERATION =====================

        r.add(n("edge-generation", null, "Relationship and Edge Generation", "relationship_generation",
                "Assigns every cross-entity relationship (supplier→material, material→plant, plant→product, product→region) using a mix of random sourcing decisions and preferential attachment.",
                null, Map.of(), Map.of(), List.of(), List.of(),
                "src/scm_dataset/generator/topology.py", "generate_graph", false, null));

        r.add(n("edge-single-multi-decision", "edge-generation", "Single- vs. Multi-Source Decision", "relationship_generation",
                "For each material, a Bernoulli draw decides whether it is single-sourced or multi-sourced.",
                "single-sourced with probability p_single_source_material, else multi-sourced",
                Map.of("p_single_source_material", "topology.p_single_source_material"),
                Map.of("topology.p_single_source_material", "0.3"),
                List.of("material-generation"),
                List.of("material_0: draw 0.981 ≥ 0.3 → multi-source"),
                "src/scm_dataset/generator/topology.py", "_assign_supplier_material_edges", true, null));

        r.add(n("edge-supplier-count", "edge-generation", "Supplier Count Selection (k)", "relationship_generation",
                "If multi-sourced, how many suppliers (k) a material gets is drawn uniformly from a configured range.",
                "k ~ Integer(multi_source_min, multi_source_max)",
                Map.of("multi_source_min", "topology.multi_source_min", "multi_source_max", "topology.multi_source_max"),
                Map.of("topology.multi_source_min", "2", "topology.multi_source_max", "5"),
                List.of("edge-single-multi-decision"),
                List.of("material_0: k=4", "material_1: k=1 (single-source draw)", "material_2: k=5"),
                "src/scm_dataset/generator/topology.py", "_assign_supplier_material_edges", true, null));

        r.add(n("edge-candidate-pool", "edge-generation", "Candidate Pool Selection", "relationship_generation",
                "A second Bernoulli draw decides whether candidate suppliers are restricted to the material's own industry, or drawn from the full supplier pool.",
                "same-industry pool with probability same_industry_bias, else all suppliers",
                Map.of("same_industry_bias", "topology.same_industry_bias"),
                Map.of("topology.same_industry_bias", "0.8"),
                List.of("edge-supplier-count"),
                List.of("material_0: draw 0.632 < 0.8 → restricted to 55 'machinery' suppliers"),
                "src/scm_dataset/generator/topology.py", "_assign_supplier_material_edges", true, null));

        r.add(n("edge-preferential-attachment", "edge-generation", "Preferential Attachment Selection", "relationship_generation",
                "Within the candidate pool, which k suppliers are actually picked is weighted by how often each supplier has already been picked for earlier materials — a 'rich get richer' hub effect, using one shared usage counter across the whole generation run.",
                "P(pick i) ∝ (usage_i + 1)",
                Map.of(), Map.of(), List.of("edge-candidate-pool"),
                List.of("material_0 (k=4): supplier_48, 55, 139, 226",
                        "material_1 (k=1): supplier_204", "material_2 (k=5): supplier_179, 219, 114, 117, 3",
                        "After 10 materials, suppliers 204/3/294/45 each already picked twice → 3x the lottery weight of an unused supplier for every subsequent material",
                        "measured topology_report.json: gini=0.301, top_decile_share=0.243 (seed43)"),
                "src/scm_dataset/generator/topology.py", "_assign_supplier_material_edges", false, null));

        r.add(n("material-plant-edges", "edge-generation", "Material → Plant BOM Assignment", "relationship_generation",
                "Each plant's bill-of-materials is built with the same preferential-attachment usage counter, plus a static multiplicative bias toward more-critical materials.",
                "weight = (usage + 1) × (criticality + 0.1)",
                Map.of("materials_per_plant_min", "topology.materials_per_plant_min", "materials_per_plant_max", "topology.materials_per_plant_max"),
                Map.of("topology.materials_per_plant_min", "5", "topology.materials_per_plant_max", "20"),
                List.of("material-generation", "plant-generation", "edge-preferential-attachment"),
                List.of("distinct from the supplier-material mechanism: adds a criticality-based static weight on top of usage"),
                "src/scm_dataset/generator/topology.py", "_assign_material_plant_edges", true, null));

        r.add(n("orphan-material-repair", "edge-generation", "Orphan Material Repair", "relationship_generation",
                "After the normal BOM-size sampling, any material left with zero plant connections is force-connected to at least one plant, so every material has a real downstream consumer.",
                null, Map.of(), Map.of(), List.of("material-plant-edges"),
                List.of("seed43 topology_report.json: materials_with_no_supplier=0, materials_with_no_plant=0 — repair step verified working"),
                "src/scm_dataset/generator/topology.py", "_repair_orphan_materials", false, null));

        r.add(n("plant-product-edges", "edge-generation", "Plant → Product Assignment", "relationship_generation",
                "Assigns which plants produce each product.",
                null, Map.of(), Map.of(), List.of("plant-generation", "product-generation"), List.of(),
                "src/scm_dataset/generator/topology.py", "_assign_plant_product_edges", false, null));

        r.add(n("product-region-edges", "edge-generation", "Product → Region Market Assignment", "relationship_generation",
                "Assigns each product's market region, biased toward the producing plant's own region.",
                null, Map.of("home_region_bias", "topology.home_region_bias"),
                Map.of("topology.home_region_bias", "0.7"),
                List.of("plant-product-edges", "region-generation"), List.of(),
                "src/scm_dataset/generator/topology.py", "_assign_product_region_edges", true, null));

        // ===================== C. RISK AND DISRUPTION EVENTS =====================

        r.add(n("events-root", null, "Risk and Disruption Events", "risk_and_disruption",
                "5 event types, each firing independently per simulated week when events.enabled=true, with per-type channel weighting applied through one shared severity/intensity/recovery model.",
                null, Map.of("enabled", "events.enabled"), Map.of("events.enabled", "false"),
                List.of(), List.of(), "src/scm_dataset/events/generate.py", "maybe_generate_events", true, null));

        r.add(n("severity-intensity-mapping", "events-root", "Severity → Base Intensity Mapping", "risk_and_disruption",
                "Every event's integer severity (1-5) maps to a fixed base intensity used by the capacity/lead-time formulas.",
                null, Map.of(), Map.of(), List.of(),
                List.of("severity 1→0.15, 2→0.35, 3→0.55, 4→0.75, 5→0.95"),
                "src/scm_dataset/events/base.py", "SEVERITY_INTENSITY", false, null));

        r.add(n("supplier-failure-event", "events-root", "Supplier Failure", "risk_and_disruption",
                "Targets 1 random supplier. Capacity reduction is the dominant channel (this is a failure of the supplier itself).",
                "capacity_weight=×1.0 (dominant), lead_time_weight=×0.5, duration~Gamma(2, 1.5×severity)",
                Map.of("probability", "events.supplier_failure.probability"),
                Map.of("events.supplier_failure.probability", "0.02"),
                List.of("supplier-generation", "severity-intensity-mapping"), List.of(),
                "src/scm_dataset/events/supplier_failure.py", "create_event", true, null));

        r.add(n("natural-disaster-event", "events-root", "Natural Disaster", "risk_and_disruption",
                "Targets 1 region, affecting both suppliers AND plants in it (the only event type that hits plants directly). Capacity reduction dominant.",
                "capacity_weight=×1.0 (dominant), lead_time_weight=×0.7, duration~Gamma(2.5, 2×severity)",
                Map.of("probability", "events.natural_disaster.probability"),
                Map.of("events.natural_disaster.probability", "0.01"),
                List.of("region-generation", "supplier-generation", "plant-generation", "severity-intensity-mapping"),
                List.of(), "src/scm_dataset/events/natural_disaster.py", "create_event", true, null));

        r.add(n("geopolitical-event", "events-root", "Geopolitical Event", "risk_and_disruption",
                "Targets 1 region's suppliers only. Lead-time increase dominant (trade friction/customs delay, not a capacity hit), with a slower recovery profile.",
                "capacity_weight=×0.6 (small), lead_time_weight=×1.0 (dominant), duration~Gamma(2.5, 2×severity), slow recovery",
                Map.of("probability", "events.geopolitical.probability"),
                Map.of("events.geopolitical.probability", "0.005"),
                List.of("region-generation", "supplier-generation", "severity-intensity-mapping"), List.of(),
                "src/scm_dataset/events/geopolitical.py", "create_event", true, null));

        r.add(n("cyberattack-event", "events-root", "Cyberattack", "risk_and_disruption",
                "Targets 1-2 suppliers directly. Fast recovery relative to other event types.",
                "capacity_weight=×0.5, lead_time_weight=×0.6, duration~Gamma(1.5, 1×severity), fast recovery",
                Map.of("probability", "events.cyberattack.probability"),
                Map.of("events.cyberattack.probability", "0.01"),
                List.of("supplier-generation", "severity-intensity-mapping"), List.of(),
                "src/scm_dataset/events/cyberattack.py", "create_event", true, null));

        r.add(n("logistics-event", "events-root", "Logistics Disruption", "risk_and_disruption",
                "Targets 1 region's suppliers only. Lead-time increase strongly dominant; capacity effect is tiny (this is a shipping/transit delay, not a production hit).",
                "capacity_weight=×0.15 (tiny), lead_time_weight=×1.0 (dominant), duration~Gamma(2, 1.5×severity)",
                Map.of("probability", "events.logistics.probability"),
                Map.of("events.logistics.probability", "0.015"),
                List.of("region-generation", "supplier-generation", "severity-intensity-mapping"),
                List.of("Traced example event_0 (seed43 black_swan, severity 2, start_time=11): capacity_reduction_fraction=0.0552, lead_time_increase_fraction=0.3452, recovery_delay=0, recovery_periods=3"),
                "src/scm_dataset/events/logistics.py", "create_event", true, null));

        r.add(n("recovery-decay-model", "events-root", "Recovery and Decay Behavior", "risk_and_disruption",
                "Shared formula every event type uses: full intensity (1.0) for `duration` weeks, held through `recovery_delay`, then a linear ramp down to 0 over `recovery_periods` weeks. Converts into capacity/lead-time multipliers applied each week an event is active.",
                "event_intensity(t): 1.0 while t<duration+recovery_delay, then linear ramp to 0 over recovery_periods; capacity_multiplier(t)=1−capacity_reduction_fraction×intensity(t); lead_time_multiplier(t)=1+lead_time_increase_fraction×intensity(t)",
                Map.of(), Map.of(), List.of("severity-intensity-mapping"),
                List.of("Traced event_0 (start=11, duration=2, recovery_delay=0, recovery_periods=3): week10 ×1.000/×1.000, week11-13 ×0.945/×1.345 (full intensity), week14 ×0.963/×1.230, week15 ×0.982/×1.115, week16 ×1.000/×1.000 (fully recovered)"),
                "src/scm_dataset/events/base.py", "event_intensity / capacity_multiplier / lead_time_multiplier", false,
                "With recovery_delay=0 the acute window is effectively duration+1 weeks: the first recovery week still shows intensity 1.0 before the ramp-down begins (confirmed in the traced example, not a bug)."));

        // ===================== D. SIMULATION RULES =====================

        r.add(n("simulation-root", null, "Weekly Operations Simulation", "temporal_behavior",
                "Runs the real supply-chain operational simulation over horizon_periods weekly periods, in a fixed 7-step sequence per week.",
                null, Map.of("horizon_periods", "simulation.horizon_periods"), Map.of("simulation.horizon_periods", "104"),
                List.of("events-root"), List.of(),
                "src/scm_dataset/simulation/engine.py", "run_simulation", true, null));

        String[][] steps = {
                {"sim-step-1", "1. Check for New Disruption Events", "Each week, checks whether any new event fires this period (see event-orchestration)."},
                {"sim-step-2", "2. Record Scheduled Demand", "This week's demand is recorded as already pre-scheduled — it is not re-rolled at this step."},
                {"sim-step-3", "3. Apply Arriving Deliveries", "Any delivery scheduled to arrive this week is added to inventory BEFORE production runs."},
                {"sim-step-4", "4. Calculate Plant Production", "Each plant produces, bounded by min(capacity, every required material's inventory/requirement ratio, demand+backlog) — see sim-production-constraint."},
                {"sim-step-5", "5. Consume Materials", "Materials actually used in this week's production are deducted from inventory."},
                {"sim-step-6", "6. Update Backlog", "backlog = max(0, backlog + demand − produced)."},
                {"sim-step-7", "7. Reorder Check and Supplier Fulfillment", "Checks reorder thresholds and places orders (order-up-to policy); suppliers fulfill proportionally if demand exceeds their capacity; delivery is scheduled after lead_time plus a reliability-linked slip."},
        };
        for (String[] s : steps) {
            r.add(n(s[0], "simulation-root", s[1], "temporal_behavior", s[2], null, Map.of(), Map.of(),
                    List.of(), List.of(), "src/scm_dataset/simulation/engine.py", "run_simulation", false, null));
        }

        r.add(n("sim-production-constraint", "simulation-root", "Production Constraint (Minimum Material Ratio)", "temporal_behavior",
                "A plant's production is bounded by the SINGLE scarcest material it needs — one exhausted input halts output for every product that plant makes, regardless of how well-stocked everything else is.",
                "production = min(capacity, min over all required materials of inventory/requirement, demand+backlog)",
                Map.of(), Map.of(), List.of("sim-step-4"),
                List.of("Traced cascade (seed43-style trace): material_60 hit inventory=0.0 at plant_0 in week 6 → plant_0 production crashed to 0.0 that week even though material_24 (same plant) still had 8568.05 units in stock",
                        "product_2 (made at plant_0) demand/production/backlog weeks 0-8: see Simulation Explorer for the full traced table"),
                "src/scm_dataset/simulation/engine.py", "compute_plant_production", false, null));

        // ===================== E. GROUND-TRUTH LABELS =====================

        r.add(n("labels-root", null, "Ground-Truth Label Generation", "label_generation",
                "Labels are a deterministic read-out of what the simulation actually produced, compared against a reference or threshold — never copied from static input risk/criticality attributes, so a model cannot read a label off an input feature.",
                null, Map.of(), Map.of(), List.of("simulation-root"), List.of(),
                "src/scm_dataset/labels/risk_labels.py", "compute_supplier_labels / compute_material_labels / compute_plant_labels / compute_product_labels / compute_event_impact_labels",
                false, null));

        r.add(n("label-supplier-disrupted", "labels-root", "supplier_disrupted", "label_generation",
                "Binary, per-period. Pure event-window membership lookup, no simulation consequence needed.",
                "1 iff an active event's affected_suppliers list includes this supplier this week, else 0",
                Map.of(), Map.of(), List.of("events-root"),
                List.of("supplier_19 (seed43 black_swan, event_0 active weeks 11-15): flag is 0,0,1,1,1,1,1,0 for weeks 9-16 — turns on exactly at event start, off exactly at end of active window"),
                "src/scm_dataset/labels/risk_labels.py", "compute_supplier_labels", false, null));

        r.add(n("label-supplier-risk-score", "labels-root", "supplier_risk_score", "label_generation",
                "Continuous, per-period, only defined for weeks with an order placed.",
                "1 − quantity_fulfilled / quantity_ordered (None if no order that week)",
                Map.of(), Map.of(), List.of("sim-step-7"), List.of(),
                "src/scm_dataset/labels/risk_labels.py", "compute_supplier_labels", false, null));

        r.add(n("label-material-shortage", "labels-root", "material_shortage", "label_generation",
                "Binary, per-period, compares inventory to a derived (plant, material) reorder threshold.",
                "1 iff inventory < reorder_threshold, else 0",
                Map.of(), Map.of(), List.of("sim-step-6"),
                List.of("material_60 at plant_0, weeks 4-7: shortage=1,1,1,1"),
                "src/scm_dataset/labels/risk_labels.py", "compute_material_labels", false, null));

        r.add(n("label-material-risk-score", "labels-root", "material_risk_score", "label_generation",
                "Continuous counterpart of material_shortage.",
                "clip(1 − inventory/threshold, 0, 1)",
                Map.of(), Map.of(), List.of("label-material-shortage"),
                List.of("material_60 at plant_0, weeks 4-7: 0.408, 0.9999, 1.0000, 0.516 — hits exactly 1.0 at week 6 (fully depleted), the same week plant_0's production crashed"),
                "src/scm_dataset/labels/risk_labels.py", "compute_material_labels", false, null));

        r.add(n("label-plant-disruption", "labels-root", "plant_disruption", "label_generation",
                "Binary, per-period. A deliberate threshold judgment call, not a continuous readout: real production loss below 10% does NOT count as 'disrupted'.",
                "1 iff production_loss_fraction > PLANT_DISRUPTION_THRESHOLD (0.1), else 0",
                Map.of("PLANT_DISRUPTION_THRESHOLD", "0.1"), Map.of(), List.of("sim-production-constraint"),
                List.of("plant_0 weeks 5-7: loss_fraction=0.0928→disrupted=0 (below threshold, even though real loss of 122 units occurred); week6 loss_fraction≈0.99999→disrupted=1; week7 loss_fraction=0.0→disrupted=0"),
                "src/scm_dataset/labels/risk_labels.py", "compute_plant_labels", false,
                "Hardcoded threshold constant, not a configurable parameter in GeneratorConfig — confirmed by its ALL_CAPS naming in source."));

        r.add(n("label-product-shortage", "labels-root", "product_shortage / revenue_impact", "label_generation",
                "product_shortage is binary; revenue_impact is its continuous, priced counterpart.",
                "product_shortage = 1 iff (demand − production) > 0; revenue_impact = (demand − production) × revenue_per_unit",
                Map.of(), Map.of(), List.of("sim-production-constraint"),
                List.of("product_2, weeks 5-7 (cascading from the material_60 shortage at plant_0): shortage=1 ($1,094 impact), shortage=1 ($23,537 impact, 20x bigger — the week plant_0 was fully disrupted), shortage=0 ($0)"),
                "src/scm_dataset/labels/risk_labels.py", "compute_product_labels", false, null));

        r.add(n("label-event-impact", "labels-root", "event_impact", "label_generation",
                "The one label that is NOT per-period: computed once per event, over its full active window and downstream reach.",
                "cascade_severity = mean plant-level loss fraction across all plants reachable from the event; total_affected_nodes = count across suppliers→materials→plants→products; time_to_impact = weeks until a purely-downstream plant first shows disruption; recovery_time = last week any affected plant/product still shows disruption",
                Map.of(), Map.of(), List.of("events-root", "label-plant-disruption", "label-product-shortage"),
                List.of(), "src/scm_dataset/labels/risk_labels.py", "compute_event_impact_labels", false,
                "Documented limitation (disclosed in source/walkthrough, not hidden): no counterfactual re-simulation isolates one event's effect from concurrent events or ordinary demand noise — this is an acknowledged approximation, not an exact causal measurement."));

        // ===================== F. DATASET VALIDATION =====================

        r.add(n("validation-root", null, "Dataset Validation", "validation",
                "A separate, read-only diagnostic script run manually against an already-finished dataset (not part of the generation pipeline itself). Writes 4 independent JSON reports.",
                null, Map.of(), Map.of(), List.of(), List.of(),
                "scripts/validate_dataset.py", "main", false, null));

        r.add(n("validation-constraints", "validation-root", "Constraints Report", "validation",
                "\"Did the physics hold?\" — re-checks the exported CSVs directly for impossible states.",
                null, Map.of(), Map.of(), List.of(), List.of(),
                "src/scm_dataset/validation/constraints.py", "run_constraint_checks", false, null));
        r.add(n("validation-constraints-negative-inventory", "validation-constraints", "negative_inventory", "validation",
                "Flags any inventory value below zero.",
                "any row where inventory < 0", Map.of(), Map.of(), List.of(),
                List.of("seed43: [] — 0 violations", "a violation would read: \"plant_12/material_7 at t=44: inventory=-3.2000 < 0\""),
                "src/scm_dataset/validation/constraints.py", "check_negative_inventory", false, null));
        r.add(n("validation-constraints-production-capacity", "validation-constraints", "production_within_capacity", "validation",
                "Flags any plant whose weekly production total exceeds its stated production_capacity.",
                null, Map.of(), Map.of(), List.of(), List.of("seed43: [] — 0 violations"),
                "src/scm_dataset/validation/constraints.py", "check_production_within_capacity", false, null));
        r.add(n("validation-constraints-deliveries", "validation-constraints", "deliveries_follow_orders", "validation",
                "Flags any delivery record with no matching earlier procurement order.",
                null, Map.of(), Map.of(), List.of(), List.of("seed43: [] — 0 violations"),
                "src/scm_dataset/validation/constraints.py", "check_deliveries_follow_orders", false, null));
        r.add(n("validation-constraints-events", "validation-constraints", "event_references_valid", "validation",
                "Flags any event naming a supplier/plant/region ID that doesn't exist in the graph.",
                null, Map.of(), Map.of(), List.of(), List.of("seed43: [] — 0 violations"),
                "src/scm_dataset/validation/constraints.py", "check_event_references", false, null));

        r.add(n("validation-topology", "validation-root", "Topology Report", "validation",
                "\"Does the graph's shape look designed, not random?\" — the formal version of the preferential-attachment hub effect.",
                null, Map.of(), Map.of(), List.of("edge-preferential-attachment"), List.of(),
                "src/scm_dataset/validation/topology.py", "build_topology_report", false, null));
        r.add(n("validation-topology-gini", "validation-topology", "gini (supplier concentration)", "validation",
                "0 = every supplier used equally, 1 = one supplier gets everything.",
                null, Map.of(), Map.of(), List.of(), List.of("seed43: 0.301"),
                "src/scm_dataset/validation/topology.py", "compute_supplier_concentration", false, null));
        r.add(n("validation-topology-top-decile", "validation-topology", "top_decile_share", "validation",
                "Share of all supplier-material edges held by the top 10% most-used suppliers.",
                null, Map.of(), Map.of(), List.of(), List.of("seed43: 0.243 (top 10% hold 24.3% of edges)"),
                "src/scm_dataset/validation/topology.py", "compute_supplier_concentration", false, null));
        r.add(n("validation-topology-multi-source-rate", "validation-topology", "multi_source_rate", "validation",
                "Fraction of materials that ended up multi-sourced; sanity-checks against the configured p_single_source_material.",
                null, Map.of(), Map.of(), List.of("edge-single-multi-decision"),
                List.of("seed43: 0.68 — consistent with p_single_source_material=0.3"),
                "src/scm_dataset/validation/topology.py", "compute_multi_source_rate", false, null));
        r.add(n("validation-topology-orphans", "validation-topology", "materials_with_no_supplier / no_plant", "validation",
                "Confirms the orphan-repair step actually worked.",
                null, Map.of(), Map.of(), List.of("orphan-material-repair"), List.of("seed43: 0 / 0"),
                "src/scm_dataset/validation/topology.py", "compute_connectivity_stats", false, null));
        r.add(n("validation-topology-connectivity", "validation-topology", "largest_component_fraction", "validation",
                "Fraction of the graph in a single connected component.",
                null, Map.of(), Map.of(), List.of(), List.of("seed43: 1.0 — whole graph is one connected piece"),
                "src/scm_dataset/validation/topology.py", "compute_graph_connectivity", false, null));
        r.add(n("validation-topology-nist", "validation-topology", "nist_comparison", "validation",
                "Compares the synthetic multi-source rate against a tiny real NIST structural sample — explicitly flagged as illustrative only.",
                null, Map.of(), Map.of(), List.of(), List.of("seed43: difference=0.476 (synthetic 0.68 vs. NIST's 0.20 on a 56-row sample)"),
                "src/scm_dataset/validation/topology.py", "compare_topology_to_nist", false,
                "Source docstring/walkthrough both explicitly caveat this as \"illustrative only, not statistically powered\" given the tiny real sample size."));

        r.add(n("validation-statistical", "validation-root", "Statistical Report", "validation",
                "\"Does the one real-calibrated attribute actually look real?\" — compares region risk only, the sole field with both a real source (WGI/INFORM) and a synthetic generator.",
                "KS statistic and Wasserstein distance between real_mean and synthetic_mean per risk dimension",
                Map.of(), Map.of(), List.of("region-generation"),
                List.of("example: geopolitical_risk real_mean=0.512, synthetic_mean=0.437, KS=0.309, Wasserstein=0.094 — a large gap is EXPECTED for default Mode A (uncalibrated), not a failure; it's the documented reason the real-calibrated Mode B (real_data.use_real_region_calibration=true) exists"),
                "src/scm_dataset/validation/statistical.py", "build_statistical_report", false, null));

        r.add(n("validation-events", "validation-root", "Event Validation Report", "validation",
                "\"Does the event engine behave sensibly, in general?\" — generates 100 fresh synthetic test events on the fly; does NOT read this dataset's own recorded events.",
                null, Map.of(), Map.of(), List.of("events-root"), List.of(),
                "src/scm_dataset/validation/report.py", "build_event_validation_report", false,
                "Important distinction: this report validates the event-generation ENGINE in general (fresh synthetic draws), not whether THIS dataset's events.csv rows are individually correct."));
        r.add(n("validation-events-severity-monotonicity", "validation-events", "severity_monotonicity", "validation",
                "Checks that mean capacity reduction increases with severity, over 100 fresh draws per severity level.",
                null, Map.of(), Map.of(), List.of("severity-intensity-mapping"),
                List.of("seed43: severity 1 mean=0.152 vs. severity 5 mean=0.945 — clearly monotonic"),
                "src/scm_dataset/validation/report.py", "validate_severity_monotonicity", false, null));
        r.add(n("validation-events-geographic-isolation", "validation-events", "geographic_isolation", "validation",
                "Checks that a Natural Disaster's affected entities actually sit in its targeted region, over 50 draws.",
                null, Map.of(), Map.of(), List.of("natural-disaster-event"),
                List.of("seed43: 0 violations"),
                "src/scm_dataset/validation/report.py", "validate_geographic_isolation", false, null));
        r.add(n("validation-events-single-source-concentration", "validation-events", "single_source_concentration", "validation",
                "For every material with exactly 1 supplier, checks that concentration is exactly 1.0.",
                null, Map.of(), Map.of(), List.of("material-generation"),
                List.of("seed43: 32 single-source materials, 0 violations"),
                "src/scm_dataset/validation/report.py", "validate_single_source_concentration", false, null));

        return List.copyOf(r);
    }

    private static void addSupplierAttrs(List<RuleNode> r) {
        Object[][] a = {
            {"supplier-region", "region", "Uniform{0..19}", "independent", "idx 19 → region_19"},
            {"supplier-industry", "industry", "Uniform{7 industries}", "independent", "idx 4 → machinery"},
            {"supplier-tier", "tier", "Integer(1,4)", "independent", "2"},
            {"supplier-latent-health", "latent_health", "clip(Normal(0.6, 0.15), 0, 1)", "independent", "0.6953"},
            {"supplier-financial-health", "financial_health", "Beta(mean=latent_health + Normal(0,0.05))", "depends on latent_health", "mean 0.684 → 0.4790"},
            {"supplier-reliability-pre", "reliability (pre-penalty)", "Beta, same formula shape, fresh noise", "depends on latent_health", "mean 0.795 → 0.7050"},
            {"supplier-quality-score", "quality_score", "Beta, same formula shape, fresh noise", "depends on latent_health", "mean 0.675 → 0.4704"},
            {"supplier-capacity", "capacity", "Lognormal(ln(1000) − 0.3×(tier−1), 0.5)", "depends on tier", "tier=2 → 684.33"},
            {"supplier-capacity-utilization", "capacity_utilization", "Beta(mean=0.55)", "independent", "0.4844"},
            {"supplier-reliability-final", "reliability (final)", "reliability − 0.15×max(0, utilization−0.8)", "depends on reliability-pre, capacity_utilization", "util=0.484<0.8 → penalty=0 → unchanged 0.7050"},
            {"supplier-lead-time-mean", "lead_time_mean", "Gamma(shape=4, scale=2.5)", "independent", "10.577"},
            {"supplier-lead-time-variability", "lead_time_variability", "lead_time_mean × Uniform(0.1,0.4)", "depends on lead_time_mean", "×0.331 → 3.497"},
            {"supplier-inventory-buffer", "inventory_buffer", "Gamma(shape=2, scale=capacity×0.05)", "depends on capacity", "112.39"},
            {"supplier-substitution-availability", "substitution_availability", "Beta(mean=0.5)", "independent", "0.4285"},
            {"supplier-geo-exposure", "geopolitical_exposure", "clip(region.geopolitical_risk + Normal(0,0.05))", "depends on region", "0.4835 − 0.041 → 0.4424"},
            {"supplier-disaster-exposure", "disaster_exposure", "clip(region.natural_disaster_risk + Normal(0,0.05))", "depends on region", "0.4357 + 0.042 → 0.4776"},
            {"supplier-cyber-exposure", "cyber_exposure", "clip(region.cyber_risk + Normal(0,0.05))", "depends on region", "0.3360 − 0.045 → 0.2909"},
            {"supplier-criticality", "criticality", "Beta(mean=0.4)", "independent", "0.5341"},
        };
        for (Object[] x : a) {
            r.add(n((String) x[0], "supplier-generation", (String) x[1], "node_generation",
                    (String) x[3] + " — " + x[1], (String) x[2], Map.of(), Map.of(),
                    ((String) x[3]).startsWith("depends") ? List.of("supplier-generation") : List.of(),
                    List.of("supplier_0 (seed42): " + x[4]),
                    "src/scm_dataset/generator/suppliers.py", "generate_suppliers", false, null));
        }
    }

    private static void addMaterialAttrs(List<RuleNode> r) {
        Object[][] a = {
            {"material-category", "material_category", "Uniform{7 categories}", "independent", "idx 4 → machinery"},
            {"material-criticality", "criticality", "Beta(2.5, 3.0)", "independent", "0.4287"},
            {"material-substitutability", "substitutability", "Beta(2,2) × (1 − 0.5×criticality)", "depends on criticality", "raw 0.3524 × 0.7857 → 0.2769"},
            {"material-demand", "demand", "Lognormal(ln 200, 0.6)", "independent", "89.03"},
            {"material-unit-cost", "unit_cost", "Lognormal(ln 20, 0.8)", "independent", "14.30"},
            {"material-safety-stock", "safety_stock", "demand × Uniform(0.1,0.3)", "depends on demand", "89.03 × 0.2263 → 20.15"},
            {"material-inventory-level", "inventory_level", "safety_stock × Uniform(1.0,2.5)", "depends on safety_stock", "20.15 × 1.2131 → 24.44"},
            {"material-required-qty", "required_quantity_per_product", "Gamma(2, 1.5)", "independent", "5.21"},
            {"material-procurement-type", "procurement_type", "Uniform{MTS, OTS, None}", "independent", "idx 0 → MTS"},
            {"material-supplier-count", "supplier_count", "counted from real graph edges AFTER topology (not random)", "depends on edge-preferential-attachment", "4"},
            {"material-concentration", "concentration", "1 / supplier_count (not random)", "depends on material-supplier-count", "0.25"},
        };
        for (Object[] x : a) {
            r.add(n((String) x[0], "material-generation", (String) x[1], "node_generation",
                    (String) x[3] + " — " + x[1], (String) x[2], Map.of(), Map.of(),
                    ((String) x[3]).startsWith("depends") ? List.of("material-generation") : List.of(),
                    List.of("material_0 (seed42): " + x[4]
                            + (((String) x[0]).equals("material-criticality-substitutability-check") ? "" : "")),
                    "src/scm_dataset/generator/materials.py", "generate_materials", false, null));
        }
        r.add(n("material-criticality-substitutability-check", "material-generation",
                "Criticality ↔ Substitutability Anti-Correlation", "node_generation",
                "Aggregate check over all 100 materials: more-critical materials tend to have LESS substitutability — by design, not guaranteed per-pair (noise can make 2 individual materials look non-monotonic).",
                "overall correlation ≈ −0.26",
                Map.of(), Map.of(), List.of("material-substitutability"),
                List.of("Least-critical 5 materials: avg substitutability=0.437 (avg criticality 0.118)",
                        "Most-critical 5 materials: avg substitutability=0.245 (avg criticality 0.854)"),
                "src/scm_dataset/generator/materials.py", "generate_materials", false,
                "Walkthrough-only aggregate analysis, not a stored per-material field."));
    }

    private static void addPlantAttrs(List<RuleNode> r) {
        Object[][] a = {
            {"plant-region", "region", "Uniform{0..19}", "independent", "idx 17 → region_17 (infra_risk=0.2554)"},
            {"plant-production-capacity", "production_capacity", "Lognormal(ln 2000, 0.5)", "independent", "1348.52"},
            {"plant-utilization", "utilization", "Beta(5,3)", "independent", "0.6225"},
            {"plant-operating-cost", "operating_cost", "production_capacity × Uniform(2,6)", "depends on production_capacity", "×2.753 → 3712.10"},
            {"plant-inventory-capacity", "inventory_capacity", "production_capacity × Uniform(0.5,1.5)", "depends on production_capacity", "×1.278 → 1723.24"},
            {"plant-resilience-score", "resilience_score", "Beta(4,2) − 0.3×region.infrastructure_risk", "depends on region", "0.2943 − 0.0766 → 0.2176"},
            {"plant-downtime-cost", "downtime_cost", "operating_cost × Uniform(0.5,2)", "depends on operating_cost", "×0.894 → 3316.72"},
            {"plant-recovery-rate", "recovery_rate", "Uniform(0.05,0.3)", "independent", "0.1565"},
        };
        for (Object[] x : a) {
            r.add(n((String) x[0], "plant-generation", (String) x[1], "node_generation",
                    (String) x[3] + " — " + x[1], (String) x[2], Map.of(), Map.of(),
                    ((String) x[3]).startsWith("depends") ? List.of("plant-generation") : List.of(),
                    List.of("plant_0 (seed42): " + x[4]),
                    "src/scm_dataset/generator/plants.py", "generate_plants", false, null));
        }
    }

    private static void addProductAttrs(List<RuleNode> r) {
        Object[][] a = {
            {"product-category", "category", "Uniform{6 categories}", "independent", "idx 5 → software"},
            {"product-demand", "demand", "Lognormal(ln 150, 0.7)", "independent", "114.50"},
            {"product-revenue-per-unit", "revenue_per_unit", "Lognormal(ln 50, 0.9)", "independent", "191.45"},
            {"product-margin", "margin", "clip(Normal(0.25,0.15), −0.5, 0.9)", "independent", "0.0061"},
            {"product-criticality", "criticality", "Beta(2,3)", "independent", "0.1795"},
            {"product-substitution-score", "substitution_score", "Beta(2,2) — NOT linked to criticality (unlike materials)", "independent", "0.1861"},
            {"product-backlog", "backlog", "Gamma(1.5, scale=demand×0.05)", "depends on demand", "scale=5.725 → 3.829"},
            {"product-material-dependency", "material_dependency", "placeholder 0.5 at creation, overwritten after topology: clip(0.3×0.5 + 0.7×topology_signal)", "recalculated after topology construction", "topology_signal≈0.43 → final 0.45"},
        };
        for (Object[] x : a) {
            r.add(n((String) x[0], "product-generation", (String) x[1], "node_generation",
                    (String) x[3] + " — " + x[1], (String) x[2], Map.of(), Map.of(),
                    ((String) x[3]).toString().toLowerCase().contains("depends") || ((String) x[0]).equals("product-material-dependency")
                            ? List.of("product-generation", "edge-generation") : List.of(),
                    List.of("product_0 (seed42): " + x[4]),
                    "src/scm_dataset/generator/products.py", "generate_products", false, null));
        }
    }

    private static void addProcurementAttrs(List<RuleNode> r) {
        Object[][] a = {
            {"procurement-pair", "(supplier, material) pair", "Uniform over real existing edges that also connect onward to a plant", "depends on edge-generation", "(supplier_92, material_96) — one of 276 valid edges"},
            {"procurement-plant", "plant", "Uniform over that material's real connected plants", "depends on procurement-pair", "plant_38"},
            {"procurement-quantity", "order_quantity", "Gamma(2, scale=material.required_qty×10)", "depends on material", "77.42"},
            {"procurement-value", "order_value", "quantity × unit_cost × Uniform(0.9,1.1)", "depends on procurement-pair, procurement-quantity", "$4,321.47"},
            {"procurement-frequency", "order_frequency", "Gamma(2, 2)", "independent", "5.79"},
            {"procurement-promised-lead-time", "promised_lead_time", "supplier.lead_time_mean + Normal(0, variability×0.5)", "inherited from supplier", "10.72"},
            {"procurement-slip", "actual_lead_time (slip)", "expected_slip=(1−supplier.reliability)×promised×0.3; slip~Normal(expected_slip, variability×0.3)", "inherited from supplier", "slip 1.17 → actual 11.89"},
            {"procurement-urgency", "urgency", "clip(material.criticality + Normal(0,0.1))", "inherited from material", "0.1717"},
            {"procurement-priority", "priority", "clip(material.criticality + Normal(0,0.1)) — separate noise draw from urgency", "inherited from material", "0.3317"},
            {"procurement-contract-duration", "contract_duration", "Gamma(3, 90)", "independent", "223.40"},
        };
        for (Object[] x : a) {
            r.add(n((String) x[0], "procurement-generation", (String) x[1], "node_generation",
                    (String) x[3] + " — " + x[1], (String) x[2], Map.of(), Map.of(),
                    List.of("procurement-generation"),
                    List.of("procurement_0 (seed42): " + x[4]),
                    "src/scm_dataset/generator/procurement.py", "generate_procurement_orders", false, null));
        }
    }
}
