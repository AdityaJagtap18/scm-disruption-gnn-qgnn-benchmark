package com.scmplatform.app.dataset;

import com.scmplatform.app.common.ResourceNotFoundException;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Stream;

/**
 * Reads real dataset-version artifact files (the actual CSVs the
 * generation pipeline wrote to `storagePath`: graph/, operations/,
 * labels/, events/) for the Dataset Explorer, Feature Engineering and
 * Graph Studio pages -- no synthetic/fabricated preview data. Every path
 * returned to a caller is first validated against the real directory
 * listing to prevent path traversal outside the dataset's own storage
 * root.
 */
@Service
public class DatasetArtifactService {

    public record ArtifactFile(String relativePath, String category, long sizeBytes) {}

    public record CsvPreview(List<String> columns, List<List<String>> rows, long totalDataRows, boolean truncated) {}

    public List<ArtifactFile> listFiles(DatasetVersion dataset) {
        Path root = requireStorageRoot(dataset);
        List<ArtifactFile> files = new ArrayList<>();
        try (Stream<Path> walk = Files.walk(root)) {
            walk.filter(Files::isRegularFile)
                    .sorted(Comparator.comparing(Path::toString))
                    .forEach(p -> {
                        String relative = root.relativize(p).toString().replace('\\', '/');
                        String category = relative.contains("/") ? relative.substring(0, relative.indexOf('/')) : "root";
                        try {
                            files.add(new ArtifactFile(relative, category, Files.size(p)));
                        } catch (IOException e) {
                            throw new UncheckedIOException(e);
                        }
                    });
        } catch (IOException e) {
            throw new UncheckedIOException("Could not list dataset artifact files at " + root, e);
        }
        return files;
    }

    public CsvPreview previewCsv(DatasetVersion dataset, String relativePath, int limit) {
        Path root = requireStorageRoot(dataset);
        Path resolved = resolveWithinRoot(root, relativePath);
        if (!relativePath.endsWith(".csv")) {
            throw new IllegalArgumentException("Only .csv artifact files can be previewed: " + relativePath);
        }
        if (!Files.isRegularFile(resolved)) {
            throw new ResourceNotFoundException("Artifact file not found: " + relativePath);
        }
        try (BufferedReader reader = Files.newBufferedReader(resolved, StandardCharsets.UTF_8)) {
            String headerLine = reader.readLine();
            List<String> columns = headerLine == null ? List.of() : List.of(splitCsvLine(headerLine));
            List<List<String>> rows = new ArrayList<>();
            long totalDataRows = 0;
            String line;
            while ((line = reader.readLine()) != null) {
                if (line.isBlank()) continue;
                totalDataRows++;
                if (rows.size() < limit) {
                    rows.add(List.of(splitCsvLine(line)));
                }
            }
            return new CsvPreview(columns, rows, totalDataRows, totalDataRows > limit);
        } catch (IOException e) {
            throw new UncheckedIOException("Could not read artifact file " + relativePath, e);
        }
    }

    private String[] splitCsvLine(String line) {
        return line.split(",", -1);
    }

    private Path requireStorageRoot(DatasetVersion dataset) {
        String storagePath = dataset.getStoragePath();
        if (storagePath == null || storagePath.isBlank()) {
            throw new ResourceNotFoundException("Dataset version has no storage path yet (status: " + dataset.getStatus() + ")");
        }
        Path root = Path.of(storagePath).toAbsolutePath().normalize();
        if (!Files.isDirectory(root)) {
            throw new ResourceNotFoundException("Dataset artifact directory no longer exists on disk: " + root);
        }
        return root;
    }

    private Path resolveWithinRoot(Path root, String relativePath) {
        Path resolved = root.resolve(relativePath).normalize();
        if (!resolved.startsWith(root)) {
            throw new IllegalArgumentException("Invalid artifact path");
        }
        return resolved;
    }
}
