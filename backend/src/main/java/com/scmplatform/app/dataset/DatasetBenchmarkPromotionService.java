package com.scmplatform.app.dataset;

import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

/**
 * Bridges a real Data Engineer-generated dataset into a real, trainable
 * GNN benchmark -- the exact gap
 * infra/postgres/migrations/V4__models_benchmark_dataset_id.sql's own
 * comment and docs/platform-implementation/BLOCKERS_AND_DEPENDENCIES.md
 * both flagged as missing. Delegates the actual work to
 * python-runtime/app/adapters/benchmark_adapter.py (an isolated
 * integration adapter wrapping scripts/build_benchmark.py's existing
 * logic) -- no research methodology is touched here.
 */
@Service
public class DatasetBenchmarkPromotionService {

    private final DatasetVersionRepository datasetVersionRepository;
    private final PythonRuntimeClient pythonRuntimeClient;

    public DatasetBenchmarkPromotionService(DatasetVersionRepository datasetVersionRepository,
                                             PythonRuntimeClient pythonRuntimeClient) {
        this.datasetVersionRepository = datasetVersionRepository;
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @Transactional
    public DatasetVersion promote(DatasetVersion dataset) {
        if (dataset.getStatus() != DatasetVersionStatus.ready) {
            throw new IllegalArgumentException("Only a ready dataset can be promoted to a benchmark (status is " + dataset.getStatus() + ")");
        }
        if (dataset.getStoragePath() == null) {
            throw new IllegalArgumentException("Dataset has no storage path to promote");
        }
        String benchmarkId = "de-" + dataset.getId().toString().replace("-", "").substring(0, 16);
        PythonRuntimeClient.BenchmarkPromotionResult result =
                pythonRuntimeClient.promoteDatasetToBenchmark(dataset.getStoragePath(), benchmarkId);
        dataset.setBenchmarkId(result.benchmarkId());
        return datasetVersionRepository.save(dataset);
    }
}
