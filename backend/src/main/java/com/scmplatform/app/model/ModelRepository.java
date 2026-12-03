package com.scmplatform.app.model;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface ModelRepository extends JpaRepository<GnnModel, UUID> {
    List<GnnModel> findByProjectId(UUID projectId);
    Optional<GnnModel> findByJobId(UUID jobId);
    List<GnnModel> findByCreatedByIdAndEmbeddingsPathIsNotNull(UUID createdById);
}
