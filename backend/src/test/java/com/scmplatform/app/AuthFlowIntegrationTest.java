package com.scmplatform.app;

import com.fasterxml.jackson.databind.ObjectMapper;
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

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.springframework.http.MediaType.APPLICATION_JSON;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class AuthFlowIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    private final ObjectMapper objectMapper = new ObjectMapper();

    @Test
    void loginThenMe_returnsAuthenticatedUser() throws Exception {
        User user = new User();
        user.setEmail("sme@dev.local");
        user.setPasswordHash(passwordEncoder.encode("devpassword123"));
        user.setDisplayName("Dev SME");
        user.setRole(UserRole.SUPPLY_CHAIN_SME);
        userRepository.save(user);

        String loginBody = objectMapper.writeValueAsString(Map.of("email", "sme@dev.local", "password", "devpassword123"));

        String response = mockMvc.perform(post("/api/v1/auth/login").contentType(APPLICATION_JSON).content(loginBody))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.accessToken").isNotEmpty())
                .andExpect(jsonPath("$.user.email").value("sme@dev.local"))
                .andReturn().getResponse().getContentAsString();

        String token = objectMapper.readTree(response).get("accessToken").asText();

        mockMvc.perform(get("/api/v1/auth/me").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.email").value("sme@dev.local"))
                .andExpect(jsonPath("$.role").value("SUPPLY_CHAIN_SME"));
    }

    @Test
    void login_withWrongPassword_returns401() throws Exception {
        User user = new User();
        user.setEmail("wrongpass@dev.local");
        user.setPasswordHash(passwordEncoder.encode("correct-password"));
        user.setDisplayName("Dev User");
        user.setRole(UserRole.DATA_ENGINEER);
        userRepository.save(user);

        String loginBody = objectMapper.writeValueAsString(Map.of("email", "wrongpass@dev.local", "password", "wrong-password"));

        mockMvc.perform(post("/api/v1/auth/login").contentType(APPLICATION_JSON).content(loginBody))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void me_withoutToken_returns401() throws Exception {
        mockMvc.perform(get("/api/v1/auth/me")).andExpect(status().isUnauthorized());
    }
}
