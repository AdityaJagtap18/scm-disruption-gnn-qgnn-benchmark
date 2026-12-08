package com.scmplatform.app;

import com.scmplatform.app.dataset.DatasetVersion;
import com.scmplatform.app.dataset.DatasetVersionRepository;
import com.scmplatform.app.dataset.DatasetVersionStatus;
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

import java.nio.file.Path;

import static org.hamcrest.Matchers.greaterThan;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Regression test for the user-reported "Control Tower shows Somalia/
 * Afghanistan but no dataset is called that" bug: the old page read an
 * external, UNCONNECTED WGI/INFORM country table instead of the
 * selected dataset's own real region nodes. This exercises the fix
 * (`SmeAnalyticsService.regionSummary`) against a REAL, already-built
 * benchmark dataset on disk (`data/benchmark/scm_v1_black_swan_seed43`,
 * not a synthetic test fixture written by this test), so the assertions
 * are against genuinely real, pre-existing region data: synthetic
 * "stable_N"/"volatile_N" labels (since this benchmark was NOT
 * generated with real-world calibration), each with real
 * independently-measured risk scores.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class SmeRegionSummaryIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private DatasetVersionRepository datasetVersionRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;

    @Test
    void regionSummary_readsRealRegionNodesFromAnExistingRealBenchmark() throws Exception {
        User owner = new User();
        owner.setEmail("region-summary-test@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev");
        owner.setRole(UserRole.SUPPLY_CHAIN_SME);
        userRepository.save(owner);

        Project project = new Project();
        project.setName("Region summary test project");
        project.setOwner(owner);
        projectRepository.save(project);

        String token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());

        Path realBenchmarkRoot = Path.of("..", "data", "benchmark", "scm_v1_black_swan_seed43").toAbsolutePath().normalize();

        DatasetVersion dv = new DatasetVersion();
        dv.setProject(project);
        dv.setVersionLabel("real-benchmark-pointer");
        dv.setSeed(43);
        dv.setStatus(DatasetVersionStatus.ready);
        dv.setStoragePath(realBenchmarkRoot.toString());
        dv.setGeneratorConfig(java.util.Map.of("configName", "black_swan.yaml"));
        dv.setCreatedBy(owner);
        datasetVersionRepository.save(dv);

        mockMvc.perform(get("/api/v1/projects/{pid}/datasets/{did}/sme/region-summary", project.getId(), dv.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.regions.length()", greaterThan(0)))
                .andExpect(jsonPath("$.usesRealWorldCalibration").value(false)) // synthetic stable/moderate/volatile labels only
                .andExpect(jsonPath("$.regions[0].countryOrRegion").exists())
                .andExpect(jsonPath("$.regions[0].geopoliticalRisk").exists());
    }
}
