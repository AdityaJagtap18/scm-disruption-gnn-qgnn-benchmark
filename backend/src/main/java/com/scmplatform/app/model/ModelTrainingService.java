package com.scmplatform.app.model;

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
import java.util.UUID;

@Service
public class ModelTrainingService {

    // Our own stored architecture name vs. the Python runtime's internal
    // name (scm_dataset.modeling.model_registry's dispatch keys) — kept
    // separate so `models.architecture`'s DB CHECK constraint
    // ('graphsage','gat','gcn','qgnn') stays meaningful on its own terms
    // rather than mirroring an internal Python module's naming exactly.
    public static final Map<String, String> ARCHITECTURE_TO_PYTHON_NAME = Map.of(
            "graphsage", "hetero_graphsage",
            "gat", "gat",
            "gcn", "gcn"
    );
    public static final Set<String> ALLOWED_ARCHITECTURES = ARCHITECTURE_TO_PYTHON_NAME.keySet();

    private final JobRepository jobRepository;
    private final ModelRepository modelRepository;
    private final PythonRuntimeClient pythonRuntimeClient;

    public ModelTrainingService(JobRepository jobRepository, ModelRepository modelRepository,
                                 PythonRuntimeClient pythonRuntimeClient) {
        this.jobRepository = jobRepository;
        this.modelRepository = modelRepository;
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @Transactional
    public GnnModel submit(Project project, User requestedBy, String benchmarkDatasetId, String architecture,
                            long seed, String modelLabel, Map<String, Object> hyperparameters) {
        if (!ALLOWED_ARCHITECTURES.contains(architecture)) {
            throw new IllegalArgumentException("Unknown architecture '" + architecture + "'. Allowed: " + ALLOWED_ARCHITECTURES);
        }

        Job job = new Job();
        job.setProject(project);
        job.setJobType("gnn_training");
        job.setStatus(JobStatus.queued);
        Map<String, Object> payload = new java.util.HashMap<>();
        payload.put("benchmarkDatasetId", benchmarkDatasetId);
        payload.put("architecture", architecture);
        payload.put("seed", seed);
        payload.put("modelLabel", modelLabel);
        job.setPayload(payload);
        job.setCreatedBy(requestedBy);
        job = jobRepository.save(job);

        GnnModel model = new GnnModel();
        model.setProject(project);
        model.setBenchmarkDatasetId(benchmarkDatasetId);
        model.setArchitecture(architecture);
        model.setHyperparameters(hyperparameters == null ? Map.of() : hyperparameters);
        model.setSeed(seed);
        model.setStatus(ModelStatus.queued);
        model.setJob(job);
        model.setCreatedBy(requestedBy);
        model = modelRepository.save(model);

        PythonRuntimeClient.TaskSubmitResponse submitResponse = pythonRuntimeClient.submitGnnTraining(
                benchmarkDatasetId, ARCHITECTURE_TO_PYTHON_NAME.get(architecture), seed, modelLabel, hyperparameters);

        job.setCeleryTaskId(submitResponse.taskId());
        job.setStatus(JobStatus.running);
        job.setStartedAt(Instant.now());
        jobRepository.save(job);

        model.setStatus(ModelStatus.training);
        return modelRepository.save(model);
    }
}
