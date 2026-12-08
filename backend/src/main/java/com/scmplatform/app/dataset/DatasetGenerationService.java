package com.scmplatform.app.dataset;

import com.scmplatform.app.job.Job;
import com.scmplatform.app.job.JobRepository;
import com.scmplatform.app.job.JobStatus;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import com.scmplatform.app.user.User;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.Map;
import java.util.Set;

/**
 * The one allowed set of generator configs a request may name — mirrors
 * python-runtime/app/adapters/dataset_adapter.py's own ALLOWED_CONFIG_NAMES
 * allowlist, so a bad request is rejected here before an HTTP round trip to
 * the Python runtime (which independently re-checks the same allowlist).
 */
@Service
public class DatasetGenerationService {

    public static final Set<String> ALLOWED_CONFIG_NAMES = Set.of("base.yaml", "normal.yaml", "black_swan.yaml");

    private final JobRepository jobRepository;
    private final DatasetVersionRepository datasetVersionRepository;
    private final PythonRuntimeClient pythonRuntimeClient;

    public DatasetGenerationService(JobRepository jobRepository,
                                     DatasetVersionRepository datasetVersionRepository,
                                     PythonRuntimeClient pythonRuntimeClient) {
        this.jobRepository = jobRepository;
        this.datasetVersionRepository = datasetVersionRepository;
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @Transactional
    public DatasetVersion submit(Project project, User requestedBy, String configName, Integer seed, String versionLabel) {
        if (!ALLOWED_CONFIG_NAMES.contains(configName)) {
            throw new IllegalArgumentException("Unknown generator config '" + configName + "'. Allowed: " + ALLOWED_CONFIG_NAMES);
        }

        Job job = new Job();
        job.setProject(project);
        job.setJobType("dataset_generation");
        job.setStatus(JobStatus.queued);
        Map<String, Object> payload = new java.util.HashMap<>();
        payload.put("configName", configName);
        payload.put("seed", seed);
        payload.put("versionLabel", versionLabel);
        job.setPayload(payload);
        job.setCreatedBy(requestedBy);
        job = jobRepository.save(job);

        DatasetVersion datasetVersion = new DatasetVersion();
        datasetVersion.setProject(project);
        datasetVersion.setVersionLabel(versionLabel);
        datasetVersion.setGeneratorConfig(Map.of("configName", configName, "requestedSeed", seed == null ? "default" : seed));
        datasetVersion.setSeed(seed == null ? 0 : seed);
        datasetVersion.setStatus(DatasetVersionStatus.queued);
        datasetVersion.setJob(job);
        datasetVersion.setCreatedBy(requestedBy);
        datasetVersion = datasetVersionRepository.save(datasetVersion);

        // Submit to the Python runtime only after both rows are durably
        // saved, so a crash between "job created" and "submitted" leaves a
        // recoverable queued job rather than an orphaned Celery task.
        PythonRuntimeClient.TaskSubmitResponse submitResponse =
                pythonRuntimeClient.submitDatasetGeneration(configName, seed, versionLabel);

        job.setCeleryTaskId(submitResponse.taskId());
        job.setStatus(JobStatus.running);
        job.setStartedAt(Instant.now());
        jobRepository.save(job);

        datasetVersion.setStatus(DatasetVersionStatus.generating);
        return datasetVersionRepository.save(datasetVersion);
    }
}
