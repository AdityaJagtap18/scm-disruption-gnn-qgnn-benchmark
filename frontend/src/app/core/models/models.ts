export type UserRole = 'DATA_ENGINEER' | 'DATA_SCIENTIST' | 'QUANTUM_ENGINEER' | 'SUPPLY_CHAIN_SME';

export interface CurrentUser {
  id: string;
  email: string;
  displayName: string;
  role: UserRole;
}

export interface LoginResponse {
  accessToken: string;
  tokenType: string;
  user: CurrentUser;
}

export interface ProjectDto {
  id: string;
  name: string;
  description: string | null;
  ownerId: string;
  owned: boolean;
  myRole: 'owner' | 'editor' | 'viewer';
  createdAt: string;
  updatedAt: string;
}

export interface ProjectMemberDto {
  userId: string;
  email: string;
  displayName: string;
  role: string;
}

export type DatasetVersionStatus = 'queued' | 'generating' | 'validating' | 'ready' | 'failed';

export interface DatasetVersionDto {
  id: string;
  projectId: string;
  versionLabel: string;
  status: DatasetVersionStatus;
  nodeCount: number | null;
  edgeCount: number | null;
  storagePath: string | null;
  validationReport: Record<string, unknown> | null;
  generatorConfig: Record<string, unknown>;
  benchmarkId: string | null;
  createdAt: string;
}

export interface GenerateDatasetRequest {
  configName: 'base.yaml' | 'normal.yaml' | 'black_swan.yaml';
  seed?: number;
  versionLabel: string;
}

export type ModelArchitecture = 'graphsage' | 'gat' | 'gcn';
export type ModelStatus = 'queued' | 'training' | 'evaluating' | 'completed' | 'failed' | 'cancelled';
export type ModelStage = 'staging' | 'production' | 'archived';

export interface ModelDto {
  id: string;
  projectId: string;
  benchmarkDatasetId: string;
  architecture: ModelArchitecture;
  seed: number;
  status: ModelStatus;
  stage: ModelStage;
  hyperparameters: Record<string, unknown>;
  metrics: Record<string, unknown> | null;
  checkpointPath: string | null;
  jobId: string | null;
  embeddingsPath: string | null;
  embeddingsPublishedAt: string | null;
  createdAt: string;
}

export interface FeatureImportance {
  feature: string;
  importance: number;
}

/** Field names match the raw python-runtime JSON verbatim (snake_case),
 * same convention as ModelDto.metrics / quantum research endpoints
 * elsewhere in this app -- not re-cased through the Java layer. */
export interface SupplierExplanationDto {
  supplier_id: string;
  time: number;
  predicted_probability: number;
  actual_label: number | null;
  top_features: FeatureImportance[];
}

export type JobStatus = 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';

export interface JobDto {
  id: string;
  jobType: string;
  status: JobStatus;
  progressPct: number;
  payload: Record<string, unknown>;
  result: Record<string, unknown> | null;
  errorMessage: string | null;
  createdAt: string;
  startedAt: string | null;
  finishedAt: string | null;
}

export interface ArtifactFileDto {
  relativePath: string;
  category: string;
  sizeBytes: number;
}

export interface CsvPreviewDto {
  columns: string[];
  rows: string[][];
  totalDataRows: number;
  truncated: boolean;
}

export interface GenerationRuleDto {
  id: string;
  name: string;
  category: string;
  description: string;
  sourceFile: string;
  sourceFunction: string;
  produces: string[];
  parameters: Record<string, string>;
  defaults: Record<string, string>;
  dependsOn: string[];
}

export interface RuleNodeDto {
  id: string;
  parentId: string | null;
  name: string;
  category: string;
  description: string;
  formula: string | null;
  parameters: Record<string, string>;
  defaults: Record<string, string>;
  dependsOn: string[];
  exampleValues: string[];
  sourceFile: string;
  sourceFunction: string;
  configurable: boolean;
  notes: string | null;
}

export interface CircuitMeasuredMetrics {
  n_qubits: number;
  total_gate_count: number;
  single_qubit_gate_count: number;
  two_qubit_gate_count: number;
  unclassified_gate_count: number;
  circuit_depth: number;
  parameterized_gate_count: number;
  measurement_count: number;
  gate_types: Record<string, number>;
  encoding_circuit_depth: number;
  state_preparation_gate_count: number;
  state_prep_decomposition_available: boolean;
  circuit_construction_and_introspection_time_seconds: number;
  circuit_execution_time_seconds_per_call: number;
  per_qubit_expectation_z: number[];
}

