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
