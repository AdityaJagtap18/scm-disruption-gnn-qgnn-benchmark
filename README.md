# Supply Chain Disruption Prediction: Classical GNN vs Quantum GNN

**A reproducible research benchmark and interactive platform for studying supplier-disruption prediction under rare, high-impact supply-chain events.**

> An independent research project conceived, designed, and developed by **Aditya Jagtap**.

This repository brings together three related but deliberately distinct components:

1. **SCM benchmark and classical GNNs** — generate a heterogeneous supply-chain environment, simulate normal operations and rare disruptions, derive cascade labels, and establish classical graph-learning baselines.
2. **Quantum machine learning (QML) and QGNN research** — investigate hybrid quantum-classical prediction heads over graph-derived representations, compare encoding strategies, and evaluate statistical and computational trade-offs.
3. **Interactive UI and application layer** — make the research pipeline explorable through separate workspaces for Data Engineers, Data Scientists, Quantum Engineers, and supply-chain subject-matter experts.

The benchmark defines the learning problem. The classical GNNs establish the graph-learning reference. The QML experiments test whether a quantum circuit head changes the result under controlled comparisons. The UI provides a practical way to inspect the data, models, experiments, and supply-chain implications.

---

## Why this project exists

A supply chain is more than a list of suppliers. It is a network of organizations, materials, procurement relationships, plants, products, and geographic regions. A disruption at one supplier can propagate through material availability, inventory, production capacity, and downstream product fulfillment.

A conventional tabular model may consider an entity's attributes without fully representing these connected dependencies. Graph Neural Networks (GNNs) learn from both node attributes and graph relationships. This project builds a controlled environment for studying whether graph-based models can forecast supplier disruption, and how their predictions behave when disruption scenarios become more severe or unfamiliar.

The research then extends the comparison to hybrid quantum-classical models. Rather than claiming that quantum computing is automatically better, the experiments hold the graph representation constant and investigate the contribution, limitations, and resource cost of the quantum circuit component.

## System overview

```mermaid
flowchart TD
    A[Configurable SCM benchmark generator] --> B[Normal operations simulation]
    B --> C[Black-swan event injection and recovery]
    C --> D[Cascade labels and benchmark splits]
    D --> E[Leakage-safe graph features]
    E --> F[Classical GNN encoders]
    F --> G[Frozen graph embeddings]
    G --> H[Classical prediction heads]
    G --> I[Hybrid QML / QGNN heads]
    H --> J[Evaluation and statistical analysis]
    I --> J
    J --> K[Application services and UI]
    K --> L[Data Engineer workspace]
    K --> M[Data Scientist workspace]
    K --> N[Quantum Engineer workspace]
    K --> O[Supply-chain SME workspace]
```

---

# 1. SCM benchmark and classical GNNs

This is the foundation of the research. It creates a repeatable supply-chain environment with explicit operational constraints, controlled disruption scenarios, and labels derived from simulated consequences. The generator is useful independently of the model comparison: another researcher can use the exported benchmark to test a different prediction method without having to recreate the simulator.

## 1.1 A heterogeneous supply-chain graph

The benchmark uses six node types:

| Node type | Meaning in the simulated supply chain |
|---|---|
| **Supplier** | An organization that provides raw materials or components. |
| **Procurement Order** | A purchasing relationship connecting a supplier, material, and receiving plant. |
| **Material** | A raw material, component, or intermediate input required for production. |
| **Plant** | A manufacturing or production facility. |
| **Product** | A finished or intermediate product produced by a plant. |
| **Region** | A geographic area associated with suppliers, plants, and market exposure. |

Nine typed edge relationships capture supplier-to-material, supplier-to-procurement, procurement-to-material, procurement-to-plant, material-to-plant, plant-to-product, and geographic relationships. The documented baseline topology contains approximately **2,670 nodes** and **7,600+ edges**.

The topology is not wired uniformly at random. Generation accounts for supplier concentration, single-source and multi-source procurement, preferential attachment, geographic clustering, material specialization, and capacity-aware assignments. Values such as a material's supplier count and sourcing concentration are derived from the graph that was generated instead of being sampled independently.

## 1.2 Simulating normal operations

