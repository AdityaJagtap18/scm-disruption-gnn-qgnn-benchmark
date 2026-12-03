package com.scmplatform.app.dataset;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface DatasetVersionRepository extends JpaRepository<DatasetVersion, UUID> {
    List<DatasetVersion> findByProjectId(UUID projectId);
    Optional<DatasetVersion> findByJobId(UUID jobId);
}