export interface CircuitMetricsDto {
  encoding_type: string;
  ansatz: string;
  n_layers: number;
  device_name: string;
  measured: CircuitMeasuredMetrics;
  estimated: { estimated_statevector_memory_bytes: number; note: string };
  variational_circuit_depth: number;
}

export interface CircuitGate {
  name: string;
  wires: number[];
  n_params: number;
}

export interface CircuitGatesResponse {
  gates: CircuitGate[];
}

export interface QuantumEncodingCapability {
  name: string;
  description: string;
  n_qubits: number;
  reachable_via: string;
}

export interface QuantumAnsatzCapability {
  name: string;
  description: string;
  reachable_via: string[];
}

export interface QuantumCapabilitiesDto {
  encodings: QuantumEncodingCapability[];
  ansatze: QuantumAnsatzCapability[];
  diff_methods: string[];
  measurement: string;
  devices: {
    classical_gnn: { cpu: boolean; cuda_available: boolean; cuda_device_name: string | null; cuda_version: string | null };
    quantum_simulator: {
      pennylane_default_qubit_cpu: boolean;
      pennylane_lightning_qubit_cpu: boolean;
      pennylane_lightning_gpu_available: boolean;
      pennylane_gpu_recommendation: string;
      qiskit_aer_cpu_available: boolean;
      qiskit_aer_gpu_available: boolean;
      qiskit_aer_gpu_note: string;
    };
  };
  cudaq_installed: boolean;
  live_hardware_execution_exists: boolean;
  live_execution_note: string;
}

export interface TranspileSideMetrics {
  gate_count: number;
  depth: number;
  two_qubit_gate_count: number;
  op_counts: Record<string, number>;
}

export interface TranspileComparisonDto {
  encoding_type: string;
  optimization_level: number;
  original: TranspileSideMetrics;
  transpiled: TranspileSideMetrics;
  comparison: {
    gate_count_delta: number;
    depth_delta: number;
    two_qubit_gate_count_delta: number;
    swap_gates_in_transpiled: number;
    routing_overhead_two_qubit_gates: number;
  };
}

export interface TranspileGateListsDto {
  encoding_type: string;
  optimization_level: number;
  n_qubits: number;
  original_gates: CircuitGate[];
  transpiled_gates: CircuitGate[];
}

export interface QuantumResearchSummaryGroup {
  encoding: string;
  run_count: number;
  qubits_min: number | null;
  qubits_max: number | null;
  mean_total_trainable_parameters: number | null;
  backends: string[];
}

export interface QuantumResearchSummaryDto {
  total_runs_found: number;
  groups: QuantumResearchSummaryGroup[];
}

export interface QuantumHistoricalRunDto {
  run_id: string;
  qubits?: number;
  variational_layers?: number;
  trainable_quantum_parameters?: number;
  total_trainable_parameters?: number;
  encoding?: string;
  backend?: string;
  observable?: string;
  entanglement_pattern?: string;
}

export interface ClassicalVsQuantumReportDto {
  rows: Record<string, string>[];
  source_path?: string;
}

export interface PublishedEmbeddingDto {
  modelId: string;
  projectId: string;
  architecture: string;
  benchmarkDatasetId: string;
  embeddingsPath: string;
  embeddingsPublishedAt: string;
}

export interface EmbeddingProjectionPoint {
  supplier_id: string;
  time: number | null;
  x: number;
  y: number;
}

export interface EmbeddingProjectionDto {
  points: EmbeddingProjectionPoint[];
  embedding_dim: number;
  n_components: number;
  explained_variance_ratio: number[];
  total_rows_in_file: number;
  rows_projected: number;
}

export interface TrainModelRequest {
  benchmarkDatasetId: string;
  architecture: ModelArchitecture;
  seed: number;
  modelLabel: string;
  hyperparameters?: Record<string, unknown>;
}

export interface RegionalRiskRow {
  country: string;
  iso3: string;
  geopolitical_risk: number;
  trade_risk: number;
  natural_disaster_risk: number;
  infrastructure_risk: number;
}
