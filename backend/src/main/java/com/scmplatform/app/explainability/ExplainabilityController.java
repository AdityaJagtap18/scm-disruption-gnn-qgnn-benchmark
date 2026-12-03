package com.scmplatform.app.explainability;

import com.scmplatform.app.common.AccessDeniedCustomException;
import com.scmplatform.app.common.ResourceNotFoundException;
import com.scmplatform.app.dataset.DatasetVersion;
import com.scmplatform.app.dataset.DatasetVersionRepository;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.project.ProjectRepository;
import com.scmplatform.app.security.AuthenticatedUser;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

/**
 * Explainability endpoints for the Data Engineer persona. Rule Registry is a
 * static, code-derived catalog (see GenerationRuleCatalog). The per-dataset
 * endpoints reuse the EXISTING DatasetVersion entity as the "generation run"
 * record -- its own stored seed/generatorConfig/validationReport ARE the
 * effective-configuration and reproducibility record; no new GenerationRun
 * table is introduced.
 */
@RestController
public class ExplainabilityController {

    private final GenerationRuleCatalog ruleCatalog;
    private final RuleNodeCatalog ruleNodeCatalog;
    private final ProjectRepository projectRepository;
    private final DatasetVersionRepository datasetVersionRepository;

    public ExplainabilityController(GenerationRuleCatalog ruleCatalog, RuleNodeCatalog ruleNodeCatalog,
                                     ProjectRepository projectRepository,
                                     DatasetVersionRepository datasetVersionRepository) {
        this.ruleCatalog = ruleCatalog;
        this.ruleNodeCatalog = ruleNodeCatalog;
        this.projectRepository = projectRepository;
        this.datasetVersionRepository = datasetVersionRepository;
    }

    @GetMapping("/api/v1/explainability/rules")
    public List<GenerationRule> rules() {
        return ruleCatalog.all();
    }

    /** The deepened hierarchical Rule Explorer tree (see RuleNodeCatalog). */
    @GetMapping("/api/v1/explainability/rule-tree")
    public List<RuleNode> ruleTree() {
        return ruleNodeCatalog.all();
    }

    @GetMapping("/api/v1/projects/{projectId}/datasets/{datasetId}/explainability/rules")
    public List<GenerationRule> rulesForDataset(@AuthenticationPrincipal AuthenticatedUser principal,
                                                 @PathVariable UUID projectId, @PathVariable UUID datasetId) {
        requireOwnedProject(projectId, principal.id());
        DatasetVersion dataset = requireDatasetInProject(projectId, datasetId);
        boolean eventsEnabled = isEventsEnabled(dataset);
        return ruleCatalog.all().stream()
                .filter(r -> eventsEnabled || !"risk_and_disruption".equals(r.category()))
                .toList();
    }

    @SuppressWarnings("unchecked")
    private boolean isEventsEnabled(DatasetVersion dataset) {
        if (dataset.getGeneratorConfig() == null) {
            return false;
        }
        Object events = dataset.getGeneratorConfig().get("events");
        if (!(events instanceof java.util.Map<?, ?> eventsMap)) {
            return false;
        }
        Object enabled = eventsMap.get("enabled");
        return Boolean.TRUE.equals(enabled);
    }

    private Project requireOwnedProject(UUID projectId, UUID requesterId) {
        Project project = projectRepository.findById(projectId)
                .orElseThrow(() -> new ResourceNotFoundException("Project not found: " + projectId));
        if (!project.getOwner().getId().equals(requesterId)) {
            throw new AccessDeniedCustomException("Not a member of this project");
        }
        return project;
    }

    private DatasetVersion requireDatasetInProject(UUID projectId, UUID datasetId) {
        DatasetVersion dataset = datasetVersionRepository.findById(datasetId)
                .orElseThrow(() -> new ResourceNotFoundException("Dataset version not found: " + datasetId));
        if (!dataset.getProject().getId().equals(projectId)) {
            throw new ResourceNotFoundException("Dataset version not found in project " + projectId + ": " + datasetId);
        }
        return dataset;
    }
}
