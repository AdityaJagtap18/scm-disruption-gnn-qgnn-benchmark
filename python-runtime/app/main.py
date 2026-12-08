import os

from celery.result import AsyncResult
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from app.adapters.benchmark_adapter import BenchmarkPromotionError, promote_dataset_to_benchmark
from app.adapters.dataset_adapter import ALLOWED_CONFIG_NAMES
from app.adapters.embedding_adapter import EmbeddingPublicationError, extract_and_save_embeddings
from app.adapters.embedding_projection_adapter import EmbeddingProjectionError, project_embeddings_to_2d
from app.adapters.explain_adapter import ExplainAdapterError, explain_supplier
from app.adapters.gnn_training_adapter import ALLOWED_ARCHITECTURES, _available_dataset_ids
from app.adapters.prediction_adapter import PredictionAdapterError, predict_supplier_risk
from app.adapters.quantum_adapter import (
    QuantumAdapterError,
    get_capabilities,
    get_circuit_gates,
    get_circuit_metrics,
    get_transpile_comparison,
    get_transpile_gate_lists,
)
from app.adapters.quantum_research_adapter import (
    get_classical_vs_quantum_report,
    get_research_summary,
    get_seed_level_comparison,
    list_historical_runs,
)
from app.adapters.research_experiments_adapter import (
    get_coverage_matrix,
    get_experiment_metadata,
    get_multi_seed_summary,
    get_per_seed_values,
    get_significance_table,
)
from app.adapters.sme_adapter import SmeAdapterError, get_regional_risk_table
from app.workers.celery_app import celery_app
from app.workers.tasks import generate_dataset_task, train_gnn_task

INTERNAL_API_KEY = os.environ.get("INTERNAL_API_KEY", "dev-internal-key")

app = FastAPI(
    title="SCM Platform Python Runtime",
    description=(
        "Internal service (not exposed to end users directly) that wraps "
        "the existing scm_dataset research package and quantum/ML tooling "
        "behind job-based adapters, invoked by the Spring Boot backend."
    ),
    version="0.1.0",
)


def require_internal_api_key(x_internal_api_key: str = Header(default="")) -> None:
    if x_internal_api_key != INTERNAL_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing X-Internal-Api-Key")


@app.get("/health")
def health():
    return {"status": "ok"}


class GenerateDatasetRequest(BaseModel):
    config_name: str
    seed: int | None = None
    version_label: str


class JobSubmitResponse(BaseModel):
    task_id: str


@app.post("/api/internal/v1/datasets/generate", response_model=JobSubmitResponse, dependencies=[Depends(require_internal_api_key)])
def submit_generate_dataset(request: GenerateDatasetRequest):
    if request.config_name not in ALLOWED_CONFIG_NAMES:
        raise HTTPException(status_code=400, detail=f"Unknown config_name. Allowed: {sorted(ALLOWED_CONFIG_NAMES)}")
    async_result = generate_dataset_task.delay(request.config_name, request.seed, request.version_label)
    return JobSubmitResponse(task_id=async_result.id)


class TrainGnnRequest(BaseModel):
    dataset_id: str
    architecture: str
    seed: int
    model_label: str
    hyperparameters: dict | None = None


@app.post("/api/internal/v1/models/train", response_model=JobSubmitResponse, dependencies=[Depends(require_internal_api_key)])
def submit_train_gnn(request: TrainGnnRequest):
    if request.architecture not in ALLOWED_ARCHITECTURES:
        raise HTTPException(status_code=400, detail=f"Unknown architecture. Allowed: {sorted(ALLOWED_ARCHITECTURES)}")
    available = _available_dataset_ids()
    if request.dataset_id not in available:
        raise HTTPException(status_code=400, detail=f"Unknown or unbuilt dataset_id. Available: {available}")
    async_result = train_gnn_task.delay(
        request.dataset_id, request.architecture, request.seed, request.model_label, request.hyperparameters
    )
    return JobSubmitResponse(task_id=async_result.id)


