package com.scmplatform.app.model;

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
 * Same polling pattern as DatasetGenerationJobPoller, for "gnn_training"
 * jobs — see that class's javadoc for why this is a poll (not a push) and
 * what would replace it later.
 */
@Component
public class ModelTrainingJobPoller {

    private static final Logger log = LoggerFactory.getLogger(ModelTrainingJobPoller.class);

    private final JobRepository jobRepository;
    private final ModelRepository modelRepository;
    private final PythonRuntimeClient pythonRuntimeClient;

    public ModelTrainingJobPoller(JobRepository jobRepository, ModelRepository modelRepository,
                                   PythonRuntimeClient pythonRuntimeClient) {
        this.jobRepository = jobRepository;
        this.modelRepository = modelRepository;
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @Scheduled(fixedDelayString = "${platform.job-poller.fixed-delay-ms:3000}")
    @Transactional
    public void pollRunningJobs() {
        for (Job job : jobRepository.findByJobTypeAndStatusAndCeleryTaskIdIsNotNull("gnn_training", JobStatus.running)) {
            try {
                pollOne(job);
            } catch (Exception ex) {
                log.warn("Failed to poll training job {} (celery task {}): {}", job.getId(), job.getCeleryTaskId(), ex.getMessage());
            }
        }
    }

    private void pollOne(Job job) {
        PythonRuntimeClient.TaskStatusResponse status = pythonRuntimeClient.getTaskStatus(job.getCeleryTaskId());

        switch (status.state()) {
            case "PENDING" -> { }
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
                applyToModel(job, status.result());
            }
            case "FAILURE" -> {
                job.setStatus(JobStatus.failed);
                job.setErrorMessage(status.error());
                job.setFinishedAt(Instant.now());
                modelRepository.findByJobId(job.getId()).ifPresent(m -> {
                    m.setStatus(ModelStatus.failed);
                    modelRepository.save(m);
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
    private void applyToModel(Job job, Map<String, Object> result) {
        modelRepository.findByJobId(job.getId()).ifPresent(m -> {
            m.setStatus(ModelStatus.completed);
            if (result != null) {
                if (result.get("checkpoint_path") instanceof String s) m.setCheckpointPath(s);
                Map<String, Object> metrics = new java.util.HashMap<>();
                if (result.get("best_val_pr_auc") != null) metrics.put("bestValPrAuc", result.get("best_val_pr_auc"));
                if (result.get("best_epoch") != null) metrics.put("bestEpoch", result.get("best_epoch"));
                if (result.get("validation_metrics") != null) metrics.put("validation", result.get("validation_metrics"));
                if (result.get("test_metrics") != null) metrics.put("test", result.get("test_metrics"));
                m.setMetrics(metrics);
            }
            modelRepository.save(m);
        });
    }
}
