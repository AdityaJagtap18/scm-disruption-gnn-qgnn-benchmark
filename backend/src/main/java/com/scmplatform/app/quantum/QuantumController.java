package com.scmplatform.app.quantum;

import com.scmplatform.app.common.AccessDeniedCustomException;
import com.scmplatform.app.common.ResourceNotFoundException;
import com.scmplatform.app.model.GnnModel;
import com.scmplatform.app.model.ModelRepository;
import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import com.scmplatform.app.security.AuthenticatedUser;
import jakarta.validation.constraints.NotBlank;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Real implementation of the Quantum Engineer workspace's backend
 * surface. Every endpoint here is a thin pass-through to python-runtime
 * adapters that call existing, unmodified `scm_dataset.modeling.quantum_encoding`
 * functions (real PennyLane/Qiskit circuit construction, introspection
 * and transpilation) or read real, already-completed research results
 * on disk -- see `quantum_adapter.py`/`quantum_research_adapter.py` for
 * the research-package call chain. No new quantum research methodology
 * is implemented here.
 *
 * Not project-scoped: circuits/research results are a shared,
 * stateless, read-mostly resource (same reasoning as `BenchmarkController`).
 * The one exception -- discoverable embeddings -- is scoped to the
 * calling user's own published models (`createdBy`), since this
 * platform's single-owner `Project` model has no cross-user/team sharing
 * concept yet; genuinely cross-persona discovery would need that data
 * model change, out of scope here and stated plainly.
 */
@RestController
@RequestMapping("/api/v1/quantum")
public class QuantumController {

    private final PythonRuntimeClient pythonRuntimeClient;
    private final ModelRepository modelRepository;

    public QuantumController(PythonRuntimeClient pythonRuntimeClient, ModelRepository modelRepository) {
        this.pythonRuntimeClient = pythonRuntimeClient;
        this.modelRepository = modelRepository;
    }

    public record CircuitMetricsRequest(@NotBlank String encodingType, int nLayers, @NotBlank String ansatz,
                                         String deviceName) {
        String deviceNameOrDefault() { return deviceName == null || deviceName.isBlank() ? "default.qubit" : deviceName; }
    }
    public record TranspileRequest(@NotBlank String encodingType, int optimizationLevel) {}

    public record EmbeddingSummary(String modelId, String projectId, String architecture, String benchmarkDatasetId,
                                    String embeddingsPath, Instant embeddingsPublishedAt) {
        static EmbeddingSummary from(GnnModel m) {
            return new EmbeddingSummary(m.getId().toString(), m.getProject().getId().toString(), m.getArchitecture(),
                    m.getBenchmarkDatasetId(), m.getEmbeddingsPath(), m.getEmbeddingsPublishedAt());
        }
    }

    @PostMapping("/circuit-metrics")
    public Map<String, Object> circuitMetrics(@RequestBody CircuitMetricsRequest request) {
        return pythonRuntimeClient.getCircuitMetrics(request.encodingType(), request.nLayers(), request.ansatz(),
                request.deviceNameOrDefault());
    }

    @PostMapping("/circuit-gates")
    public Map<String, Object> circuitGates(@RequestBody CircuitMetricsRequest request) {
        return pythonRuntimeClient.getCircuitGates(request.encodingType(), request.nLayers(), request.ansatz(),
                request.deviceNameOrDefault());
    }

    @GetMapping("/capabilities")
    public Map<String, Object> capabilities() {
        return pythonRuntimeClient.getQuantumCapabilities();
    }

    @PostMapping("/transpile")
    public Map<String, Object> transpile(@RequestBody TranspileRequest request) {
        return pythonRuntimeClient.getTranspileComparison(request.encodingType(), request.optimizationLevel());
    }

    @PostMapping("/transpile-gates")
    public Map<String, Object> transpileGates(@RequestBody TranspileRequest request) {
        return pythonRuntimeClient.getTranspileGateLists(request.encodingType(), request.optimizationLevel());
    }

    @GetMapping("/research-summary")
    public Map<String, Object> researchSummary() {
        return pythonRuntimeClient.getQuantumResearchSummary();
    }

    @GetMapping("/historical-runs")
    public List<Map<String, Object>> historicalRuns(@RequestParam(defaultValue = "200") int limit) {
        return pythonRuntimeClient.getQuantumHistoricalRuns(limit);
    }

    @GetMapping("/classical-vs-quantum-report")
    public Map<String, Object> classicalVsQuantumReport() {
        return pythonRuntimeClient.getClassicalVsQuantumReport();
    }

    @GetMapping("/seed-comparison")
    public Map<String, Object> seedComparison() {
        return pythonRuntimeClient.getSeedComparison();
    }

    @GetMapping("/embeddings")
    public List<EmbeddingSummary> myPublishedEmbeddings(@AuthenticationPrincipal AuthenticatedUser principal) {
        return modelRepository.findByCreatedByIdAndEmbeddingsPathIsNotNull(principal.id()).stream()
                .map(EmbeddingSummary::from).toList();
    }

    @PostMapping("/embeddings/{modelId}/project")
    public Map<String, Object> projectEmbeddings(@AuthenticationPrincipal AuthenticatedUser principal,
                                                  @PathVariable UUID modelId) {
        GnnModel model = modelRepository.findById(modelId)
                .orElseThrow(() -> new ResourceNotFoundException("Model not found: " + modelId));
        if (!model.getCreatedBy().getId().equals(principal.id())) {
            throw new AccessDeniedCustomException("Not the publisher of this model's embeddings");
        }
        if (model.getEmbeddingsPath() == null) {
            throw new ResourceNotFoundException("Model has no published embeddings: " + modelId);
        }
        return pythonRuntimeClient.projectEmbeddingsTo2d(model.getEmbeddingsPath());
    }
}
