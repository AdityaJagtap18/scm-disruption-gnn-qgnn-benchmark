package com.scmplatform.app.explainability;

import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

/**
 * Real inventory of every dataset-generation and simulation rule found
 * during a source-code audit of `src/scm_dataset/generator/`,
 * `src/scm_dataset/events/` and `src/scm_dataset/simulation/`. Every
 * entry's file/function/description/parameters/defaults were read
 * directly from that code (dataclass defaults in
 * `generator/config.py`, docstrings in each rule's own module) -- none
 * are invented. This catalog is NOT regenerated at runtime and does not
 * track per-execution state; it documents what rules exist and how
 * they're configured. See `docs/platform-implementation/DATA_ENGINEER_EXPLAINABILITY.md`.
 */
@Component
public class GenerationRuleCatalog {

    private final List<GenerationRule> rules = List.of(
            new GenerationRule(
                    "region-generation", "Region generation", "topology",
                    "Creates Region nodes. Two modes: purely synthetic risk scores, or calibrated from real World Governance Indicators + INFORM Risk Index data when real_data.use_real_region_calibration is enabled.",
                    "src/scm_dataset/generator/regions.py", "generate_regions / _generate_synthetic_regions / _generate_calibrated_regions",
                    List.of("region nodes"),
                    Map.of("num_regions", "network.regions"),
                    Map.of("network.regions", "20", "real_data.use_real_region_calibration", "false"),
                    List.of()
            ),
            new GenerationRule(
                    "supplier-generation", "Supplier generation", "node_generation",
                    "Creates Supplier nodes, each assigned to a region.",
                    "src/scm_dataset/generator/suppliers.py", "generate_suppliers",
                    List.of("supplier nodes"),
                    Map.of("num_suppliers", "network.suppliers"),
                    Map.of("network.suppliers", "300"),
                    List.of("region-generation")
            ),
            new GenerationRule(
                    "material-generation", "Material generation", "node_generation",
                    "Creates Material nodes.",
                    "src/scm_dataset/generator/materials.py", "generate_materials",
                    List.of("material nodes"),
                    Map.of("num_materials", "network.materials"),
                    Map.of("network.materials", "100"),
                    List.of()
            ),
            new GenerationRule(
                    "plant-generation", "Plant generation", "node_generation",
                    "Creates Plant nodes, each assigned to a region.",
                    "src/scm_dataset/generator/plants.py", "generate_plants",
                    List.of("plant nodes"),
                    Map.of("num_plants", "network.plants"),
                    Map.of("network.plants", "50"),
                    List.of("region-generation")
            ),
            new GenerationRule(
                    "product-generation", "Product generation", "node_generation",
                    "Creates Product nodes.",
                    "src/scm_dataset/generator/products.py", "generate_products",
                    List.of("product nodes"),
                    Map.of("num_products", "network.products"),
                    Map.of("network.products", "200"),
                    List.of()
            ),
            new GenerationRule(
                    "procurement-generation", "Procurement order generation", "node_generation",
                    "Creates Procurement order nodes.",
                    "src/scm_dataset/generator/procurement.py", "generate_procurement_orders",
                    List.of("procurement nodes"),
                    Map.of("num_orders", "network.procurement_orders"),
                    Map.of("network.procurement_orders", "2000"),
                    List.of("supplier-generation", "material-generation")
            ),
            new GenerationRule(
                    "supplier-material-edges", "Supplier → Material sourcing assignment", "relationship_generation",
                    "Assigns which suppliers provide each material. A material is single-sourced with probability p_single_source_material, otherwise multi-sourced by a random count in [multi_source_min, multi_source_max]; supplier selection is biased toward suppliers in the same industry as the material.",
                    "src/scm_dataset/generator/topology.py", "_assign_supplier_material_edges",
                    List.of("supplier_material edges"),
                    Map.of("p_single_source_material", "topology.p_single_source_material", "multi_source_min", "topology.multi_source_min", "multi_source_max", "topology.multi_source_max", "same_industry_bias", "topology.same_industry_bias"),
                    Map.of("topology.p_single_source_material", "0.3", "topology.multi_source_min", "2", "topology.multi_source_max", "5", "topology.same_industry_bias", "0.8"),
                    List.of("supplier-generation", "material-generation")
            ),
            new GenerationRule(
                    "material-plant-edges", "Material → Plant BOM assignment", "relationship_generation",
                    "Assigns each plant a bill-of-materials: a random count of materials per plant in [materials_per_plant_min, materials_per_plant_max].",
                    "src/scm_dataset/generator/topology.py", "_assign_material_plant_edges",
                    List.of("material_plant edges"),
                    Map.of("materials_per_plant_min", "topology.materials_per_plant_min", "materials_per_plant_max", "topology.materials_per_plant_max"),
                    Map.of("topology.materials_per_plant_min", "5", "topology.materials_per_plant_max", "20"),
                    List.of("material-generation", "plant-generation")
            ),
            new GenerationRule(
                    "orphan-material-repair", "Orphan material repair", "validation",
                    "Connects any material left with no plant assignment after the normal BOM-size sampling, so every material has at least one real downstream consumer.",
                    "src/scm_dataset/generator/topology.py", "_repair_orphan_materials",
                    List.of("material_plant edges (repair)"),
                    Map.of(),
                    Map.of(),
                    List.of("material-plant-edges")
            ),
            new GenerationRule(
                    "plant-product-edges", "Plant → Product assignment", "relationship_generation",
                    "Assigns which plants produce each product.",
                    "src/scm_dataset/generator/topology.py", "_assign_plant_product_edges",
                    List.of("plant_product edges"),
                    Map.of(),
                    Map.of(),
                    List.of("plant-generation", "product-generation")
            ),
            new GenerationRule(
                    "product-region-edges", "Product → Region market assignment", "relationship_generation",
                    "Assigns each product's market region, biased toward the producing plant's own region.",
                    "src/scm_dataset/generator/topology.py", "_assign_product_region_edges",
                    List.of("product_region edges"),
                    Map.of("home_region_bias", "topology.home_region_bias"),
                    Map.of("topology.home_region_bias", "0.7"),
                    List.of("plant-product-edges", "region-generation")
            ),
            new GenerationRule(
                    "supplier-failure-event", "Supplier Failure event", "risk_and_disruption",
                    "Reduces one randomly-selected supplier's capacity and increases its lead time. Capacity reduction is the dominant effect channel for this event type (vs. lead-time dominance for Logistics/Geopolitical).",
                    "src/scm_dataset/events/supplier_failure.py", "create_event",
                    List.of("Event(event_type=SUPPLIER_FAILURE)"),
                    Map.of("probability", "events.supplier_failure.probability"),
                    Map.of("events.supplier_failure.probability", "0.02 (per period, when events.enabled=true)"),
                    List.of("supplier-generation")
            ),
            new GenerationRule(
                    "natural-disaster-event", "Natural Disaster event", "risk_and_disruption",
                    "Affects a severity-scaled fraction of suppliers/plants in one region.",
                    "src/scm_dataset/events/natural_disaster.py", "create_event",
                    List.of("Event(event_type=NATURAL_DISASTER)"),
                    Map.of("probability", "events.natural_disaster.probability"),
                    Map.of("events.natural_disaster.probability", "0.01"),
                    List.of("region-generation", "supplier-generation", "plant-generation")
            ),
            new GenerationRule(
                    "logistics-event", "Logistics disruption event", "risk_and_disruption",
                    "Region-wide event where lead-time increase dominates over capacity reduction.",
                    "src/scm_dataset/events/logistics.py", "create_event",
                    List.of("Event(event_type=LOGISTICS)"),
                    Map.of("probability", "events.logistics.probability"),
                    Map.of("events.logistics.probability", "0.015"),
                    List.of("region-generation")
            ),
            new GenerationRule(
                    "cyberattack-event", "Cyberattack event", "risk_and_disruption",
                    "Targets one or more suppliers directly.",
                    "src/scm_dataset/events/cyberattack.py", "create_event",
                    List.of("Event(event_type=CYBERATTACK)"),
                    Map.of("probability", "events.cyberattack.probability"),
                    Map.of("events.cyberattack.probability", "0.01"),
                    List.of("supplier-generation")
            ),
            new GenerationRule(
                    "geopolitical-event", "Geopolitical event", "risk_and_disruption",
                    "Region-wide event, lead-time-dominant like Logistics.",
                    "src/scm_dataset/events/geopolitical.py", "create_event",
                    List.of("Event(event_type=GEOPOLITICAL)"),
                    Map.of("probability", "events.geopolitical.probability"),
                    Map.of("events.geopolitical.probability", "0.005"),
                    List.of("region-generation")
            ),
            new GenerationRule(
                    "event-orchestration", "Event firing decision", "risk_and_disruption",
                    "Per simulated period, decides whether each event type fires (independent Bernoulli draw per type at its configured probability) and samples its severity from severity_weights (skewed toward low severity so severity-5 'Black Swan' events stay rare). Only runs when events.enabled is true (off for base.yaml/normal.yaml, on for black_swan.yaml).",
                    "src/scm_dataset/events/generate.py", "maybe_generate_events",
                    List.of("events/events.csv rows"),
                    Map.of("enabled", "events.enabled", "severity_weights", "events.severity_weights"),
                    Map.of("events.enabled", "false", "events.severity_weights", "[0.35, 0.30, 0.20, 0.10, 0.05]"),
                    List.of("supplier-failure-event", "natural-disaster-event", "logistics-event", "cyberattack-event", "geopolitical-event")
            ),
            new GenerationRule(
                    "event-impact-model", "Event impact over time (capacity/lead-time multipliers)", "risk_and_disruption",
                    "Shared formula every event type uses to convert its stored severity/duration/recovery fields into a real effect over time: event_intensity(t) is 1.0 for `duration` periods, held through `recovery_delay`, then ramps linearly to 0 over `recovery_periods`. capacity_multiplier(t) = 1 - capacity_reduction_fraction * event_intensity(t); lead_time_multiplier(t) = 1 + lead_time_increase_fraction * event_intensity(t). This is the real chain-of-effects formula from trigger to entity impact.",
                    "src/scm_dataset/events/base.py", "event_intensity / capacity_multiplier / lead_time_multiplier",
                    List.of("per-period capacity/lead-time effect on affected entities"),
                    Map.of(),
                    Map.of(),
                    List.of("event-orchestration")
            ),
            new GenerationRule(
                    "operations-simulation", "Weekly operations simulation", "temporal_behavior",
                    "Runs the real supply-chain operational simulation (demand, production, procurement, inventory, deliveries, backlog) over horizon_periods weekly periods, applying any active event's capacity/lead-time multipliers each period.",
                    "src/scm_dataset/simulation/engine.py", "run_simulation",
                    List.of("operations/*.csv rows"),
                    Map.of("horizon_periods", "simulation.horizon_periods", "demand_seasonal_amplitude", "simulation.demand_seasonal_amplitude"),
                    Map.of("simulation.horizon_periods", "104", "simulation.periods_per_year", "52", "simulation.demand_seasonal_amplitude", "0.3"),
                    List.of("event-orchestration")
            )
    );

    public List<GenerationRule> all() {
        return rules;
    }
}