@app.get("/api/internal/v1/benchmarks", dependencies=[Depends(require_internal_api_key)])
def list_benchmarks():
    return {"benchmark_ids": _available_dataset_ids()}


class PromoteBenchmarkRequest(BaseModel):
    dataset_dir: str
    benchmark_id: str


@app.post("/api/internal/v1/benchmarks/promote", dependencies=[Depends(require_internal_api_key)])
def promote_benchmark(request: PromoteBenchmarkRequest):
    try:
        return promote_dataset_to_benchmark(request.dataset_dir, request.benchmark_id)
    except BenchmarkPromotionError as e:
        raise HTTPException(status_code=400, detail=str(e))


class PublishEmbeddingsRequest(BaseModel):
    dataset_id: str
    architecture: str
    seed: int
    hyperparameters: dict | None = None
    checkpoint_path: str
    output_path: str


@app.post("/api/internal/v1/models/publish-embeddings", dependencies=[Depends(require_internal_api_key)])
def publish_embeddings(request: PublishEmbeddingsRequest):
    try:
        return extract_and_save_embeddings(
            request.dataset_id, request.architecture, request.seed,
            request.hyperparameters or {}, request.checkpoint_path, request.output_path,
        )
    except EmbeddingPublicationError as e:
        raise HTTPException(status_code=400, detail=str(e))


class CircuitMetricsRequest(BaseModel):
    encoding_type: str
    n_layers: int = 2
    ansatz: str = "strongly_entangling"
    device_name: str = "default.qubit"


@app.post("/api/internal/v1/quantum/circuit-metrics", dependencies=[Depends(require_internal_api_key)])
def circuit_metrics_endpoint(request: CircuitMetricsRequest):
    try:
        return get_circuit_metrics(request.encoding_type, request.n_layers, request.ansatz, request.device_name)
    except QuantumAdapterError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/internal/v1/quantum/circuit-gates", dependencies=[Depends(require_internal_api_key)])
def circuit_gates_endpoint(request: CircuitMetricsRequest):
    try:
        return {"gates": get_circuit_gates(request.encoding_type, request.n_layers, request.ansatz, request.device_name)}
    except QuantumAdapterError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/internal/v1/quantum/capabilities", dependencies=[Depends(require_internal_api_key)])
def capabilities_endpoint():
    return get_capabilities()


class TranspileRequest(BaseModel):
    encoding_type: str
    optimization_level: int = 1


@app.post("/api/internal/v1/quantum/transpile", dependencies=[Depends(require_internal_api_key)])
def transpile_endpoint(request: TranspileRequest):
    try:
        return get_transpile_comparison(request.encoding_type, request.optimization_level)
    except QuantumAdapterError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/internal/v1/quantum/transpile-gates", dependencies=[Depends(require_internal_api_key)])
def transpile_gates_endpoint(request: TranspileRequest):
    try:
        return get_transpile_gate_lists(request.encoding_type, request.optimization_level)
    except QuantumAdapterError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/internal/v1/quantum/research-summary", dependencies=[Depends(require_internal_api_key)])
def research_summary_endpoint():
    return get_research_summary()


@app.get("/api/internal/v1/research/coverage", dependencies=[Depends(require_internal_api_key)])
def research_coverage_endpoint():
    return get_coverage_matrix()


@app.get("/api/internal/v1/research/summary", dependencies=[Depends(require_internal_api_key)])
def research_summary_multi_seed_endpoint(architecture: str, configuration: str, metric: str = "pr_auc"):
    return get_multi_seed_summary(architecture, configuration, metric)


@app.get("/api/internal/v1/research/seeds", dependencies=[Depends(require_internal_api_key)])
def research_per_seed_endpoint(architecture: str, configuration: str, metric: str = "pr_auc"):
    return get_per_seed_values(architecture, configuration, metric)


@app.get("/api/internal/v1/research/metadata", dependencies=[Depends(require_internal_api_key)])
def research_metadata_endpoint(architecture: str, configuration: str, seed: int):
    metadata = get_experiment_metadata(architecture, configuration, seed)
    if metadata is None:
        raise HTTPException(status_code=404, detail="no experiment artifact found for this architecture/configuration/seed")
    return metadata