A discrete-time simulation models the operational behavior of the network over a 104-period horizon (weekly by default). It represents demand, procurement orders, supplier deliveries, lead times, inventory, plant production, backlog, and fulfillment.

The simulator enforces operational constraints so that the generated time series remain internally consistent:

- Production is bounded by available plant capacity.
- Material consumption cannot exceed available inventory.
- Deliveries respect procurement lead times.
- Supplier capacity constrains fulfillment.
- Production responds to demand and backlog rather than evolving independently of them.

This matters because the downstream learning task should be based on plausible consequences of the network, not on unrelated random values assembled into a graph-shaped dataset.

## 1.3 Black-swan events and cascading impact

The event engine injects five types of disruptions:

1. Supplier failure
2. Natural disaster
3. Geopolitical disruption
4. Cyberattack
5. Logistics disruption

Each event has a severity level, a start period, affected entities or regions, operational effects, duration, and a recovery profile. Depending on the event type, the direct impact can reduce supplier capacity, increase lead time, or affect a plant or a region.

The cascade is produced through the operational simulation. For example:

```text
Supplier disruption
      ↓
Reduced material availability / delayed delivery
      ↓
Material shortage at a plant
      ↓
Production loss or backlog growth
      ↓
Product shortage and potential revenue impact
```

The simulator derives labels for supplier disruption, material shortage, plant production loss/disruption, and product shortage/revenue impact from the resulting operational time series. The labels are not simply copied from static risk scores. Event-impact records also summarize downstream reach and time-to-impact for individual events, with documented limits where multiple simultaneous events prevent clean isolation of one event's marginal effect.

## 1.4 Real-data anchors, validation, and provenance

The benchmark uses public sources for specific purposes and documents their limitations:

- **World Bank Worldwide Governance Indicators (WGI)** inform geopolitical and trade-related regional risk dimensions.
- **EU JRC INFORM Risk Index** informs natural-disaster and infrastructure risk dimensions.
- **NIST sample purchasing data** informs supplier, product/part, and relationship schema design. It is treated as a small schema/relationship reference, not as a large transaction dataset suitable for statistical calibration.

The generation pipeline produces validation reports for operational constraints, topology, statistical comparisons, and event behavior. Provenance metadata records the configuration, seed, generator version, source data, software versions, and code revision needed to reproduce a dataset.

## 1.5 Benchmark splits and leakage control

The exported benchmark supports three evaluation strategies:

| Split | What it tests |
|---|---|
| **Temporal** | Train on earlier periods and evaluate on later periods, preserving the time ordering of the simulated process. |
| **Scenario** | Hold out disruption types to test generalization to event scenarios not seen during training. |
| **Severity** | Train on lower-severity disruptions and evaluate on more severe events. |

A feature audit marks which exported fields may be used as model inputs and which must be excluded. Event records, post-hoc cascade summaries, and target-label tables are not legitimate pre-event model inputs. This separation is central to preventing target leakage.

## 1.6 Classical graph-learning pipeline

The modeling pipeline builds heterogeneous graph snapshots and time-indexed feature vectors. Static attributes describe the entity itself; rolling-window features summarize recent operational behavior. Preprocessing is fitted on the training data only, including numeric scaling, missing-value handling, and categorical vocabularies.

Three classical graph encoders are investigated:

| Encoder | Role |
|---|---|
| **GraphSAGE** | Mean-aggregation neighborhood encoder used as a principal classical reference. |
| **GAT** | Graph attention encoder that learns how to weight neighbor messages. |
| **GCN** | Graph convolution baseline, with a custom bipartite-aware convolution for the heterogeneous relations. |

The documented implementations use type-specific input projections and two graph-learning layers with a 128-dimensional hidden representation. The prediction target is supplier-level and binary: using information available at time *t*, predict whether that supplier will be disrupted during the next **four weeks**. Imbalanced-class loss weighting is computed from training examples, and validation PR-AUC is used for early stopping. The test set is held out for final evaluation.

The encoders can export frozen 128-dimensional supplier embeddings. Those representations are then reused in the QML experiments, so the quantum and classical prediction heads can be compared on the same graph-derived input.

### Classical GNN architecture

GraphSAGE, GAT, and GCN are alternative encoder choices in the same pipeline; they are not stacked sequentially. The selected encoder processes the heterogeneous supply-chain graph and produces a supplier representation for the four-week-ahead prediction task.

