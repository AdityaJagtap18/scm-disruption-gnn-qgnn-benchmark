/*
  Shared mock dataset for the Data Engineer workspace. Every DE screen
  reads from this module so the schema, pipeline, dataset versions and
  validation results stay consistent with each other across pages.
  Illustrative data for a UI/UX prototype — not a real data platform.
*/
const DEData = (() => {
  function mulberry32(seed) {
    return function () {
      seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ---------------- Schema for the current published dataset (node feature table) ----------------
  const columns = [
    { name: 'node_id', dtype: 'string', nullable: false, missingPct: 0.0, role: 'identifier', description: 'Unique supply-chain entity identifier' },
    { name: 'tier', dtype: 'categorical', nullable: false, missingPct: 0.0, role: 'feature', description: 'Supplier / Manufacturer / Distributor / Retailer' },
    { name: 'lead_time_days', dtype: 'numeric', nullable: true, missingPct: 0.1, role: 'feature', mean: 18.4, std: 6.2, min: 2, max: 61 },
    { name: 'cost_index', dtype: 'numeric', nullable: true, missingPct: 0.4, role: 'feature', mean: 0.52, std: 0.19, min: 0.01, max: 0.99 },
    { name: 'capacity_utilization', dtype: 'numeric', nullable: false, missingPct: 0.0, role: 'feature', mean: 0.71, std: 0.14, min: 0.12, max: 1.0 },
    { name: 'demand_history_7d', dtype: 'numeric', nullable: true, missingPct: 2.1, role: 'feature', mean: 412.8, std: 133.5, min: 0, max: 1180 },
    { name: 'certification_status', dtype: 'categorical', nullable: false, missingPct: 0.0, role: 'feature', description: 'ISO9001 / ISO14001 / None' },
    { name: 'geo_region', dtype: 'categorical', nullable: false, missingPct: 0.0, role: 'feature' },
    { name: 'contract_value_usd', dtype: 'numeric', nullable: true, missingPct: 0.6, role: 'feature', mean: 184200, std: 96400, min: 1200, max: 612000 },
    { name: 'degree', dtype: 'numeric', nullable: false, missingPct: 0.0, role: 'derived', mean: 5.75, std: 3.1, min: 0, max: 22 },
    { name: 'disruption_label', dtype: 'binary', nullable: false, missingPct: 0.0, role: 'label', description: 'Target: disrupted in next period (1) or not (0)' },
  ];

  const correlationMatrix = [
    [1.00, -0.12, 0.08, -0.31, 0.22, 0.05, 0.41],
    [-0.12, 1.00, 0.18, -0.09, 0.14, -0.02, 0.09],
    [0.08, 0.18, 1.00, 0.27, -0.06, 0.11, 0.33],
    [-0.31, -0.09, 0.27, 1.00, -0.18, -0.04, -0.52],
    [0.22, 0.14, -0.06, -0.18, 1.00, 0.07, 0.29],
    [0.05, -0.02, 0.11, -0.04, 0.07, 1.00, 0.03],
    [0.41, 0.09, 0.33, -0.52, 0.29, 0.03, 1.00],
  ];
  const correlationFeatures = ['lead_time_days', 'cost_index', 'capacity_util.', 'demand_hist_7d', 'contract_value', 'degree', 'disruption_label'];

  // ---------------- Data sources ----------------
  const dataSources = [
    { name: 'Synthetic Generator', type: 'Generated', format: '—', records: '2,670 nodes', lastSync: '2 hours ago', status: 'healthy' },
    { name: 'ERP export — procurement.csv', type: 'File upload', format: 'CSV', records: '8,412 rows', lastSync: '3 days ago', status: 'healthy' },
    { name: 'Logistics API (mock)', type: 'REST API', format: 'JSON', records: '41,009 events', lastSync: '6 hours ago', status: 'warning' },
    { name: 'Supplier registry (legacy)', type: 'Database', format: 'PostgreSQL', records: '1,980 rows', lastSync: '14 days ago', status: 'danger' },
    { name: 'Warehouse snapshots', type: 'File upload', format: 'Parquet', records: '19,204 rows', lastSync: '1 day ago', status: 'healthy' },
  ];

  // ---------------- Pipeline ----------------
  const pipelineSteps = [
    { key: 'ingest', name: 'Ingestion', icon: 'download', status: 'completed', duration: '0m 42s', logs: ['Connected to 3 sources', 'Pulled 2,670 node records, 7,675 edge records', 'No schema drift detected'] },
    { key: 'clean', name: 'Cleaning', icon: 'sparkles', status: 'completed', duration: '0m 18s', logs: ['Dropped 3 duplicate edges', 'Imputed 112 missing demand_history_7d values (median)', 'Coerced 4 malformed lead_time_days values'] },
    { key: 'transform', name: 'Transformation', icon: 'shuffle', status: 'completed', duration: '0m 26s', logs: ['Applied min-max normalization to 4 numeric columns', 'One-hot encoded certification_status'] },
    { key: 'graph', name: 'Graph Construction', icon: 'share-2', status: 'completed', duration: '1m 04s', logs: ['Built directed graph: 2,670 nodes, 7,675 edges', 'Detected 0 isolated nodes', 'Detected 3 duplicate edges (resolved)'] },
    { key: 'feature', name: 'Feature Engineering', icon: 'table-properties', status: 'completed', duration: '1m 48s', logs: ['Computed 7-day rolling demand mean', 'Computed node degree and betweenness centrality', 'Generated 18 engineered features'] },
    { key: 'validate', name: 'Validation', icon: 'shield-check', status: 'completed', duration: '0m 36s', logs: ['Schema check passed', 'Class balance within tolerance (13.8% positive)', '2 warnings — see Data Quality'] },
    { key: 'publish', name: 'Dataset Publishing', icon: 'library', status: 'running', duration: '—', logs: ['Writing PyTorch Geometric export…', 'Registering version v1.5-rc in catalog…'] },
  ];

  // ---------------- Validation rules & results ----------------
  const validationResults = [
    { rule: 'Schema conformance', category: 'Schema', severity: 'pass', affected: 0, detail: 'All 11 columns match the registered schema (v1.4).', remediation: '—' },
    { rule: 'Null checks — required columns', category: 'Nulls', severity: 'pass', affected: 0, detail: 'No nulls in non-nullable columns.', remediation: '—' },
    { rule: 'Range validation — capacity_utilization', category: 'Range', severity: 'pass', affected: 0, detail: 'All values within [0, 1].', remediation: '—' },
    { rule: 'Type validation', category: 'Type', severity: 'pass', affected: 0, detail: 'All columns match declared dtypes.', remediation: '—' },
    { rule: 'Referential integrity — edges → nodes', category: 'Graph', severity: 'pass', affected: 0, detail: 'Every edge endpoint resolves to a known node.', remediation: '—' },
    { rule: 'Graph integrity — isolated nodes', category: 'Graph', severity: 'pass', affected: 0, detail: 'No nodes with zero edges.', remediation: '—' },
    { rule: 'Duplicate edge detection', category: 'Graph', severity: 'warning', affected: 3, detail: '3 duplicate (source, target) edge pairs found before de-duplication.', remediation: 'Auto-resolved by the Cleaning step; verify generator edge-sampling logic is not the root cause.' },
    { rule: 'Temporal consistency', category: 'Temporal', severity: 'pass', affected: 0, detail: '104 time periods are contiguous with no gaps.', remediation: '—' },
    { rule: 'Class distribution within tolerance', category: 'Labels', severity: 'warning', affected: 369, detail: 'Positive class at 13.8%, configured target was 12.5% (1:8). Borderline but within the ±2% tolerance band.', remediation: 'Consider re-seeding or adjusting disruption_probability slightly if this drifts further in future versions.' },
    { rule: 'Feature leakage check — degree vs. label', category: 'Leakage', severity: 'info', affected: 0, detail: 'degree correlates with disruption_label at r=0.41 — expected (central nodes are modeled as more exposed), not leakage.', remediation: '—' },
    { rule: 'Duplicate record detection', category: 'Duplicates', severity: 'pass', affected: 0, detail: 'No duplicate node_id values.', remediation: '—' },
  ];

  // ---------------- Dataset catalog / versions ----------------
  const datasetVersions = [
    { version: 'v1.5-rc', nodes: 2910, edges: 8330, periods: 112, published: null, status: 'in-review', parent: 'v1.4', consumers: 0,
      config: { suppliers: 130, manufacturers: 48, distributors: 62, retailers: 62, density: 0.38, seed: 51 } },
    { version: 'v1.4', nodes: 2670, edges: 7675, periods: 104, published: '2 hours ago', status: 'active', parent: 'v1.3', consumers: 3,
      config: { suppliers: 120, manufacturers: 45, distributors: 60, retailers: 60, density: 0.35, seed: 42 } },
    { version: 'v1.3', nodes: 2480, edges: 7102, periods: 96, published: '9 days ago', status: 'archived', parent: 'v1.2', consumers: 5,
      config: { suppliers: 112, manufacturers: 42, distributors: 55, retailers: 55, density: 0.33, seed: 42 } },
    { version: 'v1.2', nodes: 2210, edges: 6340, periods: 88, published: '23 days ago', status: 'archived', parent: 'v1.1', consumers: 2,
      config: { suppliers: 100, manufacturers: 38, distributors: 50, retailers: 48, density: 0.31, seed: 37 } },
    { version: 'v1.1', nodes: 1840, edges: 5116, periods: 72, published: '41 days ago', status: 'archived', parent: null, consumers: 1,
      config: { suppliers: 84, manufacturers: 30, distributors: 40, retailers: 40, density: 0.28, seed: 7 } },
  ];

  // ---------------- Generator presets ----------------
  const generatorPresets = [
    { key: 'small-dev', name: 'Small (dev/test)', desc: 'Fast iteration — small network, few periods.', suppliers: 20, manufacturers: 8, distributors: 10, retailers: 10, periods: 24, density: 30, disruption: 10 },
    { key: 'standard', name: 'Standard (current default)', desc: 'Matches the published v1.4 configuration.', suppliers: 120, manufacturers: 45, distributors: 60, retailers: 60, periods: 104, density: 35, disruption: 8 },
    { key: 'large-scale', name: 'Large-scale stress test', desc: 'Large network for scalability testing.', suppliers: 350, manufacturers: 120, distributors: 140, retailers: 140, periods: 156, density: 42, disruption: 8 },
    { key: 'high-disruption', name: 'High-disruption research', desc: 'Elevated disruption probability for robustness research.', suppliers: 120, manufacturers: 45, distributors: 60, retailers: 60, periods: 104, density: 35, disruption: 22 },
  ];

  // ---------------- Feature engineering definitions ----------------
  const rawFeatures = ['lead_time_days', 'cost_index', 'capacity_utilization', 'demand_history_7d', 'certification_status', 'geo_region', 'contract_value_usd'];
  const engineeredFeatures = [
    { name: 'demand_rolling_mean_7d', source: 'demand_history_7d', transform: 'Rolling mean, 7-period window', importance: 0.21 },
    { name: 'demand_rolling_std_7d', source: 'demand_history_7d', transform: 'Rolling std., 7-period window', importance: 0.09 },
    { name: 'lead_time_zscore', source: 'lead_time_days', transform: 'Standardize (z-score)', importance: 0.14 },
    { name: 'cost_index_minmax', source: 'cost_index', transform: 'Min-max [0,1]', importance: 0.11 },
    { name: 'node_degree', source: '(graph structure)', transform: 'Degree centrality', importance: 0.33 },
    { name: 'betweenness_centrality', source: '(graph structure)', transform: 'Betweenness centrality', importance: 0.19 },
    { name: 'certification_onehot', source: 'certification_status', transform: 'One-hot encode', importance: 0.06 },
    { name: 'geo_region_target_enc', source: 'geo_region', transform: 'Target encode', importance: 0.08 },
  ];

  // ---------------- Drift / monitoring series ----------------
  function driftSeries(seedN, base, n = 12) {
    const r = mulberry32(seedN);
    let v = base;
    return Array.from({ length: n }, () => { v = v + (r() - 0.5) * base * 0.12; return +v.toFixed(3); });
  }

  return {
    columns, correlationMatrix, correlationFeatures, dataSources, pipelineSteps,
    validationResults, datasetVersions, generatorPresets, rawFeatures, engineeredFeatures,
    mulberry32, driftSeries,
  };
})();
