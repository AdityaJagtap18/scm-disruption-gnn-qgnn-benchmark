package com.scmplatform.app;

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

import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Covers the real Supply Chain SME regional-risk pass-through endpoint.
 * PythonRuntimeClient mocked at the external-HTTP boundary, same
 * approach every other flow test in this suite uses.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class SmeControllerIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;
    @MockBean private PythonRuntimeClient pythonRuntimeClient;

    @Test
    void regionalRisk_requiresAuthentication() throws Exception {
        mockMvc.perform(get("/api/v1/sme/regional-risk")).andExpect(status().isUnauthorized());
    }

    @Test
    void regionalRisk_returnsRealAdapterResult() throws Exception {
        User user = new User();
        user.setEmail("sme-regional-risk@dev.local");
        user.setPasswordHash(passwordEncoder.encode("x"));
        user.setDisplayName("Dev SME");
        user.setRole(UserRole.SUPPLY_CHAIN_SME);
        userRepository.save(user);
        String token = jwtService.generateToken(user.getId(), user.getEmail(), user.getRole().name());

        when(pythonRuntimeClient.getRegionalRisk())
                .thenReturn(Map.of("regions", List.of(Map.of("country", "Testland", "geopolitical_risk", 0.5))));

        mockMvc.perform(get("/api/v1/sme/regional-risk").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.regions[0].country").value("Testland"));
    }
}