```mermaid
flowchart TD
    A[Time-indexed SCM graph snapshot] --> B[Typed nodes, edges and node features]
    B --> C[Train-only preprocessing\nscaling, missing values, categories]
    C --> D[Type-specific input projections]
    D --> E[Graph message-passing layer 1]
    E --> F[Graph message-passing layer 2]
    F --> G[128-dimensional supplier embeddings]
    G --> H[Supplier prediction head]
    H --> I[Disruption logit / probability]
    I --> J[Weighted binary classification loss]
    J --> K[Validation PR-AUC and early stopping]
    K --> L[Temporal, scenario and severity evaluation]
    G --> M[Export frozen embeddings for QML]

    subgraph Alternative encoder configurations
      S[GraphSAGE: mean aggregation]
      T[GAT: attention aggregation]
      U[GCN: graph convolution]
    end
    S -. selected encoder .-> E
    T -. selected encoder .-> E
    U -. selected encoder .-> E
```

**Architecture walkthrough:** features are prepared using training data only, then projected according to node type. Two graph-learning layers aggregate information from connected entities and relationships. The supplier embedding feeds a prediction head that estimates disruption risk over the next four weeks. The frozen 128-dimensional embeddings can also be exported to the QML track, where they become the shared input for controlled head comparisons.

## 1.7 Selected classical results

The consolidated experimental report records the following five-seed results on the primary temporal split for the seed43 benchmark:

| Encoder | PR-AUC | ROC-AUC | F1 |
|---|---:|---:|---:|
| GraphSAGE | 0.8070 ± 0.0655 | 0.9871 ± 0.0083 | 0.6771 ± 0.0355 |
| GAT | 0.8809 ± 0.0216 | 0.9936 ± 0.0010 | 0.8173 ± 0.0695 |
| GCN | 0.8268 ± 0.0474 | 0.9891 ± 0.0036 | 0.7091 ± 0.0499 |

GAT has the highest numerical mean in this particular comparison. However, the report states that the pairwise encoder comparisons are **not statistically significant after Holm correction** at five seeds. The values should therefore be interpreted as measured results for this benchmark and split, not as proof that one encoder is universally superior.

The severity/OOD experiments show a substantial performance drop. The project also identifies a fresh-onset detection weakness: when the event engine applies disruption effects as an abrupt step with no pre-event leading indicator, the available operational features do not reliably allow a model to anticipate a disruption before it begins. This is an important limitation of the current benchmark design and prediction setup.

**Further reading:** [Dataset generation plan](docs/phases/SCM_DATASET_GENERATION_PLAN.md) · [Dataset design review](docs/phases/DATASET_DESIGN_REVIEW.md) · [Classical GraphSAGE model reference](docs/CLASSICAL_GRAPHSAGE_MODEL.md) · [Dataset walkthrough](docs/SCM_GENERATOR_WALKTHROUGH.md)

---

# 2. Quantum machine learning (QML) and QGNN research

The QML component is a separate research track built on the classical graph encoders. It investigates whether a trainable quantum circuit can provide a useful transformation for supplier-disruption prediction when it receives the same learned graph representation as a classical prediction head.

### Important terminology

This repository studies a **hybrid quantum-classical graph-learning architecture**. Graph construction and message passing are performed by a classical GNN. Its supplier embeddings are then passed into a quantum circuit layer, and the circuit measurements are processed by a classical output layer. The graph encoder is frozen during the documented quantum-head comparisons.

This is not a fully quantum graph neural network, and the work does not claim quantum computational advantage.

## 2.1 Why use a frozen GNN representation?

A classical GNN converts each supplier's own features and its connected neighborhood into a 128-dimensional embedding. That representation carries information aggregated from connected materials, procurement relationships, plants, products, and regions.

The QML experiments focus on what happens after this graph representation has been learned. By feeding the same frozen representation into classical and quantum heads, the research can study the effect of the prediction head more directly, without simultaneously changing the graph encoder or the information it receives.

## 2.2 QGNN-v4 architecture

The later QGNN-v4 reference uses a trainable bottleneck followed by a parameterized quantum circuit:

