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
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Covers DatasetArtifactService + the new file-listing/preview endpoints
 * that the Dataset Explorer, Feature Engineering and Graph Studio pages
 * read real on-disk dataset artifacts through -- not fabricated preview
 * data. Uses a real temp directory with real CSV files, written by this
 * test itself (standing in for the real generation pipeline's output),
 * read back through the real service.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class DatasetArtifactFlowIntegrationTest {

    @Autowired private MockMvc mockMvc;
    @Autowired private UserRepository userRepository;
    @Autowired private ProjectRepository projectRepository;
    @Autowired private DatasetVersionRepository datasetVersionRepository;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JwtService jwtService;

    @TempDir
    Path tempDir;

    private User owner;
    private Project project;
    private String token;

    private void setUp(String suffix) {
        owner = new User();
        owner.setEmail("artifact-" + suffix + "@dev.local");
        owner.setPasswordHash(passwordEncoder.encode("x"));
        owner.setDisplayName("Dev");
        owner.setRole(UserRole.DATA_ENGINEER);
        userRepository.save(owner);

        project = new Project();
        project.setName("Artifact test project " + suffix);
        project.setOwner(owner);
        projectRepository.save(project);

        token = jwtService.generateToken(owner.getId(), owner.getEmail(), owner.getRole().name());
    }

    private DatasetVersion saveDatasetWithRealFiles(String label, Path storageRoot) throws IOException {
        Files.createDirectories(storageRoot.resolve("graph"));
        Files.writeString(storageRoot.resolve("graph/nodes.csv"), "node_id,node_type\nS1,supplier\nP1,plant\n");
        Files.writeString(storageRoot.resolve("graph/edges.csv"), "src,dst,edge_type\nS1,P1,supplies\n");

        DatasetVersion dv = new DatasetVersion();
        dv.setProject(project);
        dv.setVersionLabel(label);
        dv.setSeed(42);
        dv.setStatus(DatasetVersionStatus.ready);
        dv.setStoragePath(storageRoot.toString());
        dv.setGeneratorConfig(java.util.Map.of("configName", "base.yaml"));
        dv.setCreatedBy(owner);
        return datasetVersionRepository.save(dv);
    }

    @Test
    void listFiles_returnsRealFilesUnderStoragePath() throws Exception {
        setUp("a");
        Path storageRoot = tempDir.resolve("ds-a");
        DatasetVersion dv = saveDatasetWithRealFiles("v1", storageRoot);

        mockMvc.perform(get("/api/v1/projects/{pid}/datasets/{did}/files", project.getId(), dv.getId())
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(2))
                .andExpect(jsonPath("$[0].relativePath").value("graph/edges.csv"))
                .andExpect(jsonPath("$[0].category").value("graph"))
                .andExpect(jsonPath("$[1].relativePath").value("graph/nodes.csv"));
    }

    @Test
    void previewFile_returnsRealColumnsAndRows() throws Exception {
        setUp("b");
        Path storageRoot = tempDir.resolve("ds-b");
        DatasetVersion dv = saveDatasetWithRealFiles("v1", storageRoot);

        mockMvc.perform(get("/api/v1/projects/{pid}/datasets/{did}/files/preview", project.getId(), dv.getId())
                        .param("path", "graph/nodes.csv")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.columns[0]").value("node_id"))
                .andExpect(jsonPath("$.columns[1]").value("node_type"))
                .andExpect(jsonPath("$.rows.length()").value(2))
                .andExpect(jsonPath("$.rows[0][0]").value("S1"))
                .andExpect(jsonPath("$.totalDataRows").value(2))
                .andExpect(jsonPath("$.truncated").value(false));
    }

    @Test
    void previewFile_rejectsPathTraversal() throws Exception {
        setUp("c");
        Path storageRoot = tempDir.resolve("ds-c");
        DatasetVersion dv = saveDatasetWithRealFiles("v1", storageRoot);

        mockMvc.perform(get("/api/v1/projects/{pid}/datasets/{did}/files/preview", project.getId(), dv.getId())
                        .param("path", "../../etc/passwd.csv")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isBadRequest());
    }

    @Test
    void previewFile_rejectsNonCsvFile() throws Exception {
        setUp("d");
        Path storageRoot = tempDir.resolve("ds-d");
        DatasetVersion dv = saveDatasetWithRealFiles("v1", storageRoot);

        mockMvc.perform(get("/api/v1/projects/{pid}/datasets/{did}/files/preview", project.getId(), dv.getId())
                        .param("path", "graph/nodes.csv.bak")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isBadRequest());
    }

    @Test
    void listFiles_rejectsNonOwner() throws Exception {
        setUp("e");
        Path storageRoot = tempDir.resolve("ds-e");
        DatasetVersion dv = saveDatasetWithRealFiles("v1", storageRoot);

        User intruder = new User();
        intruder.setEmail("intruder-artifact@dev.local");
        intruder.setPasswordHash(passwordEncoder.encode("x"));
        intruder.setDisplayName("Intruder");
        intruder.setRole(UserRole.DATA_ENGINEER);
        userRepository.save(intruder);
        String intruderToken = jwtService.generateToken(intruder.getId(), intruder.getEmail(), intruder.getRole().name());

        mockMvc.perform(get("/api/v1/projects/{pid}/datasets/{did}/files", project.getId(), dv.getId())
                        .header("Authorization", "Bearer " + intruderToken))
                .andExpect(status().isForbidden());
    }
}
