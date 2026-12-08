package com.scmplatform.app.pythonruntime;

import org.springframework.core.ParameterizedTypeReference;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.util.List;
import java.util.Map;

/**
 * Client for the internal-only FastAPI service in python-runtime/. Not
 * exposed to end users directly — only called from backend services acting
 * on an authenticated user's behalf.
 */
@Component
public class PythonRuntimeClient {

    private final RestClient restClient;

    public PythonRuntimeClient(RestClient pythonRuntimeRestClient) {
        this.restClient = pythonRuntimeRestClient;
    }

    public record GenerateDatasetRequest(String configName, Integer seed, String versionLabel) {}
    public record TaskSubmitResponse(String taskId) {}

    public record TaskStatusResponse(String taskId, String state, Integer progressPct, String message,
                                      Map<String, Object> result, String error) {}

    public TaskSubmitResponse submitDatasetGeneration(String configName, Integer seed, String versionLabel) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("config_name", configName);
        body.put("seed", seed);
        body.put("version_label", versionLabel);
        PythonTaskSubmitDto dto = restClient.post()
                .uri("/api/internal/v1/datasets/generate")
                .body(body)
                .retrieve()
                .body(PythonTaskSubmitDto.class);
        return new TaskSubmitResponse(dto.task_id());
    }

    public TaskSubmitResponse submitGnnTraining(String datasetId, String architecture, long seed, String modelLabel,
                                                 Map<String, Object> hyperparameters) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("dataset_id", datasetId);
        body.put("architecture", architecture);
        body.put("seed", seed);
        body.put("model_label", modelLabel);
        body.put("hyperparameters", hyperparameters);
        PythonTaskSubmitDto dto = restClient.post()
                .uri("/api/internal/v1/models/train")
                .body(body)
                .retrieve()
                .body(PythonTaskSubmitDto.class);
        return new TaskSubmitResponse(dto.task_id());
    }

    public record BenchmarkPromotionResult(String benchmarkId, String benchmarkPath, int numNodes, int numEdges,
                                            int numEvents, int horizonPeriods) {}

    public List<String> listBenchmarks() {
        PythonBenchmarkListDto dto = restClient.get()
                .uri("/api/internal/v1/benchmarks")
                .retrieve()
                .body(PythonBenchmarkListDto.class);
        return dto.benchmark_ids();
    }

    public BenchmarkPromotionResult promoteDatasetToBenchmark(String datasetDir, String benchmarkId) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("dataset_dir", datasetDir);
        body.put("benchmark_id", benchmarkId);
        PythonBenchmarkPromotionDto dto = restClient.post()
                .uri("/api/internal/v1/benchmarks/promote")
                .body(body)
                .retrieve()
                .body(PythonBenchmarkPromotionDto.class);
        return new BenchmarkPromotionResult(dto.benchmark_id(), dto.benchmark_path(), dto.num_nodes(),
                dto.num_edges(), dto.num_events(), dto.horizon_periods());
    }

    public record EmbeddingPublicationResult(String embeddingsPath, int numSuppliers, int numTimesteps,
                                              int embeddingDim, int numRows) {}

    public EmbeddingPublicationResult publishEmbeddings(String datasetId, String architecture, long seed,
                                                         Map<String, Object> hyperparameters, String checkpointPath,
                                                         String outputPath) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("dataset_id", datasetId);
        body.put("architecture", architecture);
        body.put("seed", seed);
        body.put("hyperparameters", hyperparameters);
        body.put("checkpoint_path", checkpointPath);
        body.put("output_path", outputPath);
        PythonEmbeddingPublicationDto dto = restClient.post()
                .uri("/api/internal/v1/models/publish-embeddings")
                .body(body)
                .retrieve()
                .body(PythonEmbeddingPublicationDto.class);
        return new EmbeddingPublicationResult(dto.embeddings_path(), dto.num_suppliers(), dto.num_timesteps(),
                dto.embedding_dim(), dto.num_rows());
    }

    // Quantum circuit/research endpoints return rich, variably-shaped
    // JSON (nested measured/estimated metrics, CSV-derived rows with
    // arbitrary columns) -- passed through as Map<String,Object>/List
    // rather than exhaustively typed DTOs, same convention already used
    // for TaskStatusResponse.result above.

    public Map<String, Object> getCircuitMetrics(String encodingType, int nLayers, String ansatz, String deviceName) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("encoding_type", encodingType);
        body.put("n_layers", nLayers);
        body.put("ansatz", ansatz);
        body.put("device_name", deviceName);
        return restClient.post()
                .uri("/api/internal/v1/quantum/circuit-metrics")
                .body(body)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getCircuitGates(String encodingType, int nLayers, String ansatz, String deviceName) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("encoding_type", encodingType);
        body.put("n_layers", nLayers);
        body.put("ansatz", ansatz);
        body.put("device_name", deviceName);
        return restClient.post()
                .uri("/api/internal/v1/quantum/circuit-gates")
                .body(body)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getQuantumCapabilities() {
        return restClient.get()
                .uri("/api/internal/v1/quantum/capabilities")
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getTranspileComparison(String encodingType, int optimizationLevel) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("encoding_type", encodingType);
        body.put("optimization_level", optimizationLevel);
        return restClient.post()
                .uri("/api/internal/v1/quantum/transpile")
                .body(body)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getTranspileGateLists(String encodingType, int optimizationLevel) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("encoding_type", encodingType);
        body.put("optimization_level", optimizationLevel);
        return restClient.post()
                .uri("/api/internal/v1/quantum/transpile-gates")
                .body(body)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getQuantumResearchSummary() {
        return restClient.get()
                .uri("/api/internal/v1/quantum/research-summary")
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    @SuppressWarnings("unchecked")
    public List<Map<String, Object>> getQuantumHistoricalRuns(int limit) {
        Map<String, Object> dto = restClient.get()
                .uri("/api/internal/v1/quantum/historical-runs?limit={limit}", limit)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
        Object runs = dto.get("runs");
        return runs instanceof List<?> list ? (List<Map<String, Object>>) (List<?>) list : List.of();
    }

    public Map<String, Object> getClassicalVsQuantumReport() {
        return restClient.get()
                .uri("/api/internal/v1/quantum/classical-vs-quantum-report")
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getSeedComparison() {
        return restClient.get()
                .uri("/api/internal/v1/quantum/seed-comparison")
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getResearchCoverage() {
        return restClient.get()
                .uri("/api/internal/v1/research/coverage")
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getResearchMultiSeedSummary(String architecture, String configuration, String metric) {
        return restClient.get()
                .uri("/api/internal/v1/research/summary?architecture={architecture}&configuration={configuration}&metric={metric}",
                        architecture, configuration, metric)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getResearchPerSeedValues(String architecture, String configuration, String metric) {
        return restClient.get()
                .uri("/api/internal/v1/research/seeds?architecture={architecture}&configuration={configuration}&metric={metric}",
                        architecture, configuration, metric)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getResearchExperimentMetadata(String architecture, String configuration, int seed) {
        return restClient.get()
                .uri("/api/internal/v1/research/metadata?architecture={architecture}&configuration={configuration}&seed={seed}",
                        architecture, configuration, seed)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getResearchSignificanceTable() {
        return restClient.get()
                .uri("/api/internal/v1/research/significance")
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> projectEmbeddingsTo2d(String embeddingsPath) {
        Map<String, Object> body = Map.of("embeddings_path", embeddingsPath);
        return restClient.post()
                .uri("/api/internal/v1/quantum/embeddings/project")
                .body(body)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> getRegionalRisk() {
        return restClient.get()
                .uri("/api/internal/v1/sme/regional-risk")
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> explainSupplier(String datasetId, String architecture, long seed,
                                                Map<String, Object> hyperparameters, String checkpointDir, String supplierId) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("dataset_id", datasetId);
        body.put("architecture", architecture);
        body.put("seed", seed);
        body.put("hyperparameters", hyperparameters);
        body.put("checkpoint_dir", checkpointDir);
        body.put("supplier_id", supplierId);
        return restClient.post()
                .uri("/api/internal/v1/models/explain")
                .body(body)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public Map<String, Object> predictSupplierRisk(String datasetId, String architecture, long seed,
                                                    Map<String, Object> hyperparameters, String checkpointDir) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("dataset_id", datasetId);
        body.put("architecture", architecture);
        body.put("seed", seed);
        body.put("hyperparameters", hyperparameters);
        body.put("checkpoint_dir", checkpointDir);
        return restClient.post()
                .uri("/api/internal/v1/models/predict")
                .body(body)
                .retrieve()
                .body(new ParameterizedTypeReference<Map<String, Object>>() {});
    }

    public TaskStatusResponse getTaskStatus(String taskId) {
        PythonTaskStatusDto dto = restClient.get()
                .uri("/api/internal/v1/tasks/{taskId}", taskId)
                .retrieve()
                .body(PythonTaskStatusDto.class);
        return new TaskStatusResponse(dto.task_id(), dto.state(), dto.progress_pct(), dto.message(), dto.result(), dto.error());
    }

    // DTOs matching python-runtime/app/main.py's snake_case JSON field names exactly.
    private record PythonTaskSubmitDto(String task_id) {}
    private record PythonTaskStatusDto(String task_id, String state, Integer progress_pct, String message,
                                        Map<String, Object> result, String error) {}
    private record PythonBenchmarkListDto(List<String> benchmark_ids) {}
    private record PythonBenchmarkPromotionDto(String benchmark_id, String benchmark_path, int num_nodes,
                                                int num_edges, int num_events, int horizon_periods) {}
    private record PythonEmbeddingPublicationDto(String embeddings_path, int num_suppliers, int num_timesteps,
                                                  int embedding_dim, int num_rows) {}
}
