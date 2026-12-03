package com.scmplatform.app;

import com.scmplatform.app.model.GnnModel;
import com.scmplatform.app.model.ModelRepository;
import com.scmplatform.app.model.ModelStage;
import com.scmplatform.app.model.ModelStatus;
import com.scmplatform.app.project.Project;
import com.scmplatform.app.project.ProjectRepository;
import com.scmplatform.app.security.JwtService;
import com.scmplatform.app.user.User;
import com.scmplatform.app.user.UserRepository;
import com.scmplatform.app.user.UserRole;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.util.Map;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Covers the real "Promote to production" / "Rollback" actions
 * (ModelPromotionService) -- previously mock-only client-side state in
 * UI design/quantum-supply-prototype/data-scientist/model-registry.html.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class ModelPromotionFlowIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private ModelRepository modelRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;

    private User owner;
    private Project project;
    private String token;

    private void setUpOwnerAndProject(String emailSuffix) {
        owner = new User();
        owner.setEmail("promote-" + emailSuffix + "@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev DS");
        owner.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(owner);

        project = new Project();
        project.setName("Promotion test project " + emailSuffix);
        project.setOwner(owner);
        projectRepository.save(project);

        token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());
    }

    private GnnModel saveModel(String label, ModelStatus status, ModelStage stage) {
        GnnModel m = new GnnModel();
        m.setProject(project);
        m.setBenchmarkDatasetId(label);
        m.setArchitecture("graphsage");
        m.setHyperparameters(Map.of());
        m.setSeed(42);
        m.setStatus(status);
        m.setStage(stage);
        m.setCreatedBy(owner);
        return modelRepository.save(m);
    }

    @Test
    void promote_setsStageToProduction_andDemotesExistingProductionModel() throws Exception {
        setUpOwnerAndProject("a");
        GnnModel currentProd = saveModel("old-prod", ModelStatus.completed, ModelStage.production);
        GnnModel candidate = saveModel("new-candidate", ModelStatus.completed, ModelStage.staging);

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/promote", project.getId(), candidate.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.stage").value("production"));

        GnnModel reloadedOld = modelRepository.findById(currentProd.getId()).orElseThrow();
        GnnModel reloadedNew = modelRepository.findById(candidate.getId()).orElseThrow();
        org.junit.jupiter.api.Assertions.assertEquals(ModelStage.staging, reloadedOld.getStage());
        org.junit.jupiter.api.Assertions.assertEquals(ModelStage.production, reloadedNew.getStage());
    }

    @Test
    void promote_rejectsAnIncompleteModel() throws Exception {
        setUpOwnerAndProject("b");
        GnnModel training = saveModel("still-training", ModelStatus.training, ModelStage.staging);

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/promote", project.getId(), training.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isBadRequest());
    }

    @Test
    void rollback_setsStageToArchived() throws Exception {
        setUpOwnerAndProject("c");
        GnnModel prod = saveModel("prod-model", ModelStatus.completed, ModelStage.production);

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/rollback", project.getId(), prod.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.stage").value("archived"));
    }

    @Test
    void rollback_rejectsANonProductionModel() throws Exception {
        setUpOwnerAndProject("d");
        GnnModel staging = saveModel("staging-model", ModelStatus.completed, ModelStage.staging);

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/rollback", project.getId(), staging.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isBadRequest());
    }

    @Test
    void archive_setsStageToArchivedForANonProductionModel() throws Exception {
        setUpOwnerAndProject("f");
        GnnModel staging = saveModel("staging-to-archive", ModelStatus.completed, ModelStage.staging);

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/archive", project.getId(), staging.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.stage").value("archived"));
    }

    @Test
    void archive_rejectsAProductionModel() throws Exception {
        setUpOwnerAndProject("g");
        GnnModel prod = saveModel("prod-cannot-archive", ModelStatus.completed, ModelStage.production);

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/archive", project.getId(), prod.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isBadRequest());
    }

    @Test
    void promote_rejectsRequestFromNonOwner() throws Exception {
        setUpOwnerAndProject("e");
        GnnModel candidate = saveModel("candidate", ModelStatus.completed, ModelStage.staging);

        User intruder = new User();
        intruder.setEmail("intruder-promote@dev.local");
        intruder.setPasswordHash(passwordEncoder.encode("x"));
        intruder.setDisplayName("Intruder");
        intruder.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(intruder);
        String intruderToken = jwtService.generateToken(intruder.getId(), intruder.getEmail(), intruder.getRole().name());

        mockMvc.perform(post("/api/v1/projects/{pid}/models/{mid}/promote", project.getId(), candidate.getId())
                        .header("Authorization", "Bearer " + intruderToken))
                .andExpect(status().isForbidden());
    }
}