@app.get("/api/internal/v1/research/significance", dependencies=[Depends(require_internal_api_key)])
def research_significance_endpoint():
    return get_significance_table()


@app.get("/api/internal/v1/quantum/historical-runs", dependencies=[Depends(require_internal_api_key)])
def historical_runs_endpoint(limit: int = 200):
    return {"runs": list_historical_runs(limit)}


@app.get("/api/internal/v1/quantum/classical-vs-quantum-report", dependencies=[Depends(require_internal_api_key)])
def classical_vs_quantum_report_endpoint():
    return get_classical_vs_quantum_report()


@app.get("/api/internal/v1/quantum/seed-comparison", dependencies=[Depends(require_internal_api_key)])
def seed_comparison_endpoint():
    return get_seed_level_comparison()


class ProjectEmbeddingsRequest(BaseModel):
    embeddings_path: str


@app.post("/api/internal/v1/quantum/embeddings/project", dependencies=[Depends(require_internal_api_key)])
def project_embeddings_endpoint(request: ProjectEmbeddingsRequest):
    try:
        return project_embeddings_to_2d(request.embeddings_path)
    except EmbeddingProjectionError as e:
        raise HTTPException(status_code=400, detail=str(e))


class ExplainSupplierRequest(BaseModel):
    dataset_id: str
    architecture: str
    seed: int
    hyperparameters: dict | None = None
    checkpoint_dir: str
    supplier_id: str


@app.post("/api/internal/v1/models/explain", dependencies=[Depends(require_internal_api_key)])
def explain_supplier_endpoint(request: ExplainSupplierRequest):
    try:
        explanation = explain_supplier(
            request.dataset_id, request.architecture, request.seed, request.hyperparameters or {},
            request.checkpoint_dir, request.supplier_id,
        )
        return {
            "supplier_id": explanation.supplier_id,
            "time": explanation.time,
            "predicted_probability": explanation.predicted_probability,
            "actual_label": explanation.actual_label,
            "top_features": explanation.top_features,
        }
    except ExplainAdapterError as e:
        raise HTTPException(status_code=400, detail=str(e))


class PredictSupplierRiskRequest(BaseModel):
    dataset_id: str
    architecture: str
    seed: int
    hyperparameters: dict | None = None
    checkpoint_dir: str


@app.post("/api/internal/v1/models/predict", dependencies=[Depends(require_internal_api_key)])
def predict_supplier_risk_endpoint(request: PredictSupplierRiskRequest):
    try:
        return predict_supplier_risk(
            request.dataset_id, request.architecture, request.seed,
            request.hyperparameters or {}, request.checkpoint_dir,
        )
    except PredictionAdapterError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/internal/v1/sme/regional-risk", dependencies=[Depends(require_internal_api_key)])
def regional_risk_endpoint():
    try:
        return {"regions": get_regional_risk_table()}
    except SmeAdapterError as e:
        raise HTTPException(status_code=400, detail=str(e))


class TaskStatusResponse(BaseModel):
    task_id: str
    state: str
    progress_pct: int | None = None
    message: str | None = None
    result: dict | None = None
    error: str | None = None


@app.get("/api/internal/v1/tasks/{task_id}", response_model=TaskStatusResponse, dependencies=[Depends(require_internal_api_key)])
def get_task_status(task_id: str):
    async_result = AsyncResult(task_id, app=celery_app)
    response = TaskStatusResponse(task_id=task_id, state=async_result.state)
    if async_result.state == "PROGRESS" and isinstance(async_result.info, dict):
        response.progress_pct = async_result.info.get("progress_pct")
        response.message = async_result.info.get("message")
    elif async_result.state == "SUCCESS":
        response.progress_pct = 100
        response.result = async_result.result
    elif async_result.state == "FAILURE":
        response.error = str(async_result.info)
    return response