1. **Graph embedding:** receive a frozen 128-dimensional supplier embedding from the classical GNN.
2. **Trainable projection:** map the embedding from 128 dimensions to 6 circuit inputs using a learned linear layer.
3. **Angle scaling:** bound the projected values using a \(\pi\tanh(x)\) transform.
4. **Quantum encoding:** encode the six values using qubit rotation operations.
5. **Variational circuit:** apply two layers of strongly entangling operations across six qubits.
6. **Measurement:** measure Pauli-Z expectation values from the circuit.
7. **Classical readout:** apply LayerNorm and a linear output layer to produce the supplier-disruption logit.

The documented standing reference uses six qubits, two variational layers, and 36 trainable circuit parameters. Together with the trainable input projection and readout, the documented quantum head contains 817 parameters.

## 2.3 QML encoding strategies

The project investigates several ways of mapping classical graph-derived values into quantum states:

| Encoding | Core idea | What the experiments examine |
|---|---|---|
| **Angle encoding** | Map input values to rotation angles applied to qubits. | A direct encoding strategy and a practical reference for the small circuit sizes used here. |
| **Amplitude encoding** | Encode a normalized input vector into the amplitudes of a quantum state. | Whether a compact state representation changes predictive or representational behavior, while accounting for state-preparation costs. |
| **Basis encoding** | Map discretized values to computational-basis states. | A simpler discrete encoding, including whether the chosen transformation supports useful gradients. |

Other controlled experiments investigate qubit count, circuit depth, entanglement topology, input projection, parameter initialization, normalization, and data re-uploading.

## 2.4 Statistical validation and what the results mean

The report maintains two separate result families: the five-seed QGNN-v4 architecture-development line and a separate **n=30 research-validation line**. They answer related questions but should not be merged into a single result table.

In the n=30 research-validation study, amplitude encoding outperformed matched-capacity classical controls for all three encoders in the tested primary setup. The reported Holm-adjusted results were:

| Encoder | Cohen's d | Holm-adjusted p-value |
|---|---:|---:|
| GraphSAGE | 0.843 | 0.0016 |
| GAT | 0.874 | 0.0009 |
| GCN | 0.570 | 0.023 |

These findings support a measured advantage over the particular matched-capacity classical controls used in that study. They do **not** show that amplitude encoding reliably beats angle encoding on raw predictive performance; the report does not find a statistically reliable amplitude-over-angle result in those comparisons.

The standing five-seed QGNN-v4 reference is also more nuanced. On the primary split, its PR-AUC is close to the matched classical head. On the severity/OOD split, the classical head performs better and is more strongly calibrated in the documented reference results.

| Split | Classical GraphSAGE head PR-AUC | QGNN-v4 PR-AUC |
|---|---:|---:|
| Primary / temporal | 0.807 ± 0.066 | 0.811 ± 0.074 |
| Severity / OOD | 0.449 ± 0.013 | 0.398 ± 0.057 |

The take-away is not that quantum is universally better. It is that different encodings can produce different learned representations, and those effects need parameter-matched controls, multiple seeds, appropriate statistical correction, and out-of-distribution evaluation.

### Hybrid QML / QGNN architecture

The diagram below isolates the quantum prediction head. The graph encoder is classical and frozen for these comparisons; the quantum circuit operates on a reduced representation of each supplier embedding.

```mermaid
flowchart TD
    A[Frozen classical GNN embedding\n128 dimensions] --> B[Trainable linear projection\n128 to 6 features]
    B --> C[Bounded angle scaling\npi times tanh]
    C --> D[Six-qubit angle encoding\nRY rotations]
    D --> E[Variational quantum circuit\n2 strongly-entangling layers]
    E --> F[Pauli-Z expectation measurements\n6 measured values]
    F --> G[Layer normalization]
    G --> H[Classical linear readout]
    H --> I[Supplier disruption logit / probability]
    I --> J[Loss and multi-seed evaluation]

    subgraph Other encoding experiments
      L[Amplitude encoding]
      M[Basis encoding]
    end
    L -. alternative state preparation .-> D
    M -. alternative state preparation .-> D
```

**Classical versus quantum components:** the input projection, bounded scaling, normalization, loss, and final readout are classical operations. The qubit encoding gates, variational entangling circuit, and quantum measurements form the quantum-circuit component. The reported experiments execute these circuits using classical simulation; this architecture does not imply a physical quantum processor or a quantum speedup. Amplitude and basis encoding are evaluated as alternative state-preparation strategies, not as extra layers added after angle encoding.

