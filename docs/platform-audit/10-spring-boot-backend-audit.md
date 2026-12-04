# 10 — Spring Boot Backend & Application Infrastructure Audit

**Audit Scope:** Full search of `/home/aditya/Desktop/MtechProjectWork` for Java/Spring Boot source files, Maven/Gradle build files, REST controllers, services, repositories, JPA entities, DTOs, security config, and logging.

---

## 1. Direct Inspection Result

```
Command: find /home/aditya/Desktop/MtechProjectWork -maxdepth 3 \( -name "pom.xml" -o -name "build.gradle*" -o -name "*.java" \)
Output : (0 matches)
```

| Layer / Component | Status | Evidence |
|---|---|---|
| Spring Boot project (`pom.xml` / `build.gradle`) | `MISSING` | Does not exist anywhere in the repository. (OS has `/usr/lib/jvm/java-17-openjdk-amd64/bin/java`, no Maven/Gradle installed.) |
| Controllers / REST APIs | `MISSING` | 0 endpoints exist. Only markdown API design sketches exist inside `UI design/quantum-supply-prototype/*/docs/`. |
| Services / Business Logic (Java) | `MISSING` | No workspace, project, user, experiment orchestration, or SME action-center services exist. |
| Repositories / JPA Entities / DTOs | `MISSING` | Zero database entities or DTO classes exist. |
| Authentication & Authorization (JWT/OAuth2/RBAC) | `MISSING` | `UI design/quantum-supply-prototype/login.html` states explicitly: *"This is a static prototype — any credentials are accepted."* Submitting the form redirects directly to `quantum-engineer/index.html`. |
| Workspace / Project / Config Management | `MISSING` | Project name (`SupplierRisk-QGNN`) and version (`v1.4`) are hardcoded HTML text in every page's sidebar footer. |
| Exception Handling, Input Validation, Audit Logging | `MISSING` | No centralized API error contract, request validation, or audit event trail exists. |

---

## 2. Complete Gap Inventory of Required Backend Services & APIs

Based on the four persona UI prototypes and their `DATA_API_MAPPING.md` / `VISUALIZATION_TO_API_MAPPING.md` specifications, **all** of the following Spring Boot API domains must be designed and built from scratch (or split cleanly between Spring Boot for application/auth/governance/persistence and a Python FastAPI ML/Quantum microservice):

1. **Auth, User, Role & Project Management:** `/api/v1/auth/login`, `/refresh`, `/me`, `/api/v1/projects`, role-based persona access (`DATA_ENGINEER`, `DATA_SCIENTIST`, `QUANTUM_ENGINEER`, `SUPPLY_CHAIN_SME`, `ADMIN`).
2. **Data Engineer Domain (~22 endpoints):** DataSources CRUD/test/schema/import, Synthetic Generator trigger/estimate/presets/status, Dataset Explorer profile/correlation/outliers/rows, Graph Construction & connectivity, Feature Engineering run/distributions/importance, Validation run/results, Pipeline DAG runs/retry/cancel, Dataset Catalog compare/lineage/approve/publish, Data Monitoring alerts/drift/freshness.
3. **Data Scientist Domain (~22 endpoints):** Overview, Dataset compatibility, Architecture schemas & validation, Experiment Groups & SeedRuns create/list/logs/cancel/reproduce, HPO Sweeps/Trials/Best/Importance, Training live stream (SSE/WS) & curves, Evaluation & dynamic threshold re-scoring, Model comparison & cost, Statistical analysis (Welch/paired t-test/Holm/Cohen's d), Explainability (SHAP/GNNExplainer/global importance), Model Registry register/promote/rollback/publish-embeddings.
4. **Quantum Engineer Domain (~24 endpoints):** Overview, Frameworks & Backends catalog/select/status, Embedding artifacts list/node-inspector/projection-preview, Circuits CRUD/diagram/statevector/bloch/versions, Circuit Optimization/transpilation, Executions lifecycle (draft/validate/submit/logs/cancel/retry), Quantum Metrics (circuit/execution/research), Noise Models/fidelity/noisy-sim/mitigate/sensitivity, Experiment Comparison & quantum-vs-classical stats, Resource Estimator.
5. **Supply Chain SME Domain (~18 endpoints):** Control Tower KPIs, Multi-tier/Dependency/BOM/Supplier-Plant/Order graphs, Risk Propagation wave traversal, Geographic coordinates, Material flow Sankey, Supplier Intelligence table/scatter/concentration/explainability, Inventory forecast, Procurement/Orders CRUD, Scenario Simulation async job, Action Center recommendations approve/reject + audit history, Historical & Predictive analytics timelines/heatmaps.

**Total Existing REST Endpoints:** **0** (`MISSING`).  
**Total Required Endpoints (from UI specs):** **~86+ endpoints** across Auth/Core + 4 Personas.
