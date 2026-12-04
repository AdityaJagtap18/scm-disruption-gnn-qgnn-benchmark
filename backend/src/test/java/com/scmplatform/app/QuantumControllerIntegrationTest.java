package com.scmplatform.app;

import com.scmplatform.app.model.GnnModel;
import com.scmplatform.app.model.ModelRepository;
import com.scmplatform.app.model.ModelStage;
import com.scmplatform.app.model.ModelStatus;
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

import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Covers the real Quantum Engineer backend surface (QuantumController) --
 * thin pass-throughs to python-runtime for circuit metrics/transpile/
 * research-summary/report, and the real ownership-scoped embedding
 * discovery + projection endpoints. PythonRuntimeClient mocked at the
 * external-HTTP boundary, same approach every other flow test uses.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class QuantumControllerIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private ModelRepository modelRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;
    @MockBean private PythonRuntimeClient pythonRuntimeClient;

    private User user;
    private Project project;
    private String token;

    private void setUp(String suffix) {
        user = new User();
        user.setEmail("quantum-" + suffix + "@dev.local");
        user.setPasswordHash(passwordEncoder.encode("x"));
        user.setDisplayName("Dev QE");
        user.setRole(UserRole.QUANTUM_ENGINEER);
        userRepository.save(user);

        project = new Project();
        project.setName("Quantum test project " + suffix);
        project.setOwner(user);
        projectRepository.save(project);

        token = jwtService.generateToken(user.getId(), user.getEmail(), user.getRole().name());
    }

    @Test
    void circuitMetrics_endpointsRequireAuthentication() throws Exception {
        mockMvc.perform(post("/api/v1/quantum/circuit-metrics")
                        .contentType("application/json")
                        .content("{\"encodingType\":\"angle\",\"nLayers\":2,\"ansatz\":\"strongly_entangling\"}"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void circuitMetrics_returnsRealAdapterResult() throws Exception {
        setUp("a");
        when(pythonRuntimeClient.getCircuitMetrics(anyString(), anyInt(), anyString(), anyString()))
                .thenReturn(Map.of("encoding_type", "angle", "measured", Map.of("n_qubits", 6)));

        mockMvc.perform(post("/api/v1/quantum/circuit-metrics")
                        .header("Authorization", "Bearer " + token)
                        .contentType("application/json")
                        .content("{\"encodingType\":\"angle\",\"nLayers\":2,\"ansatz\":\"strongly_entangling\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.encoding_type").value("angle"));
    }

    @Test
    void circuitGates_returnsRealAdapterResult() throws Exception {
        setUp("f");
        when(pythonRuntimeClient.getCircuitGates(anyString(), anyInt(), anyString(), anyString()))
                .thenReturn(Map.of("gates", java.util.List.of(Map.of("name", "RY", "wires", java.util.List.of(0)))));

        mockMvc.perform(post("/api/v1/quantum/circuit-gates")
                        .header("Authorization", "Bearer " + token)
                        .contentType("application/json")
                        .content("{\"encodingType\":\"angle\",\"nLayers\":1,\"ansatz\":\"strongly_entangling\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.gates[0].name").value("RY"));
    }

    @Test
    void capabilities_endpointRequiresAuthentication() throws Exception {
        mockMvc.perform(get("/api/v1/quantum/capabilities"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void capabilities_returnsRealAdapterResult() throws Exception {
        setUp("g");
        when(pythonRuntimeClient.getQuantumCapabilities())
                .thenReturn(Map.of("live_hardware_execution_exists", false));

        mockMvc.perform(get("/api/v1/quantum/capabilities")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.live_hardware_execution_exists").value(false));
    }

    @Test
    void researchSummary_returnsRealAdapterResult() throws Exception {
        setUp("b");
        when(pythonRuntimeClient.getQuantumResearchSummary()).thenReturn(Map.of("total_runs_found", 680));

        mockMvc.perform(get("/api/v1/quantum/research-summary").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.total_runs_found").value(680));
    }

    @Test
    void myPublishedEmbeddings_returnsOnlyTheCallersOwnModels() throws Exception {
        setUp("c");
        GnnModel mine = new GnnModel();
        mine.setProject(project);
        mine.setBenchmarkDatasetId("scm_v1_black_swan_seed43");
        mine.setArchitecture("graphsage");
        mine.setHyperparameters(Map.of());
        mine.setSeed(42);
        mine.setStatus(ModelStatus.completed);
        mine.setStage(ModelStage.staging);
        mine.setEmbeddingsPath("/tmp/mine/embeddings.csv");
        mine.setCreatedBy(user);
        modelRepository.save(mine);

        User other = new User();
        other.setEmail("other-quantum@dev.local");
        other.setPasswordHash(passwordEncoder.encode("x"));
        other.setDisplayName("Other");
        other.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(other);
        Project otherProject = new Project();
        otherProject.setName("Other project");
        otherProject.setOwner(other);
        projectRepository.save(otherProject);
        GnnModel theirs = new GnnModel();
        theirs.setProject(otherProject);
        theirs.setBenchmarkDatasetId("scm_v1_black_swan_seed43");
        theirs.setArchitecture("graphsage");
        theirs.setHyperparameters(Map.of());
        theirs.setSeed(42);
        theirs.setStatus(ModelStatus.completed);
        theirs.setStage(ModelStage.staging);
        theirs.setEmbeddingsPath("/tmp/theirs/embeddings.csv");
        theirs.setCreatedBy(other);
        modelRepository.save(theirs);

        mockMvc.perform(get("/api/v1/quantum/embeddings").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].embeddingsPath").value("/tmp/mine/embeddings.csv"));
    }

    @Test
    void projectEmbeddings_rejectsNonPublisher() throws Exception {
        setUp("d");
        User other = new User();
        other.setEmail("other-quantum-2@dev.local");
        other.setPasswordHash(passwordEncoder.encode("x"));
        other.setDisplayName("Other2");
        other.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(other);
        Project otherProject = new Project();
        otherProject.setName("Other project 2");
        otherProject.setOwner(other);
        projectRepository.save(otherProject);
        GnnModel theirs = new GnnModel();
        theirs.setProject(otherProject);
        theirs.setBenchmarkDatasetId("scm_v1_black_swan_seed43");
        theirs.setArchitecture("graphsage");
        theirs.setHyperparameters(Map.of());
        theirs.setSeed(42);
        theirs.setStatus(ModelStatus.completed);
        theirs.setStage(ModelStage.staging);
        theirs.setEmbeddingsPath("/tmp/theirs/embeddings.csv");
        theirs.setCreatedBy(other);
        GnnModel saved = modelRepository.save(theirs);

        mockMvc.perform(post("/api/v1/quantum/embeddings/{id}/project", saved.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isForbidden());
    }

    @Test
    void projectEmbeddings_rejectsAModelWithNoEmbeddings() throws Exception {
        setUp("e");
        GnnModel noEmbeddings = new GnnModel();
        noEmbeddings.setProject(project);
        noEmbeddings.setBenchmarkDatasetId("scm_v1_black_swan_seed43");
        noEmbeddings.setArchitecture("graphsage");
        noEmbeddings.setHyperparameters(Map.of());
        noEmbeddings.setSeed(42);
        noEmbeddings.setStatus(ModelStatus.completed);
        noEmbeddings.setStage(ModelStage.staging);
        noEmbeddings.setCreatedBy(user);
        GnnModel saved = modelRepository.save(noEmbeddings);

        mockMvc.perform(post("/api/v1/quantum/embeddings/{id}/project", saved.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isNotFound());
    }
}
