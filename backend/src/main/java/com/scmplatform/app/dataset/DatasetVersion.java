package com.scmplatform.app.dataset;

import com.scmplatform.app.job.Job;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.user.User;
import jakarta.persistence.*;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

@Entity
@Table(name = "dataset_versions")
public class DatasetVersion {

    @Id
    @GeneratedValue
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "project_id")
    private Project project;

    @Column(name = "version_label", nullable = false)
    private String versionLabel;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "generator_config", nullable = false)
    private Map<String, Object> generatorConfig;

    @Column(nullable = false)
    private long seed;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private DatasetVersionStatus status = DatasetVersionStatus.queued;

    @Column(name = "node_count")
    private Integer nodeCount;

    @Column(name = "edge_count")
    private Integer edgeCount;

    @Column(name = "storage_path")
    private String storagePath;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "validation_report")
    private Map<String, Object> validationReport;

    // Set once this dataset has been promoted into a real, trainable
    // benchmark under data/benchmark/<benchmarkId>/ via benchmark_adapter.py
    // (see infra/postgres/migrations/V5__dataset_versions_benchmark_id.sql).
    // NULL means not promoted yet.
    @Column(name = "benchmark_id")
    private String benchmarkId;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "job_id")
    private Job job;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "created_by")
    private User createdBy;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @PrePersist
    void onCreate() {
        createdAt = Instant.now();
    }

    public UUID getId() { return id; }
    public Project getProject() { return project; }
    public void setProject(Project project) { this.project = project; }
    public String getVersionLabel() { return versionLabel; }
    public void setVersionLabel(String versionLabel) { this.versionLabel = versionLabel; }
    public Map<String, Object> getGeneratorConfig() { return generatorConfig; }
    public void setGeneratorConfig(Map<String, Object> generatorConfig) { this.generatorConfig = generatorConfig; }
    public long getSeed() { return seed; }
    public void setSeed(long seed) { this.seed = seed; }
    public DatasetVersionStatus getStatus() { return status; }
    public void setStatus(DatasetVersionStatus status) { this.status = status; }
    public Integer getNodeCount() { return nodeCount; }
    public void setNodeCount(Integer nodeCount) { this.nodeCount = nodeCount; }
    public Integer getEdgeCount() { return edgeCount; }
    public void setEdgeCount(Integer edgeCount) { this.edgeCount = edgeCount; }
    public String getStoragePath() { return storagePath; }
    public void setStoragePath(String storagePath) { this.storagePath = storagePath; }
    public Map<String, Object> getValidationReport() { return validationReport; }
    public void setValidationReport(Map<String, Object> validationReport) { this.validationReport = validationReport; }
    public String getBenchmarkId() { return benchmarkId; }
    public void setBenchmarkId(String benchmarkId) { this.benchmarkId = benchmarkId; }
    public Job getJob() { return job; }
    public void setJob(Job job) { this.job = job; }
    public User getCreatedBy() { return createdBy; }
    public void setCreatedBy(User createdBy) { this.createdBy = createdBy; }
    public Instant getCreatedAt() { return createdAt; }
}