## 2.5 Quantum execution backends

PennyLane `default.qubit` with backpropagation is the adopted training backend for the small circuits in this project. NVIDIA CUDA-Q was independently assessed for numerical correctness, GPU execution, and integration into the training loop. The investigated CUDA-Q implementation matched the PennyLane reference numerically, but its measured batched training cost was substantially higher for this workload because of execution and gradient-interface constraints. qBraid was also assessed as a cloud execution option and was not adopted for the training pipeline.

All reported quantum-circuit experiments use **classical, ideal, noiseless simulation**. No physical quantum hardware, quantum speedup, or quantum computational advantage is claimed.

**Further reading:** [Consolidated experimental report](docs/CONSOLIDATED_EXPERIMENTAL_REPORT.md) · [QGNN v4 master results](QGNN_V4_MASTER_RESULTS.csv) · [QGNN v4 ablation table](QGNN_V4_ABLATION_TABLE.csv) · [QGNN reference comparison](QGNN_V4_REFERENCE_COMPARISON.csv)

---

# 3. Interactive UI and application layer

The UI is a third contribution, separate from the model research. Its goal is to make the system understandable and usable by people with different responsibilities. A data engineer needs to inspect datasets and pipelines; a data scientist needs to train and evaluate models; a quantum engineer needs to inspect circuits and execution behavior; and a supply-chain SME needs to understand risk and operational impact without having to interpret model internals.

The application therefore organizes the experience into four role-specific workspaces. They expose different parts of the same underlying research platform rather than presenting one generic dashboard to every user.

## 3.1 Data Engineer workspace

The Data Engineer workspace focuses on data creation, ingestion, quality, and graph preparation.

Its areas include dataset generation, data-source management, dataset cataloguing and exploration, feature engineering, data monitoring, pipeline building, graph exploration, and rule management.

It is intended to help answer questions such as:

- Which generated dataset, scenario, and seed are being used?
- What is the structure and quality of the exported data?
- Which fields are legitimate model inputs, and which are labels or post-event information?
- How are nodes and relationships represented in the heterogeneous graph?
- Are the data-generation and preprocessing stages producing the expected outputs?

## 3.2 Data Scientist workspace

The Data Scientist workspace focuses on model development and experimental evidence.

Its areas include dataset selection, model training and monitoring, model registry, experiment management, evaluation, statistical analysis, hyperparameter optimization, architecture visualization, model comparison, and explainability.

It is intended to help answer questions such as:

- Which encoder, head, split, and configuration produced a result?
- How do PR-AUC, ROC-AUC, precision, recall, F1, and calibration metrics compare?
- Are results stable across multiple seeds?
- Does a claimed difference remain after statistical correction?
- How does the model behave under high-severity or out-of-distribution scenarios?

## 3.3 Quantum Engineer workspace

The Quantum Engineer workspace focuses on the hybrid quantum-classical portion of the pipeline.

Its areas include circuit design, circuit optimization, embedding inspection, circuit execution management, experiment comparison, framework/backend management, quantum metrics, noise analysis, resource estimation, ansatz exploration, and multi-seed comparison.

It is intended to help answer questions such as:

- How are graph embeddings reduced and encoded into qubits?
- Which encoding, qubit count, circuit depth, and ansatz are being evaluated?
- What circuit operations and measurements form the quantum head?
- What are the execution and resource costs of the selected backend?
- Are results consistent across random seeds and controlled comparisons?

A key UI objective is to make quantum machine learning less of a black box. The user should be able to follow the path from a classical graph embedding, through dimensionality reduction and quantum encoding, to circuit operations, measurements, and the final prediction.

## 3.4 Supply-chain SME workspace

The Supply-chain SME workspace is the domain-facing view. It translates analytical outputs into supply-chain concepts and operational context instead of requiring users to understand GNN message passing or quantum gates.

Its areas include a control tower, supplier intelligence, network exploration, inventory intelligence, plant and logistics views, procurement intelligence, risk propagation, historical analytics, scenario simulation, and an action center.

It is intended to help answer questions such as:

