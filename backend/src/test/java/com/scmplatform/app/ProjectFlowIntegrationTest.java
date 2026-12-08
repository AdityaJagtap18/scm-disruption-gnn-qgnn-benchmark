package com.scmplatform.app;

import com.fasterxml.jackson.databind.ObjectMapper;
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
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;

import java.util.Map;

import static org.springframework.http.MediaType.APPLICATION_JSON;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class ProjectFlowIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;
    private final ObjectMapper objectMapper = new ObjectMapper();

    private String tokenFor(User user) {
        return jwtService.generateToken(user.getId(), user.getEmail(), user.getRole().name());
    }

    @Test
    void createThenListProjects_onlyReturnsOwnProjects() throws Exception {
        User owner = new User();
        owner.setEmail("ds@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev DS");
        owner.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(owner);

        User other = new User();
        other.setEmail("other@dev.local");
        other.setPasswordHash(passwordEncoder.encode("x"));
        other.setDisplayName("Other");
        other.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(other);

        String token = tokenFor(owner);
        String body = objectMapper.writeValueAsString(Map.of("name", "SupplierRisk-QGNN", "description", "Primary research project"));

        mockMvc.perform(post("/api/v1/projects").header("Authorization", "Bearer " + token)
                        .contentType(APPLICATION_JSON).content(body))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.name").value("SupplierRisk-QGNN"));

        mockMvc.perform(get("/api/v1/projects").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1));

        mockMvc.perform(get("/api/v1/projects").header("Authorization", "Bearer " + tokenFor(other)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }

    @Test
    void addingAMember_sharesAccessUntilRemoved() throws Exception {
        User owner = new User();
        owner.setEmail("owner@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Owner");
        owner.setRole(UserRole.DATA_ENGINEER);
        userRepository.save(owner);

        User collaborator = new User();
        collaborator.setEmail("collaborator@dev.local");
        collaborator.setPasswordHash(passwordEncoder.encode("x"));
        collaborator.setDisplayName("Collaborator");
        collaborator.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(collaborator);

        String ownerToken = tokenFor(owner);
        String collaboratorToken = tokenFor(collaborator);
        String body = objectMapper.writeValueAsString(Map.of("name", "Shared-Project"));
        String createResponse = mockMvc.perform(post("/api/v1/projects").header("Authorization", "Bearer " + ownerToken)
                        .contentType(APPLICATION_JSON).content(body))
                .andExpect(status().isCreated())
                .andReturn().getResponse().getContentAsString();
        String projectId = objectMapper.readTree(createResponse).get("id").asText();

        // Not yet a member: no access, and invisible in the list.
        mockMvc.perform(get("/api/v1/projects/" + projectId).header("Authorization", "Bearer " + collaboratorToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/v1/projects").header("Authorization", "Bearer " + collaboratorToken))
                .andExpect(jsonPath("$.length()").value(0));

        // Only the owner may add a member.
        String addBody = objectMapper.writeValueAsString(Map.of("email", "collaborator@dev.local", "role", "editor"));
        mockMvc.perform(post("/api/v1/projects/" + projectId + "/members").header("Authorization", "Bearer " + collaboratorToken)
                        .contentType(APPLICATION_JSON).content(addBody))
                .andExpect(status().isForbidden());
        mockMvc.perform(post("/api/v1/projects/" + projectId + "/members").header("Authorization", "Bearer " + ownerToken)
                        .contentType(APPLICATION_JSON).content(addBody))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.email").value("collaborator@dev.local"))
                .andExpect(jsonPath("$.role").value("editor"));

        // Now a real member: visible and accessible, but not "owned".
        mockMvc.perform(get("/api/v1/projects/" + projectId).header("Authorization", "Bearer " + collaboratorToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.owned").value(false));
        mockMvc.perform(get("/api/v1/projects").header("Authorization", "Bearer " + collaboratorToken))
                .andExpect(jsonPath("$.length()").value(1));

        // Owner removes the member: access revoked again.
        mockMvc.perform(MockMvcRequestBuilders.delete("/api/v1/projects/" + projectId + "/members/" + collaborator.getId())
                        .header("Authorization", "Bearer " + ownerToken))
                .andExpect(status().isNoContent());
        mockMvc.perform(get("/api/v1/projects/" + projectId).header("Authorization", "Bearer " + collaboratorToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void viewerMember_canReadButNotWrite() throws Exception {
        User owner = new User();
        owner.setEmail("owner2@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Owner2");
        owner.setRole(UserRole.DATA_ENGINEER);
        userRepository.save(owner);

        User viewer = new User();
        viewer.setEmail("viewer@dev.local");
        viewer.setPasswordHash(passwordEncoder.encode("x"));
        viewer.setDisplayName("Viewer");
        viewer.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(viewer);

        String ownerToken = tokenFor(owner);
        String viewerToken = tokenFor(viewer);
        String createResponse = mockMvc.perform(post("/api/v1/projects").header("Authorization", "Bearer " + ownerToken)
                        .contentType(APPLICATION_JSON).content(objectMapper.writeValueAsString(Map.of("name", "Viewer-Project"))))
                .andExpect(status().isCreated())
                .andReturn().getResponse().getContentAsString();
        String projectId = objectMapper.readTree(createResponse).get("id").asText();

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/members").header("Authorization", "Bearer " + ownerToken)
                        .contentType(APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of("email", "viewer@dev.local", "role", "viewer"))))
                .andExpect(status().isCreated());

        // Read access: fine.
        mockMvc.perform(get("/api/v1/projects/" + projectId + "/datasets").header("Authorization", "Bearer " + viewerToken))
                .andExpect(status().isOk());

        // Write access: rejected for a viewer.
        String generateBody = objectMapper.writeValueAsString(Map.of("configName", "base.yaml", "versionLabel", "v1"));
        mockMvc.perform(post("/api/v1/projects/" + projectId + "/datasets/generate").header("Authorization", "Bearer " + viewerToken)
                        .contentType(APPLICATION_JSON).content(generateBody))
                .andExpect(status().isForbidden());
    }

    @Test
    void createProject_withBlankName_returns400() throws Exception {
        User owner = new User();
        owner.setEmail("blankname@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev");
        owner.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(owner);

        String body = objectMapper.writeValueAsString(Map.of("name", "", "description", "no name"));
        mockMvc.perform(post("/api/v1/projects").header("Authorization", "Bearer " + tokenFor(owner))
                        .contentType(APPLICATION_JSON).content(body))
                .andExpect(status().isBadRequest());
    }
}
