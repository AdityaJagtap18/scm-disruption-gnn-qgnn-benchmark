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

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.http.MediaType.APPLICATION_JSON;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/**
 * Exercises the real backend-side bridge (Job + DatasetVersion persistence,
 * ownership checks, validation) with PythonRuntimeClient mocked at the
 * external-HTTP boundary only — there is no python-runtime server running
 * in this test environment, so this is the same "mock at the boundary"
 * approach python-runtime's own tests use for the Celery task.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class DatasetGenerationFlowIntegrationTest {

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
        u.setDisplayName("Dev");
        u.setRole(UserRole.DATA_ENGINEER);
        return userRepository.save(u);
    }

    private Project saveProject(User owner, String name) {
        Project p = new Project();
        p.setName(name);
        p.setOwner(owner);
        return projectRepository.save(p);
    }

    @Test
    void generate_submitsToPythonRuntimeAndPersistsJobAndDatasetVersion() throws Exception {
        User owner = saveUser("de@dev.local");
        Project project = saveProject(owner, "SupplierRisk-QGNN");
        String token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());

        when(pythonRuntimeClient.submitDatasetGeneration(eq("base.yaml"), eq(123), eq("v1")))
                .thenReturn(new PythonRuntimeClient.TaskSubmitResponse("celery-task-abc"));

        String body = objectMapper.writeValueAsString(Map.of("configName", "base.yaml", "seed", 123, "versionLabel", "v1"));

        mockMvc.perform(post("/api/v1/projects/{id}/datasets/generate", project.getId())
                        .header("Authorization", "Bearer " + token)
                        .contentType(APPLICATION_JSON).content(body))
                .andExpect(status().isAccepted())
                .andExpect(jsonPath("$.versionLabel").value("v1"))
                .andExpect(jsonPath("$.status").value("generating"));

        verify(pythonRuntimeClient).submitDatasetGeneration("base.yaml", 123, "v1");

        mockMvc.perform(get("/api/v1/projects/{id}/datasets", project.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].status").value("generating"));
    }

    @Test
    void generate_rejectsUnknownConfigName() throws Exception {
        User owner = saveUser("de2@dev.local");
        Project project = saveProject(owner, "Other project");
        String token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());

        String body = objectMapper.writeValueAsString(Map.of("configName", "not-a-real-config.yaml", "versionLabel", "v1"));

        mockMvc.perform(post("/api/v1/projects/{id}/datasets/generate", project.getId())
                        .header("Authorization", "Bearer " + token)
                        .contentType(APPLICATION_JSON).content(body))
                .andExpect(status().isBadRequest());
    }

    @Test
    void generate_rejectsNonOwner() throws Exception {
        User owner = saveUser("owner3@dev.local");
        User intruder = saveUser("intruder3@dev.local");
        Project project = saveProject(owner, "Private project");
        String intruderToken = jwtService.generateToken(intruder.getId(), intruder.getEmail(), intruder.getRole().name());

        String body = objectMapper.writeValueAsString(Map.of("configName", "base.yaml", "versionLabel", "v1"));

        mockMvc.perform(post("/api/v1/projects/{id}/datasets/generate", project.getId())
                        .header("Authorization", "Bearer " + intruderToken)
                        .contentType(APPLICATION_JSON).content(body))
                .andExpect(status().isForbidden());
    }
}
