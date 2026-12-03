package com.scmplatform.app.sme;

import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * Real backend surface for the Supply Chain SME workspace's one new
 * capability: a real, country-level regional risk table calibrated from
 * real World Governance Indicators + INFORM Risk Index data
 * (`sme_adapter.py`, reading the same `data/processed/region_risk_calibration.csv`
 * the real dataset generator itself loads). Not project-scoped: a
 * shared, stateless, read-only resource (same reasoning as
 * `BenchmarkController`/`QuantumController`).
 *
 * Every other SME page reuses the existing `DatasetController`/
 * `DatasetArtifactService` endpoints (real on-disk CSV artifacts a
 * generated dataset already has: operations/, labels/, graph/, events/)
 * rather than new backend surface -- see
 * docs/platform-implementation/SME_STATUS.md for the full page-by-page
 * mapping. No real-time supplier/shipment inference exists anywhere in
 * this platform (no `predict_snapshot()`-equivalent function) and none
 * is faked here.
 */
@RestController
@RequestMapping("/api/v1/sme")
public class SmeController {

    private final PythonRuntimeClient pythonRuntimeClient;

    public SmeController(PythonRuntimeClient pythonRuntimeClient) {
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @GetMapping("/regional-risk")
    public Map<String, Object> regionalRisk() {
        return pythonRuntimeClient.getRegionalRisk();
    }
}
