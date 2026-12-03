package com.scmplatform.app.dataset;

import com.scmplatform.app.job.Job;
import com.scmplatform.app.job.JobRepository;
import com.scmplatform.app.job.JobStatus;
import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.Map;

/**
 * Polls the Python runtime for every "dataset_generation" job currently
 * marked `running`, and reflects its Celery task state back into the
 * `jobs` row (which JobController's SSE endpoint already serves) and the
 * linked `dataset_versions` row. A later increment can replace this poll
 * with a push (Postgres LISTEN/NOTIFY, or Celery publishing straight to a
 * queue this service consumes) without changing either downstream contract.
 */
@Component
public class DatasetGenerationJobPoller {

    private static final Logger log = LoggerFactory.getLogger(DatasetGenerationJobPoller.class);

    private final JobRepository jobRepository;
    private final DatasetVersionRepository datasetVersionRepository;
    private final PythonRuntimeClient pythonRuntimeClient;

    public DatasetGenerationJobPoller(JobRepository jobRepository,
                                       DatasetVersionRepository datasetVersionRepository,
                                       PythonRuntimeClient pythonRuntimeClient) {
        this.jobRepository = jobRepository;
        this.datasetVersionRepository = datasetVersionRepository;
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @Scheduled(fixedDelayString = "${platform.job-poller.fixed-delay-ms:3000}")
    @Transactional
    public void pollRunningJobs() {
        for (Job job : jobRepository.findByJobTypeAndStatusAndCeleryTaskIdIsNotNull("dataset_generation", JobStatus.running)) {
            try {
                pollOne(job);
            } catch (Exception ex) {
                // One job's polling failure (e.g. python-runtime briefly
                // unreachable) must not stop the others from being polled.
                log.warn("Failed to poll job {} (celery task {}): {}", job.getId(), job.getCeleryTaskId(), ex.getMessage());
            }
        }
    }

    private void pollOne(Job job) {
        PythonRuntimeClient.TaskStatusResponse status = pythonRuntimeClient.getTaskStatus(job.getCeleryTaskId());

        switch (status.state()) {
            case "PENDING" -> { /* queued on the Celery side too; nothing to update yet */ }
            case "STARTED", "PROGRESS", "RETRY" -> {
                if (status.progressPct() != null) {
                    job.setProgressPct((short) (int) status.progressPct());
                }
            }
            case "SUCCESS" -> {
                job.setStatus(JobStatus.completed);
                job.setProgressPct((short) 100);
                job.setResult(status.result());
                job.setFinishedAt(Instant.now());
                applyToDatasetVersion(job, status.result());
            }
            case "FAILURE" -> {
                job.setStatus(JobStatus.failed);
                job.setErrorMessage(status.error());
                job.setFinishedAt(Instant.now());
                datasetVersionRepository.findByJobId(job.getId()).ifPresent(dv -> {
                    dv.setStatus(DatasetVersionStatus.failed);
                    datasetVersionRepository.save(dv);
                });
            }
            case "REVOKED" -> {
                job.setStatus(JobStatus.cancelled);
                job.setFinishedAt(Instant.now());
            }
            default -> log.warn("Unrecognized Celery state '{}' for job {}", status.state(), job.getId());
        }
        jobRepository.save(job);
    }

    @SuppressWarnings("unchecked")
    private void applyToDatasetVersion(Job job, Map<String, Object> result) {
        datasetVersionRepository.findByJobId(job.getId()).ifPresent(dv -> {
            dv.setStatus(DatasetVersionStatus.ready);
            if (result != null) {
                if (result.get("node_count") instanceof Number n) dv.setNodeCount(n.intValue());
                if (result.get("edge_count") instanceof Number n) dv.setEdgeCount(n.intValue());
                if (result.get("output_dir") instanceof String s) dv.setStoragePath(s);
                if (result.get("validation_report") instanceof Map<?, ?> vr) dv.setValidationReport((Map<String, Object>) vr);
            }
            datasetVersionRepository.save(dv);
        });
    }
}
