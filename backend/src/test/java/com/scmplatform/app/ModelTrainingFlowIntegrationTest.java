package com.scmplatform.app;

import com.fasterxml.jackson.databind.ObjectMapper;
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

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.http.MediaType.APPLICATION_JSON;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class ModelTrainingFlowIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;
    @MockBean private PythonRuntimeClient pythonRuntimeClient;
    private final ObjectMapper objectMapper = new ObjectMapper();

    private User saveUser(String email) {
        User u = new User();
        u.setEmail(email);
        u.setPasswordHash(passwordEncoder.encode("x"));
        u.setDisplayName("Dev DS");
        u.setRole(UserRole.DATA_SCIENTIST);
        return userRepository.save(u);
    }

    @Test
    void train_submitsToPythonRuntimeWithTranslatedArchitectureName_andPersists() throws Exception {
        User owner = saveUser("ds-train@dev.local");
        Project project = new Project();
        project.setName("QGNN project");
        project.setOwner(owner);
        project = projectRepository.save(project);
        String token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());

        when(pythonRuntimeClient.submitGnnTraining(eq("scm_v1_black_swan_seed43"), eq("hetero_graphsage"), eq(42L),
                eq("m1"), anyMap()))
                .thenReturn(new PythonRuntimeClient.TaskSubmitResponse("celery-train-task-1"));

        String body = objectMapper.writeValueAsString(Map.of(
                "benchmarkDatasetId", "scm_v1_black_swan_seed43",
                "architecture", "graphsage",
                "seed", 42,
                "modelLabel", "m1",
                "hyperparameters", Map.of("epochs", 50)));

        mockMvc.perform(post("/api/v1/projects/{id}/models/train", project.getId())
                        .header("Authorization", "Bearer " + token)
                        .contentType(APPLICATION_JSON).content(body))
                .andExpect(status().isAccepted())
                .andExpect(jsonPath("$.architecture").value("graphsage"))
                .andExpect(jsonPath("$.status").value("training"));

        // Our own stored architecture name is "graphsage"; the Python
        // runtime's internal dispatch name is "hetero_graphsage" — this
        // verifies the translation actually happens, not just that some
        // call was made.
        verify(pythonRuntimeClient).submitGnnTraining(eq("scm_v1_black_swan_seed43"), eq("hetero_graphsage"), eq(42L),
                eq("m1"), anyMap());

        mockMvc.perform(get("/api/v1/projects/{id}/models", project.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].architecture").value("graphsage"));
    }

    @Test
    void train_rejectsUnknownArchitecture() throws Exception {
        User owner = saveUser("ds-train2@dev.local");
        Project project = new Project();
        project.setName("Another project");
        project.setOwner(owner);
        project = projectRepository.save(project);
        String token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());

        String body = objectMapper.writeValueAsString(Map.of(
                "benchmarkDatasetId", "scm_v1_black_swan_seed43", "architecture", "transformer",
                "seed", 1, "modelLabel", "m2"));

        mockMvc.perform(post("/api/v1/projects/{id}/models/train", project.getId())
                        .header("Authorization", "Bearer " + token)
                        .contentType(APPLICATION_JSON).content(body))
                .andExpect(status().isBadRequest());
    }
}
