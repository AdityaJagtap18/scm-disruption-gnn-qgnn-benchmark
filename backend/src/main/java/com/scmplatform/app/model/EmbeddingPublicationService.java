package com.scmplatform.app.model;

import com.scmplatform.app.pythonruntime.PythonRuntimeClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.file.Path;
import java.time.Instant;

/**
 * Implements the Model Registry's "Publish embeddings to Quantum
 * Engineer" action (previously unwired). Delegates the actual inference
 * to python-runtime/app/adapters/embedding_adapter.py, which composes
 * real, unmodified `scm_dataset.modeling` functions
 * (`load_frozen_encoder` + `extract_supplier_embeddings`) -- no research
 * methodology is touched. Publishing requires a completed model with a
 * real checkpoint on disk; the embedding file is written alongside it.
 */
@Service
public class EmbeddingPublicationService {

    private final ModelRepository modelRepository;
    private final PythonRuntimeClient pythonRuntimeClient;

    public EmbeddingPublicationService(ModelRepository modelRepository, PythonRuntimeClient pythonRuntimeClient) {
        this.modelRepository = modelRepository;
        this.pythonRuntimeClient = pythonRuntimeClient;
    }

    @Transactional
    public GnnModel publish(GnnModel model) {
        if (model.getStatus() != ModelStatus.completed) {
            throw new IllegalArgumentException("Only a completed model can have embeddings published (status is " + model.getStatus() + ")");
        }
        if (model.getCheckpointPath() == null) {
            throw new IllegalArgumentException("Model has no checkpoint to extract embeddings from");
        }
        String pythonArchitecture = ModelTrainingService.ARCHITECTURE_TO_PYTHON_NAME.get(model.getArchitecture());
        if (pythonArchitecture == null) {
            throw new IllegalArgumentException("Unknown architecture: " + model.getArchitecture());
        }
        Path outputPath = Path.of(model.getCheckpointPath()).getParent().resolve("embeddings.csv");

        PythonRuntimeClient.EmbeddingPublicationResult result = pythonRuntimeClient.publishEmbeddings(
                model.getBenchmarkDatasetId(), pythonArchitecture, model.getSeed(), model.getHyperparameters(),
                model.getCheckpointPath(), outputPath.toString());

        model.setEmbeddingsPath(result.embeddingsPath());
        model.setEmbeddingsPublishedAt(Instant.now());
        return modelRepository.save(model);
    }
}
