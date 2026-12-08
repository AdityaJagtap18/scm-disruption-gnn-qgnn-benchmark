package com.scmplatform.app.model;

import com.scmplatform.app.common.ResourceNotFoundException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

/**
 * Real implementation of the "Promote to production" / "Rollback" actions
 * from UI design/quantum-supply-prototype/data-scientist/model-registry.html
 * (previously mock-only client-side state). Mirrors that prototype's own
 * semantics exactly: at most one `production` model per project --
 * promoting one demotes any existing production model to `staging`.
 */
@Service
public class ModelPromotionService {

    private final ModelRepository modelRepository;

    public ModelPromotionService(ModelRepository modelRepository) {
        this.modelRepository = modelRepository;
    }

    @Transactional
    public GnnModel promote(UUID projectId, UUID modelId) {
        GnnModel model = requireModelInProject(projectId, modelId);
        if (model.getStatus() != ModelStatus.completed) {
            throw new IllegalArgumentException("Only a completed model can be promoted to production (status is " + model.getStatus() + ")");
        }
        List<GnnModel> existing = modelRepository.findByProjectId(projectId);
        for (GnnModel other : existing) {
            if (!other.getId().equals(model.getId()) && other.getStage() == ModelStage.production) {
                other.setStage(ModelStage.staging);
                modelRepository.save(other);
            }
        }
        model.setStage(ModelStage.production);
        return modelRepository.save(model);
    }

    @Transactional
    public GnnModel rollback(UUID projectId, UUID modelId) {
        GnnModel model = requireModelInProject(projectId, modelId);
        if (model.getStage() != ModelStage.production) {
            throw new IllegalArgumentException("Only a production model can be rolled back (current stage is " + model.getStage() + ")");
        }
        model.setStage(ModelStage.archived);
        return modelRepository.save(model);
    }

    /**
     * Experiment Manager's "archive" action -- archives any non-production
     * experiment directly (production models must go through rollback()
     * first, preserving the "at most one production model" invariant
     * rather than letting archive silently bypass it).
     */
    @Transactional
    public GnnModel archive(UUID projectId, UUID modelId) {
        GnnModel model = requireModelInProject(projectId, modelId);
        if (model.getStage() == ModelStage.production) {
            throw new IllegalArgumentException("A production model must be rolled back before it can be archived");
        }
        model.setStage(ModelStage.archived);
        return modelRepository.save(model);
    }

    private GnnModel requireModelInProject(UUID projectId, UUID modelId) {
        GnnModel model = modelRepository.findById(modelId)
                .orElseThrow(() -> new ResourceNotFoundException("Model not found: " + modelId));
        if (!model.getProject().getId().equals(projectId)) {
            throw new ResourceNotFoundException("Model not found in project " + projectId + ": " + modelId);
        }
        return model;
    }
}
