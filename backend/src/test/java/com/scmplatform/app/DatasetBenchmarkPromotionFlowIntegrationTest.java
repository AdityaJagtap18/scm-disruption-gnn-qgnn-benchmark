package com.scmplatform.app;

import com.scmplatform.app.dataset.DatasetVersion;
import com.scmplatform.app.dataset.DatasetVersionRepository;
import com.scmplatform.app.dataset.DatasetVersionStatus;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.project.ProjectRepository;
import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import com.scmplatform.app.security.JwtService;
import com.scmplatform.app.user.User;
import com.scmplatform.app.user.UserRepository;
import com.scmplatform.app.user.UserRole;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;
import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Covers the real bridge from a Data Engineer-generated dataset to a real,
 * trainable GNN benchmark (DatasetBenchmarkPromotionService +
 * python-runtime's benchmark_adapter.py), and the dynamic benchmark
 * listing endpoint that replaces the frontend's old hardcoded 4-id list.
 * PythonRuntimeClient is mocked at the external-HTTP boundary only, same
 * approach every other flow test in this suite uses.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class DatasetBenchmarkPromotionFlowIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private DatasetVersionRepository datasetVersionRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;
    @MockBean private PythonRuntimeClient pythonRuntimeClient;

    private User owner;
    private Project project;
    private String token;

    private void setUp(String suffix) {
        owner = new User();
        owner.setEmail("promote-benchmark-" + suffix + "@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev");
        owner.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(owner);

        project = new Project();
        project.setName("Benchmark promotion test " + suffix);
        project.setOwner(owner);
        projectRepository.save(project);

        token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());
    }

    private DatasetVersion saveDataset(DatasetVersionStatus status, String storagePath) {
        DatasetVersion dv = new DatasetVersion();
        dv.setProject(project);
        dv.setVersionLabel("v1");
        dv.setSeed(42);
        dv.setStatus(status);
        dv.setStoragePath(storagePath);
        dv.setGeneratorConfig(Map.of("configName", "base.yaml"));
        dv.setCreatedBy(owner);
        return datasetVersionRepository.save(dv);
    }

    @Test
    void promoteToBenchmark_callsAdapterAndPersistsRealBenchmarkId() throws Exception {
        setUp("a");
        DatasetVersion dataset = saveDataset(DatasetVersionStatus.ready, "/tmp/some-real-dataset-dir");

        when(pythonRuntimeClient.promoteDatasetToBenchmark(anyString(), anyString()))
                .thenReturn(new PythonRuntimeClient.BenchmarkPromotionResult(
                        "de-" + dataset.getId().toString().replace("-", "").substring(0, 16),
                        "/data/benchmark/de-xxxx", 500, 1200, 3, 12));

        mockMvc.perform(post("/api/v1/projects/{pid}/datasets/{did}/promote-to-benchmark", project.getId(), dataset.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.benchmarkId").exists());

        DatasetVersion reloaded = datasetVersionRepository.findById(dataset.getId()).orElseThrow();
        org.junit.jupiter.api.Assertions.assertNotNull(reloaded.getBenchmarkId());
    }

    @Test
    void promoteToBenchmark_rejectsANonReadyDataset() throws Exception {
        setUp("b");
        DatasetVersion dataset = saveDataset(DatasetVersionStatus.generating, "/tmp/some-dir");

        mockMvc.perform(post("/api/v1/projects/{pid}/datasets/{did}/promote-to-benchmark", project.getId(), dataset.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isBadRequest());
    }

    @Test
    void promoteToBenchmark_rejectsNonOwner() throws Exception {
        setUp("c");
        DatasetVersion dataset = saveDataset(DatasetVersionStatus.ready, "/tmp/some-dir");

        User intruder = new User();
        intruder.setEmail("intruder-benchmark@dev.local");
        intruder.setPasswordHash(passwordEncoder.encode("x"));
        intruder.setDisplayName("Intruder");
        intruder.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(intruder);
        String intruderToken = jwtService.generateToken(intruder.getId(), intruder.getEmail(), intruder.getRole().name());

        mockMvc.perform(post("/api/v1/projects/{pid}/datasets/{did}/promote-to-benchmark", project.getId(), dataset.getId())
                        .header("Authorization", "Bearer " + intruderToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void listBenchmarks_returnsRealListFromPythonRuntime() throws Exception {
        setUp("d");
        when(pythonRuntimeClient.listBenchmarks()).thenReturn(List.of("scm_v1_normal_seed42", "de-abc123"));

        mockMvc.perform(get("/api/v1/benchmarks").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.benchmarkIds[0]").value("scm_v1_normal_seed42"))
                .andExpect(jsonPath("$.benchmarkIds[1]").value("de-abc123"));
    }

    @Test
    void listBenchmarks_requiresAuthentication() throws Exception {
        mockMvc.perform(get("/api/v1/benchmarks")).andExpect(status().isUnauthorized());
    }
}
