package com.scmplatform.app;

import com.scmplatform.app.job.Job;
import com.scmplatform.app.job.JobRepository;
import com.scmplatform.app.job.JobStatus;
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

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Covers the SSE-specific query-param auth path added for
 * JobService.openEventStream() (the browser's EventSource API cannot set
 * an Authorization header) -- see JwtAuthFilter.java and
 * docs/platform-implementation/BACKEND_INTEGRATION.md.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class JobEventsQueryParamAuthTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private JobRepository jobRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;

    @Test
    void eventsEndpoint_acceptsTokenAsQueryParam_forACompletedJob() throws Exception {
        User owner = new User();
        owner.setEmail("sse-test@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev");
        owner.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(owner);

        Project project = new Project();
        project.setName("SSE test project");
        project.setOwner(owner);
        projectRepository.save(project);

        Job job = new Job();
        job.setProject(project);
        job.setJobType("gnn_training");
        job.setStatus(JobStatus.completed); // terminal: the SSE handler sends one event then completes immediately
        job.setPayload(Map.of("test", true));
        job.setCreatedBy(owner);
        jobRepository.save(job);

        String token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());

        mockMvc.perform(get("/api/v1/jobs/{id}/events", job.getId()).param("token", token))
                .andExpect(status().isOk());
    }

    @Test
    void eventsEndpoint_rejectsRequestWithNoAuthAtAll() throws Exception {
        mockMvc.perform(get("/api/v1/jobs/{id}/events", java.util.UUID.randomUUID()))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void regularEndpoint_doesNotAcceptTokenAsQueryParam() throws Exception {
        User owner = new User();
        owner.setEmail("sse-test2@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev");
        owner.setRole(UserRole.DATA_SCIENTIST);
        userRepository.save(owner);
        String token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());

        // /api/v1/projects does NOT end in "/events" -- confirms the
        // query-param fallback is scoped to the SSE route only, not a
        // general "token in URL" weakening of every endpoint.
        mockMvc.perform(get("/api/v1/projects").param("token", token))
                .andExpect(status().isUnauthorized());
    }
}
