package com.scmplatform.app.model;

import com.scmplatform.app.dataset.DatasetVersion;
import com.scmplatform.app.job.Job;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.user.User;
import jakarta.persistence.*;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

/**
 * Named GnnModel, not Model, to avoid clashing with common framework
 * "Model" types (e.g. Spring MVC's) elsewhere in the codebase.
 */
@Entity
@Table(name = "models")
public class GnnModel {

    @Id
    @GeneratedValue
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "project_id")
    private Project project;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "dataset_version_id")
    private DatasetVersion datasetVersion;

    // On-disk benchmark id actually used for training (data/benchmark/<id>/)
    // — see infra/postgres/migrations/V4__models_benchmark_dataset_id.sql
    // for why this is separate from dataset_version_id today.
    @Column(name = "benchmark_dataset_id")
    private String benchmarkDatasetId;

    @Column(nullable = false)
    private String architecture;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(nullable = false)
    private Map<String, Object> hyperparameters;

    @Column(nullable = false)
    private long seed;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private ModelStatus status = ModelStatus.queued;

    @JdbcTypeCode(SqlTypes.JSON)
    private Map<String, Object> metrics;

    @Column(name = "checkpoint_path")
    private String checkpointPath;

    // "Publish embeddings to Quantum Engineer" (Model Registry) -- see
    // infra/postgres/migrations/V6__models_embeddings_published.sql and
    // EmbeddingPublicationService. NULL means not published yet.
    @Column(name = "embeddings_path")
    private String embeddingsPath;

    @Column(name = "embeddings_published_at")
    private Instant embeddingsPublishedAt;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private ModelStage stage = ModelStage.staging;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "job_id")
    private Job job;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "created_by")
    private User createdBy;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    @PrePersist
    void onCreate() {
        createdAt = Instant.now();
        updatedAt = createdAt;
    }

    @PreUpdate
    void onUpdate() {
        updatedAt = Instant.now();
    }

    public UUID getId() { return id; }
    public Project getProject() { return project; }
    public void setProject(Project project) { this.project = project; }
    public DatasetVersion getDatasetVersion() { return datasetVersion; }
    public void setDatasetVersion(DatasetVersion datasetVersion) { this.datasetVersion = datasetVersion; }
    public String getBenchmarkDatasetId() { return benchmarkDatasetId; }
    public void setBenchmarkDatasetId(String benchmarkDatasetId) { this.benchmarkDatasetId = benchmarkDatasetId; }
    public String getArchitecture() { return architecture; }
    public void setArchitecture(String architecture) { this.architecture = architecture; }
    public Map<String, Object> getHyperparameters() { return hyperparameters; }
    public void setHyperparameters(Map<String, Object> hyperparameters) { this.hyperparameters = hyperparameters; }
    public long getSeed() { return seed; }
    public void setSeed(long seed) { this.seed = seed; }
    public ModelStatus getStatus() { return status; }
    public void setStatus(ModelStatus status) { this.status = status; }
    public Map<String, Object> getMetrics() { return metrics; }
    public void setMetrics(Map<String, Object> metrics) { this.metrics = metrics; }
    public String getCheckpointPath() { return checkpointPath; }
    public void setCheckpointPath(String checkpointPath) { this.checkpointPath = checkpointPath; }
    public String getEmbeddingsPath() { return embeddingsPath; }
    public void setEmbeddingsPath(String embeddingsPath) { this.embeddingsPath = embeddingsPath; }
    public Instant getEmbeddingsPublishedAt() { return embeddingsPublishedAt; }
    public void setEmbeddingsPublishedAt(Instant embeddingsPublishedAt) { this.embeddingsPublishedAt = embeddingsPublishedAt; }
    public ModelStage getStage() { return stage; }
    public void setStage(ModelStage stage) { this.stage = stage; }
    public Job getJob() { return job; }
    public void setJob(Job job) { this.job = job; }
    public User getCreatedBy() { return createdBy; }
    public void setCreatedBy(User createdBy) { this.createdBy = createdBy; }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }
}
