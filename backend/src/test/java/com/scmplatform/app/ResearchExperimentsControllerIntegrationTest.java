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

import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Covers the Data Scientist "Multi-Seed Experiment Analysis" backend
 * surface (ResearchExperimentsController) -- thin pass-throughs to
 * python-runtime's research_experiments_adapter.py, which only reads
 * already-completed research artifacts on disk. PythonRuntimeClient
 * mocked at the external-HTTP boundary, same approach as
 * QuantumControllerIntegrationTest.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class ResearchExperimentsControllerIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;
    @MockBean private PythonRuntimeClient pythonRuntimeClient;

    private String token;

    private void setUp(String suffix) {
        User user = new User();
        user.setEmail("research-" + suffix + "@dev.local");
        user.setPasswordHash(passwordEncoder.encode("x"));
        user.setDisplayName("Dev DS");
        user.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(user);
        token = jwtService.generateToken(user.getId(), user.getEmail(), user.getRole().name());
    }

    @Test
    void coverage_endpointRequiresAuthentication() throws Exception {
        mockMvc.perform(get("/api/v1/data-scientist/research/coverage"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void coverage_returnsRealAdapterResult() throws Exception {
        setUp("a");
        when(pythonRuntimeClient.getResearchCoverage())
                .thenReturn(Map.of("target_seed_range", List.of(42, 71), "rows", List.of()));

        mockMvc.perform(get("/api/v1/data-scientist/research/coverage").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.target_seed_range[0]").value(42));
    }

    @Test
    void summary_passesQueryParamsThroughAndReturnsRealAdapterResult() throws Exception {
        setUp("b");
        when(pythonRuntimeClient.getResearchMultiSeedSummary("gat", "quantum_tanh", "pr_auc"))
                .thenReturn(Map.of("architecture", "gat", "configuration", "quantum_tanh", "n", 30, "mean", 0.892));

        mockMvc.perform(get("/api/v1/data-scientist/research/summary")
                        .param("architecture", "gat")
                        .param("configuration", "quantum_tanh")
                        .param("metric", "pr_auc")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.n").value(30))
                .andExpect(jsonPath("$.mean").value(0.892));
    }

    @Test
    void metadata_returns404WhenAdapterFindsNoArtifact() throws Exception {
        setUp("c");
        when(pythonRuntimeClient.getResearchExperimentMetadata(anyString(), anyString(), anyInt()))
                .thenThrow(org.springframework.web.client.HttpClientErrorException.create(
                        org.springframework.http.HttpStatus.NOT_FOUND, "Not Found",
                        org.springframework.http.HttpHeaders.EMPTY, new byte[0], null));

        mockMvc.perform(get("/api/v1/data-scientist/research/metadata")
                        .param("architecture", "gat")
                        .param("configuration", "classical_full")
                        .param("seed", "999999")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isNotFound());
    }

    @Test
    void significance_returnsRealAdapterResult() throws Exception {
        setUp("d");
        when(pythonRuntimeClient.getResearchSignificanceTable())
                .thenReturn(Map.of("rows", List.of(Map.of("comparison", "GAT vs GCN"))));

        mockMvc.perform(get("/api/v1/data-scientist/research/significance").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.rows[0].comparison").value("GAT vs GCN"));
    }
}
