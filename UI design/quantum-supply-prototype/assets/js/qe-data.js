/*
  Shared mock dataset for the Quantum Engineer workspace. Every QE screen
  reads from this module so circuits, frameworks/backends, embedding
  artifacts, noise models and experiments stay consistent across pages.
  Illustrative data for a UI/UX prototype — not real execution results.
*/
const QEData = (() => {
  function mulberry32(seed) {
    return function () {
      seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ---------------- Frameworks ----------------
  const frameworks = [
    { key: 'pennylane', name: 'PennyLane', version: 'v0.36.0', status: 'connected',
      supports: ['autograd', 'parameter-shift gradients', 'hybrid classical-quantum layers', 'lightning-GPU'],
      lacks: [] },
    { key: 'qiskit', name: 'Qiskit', version: 'v1.1.0', status: 'connected',
      supports: ['Aer simulator', 'IBM Quantum hardware access', 'transpiler passes', 'noise models (device-calibrated)'],
      lacks: [] },
    { key: 'cudaq', name: 'CUDA-Q', version: 'v0.8.0', status: 'degraded',
      supports: ['multi-GPU state-vector simulation', 'CUDA kernel integration'],
      lacks: ['no real QPU access in this environment', 'limited noise-model support'] },
  ];

  // ---------------- Backends ----------------
  const backends = [
    { key: 'cpu', name: 'CPU Simulator', type: 'simulator', maxQubits: 24, frameworks: ['pennylane','qiskit','cudaq'], status: 'available', queue: 'None', costPerRun: '$0.00' },
    { key: 'gpu', name: 'GPU Simulator (CUDA)', type: 'simulator', maxQubits: 32, frameworks: ['pennylane','qiskit','cudaq'], status: 'available', queue: 'None', costPerRun: '$0.00' },
    { key: 'shots', name: 'Shot-based Simulator', type: 'simulator', maxQubits: 28, frameworks: ['pennylane','qiskit'], status: 'available', queue: 'None', costPerRun: '$0.00' },
    { key: 'ibm-eagle', name: 'IBM Quantum — Eagle r3', type: 'hardware', maxQubits: 127, frameworks: ['qiskit'], status: 'available', queue: '~12 min', costPerRun: '$0.38 / 1k shots' },
    { key: 'ionq-aria', name: 'IonQ — Aria', type: 'hardware', maxQubits: 25, frameworks: ['pennylane'], status: 'available', queue: '~40 min', costPerRun: '$1.10 / 1k shots' },
  ];

  // ---------------- Embedding artifacts (published by Data Scientist workspace) ----------------
  const embeddingArtifacts = [
    { id: 'sage-3l-h128-v12-emb', sourceModel: 'sage-3l-h128-v12', architecture: 'GraphSAGE', datasetVersion: 'v1.4', dim: 64, publishedAt: '2 days ago', stage: 'production' },
    { id: 'gat-4h-2l-v7-emb', sourceModel: 'gat-4h-2l-v7', architecture: 'GAT', datasetVersion: 'v1.4', dim: 64, publishedAt: '6 days ago', stage: 'staging' },
    { id: 'sage-2l-h64-v5-emb', sourceModel: 'sage-2l-h64-v5', architecture: 'GraphSAGE', datasetVersion: 'v1.2', dim: 32, publishedAt: '24 days ago', stage: 'archived' },
  ];

  // ---------------- Circuit registry (versions) ----------------
  const circuitVersions = [
    { version: 'v1.6', qubits: 8, depth: 24, entanglement: 'ring', encoding: 'RY', ansatz: 'Hardware Efficient', createdAt: '2 hours ago', note: 'Current default — matches published v1.4 embeddings' },
    { version: 'v1.5', qubits: 8, depth: 28, entanglement: 'all', encoding: 'RY', ansatz: 'Hardware Efficient', createdAt: '2 days ago', note: 'All-to-all entanglement experiment' },
    { version: 'v1.4', qubits: 6, depth: 18, entanglement: 'linear', encoding: 'RX', ansatz: 'Hardware Efficient', createdAt: '6 days ago', note: 'Linear topology baseline' },
    { version: 'v1.3', qubits: 10, depth: 30, entanglement: 'ring', encoding: 'RY', ansatz: 'Strongly Entangling', createdAt: '9 days ago', note: 'CUDA-Q hardware-efficient sweep' },
  ];

  // ---------------- Noise models ----------------
  const noiseModels = {
    none: { label: 'None (ideal)', e1q: 0.00, e2q: 0.00, eread: 0.0, t1: Infinity, t2: Infinity },
    depolarizing: { label: 'Depolarizing (generic)', e1q: 0.08, e2q: 0.90, eread: 2.1, t1: 187, t2: 92 },
    amplitude: { label: 'Amplitude damping', e1q: 0.05, e2q: 0.60, eread: 1.4, t1: 240, t2: 130 },
    device: { label: 'Device calibration — IBM Eagle r3', e1q: 0.04, e2q: 0.70, eread: 1.1, t1: 310, t2: 160 },
  };

  // ---------------- Experiment comparison set ----------------
  const experiments = [
    { id: 'angle-enc-ring-v6', framework: 'pennylane', backend: 'gpu', qubits: 8, depth: 24, encoding: 'angle', entanglement: 'ring', shots: 8192, prauc: 0.798, rocauc: 0.929, execTimeS: 1.13, memMB: 1229, status: 'completed' },
    { id: 'amp-enc-linear-v4', framework: 'qiskit', backend: 'cpu', qubits: 6, depth: 18, encoding: 'amplitude', entanglement: 'linear', shots: 8192, prauc: 0.771, rocauc: 0.912, execTimeS: 4.82, memMB: 640, status: 'completed' },
    { id: 'cudaq-hw-efficient-v7', framework: 'cudaq', backend: 'gpu', qubits: 10, depth: 30, encoding: 'angle', entanglement: 'ring', shots: 10000, prauc: 0.784, rocauc: 0.918, execTimeS: 0.96, memMB: 2044, status: 'completed' },
    { id: 'noise-aware-v2', framework: 'qiskit', backend: 'shots', qubits: 8, depth: 24, encoding: 'angle', entanglement: 'ring', shots: 8192, prauc: 0.741, rocauc: 0.896, execTimeS: 2.31, memMB: 1180, status: 'completed' },
    { id: 'all-to-all-v5', framework: 'pennylane', backend: 'gpu', qubits: 8, depth: 28, encoding: 'angle', entanglement: 'all', shots: 8192, prauc: 0.779, rocauc: 0.921, execTimeS: 1.64, memMB: 1540, status: 'completed' },
    { id: 'ibm-hw-eagle-v1', framework: 'qiskit', backend: 'ibm-eagle', qubits: 8, depth: 19, encoding: 'angle', entanglement: 'ring', shots: 8192, prauc: 0.712, rocauc: 0.881, execTimeS: 294, memMB: null, status: 'completed' },
  ];

  // Classical baseline for the "quantum vs classical" comparison visualization
  const classicalBaseline = { id: 'sage-3l-h128-v12 (classical)', prauc: 0.812, rocauc: 0.934, execTimeS: 1.9, memMB: 480 };

  function driftSeries(seedN, base, n = 10) {
    const r = mulberry32(seedN);
    let v = base;
    return Array.from({ length: n }, () => { v = v + (r() - 0.5) * base * 0.08; return +v.toFixed(3); });
  }

  return { frameworks, backends, embeddingArtifacts, circuitVersions, noiseModels, experiments, classicalBaseline, mulberry32, driftSeries };
})();
