/*
  Shared mock dataset for the Data Scientist workspace. Every DS screen
  reads from this module so architectures, experiments, seeds, trials and
  registry entries stay numerically consistent across pages.
  Illustrative data for a UI/UX prototype — not real research results.
*/
const DSData = (() => {
  function mulberry32(seed) {
    return function () {
      seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ---------------- Architectures (config schema + default hyperparameters) ----------------
  const architectures = {
    sage: {
      key: 'sage', name: 'GraphSAGE',
      archFields: [
        { key: 'layers', label: 'Number of layers', type: 'stepper', min: 1, max: 6, default: 3 },
        { key: 'hidden', label: 'Hidden dimensions', type: 'select', options: [64, 128, 256], default: 128 },
        { key: 'output', label: 'Output dimensions', type: 'select', options: [32, 64], default: 64 },
        { key: 'aggregator', label: 'Aggregation method', type: 'select', options: ['Mean', 'Max-pool', 'LSTM'], default: 'Mean' },
        { key: 'activation', label: 'Activation', type: 'select', options: ['ReLU', 'GELU', 'LeakyReLU'], default: 'ReLU' },
        { key: 'dropout', label: 'Dropout', type: 'slider', min: 0, max: 70, default: 30 },
        { key: 'norm', label: 'Normalization', type: 'select', options: ['None', 'BatchNorm', 'LayerNorm'], default: 'BatchNorm' },
        { key: 'residual', label: 'Residual connections', type: 'toggle', default: false },
        { key: 'sampleSize', label: 'Neighbor sample size', type: 'select', options: [10, 25, 50, 'All'], default: 25 },
      ],
      layers: [
        { title: 'Input', dims: '128-dim node features', io: true, desc: 'Engineered node features from Feature Engineering: lead time, cost index, capacity, demand history, certification status.' },
        { title: 'SAGEConv 1', dims: '128 → 128', desc: 'Samples up to 25 neighbors, aggregates with mean pooling, concatenates with the node\'s own features, linear transform + ReLU.' },
        { title: 'SAGEConv 2', dims: '128 → 128', desc: '2-hop neighborhood aggregation via the previous layer\'s outputs, mean aggregator, ReLU, dropout 0.3.' },
        { title: 'SAGEConv 3', dims: '128 → 64', desc: 'Final representation layer — 64-dim embedding consumed by both the classical head and (optionally) the QGNN pipeline.' },
        { title: 'Output', dims: '64 → 1 (sigmoid)', io: true, desc: 'Linear classifier head + sigmoid producing the supplier disruption probability.' },
      ],
      params: '184K',
    },
    gat: {
      key: 'gat', name: 'GAT',
      archFields: [
        { key: 'layers', label: 'Number of layers', type: 'stepper', min: 1, max: 6, default: 2 },
        { key: 'hidden', label: 'Hidden dimensions', type: 'select', options: [64, 128, 256], default: 128 },
        { key: 'output', label: 'Output dimensions', type: 'select', options: [32, 64], default: 64 },
        { key: 'heads', label: 'Attention heads', type: 'select', options: [1, 2, 4, 8], default: 4 },
        { key: 'activation', label: 'Activation', type: 'select', options: ['ELU', 'ReLU', 'LeakyReLU'], default: 'ELU' },
        { key: 'dropout', label: 'Dropout', type: 'slider', min: 0, max: 70, default: 40 },
        { key: 'norm', label: 'Normalization', type: 'select', options: ['None', 'BatchNorm', 'LayerNorm'], default: 'None' },
        { key: 'residual', label: 'Residual connections', type: 'toggle', default: true },
        { key: 'concatHeads', label: 'Concatenate attention heads', type: 'toggle', default: true },
      ],
      layers: [
        { title: 'Input', dims: '128-dim node features', io: true, desc: 'Same engineered node features as GraphSAGE, for a fair comparison.' },
        { title: 'GATConv 1', dims: '128 → 32 × 4 heads (128)', desc: 'Computes attention coefficients over each neighbor via a shared linear transform + LeakyReLU + softmax, then aggregates — 4 heads, concatenated.' },
        { title: 'GATConv 2', dims: '128 → 128 × 1 head', desc: 'Final attention layer, single head (averaged, not concatenated), dropout 0.4 on attention weights.' },
        { title: 'Output', dims: '128 → 1 (sigmoid)', io: true, desc: 'Linear classifier head + sigmoid producing the supplier disruption probability.' },
      ],
      params: '211K',
    },
    gcn: {
      key: 'gcn', name: 'GCN',
      archFields: [
        { key: 'layers', label: 'Number of layers', type: 'stepper', min: 1, max: 6, default: 2 },
        { key: 'hidden', label: 'Hidden dimensions', type: 'select', options: [64, 128, 256], default: 128 },
        { key: 'output', label: 'Output dimensions', type: 'select', options: [32, 64], default: 64 },
        { key: 'activation', label: 'Activation', type: 'select', options: ['ReLU', 'GELU'], default: 'ReLU' },
        { key: 'dropout', label: 'Dropout', type: 'slider', min: 0, max: 70, default: 30 },
        { key: 'norm', label: 'Normalization', type: 'select', options: ['None', 'BatchNorm'], default: 'BatchNorm' },
        { key: 'residual', label: 'Residual connections', type: 'toggle', default: false },
        { key: 'selfLoops', label: 'Add self-loops', type: 'toggle', default: true },
      ],
      layers: [
        { title: 'Input', dims: '128-dim node features', io: true, desc: 'Same engineered node features as GraphSAGE and GAT.' },
        { title: 'GCNConv 1', dims: '128 → 128', desc: 'Applies the symmetric-normalized adjacency (D⁻½ A D⁻½) to aggregate neighbor features, then a linear transform + ReLU.' },
        { title: 'GCNConv 2', dims: '128 → 64', desc: 'Second convolution, reduces to a 64-dim embedding, dropout 0.3.' },
        { title: 'Output', dims: '64 → 1 (sigmoid)', io: true, desc: 'Linear classifier head + sigmoid producing the supplier disruption probability.' },
      ],
      params: '142K',
    },
  };

  const trainingDefaults = {
    learningRate: '1e-3', optimizer: 'Adam', weightDecay: '1e-4', batchSize: 64, epochs: 100,
    loss: 'Weighted BCE', classWeighting: true, earlyStoppingPatience: 20, lrScheduler: 'ReduceLROnPlateau', seed: 42,
  };

  // ---------------- Experiments (grouped; each group = multiple seeds of the same config) ----------------
  function seededMetrics(seedKey, baseMean, baseStd) {
    const r = mulberry32(seedKey);
    return +(baseMean + (r() - 0.5) * 2 * baseStd).toFixed(3);
  }

  function buildSeedRuns(groupId, arch, baseMean, baseStd, nSeeds, seedOffset) {
    return Array.from({ length: nSeeds }, (_, i) => {
      const seed = [11, 23, 37, 42, 59, 68, 71, 84, 93, 101][i] ?? (100 + i);
      const k = seedOffset + i * 13 + seed;
      const prauc = Math.max(0.55, Math.min(0.9, seededMetrics(k, baseMean, baseStd)));
      const rocauc = Math.max(0.8, Math.min(0.98, prauc + 0.12 + (mulberry32(k + 1)() - 0.5) * 0.02));
      return {
        id: `${groupId}-s${seed}`, seed, prauc: +prauc.toFixed(3), rocauc: +rocauc.toFixed(3),
        precision: +(prauc - 0.04 + (mulberry32(k + 2)() - 0.5) * 0.02).toFixed(3),
        recall: +(prauc - 0.08 + (mulberry32(k + 3)() - 0.5) * 0.03).toFixed(3),
        f1: +(prauc - 0.07 + (mulberry32(k + 4)() - 0.5) * 0.02).toFixed(3),
        trainingTimeMin: +(4 + mulberry32(k + 5)() * 6).toFixed(1),
      };
    });
  }

  const experimentGroups = [
    { id: 'sage-3l-h128', name: 'sage-3l-h128-v12', architecture: 'sage', datasetVersion: 'v1.4',
      hyperparams: { layers: 3, hidden: 128, aggregator: 'Mean', dropout: 30, learningRate: '1e-3', optimizer: 'Adam', batchSize: 64, epochs: 100 },
      status: 'completed', createdAt: '2 days ago',
      seeds: buildSeedRuns('sage-3l-h128', 'sage', 0.801, 0.015, 10, 7) },
    { id: 'gat-4h-2l', name: 'gat-4h-2l-v7', architecture: 'gat', datasetVersion: 'v1.4',
      hyperparams: { layers: 2, hidden: 128, heads: 4, dropout: 40, learningRate: '1e-3', optimizer: 'Adam', batchSize: 64, epochs: 100 },
      status: 'completed', createdAt: '6 days ago',
      seeds: buildSeedRuns('gat-4h-2l', 'gat', 0.782, 0.019, 10, 31) },
    { id: 'gcn-2l', name: 'gcn-2l-v9', architecture: 'gcn', datasetVersion: 'v1.4',
      hyperparams: { layers: 2, hidden: 128, dropout: 30, learningRate: '1e-3', optimizer: 'Adam', batchSize: 64, epochs: 100 },
      status: 'completed', createdAt: '9 days ago',
      seeds: buildSeedRuns('gcn-2l', 'gcn', 0.741, 0.021, 10, 53) },
    { id: 'sage-4l-h256', name: 'sage-4l-h256-v13', architecture: 'sage', datasetVersion: 'v1.4',
      hyperparams: { layers: 4, hidden: 256, aggregator: 'Mean', dropout: 35, learningRate: '8e-4', optimizer: 'Adam', batchSize: 64, epochs: 100 },
      status: 'running', createdAt: '12 min ago',
      seeds: buildSeedRuns('sage-4l-h256', 'sage', 0.798, 0.012, 3, 101) },
    { id: 'gat-8h-3l', name: 'gat-8h-3l-v8', architecture: 'gat', datasetVersion: 'v1.3',
      hyperparams: { layers: 3, hidden: 128, heads: 8, dropout: 40, learningRate: '1e-3', optimizer: 'AdamW', batchSize: 64, epochs: 100 },
      status: 'completed', createdAt: '18 days ago',
      seeds: buildSeedRuns('gat-8h-3l', 'gat', 0.779, 0.017, 5, 131) },
  ];

  function groupStats(group) {
    const vals = group.seeds.map(s => s.prauc);
    const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
    const variance = vals.reduce((a, b) => a + (b - mean) ** 2, 0) / Math.max(1, vals.length - 1);
    const std = Math.sqrt(variance);
    const sorted = [...vals].sort((a, b) => a - b);
    return {
      mean: +mean.toFixed(3), std: +std.toFixed(3), min: sorted[0], max: sorted[sorted.length - 1],
      median: sorted[Math.floor(sorted.length / 2)],
      q1: sorted[Math.floor(sorted.length * 0.25)], q3: sorted[Math.floor(sorted.length * 0.75)],
      ci95: [+(mean - 1.96 * std / Math.sqrt(vals.length)).toFixed(3), +(mean + 1.96 * std / Math.sqrt(vals.length)).toFixed(3)],
      n: vals.length,
    };
  }

  // ---------------- Hyperparameter optimization trials ----------------
  function buildTrials(n, seedKey) {
    const r = mulberry32(seedKey);
    return Array.from({ length: n }, (_, i) => {
      const lr = Math.pow(10, -4 + r() * 2);
      const hidden = [64, 128, 256][Math.floor(r() * 3)];
      const layers = [2, 3, 4][Math.floor(r() * 3)];
      const dropout = +(0.1 + r() * 0.4).toFixed(2);
      const prauc = Math.max(0.6, 0.83 - Math.abs(Math.log10(lr) + 3) * 0.025 - Math.abs(hidden - 128) / 128 * 0.01 + (r() - 0.5) * 0.03);
      return { trial: i + 1, lr: +lr.toExponential(1), hidden, layers, dropout, prauc: +prauc.toFixed(3) };
    });
  }
  const hpoTrials = buildTrials(40, 21);

  // ---------------- Model registry ----------------
  const modelRegistry = [
    { id: 'sage-3l-h128-v12', architecture: 'GraphSAGE', dataset: 'v1.4', prauc: 0.812, stage: 'production', registeredAt: '2 days ago', embeddingsPublished: true, checkpoint: 'sage-3l-h128-v12.pt (18.4 MB)' },
    { id: 'gat-4h-2l-v7', architecture: 'GAT', dataset: 'v1.4', prauc: 0.793, stage: 'staging', registeredAt: '6 days ago', embeddingsPublished: false, checkpoint: 'gat-4h-2l-v7.pt (21.1 MB)' },
    { id: 'gcn-2l-v9', architecture: 'GCN', dataset: 'v1.4', prauc: 0.748, stage: 'archived', registeredAt: '11 days ago', embeddingsPublished: false, checkpoint: 'gcn-2l-v9.pt (14.6 MB)' },
    { id: 'sage-2l-h64-v5', architecture: 'GraphSAGE', dataset: 'v1.2', prauc: 0.771, stage: 'archived', registeredAt: '24 days ago', embeddingsPublished: true, checkpoint: 'sage-2l-h64-v5.pt (9.8 MB)' },
    { id: 'gat-8h-3l-v8', architecture: 'GAT', dataset: 'v1.3', prauc: 0.781, stage: 'archived', registeredAt: '18 days ago', embeddingsPublished: false, checkpoint: 'gat-8h-3l-v8.pt (22.7 MB)' },
    { id: 'gcn-3l-v10', architecture: 'GCN', dataset: 'v1.4', prauc: 0.739, stage: 'archived', registeredAt: '9 days ago', embeddingsPublished: false, checkpoint: 'gcn-3l-v10.pt (15.9 MB)' },
  ];

  // ---------------- Dataset versions (mirrors Data Engineer catalog) ----------------
  const datasetVersions = [
    { version: 'v1.4', nodes: 2670, edges: 7675, periods: 104, status: 'active', classBalance: '13.8% positive', splits: { train: 70, val: 15, test: 15 } },
    { version: 'v1.3', nodes: 2480, edges: 7102, periods: 96, status: 'archived', classBalance: '12.9% positive', splits: { train: 70, val: 15, test: 15 } },
    { version: 'v1.2', nodes: 2210, edges: 6340, periods: 88, status: 'archived', classBalance: '12.4% positive', splits: { train: 70, val: 15, test: 15 } },
  ];

  return {
    architectures, trainingDefaults, experimentGroups, groupStats, hpoTrials, modelRegistry, datasetVersions, mulberry32,
  };
})();
