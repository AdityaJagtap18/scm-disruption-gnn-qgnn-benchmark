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

import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Covers the "Publish embeddings to Quantum Engineer" Model Registry
 * action (EmbeddingPublicationService), previously entirely unwired.
 * PythonRuntimeClient mocked at the external-HTTP boundary, same
 * approach every other flow test in this suite uses.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class EmbeddingPublicationFlowIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private ModelRepository modelRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;
    @MockBean private PythonRuntimeClient pythonRuntimeClient;

    private User owner;
    private Project project;
    private String token;

    private void setUp(String suffix) {
        owner = new User();
        owner.setEmail("embed-" + suffix + "@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev");
        owner.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(owner);

        project = new Project();
        project.setName("Embedding test project " + suffix);
        project.setOwner(owner);
        projectRepository.save(project);

        token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());
    }

    private GnnModel saveModel(ModelStatus status, String checkpointPath) {
        GnnModel m = new GnnModel();
        m.setProject(project);
        m.setBenchmarkDatasetId("scm_v1_black_swan_seed43");
        m.setArchitecture("graphsage");
        m.setHyperparameters(Map.of("hidden_dim", 16, "num_layers", 2));
        m.setSeed(42);
        m.setStatus(status);
        m.setStage(ModelStage.staging);
        m.setCheckpointPath(checkpointPath);
        m.setCreatedBy(owner);
        return modelRepository.save(m);
    }

    @Test
    void publishEmbeddings_callsAdapterAndPersistsRealPath() throws Exception {
        setUp("a");
        GnnModel model = saveModel(ModelStatus.completed, "/tmp/some-model-dir/model_state_dict.pt");

        when(pythonRuntimeClient.publishEmbeddings(anyString(), anyString(), anyLong(), any(), anyString(), anyString()))
                .thenReturn(new PythonRuntimeClient.EmbeddingPublicationResult(
                        "/tmp/some-model-dir/embeddings.csv", 300, 89, 16, 26700));

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/publish-embeddings", project.getId(), model.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.embeddingsPath").value("/tmp/some-model-dir/embeddings.csv"))
                .andExpect(jsonPath("$.embeddingsPublishedAt").exists());

        GnnModel reloaded = modelRepository.findById(model.getId()).orElseThrow();
        org.junit.jupiter.api.Assertions.assertNotNull(reloaded.getEmbeddingsPath());
        org.junit.jupiter.api.Assertions.assertNotNull(reloaded.getEmbeddingsPublishedAt());
    }

    @Test
    void publishEmbeddings_rejectsAnIncompleteModel() throws Exception {
        setUp("b");
        GnnModel model = saveModel(ModelStatus.training, "/tmp/some-model-dir/model_state_dict.pt");

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/publish-embeddings", project.getId(), model.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isBadRequest());
    }

    @Test
    void publishEmbeddings_rejectsAModelWithNoCheckpoint() throws Exception {
        setUp("c");
        GnnModel model = saveModel(ModelStatus.completed, null);

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/publish-embeddings", project.getId(), model.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isBadRequest());
    }

    @Test
    void publishEmbeddings_rejectsNonOwner() throws Exception {
        setUp("d");
        GnnModel model = saveModel(ModelStatus.completed, "/tmp/some-model-dir/model_state_dict.pt");

        User intruder = new User();
        intruder.setEmail("intruder-embed@dev.local");
        intruder.setPasswordHash(passwordEncoder.encode("x"));
        intruder.setDisplayName("Intruder");
        intruder.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(intruder);
        String intruderToken = jwtService.generateToken(intruder.getId(), intruder.getEmail(), intruder.getRole().name());

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/publish-embeddings", project.getId(), model.getId())
                        .header("Authorization", "Bearer " + intruderToken))
                .andExpect(status().isForbidden());
    }
}
