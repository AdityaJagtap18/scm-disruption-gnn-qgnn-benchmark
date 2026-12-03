package com.scmplatform.app.model;

import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/**
 * Real, dynamic list of training benchmarks on disk under
 * data/benchmark/ -- replaces the frontend's previous hardcoded 4-id
 * dropdown with the actual available set (which grows as datasets are
 * promoted via DatasetController.promoteToBenchmark). Not project-scoped:
 * benchmarks live on a shared filesystem, not per-project.
 */
@RestController
@RequestMapping("/api/v1/benchmarks")
public class BenchmarkController {

    private final PythonRuntimeClient pythonRuntimeClient;

    public BenchmarkController(PythonRuntimeClient pythonRuntimeClient) {
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @GetMapping
    public Map<String, List<String>> list() {
        return Map.of("benchmarkIds", pythonRuntimeClient.listBenchmarks());
    }
}
