package com.scmplatform.app;

import com.scmplatform.app.dataset.*;
import com.scmplatform.app.job.Job;
import com.scmplatform.app.job.JobRepository;
import com.scmplatform.app.job.JobStatus;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.project.ProjectRepository;
import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import com.scmplatform.app.user.User;
import com.scmplatform.app.user.UserRepository;
import com.scmplatform.app.user.UserRole;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;

@SpringBootTest
@ActiveProfiles("test")
class DatasetGenerationJobPollerTest {

    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private JobRepository jobRepository;
    @Autowired private DatasetVersionRepository datasetVersionRepository;
    @Autowired private DatasetGenerationJobPoller poller;
    @Autowired private PasswordEncoder passwordEncoder;
    @MockBean private PythonRuntimeClient pythonRuntimeClient;

    private User saveUser(String email) {
        User u = new User();
        u.setEmail(email);
        u.setPasswordHash(passwordEncoder.encode("x"));
        u.setDisplayName("Dev");
        u.setRole(UserRole.DATA_ENGINEER);
        return userRepository.save(u);
    }

    @Test
    void successfulCeleryTask_marksJobCompletedAndDatasetVersionReady() {
        User owner = saveUser("poller-success@dev.local");
        Project project = new Project();
        project.setName("Poller test project");
        project.setOwner(owner);
        project = projectRepository.save(project);

        Job job = new Job();
        job.setProject(project);
        job.setJobType("dataset_generation");
        job.setStatus(JobStatus.running);
        job.setPayload(Map.of("configName", "base.yaml"));
        job.setCeleryTaskId("celery-task-success");
        job.setCreatedBy(owner);
        job = jobRepository.save(job);

        DatasetVersion dv = new DatasetVersion();
        dv.setProject(project);
        dv.setVersionLabel("v-success");
        dv.setGeneratorConfig(Map.of("configName", "base.yaml"));
        dv.setStatus(DatasetVersionStatus.generating);
        dv.setJob(job);
        dv.setCreatedBy(owner);
        datasetVersionRepository.save(dv);

        when(pythonRuntimeClient.getTaskStatus(eq("celery-task-success"))).thenReturn(
                new PythonRuntimeClient.TaskStatusResponse("celery-task-success", "SUCCESS", 100, null,
                        Map.of("node_count", 2670, "edge_count", 7618, "output_dir", "/data/artifacts/datasets/v-success",
                                "validation_report", Map.of("ok", true)),
                        null));

        poller.pollRunningJobs();

        Job reloadedJob = jobRepository.findById(job.getId()).orElseThrow();
        assertThat(reloadedJob.getStatus()).isEqualTo(JobStatus.completed);
        assertThat(reloadedJob.getProgressPct()).isEqualTo((short) 100);
        assertThat(reloadedJob.getFinishedAt()).isNotNull();

        DatasetVersion reloadedDv = datasetVersionRepository.findByJobId(job.getId()).orElseThrow();
        assertThat(reloadedDv.getStatus()).isEqualTo(DatasetVersionStatus.ready);
        assertThat(reloadedDv.getNodeCount()).isEqualTo(2670);
        assertThat(reloadedDv.getEdgeCount()).isEqualTo(7618);
        assertThat(reloadedDv.getStoragePath()).isEqualTo("/data/artifacts/datasets/v-success");
    }

    @Test
    void failedCeleryTask_marksJobFailedAndDatasetVersionFailed() {
        User owner = saveUser("poller-fail@dev.local");
        Project project = new Project();
        project.setName("Poller fail project");
        project.setOwner(owner);
        project = projectRepository.save(project);

        Job job = new Job();
        job.setProject(project);
        job.setJobType("dataset_generation");
        job.setStatus(JobStatus.running);
        job.setPayload(Map.of("configName", "base.yaml"));
        job.setCeleryTaskId("celery-task-fail");
        job.setCreatedBy(owner);
        job = jobRepository.save(job);

        DatasetVersion dv = new DatasetVersion();
        dv.setProject(project);
        dv.setVersionLabel("v-fail");
        dv.setGeneratorConfig(Map.of("configName", "base.yaml"));
        dv.setStatus(DatasetVersionStatus.generating);
        dv.setJob(job);
        dv.setCreatedBy(owner);
        datasetVersionRepository.save(dv);

        when(pythonRuntimeClient.getTaskStatus(eq("celery-task-fail"))).thenReturn(
                new PythonRuntimeClient.TaskStatusResponse("celery-task-fail", "FAILURE", null, null, null,
                        "ValueError: something went wrong"));

        poller.pollRunningJobs();

        Job reloadedJob = jobRepository.findById(job.getId()).orElseThrow();
        assertThat(reloadedJob.getStatus()).isEqualTo(JobStatus.failed);
        assertThat(reloadedJob.getErrorMessage()).contains("ValueError");

        DatasetVersion reloadedDv = datasetVersionRepository.findByJobId(job.getId()).orElseThrow();
        assertThat(reloadedDv.getStatus()).isEqualTo(DatasetVersionStatus.failed);
    }
}
