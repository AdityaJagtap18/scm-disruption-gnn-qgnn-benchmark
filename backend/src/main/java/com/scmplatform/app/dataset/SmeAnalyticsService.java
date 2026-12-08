package com.scmplatform.app.dataset;

import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Real, per-dataset-version aggregation for the Supply Chain SME
 * workspace's 6 "operations" pages (Supplier Intelligence, Network
 * Explorer, Inventory Intelligence, Plants & Logistics, Procurement
 * Intelligence) -- was a prototype-only, generic CSV-preview table
 * (`OperationsExplorerComponent`/`DatasetArtifactService.previewCsv`,
 * capped at 500 rows, not enough to aggregate across a dataset's real
 * ~300 suppliers x ~104 timesteps, or its tens of thousands of
 * operations rows).
 *
 * Reads the SAME real on-disk CSV artifacts (graph/nodes.csv,
 * labels/supplier_labels.csv, operations/*.csv) a generated dataset
 * version already has, in FULL (not through the 500-row preview cap --
 * this is a trusted, already-access-checked local read, same as
 * `DatasetArtifactService.listFiles`), and computes real aggregates:
 * mean/sum/rate statistics, never a prediction or a fabricated score.
 *
 * `graph/nodes.csv` is a real union-by-column-NAME table across all 6
 * node types (`schema/nodes.py`'s dataclasses each contribute their own
 * field names to the same header row, so a column like "criticality"
 * genuinely holds a Supplier's criticality on supplier rows and a
 * Product's criticality on product rows -- confirmed directly against
 * `schema/nodes.py`, not assumed from column position).
 */
@Service
public class SmeAnalyticsService {

    private final DatasetArtifactService datasetArtifactService;

    public SmeAnalyticsService(DatasetArtifactService datasetArtifactService) {
        this.datasetArtifactService = datasetArtifactService;
    }

    // ---- generic CSV reading -------------------------------------------------

    private record CsvTable(List<String> header, Map<String, Integer> index, List<String[]> rows) {
        String get(String[] row, String column) {
            Integer i = index.get(column);
            if (i == null || i >= row.length) return null;
            String v = row[i];
            return (v == null || v.isBlank()) ? null : v;
        }
        Double getDouble(String[] row, String column) {
            String v = get(row, column);
            return v == null ? null : Double.parseDouble(v);
        }
    }

    private CsvTable readCsv(Path root, String relativePath) {
        Path resolved = root.resolve(relativePath).normalize();
        if (!resolved.startsWith(root) || !Files.isRegularFile(resolved)) {
            return new CsvTable(List.of(), Map.of(), List.of());
        }
        try (BufferedReader reader = Files.newBufferedReader(resolved, StandardCharsets.UTF_8)) {
            String headerLine = reader.readLine();
            List<String> header = headerLine == null ? List.of() : List.of(headerLine.split(",", -1));
            Map<String, Integer> index = new HashMap<>();
            for (int i = 0; i < header.size(); i++) index.put(header.get(i), i);
            List<String[]> rows = new ArrayList<>();
            String line;
            while ((line = reader.readLine()) != null) {
                if (line.isBlank()) continue;
                rows.add(line.split(",", -1));
            }
            return new CsvTable(header, index, rows);
        } catch (IOException e) {
            throw new UncheckedIOException("Could not read " + relativePath, e);
        }
    }

    private List<String[]> nodesOfType(CsvTable nodes, String type) {
        return nodes.rows.stream().filter(r -> type.equals(nodes.get(r, "node_type"))).toList();
    }

    // ---- Control Tower --------------------------------------------------------

    public record RegionSummaryRow(
            String regionId, String countryOrRegion, Double geopoliticalRisk, Double naturalDisasterRisk,
            Double infrastructureRisk, Double tradeRisk, Double cyberRisk, Double transportReliability) {}

    public record RegionSummary(List<RegionSummaryRow> regions, boolean usesRealWorldCalibration) {}

    /** Real per-dataset region risk, read directly from THIS dataset's own
     * `graph/nodes.csv` region rows -- replaces a previous panel that
     * showed a real-but-UNCONNECTED external WGI/INFORM country table
     * (real numbers, for real countries, but not read by, or related to,
     * any region node in any dataset this platform has ever generated,
     * since `use_real_region_calibration` defaults to False and no
     * dataset here has it enabled -- confirmed directly against
     * `generator/config.py`, not assumed). `country_or_region` here is
     * this dataset's own real synthetic label (e.g. "stable_0",
     * "volatile_12"), never a real country name, unless that dataset was
     * genuinely generated with real-world calibration turned on -- in
     * which case `usesRealWorldCalibration` says so and the label really
     * is a real country/ISO3 code the generator substituted in. */
    public RegionSummary regionSummary(DatasetVersion dataset) {
        Path root = datasetArtifactService.requireStorageRoot(dataset);
        CsvTable nodes = readCsv(root, "graph/nodes.csv");

        List<RegionSummaryRow> regions = new ArrayList<>();
        boolean looksReal = false;
        for (String[] row : nodesOfType(nodes, "region")) {
            String countryOrRegion = nodes.get(row, "country_or_region");
            // The generator's only 3 synthetic archetypes (generator/regions.py
            // `_ARCHETYPES`): "stable"/"moderate"/"volatile", each suffixed
            // "_<index>" -- anything else is a real country/ISO3 label the
            // calibrated-region path substituted in (`_generate_calibrated_regions`).
            if (countryOrRegion != null && !countryOrRegion.matches("(?i)(stable|moderate|volatile)_\\d+")) {
                looksReal = true;
            }
            regions.add(new RegionSummaryRow(
                    nodes.get(row, "region_id"), countryOrRegion,
                    nodes.getDouble(row, "geopolitical_risk"), nodes.getDouble(row, "natural_disaster_risk"),
                    nodes.getDouble(row, "infrastructure_risk"), nodes.getDouble(row, "trade_risk"),
                    nodes.getDouble(row, "cyber_risk"), nodes.getDouble(row, "transport_reliability")));
        }
        return new RegionSummary(regions, looksReal);
    }

    // ---- Supplier Intelligence -----------------------------------------------

    public record SupplierSummaryRow(
            String supplierId, String regionId, Integer tier, String industry,
            Double capacity, Double capacityUtilization, Double reliability, Double financialHealth,
            Double leadTimeMean, Double qualityScore, Double criticality,
            Double geopoliticalExposure, Double disasterExposure, Double cyberExposure,
            Double realDisruptionRate, Double meanRealRiskScore, Integer timestepsObserved) {}

    public record SupplierSummary(List<SupplierSummaryRow> suppliers, boolean labelsAvailable) {}

    public SupplierSummary supplierSummary(DatasetVersion dataset) {
        Path root = datasetArtifactService.requireStorageRoot(dataset);
        CsvTable nodes = readCsv(root, "graph/nodes.csv");
        CsvTable labels = readCsv(root, "labels/supplier_labels.csv");

        Map<String, double[]> disruptionAgg = new HashMap<>(); // [sumDisrupted, count]
        Map<String, double[]> riskAgg = new HashMap<>(); // [sumRisk, count]
        for (String[] row : labels.rows) {
            String supplierId = labels.get(row, "supplier_id");
            if (supplierId == null) continue;
            Double disrupted = labels.getDouble(row, "supplier_disrupted");
            if (disrupted != null) {
                double[] a = disruptionAgg.computeIfAbsent(supplierId, k -> new double[2]);
                a[0] += disrupted;
                a[1] += 1;
            }
            Double risk = labels.getDouble(row, "supplier_risk_score");
            if (risk != null) {
                double[] a = riskAgg.computeIfAbsent(supplierId, k -> new double[2]);
                a[0] += risk;
                a[1] += 1;
            }
        }

        List<SupplierSummaryRow> result = new ArrayList<>();
        for (String[] row : nodesOfType(nodes, "supplier")) {
            String supplierId = nodes.get(row, "supplier_id");
            double[] dAgg = disruptionAgg.get(supplierId);
            double[] rAgg = riskAgg.get(supplierId);
            Double tierVal = nodes.getDouble(row, "tier");
            result.add(new SupplierSummaryRow(
                    supplierId,
                    nodes.get(row, "region_id"),
                    tierVal == null ? null : tierVal.intValue(),
                    nodes.get(row, "industry"),
                    nodes.getDouble(row, "capacity"),
                    nodes.getDouble(row, "capacity_utilization"),
                    nodes.getDouble(row, "reliability"),
                    nodes.getDouble(row, "financial_health"),
                    nodes.getDouble(row, "lead_time_mean"),
                    nodes.getDouble(row, "quality_score"),
                    nodes.getDouble(row, "criticality"),
                    nodes.getDouble(row, "geopolitical_exposure"),
                    nodes.getDouble(row, "disaster_exposure"),
                    nodes.getDouble(row, "cyber_exposure"),
                    dAgg == null ? null : dAgg[0] / dAgg[1],
                    rAgg == null ? null : rAgg[0] / rAgg[1],
                    dAgg == null ? 0 : (int) dAgg[1]));
        }
        return new SupplierSummary(result, !labels.rows.isEmpty());
    }

    // ---- Network Explorer ------------------------------------------------------

    public record NetworkNode(String id, String nodeType, String regionId, int degree) {}
    public record NetworkEdge(String source, String target, String edgeType) {}
    public record NetworkSummary(List<NetworkNode> nodes, List<NetworkEdge> edges,
                                  Map<String, Long> nodeTypeCounts, Map<String, Long> edgeTypeCounts,
                                  long totalRealNodes, long totalRealEdges, boolean truncated) {}

    private static final int NETWORK_RENDER_CAP = 150;

    public NetworkSummary networkSummary(DatasetVersion dataset) {
        Path root = datasetArtifactService.requireStorageRoot(dataset);
        CsvTable nodes = readCsv(root, "graph/nodes.csv");
        CsvTable edges = readCsv(root, "graph/edges.csv");

        Map<String, Long> nodeTypeCounts = nodes.rows.stream()
                .collect(Collectors.groupingBy(r -> nodes.get(r, "node_type"), LinkedHashMap::new, Collectors.counting()));
        Map<String, Long> edgeTypeCounts = edges.rows.stream()
                .collect(Collectors.groupingBy(r -> edges.get(r, "edge_type"), LinkedHashMap::new, Collectors.counting()));

        Map<String, Integer> degree = new HashMap<>();
        for (String[] e : edges.rows) {
            String s = edges.get(e, "source_id"), t = edges.get(e, "target_id");
            if (s != null) degree.merge(s, 1, Integer::sum);
            if (t != null) degree.merge(t, 1, Integer::sum);
        }

        Map<String, String> regionById = new HashMap<>();
        for (String[] r : nodes.rows) {
            String id = nodes.get(r, "node_id");
            if (id != null) regionById.put(id, nodes.get(r, "region_id"));
        }

        List<NetworkNode> topNodes = nodes.rows.stream()
                .map(r -> {
                    String id = nodes.get(r, "node_id");
                    return new NetworkNode(id, nodes.get(r, "node_type"), nodes.get(r, "region_id"), degree.getOrDefault(id, 0));
                })
                .sorted((a, b) -> Integer.compare(b.degree(), a.degree()))
                .limit(NETWORK_RENDER_CAP)
                .toList();

        java.util.Set<String> renderedIds = topNodes.stream().map(NetworkNode::id).collect(Collectors.toSet());
        List<NetworkEdge> renderedEdges = edges.rows.stream()
                .map(e -> new NetworkEdge(edges.get(e, "source_id"), edges.get(e, "target_id"), edges.get(e, "edge_type")))
                .filter(e -> renderedIds.contains(e.source()) && renderedIds.contains(e.target()))
                .toList();

        return new NetworkSummary(topNodes, renderedEdges, nodeTypeCounts, edgeTypeCounts,
                nodes.rows.size(), edges.rows.size(), nodes.rows.size() > NETWORK_RENDER_CAP);
    }

    // ---- Inventory & Product Intelligence --------------------------------------

    public record MaterialSummaryRow(
            String materialId, String materialCategory, Double criticality, Double substitutability,
            Double demand, Double unitCost, Double safetyStock, Integer supplierCount, Double concentration,
            Double meanRealInventoryLevel, Integer inventoryObservations) {}

    public record ProductSummaryRow(
            String productId, String productCategory, Double demand, Double revenuePerUnit, Double margin,
            Double materialDependency, Double criticality, Double substitutionScore,
            Double meanRealBacklog, Integer backlogObservations) {}

    public record InventorySummary(List<MaterialSummaryRow> materials, List<ProductSummaryRow> products) {}

    public InventorySummary inventorySummary(DatasetVersion dataset) {
        Path root = datasetArtifactService.requireStorageRoot(dataset);
        CsvTable nodes = readCsv(root, "graph/nodes.csv");
        CsvTable inventory = readCsv(root, "operations/inventory.csv");
        CsvTable backlog = readCsv(root, "operations/backlog.csv");

        Map<String, double[]> invAgg = new HashMap<>();
        for (String[] row : inventory.rows) {
            String materialId = inventory.get(row, "material_id");
            Double level = inventory.getDouble(row, "inventory");
            if (materialId == null || level == null) continue;
            double[] a = invAgg.computeIfAbsent(materialId, k -> new double[2]);
            a[0] += level;
            a[1] += 1;
        }

        Map<String, double[]> backlogAgg = new HashMap<>();
        for (String[] row : backlog.rows) {
            String productId = backlog.get(row, "product_id");
            Double b = backlog.getDouble(row, "backlog");
            if (productId == null || b == null) continue;
            double[] a = backlogAgg.computeIfAbsent(productId, k -> new double[2]);
            a[0] += b;
            a[1] += 1;
        }

        List<MaterialSummaryRow> materials = new ArrayList<>();
        for (String[] row : nodesOfType(nodes, "material")) {
            String materialId = nodes.get(row, "material_id");
            double[] agg = invAgg.get(materialId);
            Double supplierCountVal = nodes.getDouble(row, "supplier_count");
            materials.add(new MaterialSummaryRow(
                    materialId, nodes.get(row, "material_category"),
                    nodes.getDouble(row, "criticality"), nodes.getDouble(row, "substitutability"),
                    nodes.getDouble(row, "demand"), nodes.getDouble(row, "unit_cost"),
                    nodes.getDouble(row, "safety_stock"),
                    supplierCountVal == null ? null : supplierCountVal.intValue(),
                    nodes.getDouble(row, "concentration"),
                    agg == null ? null : agg[0] / agg[1], agg == null ? 0 : (int) agg[1]));
        }

        List<ProductSummaryRow> products = new ArrayList<>();
        for (String[] row : nodesOfType(nodes, "product")) {
            String productId = nodes.get(row, "product_id");
            double[] agg = backlogAgg.get(productId);
            products.add(new ProductSummaryRow(
                    productId, nodes.get(row, "product_category"),
                    nodes.getDouble(row, "demand"), nodes.getDouble(row, "revenue_per_unit"),
                    nodes.getDouble(row, "margin"), nodes.getDouble(row, "material_dependency"),
                    nodes.getDouble(row, "criticality"), nodes.getDouble(row, "substitution_score"),
                    agg == null ? null : agg[0] / agg[1], agg == null ? 0 : (int) agg[1]));
        }

        return new InventorySummary(materials, products);
    }

    // ---- Plants & Logistics -----------------------------------------------------

    public record PlantSummaryRow(
            String plantId, String regionId, Double productionCapacity, Double utilization,
            Double resilienceScore, Double downtimeCost, Double recoveryRate,
            Double totalRealProduction, Integer productionObservations,
            Double totalRealDeliveredQuantity, Integer deliveryObservations) {}

    public record PlantsLogisticsSummary(List<PlantSummaryRow> plants) {}

    public PlantsLogisticsSummary plantsLogisticsSummary(DatasetVersion dataset) {
        Path root = datasetArtifactService.requireStorageRoot(dataset);
        CsvTable nodes = readCsv(root, "graph/nodes.csv");
        CsvTable production = readCsv(root, "operations/production.csv");
        CsvTable deliveries = readCsv(root, "operations/deliveries.csv");

        Map<String, double[]> prodAgg = new HashMap<>();
        for (String[] row : production.rows) {
            String plantId = production.get(row, "plant_id");
            Double v = production.getDouble(row, "production");
            if (plantId == null || v == null) continue;
            double[] a = prodAgg.computeIfAbsent(plantId, k -> new double[2]);
            a[0] += v;
            a[1] += 1;
        }

        Map<String, double[]> delivAgg = new HashMap<>();
        for (String[] row : deliveries.rows) {
            String plantId = deliveries.get(row, "plant_id");
            Double v = deliveries.getDouble(row, "quantity");
            if (plantId == null || v == null) continue;
            double[] a = delivAgg.computeIfAbsent(plantId, k -> new double[2]);
            a[0] += v;
            a[1] += 1;
        }

        List<PlantSummaryRow> plants = new ArrayList<>();
        for (String[] row : nodesOfType(nodes, "plant")) {
            String plantId = nodes.get(row, "plant_id");
            double[] p = prodAgg.get(plantId);
            double[] d = delivAgg.get(plantId);
            plants.add(new PlantSummaryRow(
                    plantId, nodes.get(row, "region_id"),
                    nodes.getDouble(row, "production_capacity"), nodes.getDouble(row, "utilization"),
                    nodes.getDouble(row, "resilience_score"), nodes.getDouble(row, "downtime_cost"),
                    nodes.getDouble(row, "recovery_rate"),
                    p == null ? null : p[0], p == null ? 0 : (int) p[1],
                    d == null ? null : d[0], d == null ? 0 : (int) d[1]));
        }
        return new PlantsLogisticsSummary(plants);
    }

    // ---- Procurement Intelligence ------------------------------------------------

    public record ProcurementSummaryRow(
            String supplierId, int totalOrders, double totalOrdered, double totalFulfilled,
            Double fulfillmentRate, Double meanExpectedDeliveryTime) {}

    public record ProcurementSummary(List<ProcurementSummaryRow> bySupplier, int totalOrders,
                                      Double overallFulfillmentRate) {}

    public ProcurementSummary procurementSummary(DatasetVersion dataset) {
        Path root = datasetArtifactService.requireStorageRoot(dataset);
        CsvTable procurement = readCsv(root, "operations/procurement.csv");

        Map<String, double[]> agg = new HashMap<>(); // [ordered, fulfilled, expectedDeliverySum, n]
        for (String[] row : procurement.rows) {
            String supplierId = procurement.get(row, "supplier_id");
            if (supplierId == null) continue;
            double[] a = agg.computeIfAbsent(supplierId, k -> new double[4]);
            Double ordered = procurement.getDouble(row, "quantity_ordered");
            Double fulfilled = procurement.getDouble(row, "quantity_fulfilled");
            Double expectedDelivery = procurement.getDouble(row, "expected_delivery_time");
            if (ordered != null) a[0] += ordered;
            if (fulfilled != null) a[1] += fulfilled;
            if (expectedDelivery != null) a[2] += expectedDelivery;
            a[3] += 1;
        }

        List<ProcurementSummaryRow> rows = new ArrayList<>();
        double totalOrdered = 0, totalFulfilled = 0;
        for (Map.Entry<String, double[]> e : agg.entrySet()) {
            double[] a = e.getValue();
            totalOrdered += a[0];
            totalFulfilled += a[1];
            Double rate = a[0] > 0 ? a[1] / a[0] : null;
            rows.add(new ProcurementSummaryRow(e.getKey(), (int) a[3], a[0], a[1], rate,
                    a[3] > 0 ? a[2] / a[3] : null));
        }
        rows.sort((a, b) -> Double.compare(b.totalOrdered(), a.totalOrdered()));

        Double overallRate = totalOrdered > 0 ? totalFulfilled / totalOrdered : null;
        return new ProcurementSummary(rows, procurement.rows.size(), overallRate);
    }
}
