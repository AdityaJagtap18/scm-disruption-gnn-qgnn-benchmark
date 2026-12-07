package com.scmplatform.app.model;

import com.scmplatform.app.common.ResourceNotFoundException;
import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.HttpClientErrorException;

import java.util.Map;

/**
 * Real implementation of the Data Scientist "Multi-Seed Experiment
 * Analysis" backend surface. Every endpoint here is a thin pass-through
 * to python-runtime's `research_experiments_adapter.py`, which only
 * globs and reads real, already-completed GNN/QGNN research artifacts
 * under `experiments/` on disk -- no new experiment is run, no new
 * statistical methodology is invented, and nothing here trains a model.
 *
 * Not project-scoped: like `BenchmarkController`/`QuantumController`,
 * the historical research results are a shared, stateless, read-only
 * resource that doesn't belong to any one `Project`.
 */
@RestController
@RequestMapping("/api/v1/data-scientist/research")
public class ResearchExperimentsController {

    private final PythonRuntimeClient pythonRuntimeClient;

    public ResearchExperimentsController(PythonRuntimeClient pythonRuntimeClient) {
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @GetMapping("/coverage")
    public Map<String, Object> coverage() {
        return pythonRuntimeClient.getResearchCoverage();
    }

    @GetMapping("/summary")
    public Map<String, Object> summary(@RequestParam String architecture,
                                        @RequestParam String configuration,
                                        @RequestParam(defaultValue = "pr_auc") String metric) {
        return pythonRuntimeClient.getResearchMultiSeedSummary(architecture, configuration, metric);
    }

    @GetMapping("/seeds")
    public Map<String, Object> seeds(@RequestParam String architecture,
                                      @RequestParam String configuration,
                                      @RequestParam(defaultValue = "pr_auc") String metric) {
        return pythonRuntimeClient.getResearchPerSeedValues(architecture, configuration, metric);
    }

    @GetMapping("/metadata")
    public Map<String, Object> metadata(@RequestParam String architecture,
                                         @RequestParam String configuration,
                                         @RequestParam int seed) {
        try {
            return pythonRuntimeClient.getResearchExperimentMetadata(architecture, configuration, seed);
        } catch (HttpClientErrorException.NotFound e) {
            throw new ResourceNotFoundException(
                    "No experiment artifact found for architecture=" + architecture + ", configuration=" + configuration + ", seed=" + seed);
        }
    }

    @GetMapping("/significance")
    public Map<String, Object> significance() {
        return pythonRuntimeClient.getResearchSignificanceTable();
    }
}
