package com.scmplatform.app.model;

import com.scmplatform.app.common.ResourceNotFoundException;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.project.ProjectAccessService;
import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import com.scmplatform.app.security.AuthenticatedUser;
import com.scmplatform.app.user.User;
import com.scmplatform.app.user.UserRepository;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/projects/{projectId}/models")
public class ModelController {

    private final ProjectAccessService projectAccessService;
    private final UserRepository userRepository;
    private final ModelRepository modelRepository;
    private final ModelTrainingService modelTrainingService;
    private final ModelPromotionService modelPromotionService;
    private final EmbeddingPublicationService embeddingPublicationService;
    private final PythonRuntimeClient pythonRuntimeClient;

    public ModelController(ProjectAccessService projectAccessService, UserRepository userRepository,
                            ModelRepository modelRepository, ModelTrainingService modelTrainingService,
                            ModelPromotionService modelPromotionService,
                            EmbeddingPublicationService embeddingPublicationService,
                            PythonRuntimeClient pythonRuntimeClient) {
        this.projectAccessService = projectAccessService;
        this.userRepository = userRepository;
        this.modelRepository = modelRepository;
        this.modelTrainingService = modelTrainingService;
        this.modelPromotionService = modelPromotionService;
        this.embeddingPublicationService = embeddingPublicationService;
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    public record TrainModelRequest(@NotBlank String benchmarkDatasetId, @NotBlank String architecture,
                                     @NotNull Long seed, @NotBlank String modelLabel,
                                     Map<String, Object> hyperparameters) {}

    public record ModelResponse(String id, String projectId, String benchmarkDatasetId, String architecture,
                                 long seed, String status, String stage, Map<String, Object> hyperparameters,
                                 Map<String, Object> metrics, String checkpointPath, String jobId,
                                 String embeddingsPath, Instant embeddingsPublishedAt, Instant createdAt) {
        static ModelResponse from(GnnModel m) {
            return new ModelResponse(m.getId().toString(), m.getProject().getId().toString(), m.getBenchmarkDatasetId(),
                    m.getArchitecture(), m.getSeed(), m.getStatus().name(), m.getStage().name(),
                    m.getHyperparameters(), m.getMetrics(), m.getCheckpointPath(),
                    m.getJob() != null ? m.getJob().getId().toString() : null,
                    m.getEmbeddingsPath(), m.getEmbeddingsPublishedAt(), m.getCreatedAt());
        }
    }

    private Project requireOwnedProject(UUID projectId, UUID requesterId) {
        return projectAccessService.requireAccess(projectId, requesterId);
    }

    private Project requireWriteAccess(UUID projectId, UUID requesterId) {
        return projectAccessService.requireWriteAccess(projectId, requesterId);
    }

    @GetMapping
    public List<ModelResponse> list(@AuthenticationPrincipal AuthenticatedUser principal, @PathVariable UUID projectId) {
        requireOwnedProject(projectId, principal.id());
        return modelRepository.findByProjectId(projectId).stream().map(ModelResponse::from).toList();
    }

    @PostMapping("/train")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public ModelResponse train(@AuthenticationPrincipal AuthenticatedUser principal,
                                @PathVariable UUID projectId,
                                @Valid @RequestBody TrainModelRequest request) {
        Project project = requireWriteAccess(projectId, principal.id());
        User requester = userRepository.findById(principal.id())
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
        GnnModel model = modelTrainingService.submit(project, requester, request.benchmarkDatasetId(),
                request.architecture(), request.seed(), request.modelLabel(), request.hyperparameters());
        return ModelResponse.from(model);
    }

    @PostMapping("/{modelId}/promote")
    public ModelResponse promote(@AuthenticationPrincipal AuthenticatedUser principal,
                                  @PathVariable UUID projectId, @PathVariable UUID modelId) {
        requireWriteAccess(projectId, principal.id());
        return ModelResponse.from(modelPromotionService.promote(projectId, modelId));
    }

    @PostMapping("/{modelId}/rollback")
    public ModelResponse rollback(@AuthenticationPrincipal AuthenticatedUser principal,
                                   @PathVariable UUID projectId, @PathVariable UUID modelId) {
        requireWriteAccess(projectId, principal.id());
        return ModelResponse.from(modelPromotionService.rollback(projectId, modelId));
    }

    @PostMapping("/{modelId}/archive")
    public ModelResponse archive(@AuthenticationPrincipal AuthenticatedUser principal,
                                  @PathVariable UUID projectId, @PathVariable UUID modelId) {
        requireWriteAccess(projectId, principal.id());
        return ModelResponse.from(modelPromotionService.archive(projectId, modelId));
    }

    @GetMapping("/{modelId}/explain")
    public Map<String, Object> explain(@AuthenticationPrincipal AuthenticatedUser principal,
                                        @PathVariable UUID projectId, @PathVariable UUID modelId,
                                        @RequestParam @NotBlank String supplierId) {
        Project project = requireOwnedProject(projectId, principal.id());
        GnnModel model = modelRepository.findById(modelId)
                .filter(m -> m.getProject().getId().equals(project.getId()))
                .orElseThrow(() -> new ResourceNotFoundException("Model not found in project " + projectId + ": " + modelId));
        if (model.getStatus() != ModelStatus.completed) {
            throw new IllegalArgumentException("Model is not completed (status: " + model.getStatus() + "); no checkpoint to explain");
        }
        String pythonArchitecture = ModelTrainingService.ARCHITECTURE_TO_PYTHON_NAME.get(model.getArchitecture());
        String checkpointDir = java.nio.file.Paths.get(model.getCheckpointPath()).getParent().toString();
        return pythonRuntimeClient.explainSupplier(model.getBenchmarkDatasetId(), pythonArchitecture, model.getSeed(),
                model.getHyperparameters(), checkpointDir, supplierId);
    }

    @GetMapping("/{modelId}/predict-risk")
    public Map<String, Object> predictRisk(@AuthenticationPrincipal AuthenticatedUser principal,
                                            @PathVariable UUID projectId, @PathVariable UUID modelId) {
        Project project = requireOwnedProject(projectId, principal.id());
        GnnModel model = modelRepository.findById(modelId)
                .filter(m -> m.getProject().getId().equals(project.getId()))
                .orElseThrow(() -> new ResourceNotFoundException("Model not found in project " + projectId + ": " + modelId));
        if (model.getStatus() != ModelStatus.completed) {
            throw new IllegalArgumentException("Model is not completed (status: " + model.getStatus() + "); no checkpoint to predict with");
        }
        String pythonArchitecture = ModelTrainingService.ARCHITECTURE_TO_PYTHON_NAME.get(model.getArchitecture());
        String checkpointDir = java.nio.file.Paths.get(model.getCheckpointPath()).getParent().toString();
        return pythonRuntimeClient.predictSupplierRisk(model.getBenchmarkDatasetId(), pythonArchitecture, model.getSeed(),
                model.getHyperparameters(), checkpointDir);
    }

    @PostMapping("/{modelId}/publish-embeddings")
    public ModelResponse publishEmbeddings(@AuthenticationPrincipal AuthenticatedUser principal,
                                            @PathVariable UUID projectId, @PathVariable UUID modelId) {
        Project project = requireWriteAccess(projectId, principal.id());
        GnnModel model = modelRepository.findById(modelId)
                .filter(m -> m.getProject().getId().equals(project.getId()))
                .orElseThrow(() -> new ResourceNotFoundException("Model not found in project " + projectId + ": " + modelId));
        return ModelResponse.from(embeddingPublicationService.publish(model));
    }
}