- Which suppliers or materials are flagged as higher risk?
- Which downstream plants, products, or regions could be affected?
- How might a disruption propagate through the supply-chain network?
- What do historical trends and simulated scenarios suggest?
- Which risks should be reviewed or prioritized by an operations team?

The SME workspace is a decision-support view. A model score is an analytical signal that should be interpreted alongside operational context; it is not an autonomous business decision.

## 3.5 Application architecture

The repository contains an Angular frontend, a Java Spring Boot backend, and the Python research and modeling pipeline. The Angular application defines separate authenticated route groups for the four personas. The Python package remains responsible for benchmark generation, graph-learning models, and QML experiments; the application layer provides the user-facing workflows around those capabilities.

The repository also retains static HTML design prototypes under `UI design/quantum-supply-prototype/`, organized by persona. These prototypes document the UI exploration separately from the Angular application implementation.

### Application and UI architecture

The UI is structured as four authenticated persona workspaces over the application service and research layers. This is a logical architecture view of the components in the repository; it should not be read as a claim that every research script is already exposed as a production API endpoint.

```mermaid
flowchart TB
    U[User] --> A[Angular 18 application]
    A --> AUTH[Login, auth guard and shared shell]
    AUTH --> DE[Data Engineer workspace]
    AUTH --> DS[Data Scientist workspace]
    AUTH --> QE[Quantum Engineer workspace]
    AUTH --> SME[Supply-chain SME workspace]

    DE --> API[Spring Boot application services]
    DS --> API
    QE --> API
    SME --> API

    API --> ART[Dataset and experiment artefacts]
    API --> PY[Python research and modeling layer]
    PY --> GEN[SCM generator and simulator]
    PY --> GNN[Classical GNN training and evaluation]
    PY --> QML[QML / QGNN experiments]

    ART --> VIZ[Role-specific views and visualizations]
    PY --> VIZ
    VIZ --> A
```

**Persona separation:** Data Engineers work with generation, sources, catalogues, features, pipelines, and graph preparation. Data Scientists work with training, experiment comparison, evaluation, statistics, and explainability. Quantum Engineers inspect embeddings, circuit configurations, execution backends, resource metrics, and multi-seed results. Supply-chain SMEs explore suppliers, inventory, plants, procurement, risk propagation, scenarios, and operational actions. Each workspace presents the shared research system at a different level of abstraction.

**Explore:** [Angular frontend](frontend/) · [Spring Boot backend](backend/) · [Persona-based UI prototypes](UI%20design/quantum-supply-prototype/)

---

## Technology stack

| Area | Technologies |
|---|---|
| Dataset generation and simulation | Python, NumPy, Pandas, SciPy, NetworkX |
| Classical graph learning | PyTorch, PyTorch Geometric |
| Quantum machine learning | PennyLane; CUDA-Q and qBraid backend feasibility studies; Qiskit in the research environment |
| Experiment analysis | scikit-learn, SciPy, statistical testing, Matplotlib |
| Frontend | Angular 18, TypeScript, HTML, SCSS |
| Backend | Java, Spring Boot, Maven |
| Data and configuration | CSV, JSON, YAML |
| Reproducibility | Random seeds, configuration-driven generation, provenance manifests, benchmark splits |

## Repository structure

```text
.
├── src/scm_dataset/                  # Dataset schema, generation, simulation and modeling
├── scripts/                          # Generation, training and analysis entry points
├── configs/                           # Dataset and experiment configurations
├── data/                              # Raw, processed and generated benchmark data
├── experiments/                      # QGNN validation and backend investigations
├── docs/                              # Dataset, model and consolidated research documentation
├── final_figures/                     # Research figures
├── final_tables/                      # Consolidated result tables
├── frontend/                          # Angular application
├── backend/                           # Spring Boot application service
├── UI design/quantum-supply-prototype/ # Persona-based UI prototypes
├── notebooks/                         # Dataset walkthroughs and analysis
└── tests/                             # Automated tests
```

## Research principles

