package com.scmplatform.app.dataset;

import com.scmplatform.app.common.AccessDeniedCustomException;
import com.scmplatform.app.common.ResourceNotFoundException;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.project.ProjectRepository;
import com.scmplatform.app.security.AuthenticatedUser;
import com.scmplatform.app.user.User;
import com.scmplatform.app.user.UserRepository;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/projects/{projectId}/datasets")
public class DatasetController {

    private final ProjectRepository projectRepository;
    private final UserRepository userRepository;
    private final DatasetVersionRepository datasetVersionRepository;
    private final DatasetGenerationService datasetGenerationService;
    private final DatasetArtifactService datasetArtifactService;
    private final DatasetBenchmarkPromotionService datasetBenchmarkPromotionService;

    public DatasetController(ProjectRepository projectRepository, UserRepository userRepository,
                              DatasetVersionRepository datasetVersionRepository,
                              DatasetGenerationService datasetGenerationService,
                              DatasetArtifactService datasetArtifactService,
                              DatasetBenchmarkPromotionService datasetBenchmarkPromotionService) {
        this.projectRepository = projectRepository;
        this.userRepository = userRepository;
        this.datasetVersionRepository = datasetVersionRepository;
        this.datasetGenerationService = datasetGenerationService;
        this.datasetArtifactService = datasetArtifactService;
        this.datasetBenchmarkPromotionService = datasetBenchmarkPromotionService;
    }

    public record GenerateDatasetRequest(@NotBlank String configName, Integer seed, @NotBlank String versionLabel) {}

    public record DatasetVersionResponse(String id, String projectId, String versionLabel, String status,
                                          Integer nodeCount, Integer edgeCount, String storagePath,
                                          Map<String, Object> validationReport, Map<String, Object> generatorConfig,
                                          String benchmarkId, Instant createdAt) {
        static DatasetVersionResponse from(DatasetVersion dv) {
            return new DatasetVersionResponse(dv.getId().toString(), dv.getProject().getId().toString(),
                    dv.getVersionLabel(), dv.getStatus().name(), dv.getNodeCount(), dv.getEdgeCount(),
                    dv.getStoragePath(), dv.getValidationReport(), dv.getGeneratorConfig(), dv.getBenchmarkId(),
                    dv.getCreatedAt());
        }
    }

    private Project requireOwnedProject(UUID projectId, UUID requesterId) {
        Project project = projectRepository.findById(projectId)
                .orElseThrow(() -> new ResourceNotFoundException("Project not found: " + projectId));
        if (!project.getOwner().getId().equals(requesterId)) {
            throw new AccessDeniedCustomException("Not a member of this project");
        }
        return project;
    }

    @GetMapping
    public List<DatasetVersionResponse> list(@AuthenticationPrincipal AuthenticatedUser principal, @PathVariable UUID projectId) {
        requireOwnedProject(projectId, principal.id());
        return datasetVersionRepository.findByProjectId(projectId).stream().map(DatasetVersionResponse::from).toList();
    }

    @PostMapping("/generate")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public DatasetVersionResponse generate(@AuthenticationPrincipal AuthenticatedUser principal,
                                            @PathVariable UUID projectId,
                                            @Valid @RequestBody GenerateDatasetRequest request) {
        Project project = requireOwnedProject(projectId, principal.id());
        User requester = userRepository.findById(principal.id())
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
        DatasetVersion datasetVersion = datasetGenerationService.submit(
                project, requester, request.configName(), request.seed(), request.versionLabel());
        return DatasetVersionResponse.from(datasetVersion);
    }

    private DatasetVersion requireDatasetInProject(UUID projectId, UUID datasetId) {
        DatasetVersion dataset = datasetVersionRepository.findById(datasetId)
                .orElseThrow(() -> new ResourceNotFoundException("Dataset version not found: " + datasetId));
        if (!dataset.getProject().getId().equals(projectId)) {
            throw new ResourceNotFoundException("Dataset version not found in project " + projectId + ": " + datasetId);
        }
        return dataset;
    }

    @GetMapping("/{datasetId}/files")
    public List<DatasetArtifactService.ArtifactFile> listFiles(@AuthenticationPrincipal AuthenticatedUser principal,
                                                                @PathVariable UUID projectId, @PathVariable UUID datasetId) {
        requireOwnedProject(projectId, principal.id());
        DatasetVersion dataset = requireDatasetInProject(projectId, datasetId);
        return datasetArtifactService.listFiles(dataset);
    }

    @GetMapping("/{datasetId}/files/preview")
    public DatasetArtifactService.CsvPreview previewFile(@AuthenticationPrincipal AuthenticatedUser principal,
                                                          @PathVariable UUID projectId, @PathVariable UUID datasetId,
                                                          @RequestParam String path,
                                                          @RequestParam(defaultValue = "50") int limit) {
        requireOwnedProject(projectId, principal.id());
        DatasetVersion dataset = requireDatasetInProject(projectId, datasetId);
        int safeLimit = Math.max(1, Math.min(limit, 500));
        return datasetArtifactService.previewCsv(dataset, path, safeLimit);
    }

    @PostMapping("/{datasetId}/promote-to-benchmark")
    public DatasetVersionResponse promoteToBenchmark(@AuthenticationPrincipal AuthenticatedUser principal,
                                                      @PathVariable UUID projectId, @PathVariable UUID datasetId) {
        requireOwnedProject(projectId, principal.id());
        DatasetVersion dataset = requireDatasetInProject(projectId, datasetId);
        return DatasetVersionResponse.from(datasetBenchmarkPromotionService.promote(dataset));
    }
}