- **Leakage discipline:** event records, post-hoc cascade summaries, and target labels are excluded from legitimate pre-event model inputs.
- **Temporal evaluation:** time-ordered data is split without randomly shuffling a simulated trajectory.
- **Controlled comparisons:** classical and quantum prediction heads receive shared frozen graph representations where the experiment is designed to compare heads.
- **Multi-seed reporting:** results are reported with variation rather than selecting only the best run.
- **Statistical correction:** multiple-comparison claims use Holm-Bonferroni correction where specified.
- **Honest reporting:** negative results, calibration gaps, OOD weaknesses, backend performance limitations, and inconclusive findings remain part of the research record.
- **No quantum advantage overclaim:** the quantum circuits in this work are evaluated using classical simulation.

---

## Getting started

The repository has several independently useful components. Begin with the Python environment to reproduce the data-generation and modeling workflow. The frontend and backend are separate application components and have their own configuration requirements.

### Python environment

```bash
python -m venv .venv

# Linux / macOS
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

Run the test suite:

```bash
pytest
```

Refresh the public source data and build the processed calibration files when needed:

```bash
python scripts/download_real_data.py
python scripts/calibrate.py
```

Generate a normal dataset and a black-swan variant:

```bash
python scripts/generate_normal.py \
  --config configs/normal.yaml \
  --output data/generated/scm_v1_normal_seed42

python scripts/generate_black_swan.py \
  --input data/generated/scm_v1_normal_seed42 \
  --config configs/black_swan.yaml
```

Build a benchmark package from generated dataset directories:

```bash
python scripts/build_benchmark.py \
  --input data/generated \
  --output data/benchmark
```

Refer to the [dataset generation walkthrough](docs/SCM_GENERATOR_WALKTHROUGH.md) and the [dataset generation plan](docs/phases/SCM_DATASET_GENERATION_PLAN.md) for the full workflow and configuration options.

### Angular frontend

```bash
cd frontend
npm install
ng serve
```

The standard Angular development server is used for local frontend development. Consult the Angular workspace configuration for build and environment-specific settings.

### Spring Boot backend

```bash
cd backend
mvn spring-boot:run
```

Configure the backend's environment-specific dependencies and service connectivity before running it locally. The frontend, backend, and Python research pipeline are distinct components; local integration requires their respective services and configuration to be available.

---

## Documentation and research artifacts

- [SCM dataset generation plan](docs/phases/SCM_DATASET_GENERATION_PLAN.md)
- [Dataset design review](docs/phases/DATASET_DESIGN_REVIEW.md)
- [Dataset generator walkthrough](docs/SCM_GENERATOR_WALKTHROUGH.md)
- [Classical GraphSAGE model reference](docs/CLASSICAL_GRAPHSAGE_MODEL.md)
- [Consolidated experimental report](docs/CONSOLIDATED_EXPERIMENTAL_REPORT.md)
- [QGNN v4 master results](QGNN_V4_MASTER_RESULTS.csv)
- [QGNN v4 ablation table](QGNN_V4_ABLATION_TABLE.csv)
- [QGNN reference comparison](QGNN_V4_REFERENCE_COMPARISON.csv)
- [QGNN research validation experiments](experiments/qgnn_research_validation/)
- [CUDA-Q backend investigation](experiments/cudaq/)

---

## Ownership and attribution

**SCM Disruption GNN/QGNN Benchmark** is an independent research and software project conceived, designed, and developed by **Aditya Jagtap**.

**Project creator and maintainer:** Aditya Jagtap  
**Copyright:** © 2026 Aditya Jagtap. All rights reserved.

The original project structure, implementation, research workflow, documentation, and UI composition are attributed to the project owner unless otherwise stated. Third-party libraries, public datasets, and referenced research remain the property of their respective authors and are subject to their own licenses and terms.

This repository does not currently declare an open-source license. Unless a license is added, the repository should be treated as **all rights reserved**. Public visibility of the source code does not by itself grant general permission to reuse, redistribute, or create derivative works.

The project name and original branding identify this independent project. The ™ symbol may be used to indicate a claimed mark; it does not mean the mark is registered. Do not use the ® symbol unless a trademark registration has actually been granted.

For collaboration, attribution, or licensing enquiries, please contact the repository owner through GitHub.

---

<p align="center">
  <strong>SCM Disruption GNN/QGNN Benchmark™</strong><br/>
  An independent research project by Aditya Jagtap<br/>
  © 2026 Aditya Jagtap. All rights reserved.
</p>
