# 19 — Angular Frontend Migration Assessment

**Prototype Audited:** `UI design/quantum-supply-prototype/` (44 HTML files, 12 JS files, 3 CSS files, 12,297 LOC total).  
**Migration Objective:** Preserve the exact visual identity, light warm-neutral enterprise theme (`design-system.css`), layout (`layouts.css`), component styles (`components.css`), typography (`Inter`, `IBM Plex Mono`), spacing, charts, and workflows while replacing static mock JS with Angular standalone components + typed services.

---

## 1. Proposed Angular Component Hierarchy

```mermaid
flowchart TD
    App["AppComponent (RouterOutlet)"] --> Auth["LoginComponent (/login)"]
    App --> Selector["WorkspaceSelectorComponent (/workspaces)"]
    App --> Shell["WorkspaceShellComponent\n(ShellHeader + WorkspaceSwitcher + PersonaSidebar + Breadcrumb)"]

    Shell --> DE["data-engineer/* (Lazy Feature Routes)"]
    Shell --> DS["data-scientist/* (Lazy Feature Routes)"]
    Shell --> QE["quantum-engineer/* (Lazy Feature Routes)"]
    Shell --> SME["supply-chain-sme/* (Lazy Feature Routes)"]

    subgraph SharedUI["Shared Standalone UI Library (src/app/shared/)"]
        S1["ChartWrapperComponent (Chart.js)"]
        S2["EchartsWrapperComponent (Heatmap / Sankey)"]
        S3["CytoscapeGraphComponent"]
        S4["TieredGraphSvgComponent (from QSCGraph)"]
        S5["BlochSphereThreeComponent (from QSCQuantum)"]
        S6["CircuitSvgComponent (from QSCQuantum)"]
        S7["PipelineDagComponent (from DEViz)"]
        S8["DataTableComponent / StepperComponent / DrawerComponent / ModalComponent / TabsComponent"]
    end

    DE --> SharedUI
    DS --> SharedUI
    QE --> SharedUI
    SME --> SharedUI
```

---

## 2. HTML-to-Angular Page & Component Mapping

| Prototype Location | Angular Feature Module (`lazy routes`) | Angular Page Components | Reusable Shared Components Needed |
|---|---|---|---|
| `login.html`, `index.html` | `core/auth`, `workspaces` | `LoginComponent`, `WorkspaceSelectorComponent` | `WorkspaceCardComponent` |
| `data-engineer/*.html` (10 pages) | `features/data-engineer` | `DeOverviewComponent`, `DataSourcesComponent`, `SyntheticGeneratorComponent`, `DatasetExplorerComponent`, `GraphStudioComponent`, `FeatureEngineeringComponent`, `DataQualityComponent`, `PipelineBuilderComponent`, `DatasetCatalogComponent`, `DataMonitoringComponent` | `ChartWrapper`, `EchartsWrapper` (correlation/missing heatmap), `TieredGraphSvg`, `PipelineDag`, `Stepper`, `Modal`, `Tabs` |
| `data-scientist/*.html` (12 pages) | `features/data-scientist` | `MlOverviewComponent`, `DatasetSelectionComponent`, `ArchitectureStudioComponent`, `ArchitectureVisualizationComponent`, `ExperimentManagerComponent`, `HpoSweepsComponent`, `TrainingMonitorComponent`, `EvaluationStudioComponent`, `ModelComparisonComponent`, `StatisticalAnalysisComponent`, `ExplainabilityComponent`, `ModelRegistryComponent` | `ChartWrapper`, `EchartsWrapper` (sig matrix), `CytoscapeGraph` (ego-graph), `TieredGraphSvg`, `MessagePassingSvg`, `DistributionPlotSvg` (box/violin), `Drawer` (`modelDrawer`), `Stepper`, `Tabs` |
| `quantum-engineer/*.html` (10 pages) | `features/quantum-engineer` | `QuantumOverviewComponent`, `FrameworkBackendManagerComponent`, `EmbeddingStudioComponent`, `CircuitDesignerComponent`, `CircuitOptimizationComponent`, `ExecutionManagerComponent`, `QuantumMetricsComponent`, `NoiseAnalysisComponent`, `ExperimentComparisonComponent`, `ResourceEstimatorComponent` | `ChartWrapper`, `BlochSphereThree`, `CircuitSvg`, `ReducedStatesBar`, `ExecutionTimelineChart`, `Stepper`, `Modal`, `Tabs` |
| `supply-chain-sme/*.html` (10 pages) | `features/supply-chain-sme` | `ExecutiveControlTowerComponent`, `NetworkExplorerComponent`, `PlantsLogisticsComponent`, `SupplierIntelligenceComponent`, `RiskPropagationComponent`, `InventoryIntelligenceComponent`, `ProcurementIntelligenceComponent`, `ScenarioSimulationComponent`, `ActionCenterComponent`, `HistoricalAnalyticsComponent` | `ChartWrapper`, `EchartsWrapper` (Sankey/heatmap), `CytoscapeGraph` (5 views + propagation), `RegionalMapSvg`, `Drawer` (`explainDrawer`), `Tabs` |

---

## 3. CSS & JavaScript Migration Strategy

### 3.1 Preserving Visual Identity (`assets/css/`)
- **`design-system.css` (226 LOC):** Copy verbatim into Angular `src/styles/_tokens.scss` / `styles.css`. Every CSS custom property (`--n-*`, `--accent-*`, `--status-*`, `--q-gate-*`, `--space-*`, `--font-sans`, `--font-mono`) works natively in Angular global styles.
- **`layouts.css` (197 LOC) & `components.css` (450 LOC):** Migrate `.app-shell`, `.shell-header`, `.shell-sidebar`, `.panel`, `.btn`, `.badge`, `.table`, `.drawer`, `.overlay`, `.stepper`, `.toggle`, `.tabs` directly into global styles or component-scoped stylesheets.
- **Icons (`lucide`):** Replace CDN `<script src=".../lucide.min.js">` + `lucide.createIcons()` DOM mutation with `lucide-angular` (`npm install lucide-angular`).

### 3.2 JavaScript-to-TypeScript Migration Plan

| Existing JS File | Disposition | Angular Replacement |
|---|---|---|
| `shared.js` (197 LOC) | **Replace DOM listeners** | Angular component bindings & directives: `WorkspaceShellComponent` (menus, mobile sidebar), `TabsComponent` (`@Input`/`@Output`), `DrawerComponent`, `ModalComponent`, `StepperComponent` (`ControlValueAccessor` for Reactive Forms). |
| `de-data.js`, `ds-data.js`, `qe-data.js`, `sme-data.js` | **Discard mock data** | Replace with typed TypeScript interfaces (`src/app/core/models/*.ts`) and `HttpClient` API services (`DeApiService`, `DsApiService`, `QeApiService`, `SmeApiService`). Keep only enum/constant metadata where static. |
| `charts.js` (121 LOC) | **Adapt to Angular** | Install `chart.js` via npm; create `ChartWrapperComponent` using `ngOnChanges` / `AfterViewInit` / `OnDestroy` (`chart.destroy()`). |
| `sme-graph.js` (110 LOC) | **Adapt to Angular** | Install `cytoscape` + `@types/cytoscape`; wrap `SMEGraph` styles/helpers inside `CytoscapeGraphComponent` with `@Input() elements`, `@Output() nodeSelected`. |
| `sme-viz.js` (135 LOC) | **Adapt to Angular** | Install `echarts`; wrap `initSankey` / `initHeatmap` in `EchartsWrapperComponent` with `ResizeObserver` cleanup on `ngOnDestroy`. Convert `renderRegionalMap` to Angular SVG template or Leaflet/MapLibre adapter once real coordinates exist. |
| `quantum-visualization.js` (365 LOC) | **Adapt to Angular** | Install `three` + `@types/three`; wrap `createBlochSphere` in `BlochSphereThreeComponent` (canceling `requestAnimationFrame` on destroy!). Convert `GATE_INFO`, `applyGateToVector`, `blochToState`, and circuit SVG rendering into pure TypeScript helpers + SVG component. |
| `graph-visualization.js`, `de-viz.js`, `ds-viz.js`, `qe-viz.js` | **Port logic to TS** | Convert pure math (`DSViz.stats`, `quantile`) to TS utilities (while moving Welch/Holm stats to backend API!). Convert SVG renderers to declarative Angular SVG templates or `ElementRef` wrappers. |

---

## 4. Recommended Angular Architecture

- **Angular 18/19 Standalone Components** (`provideRouter`, `provideHttpClient(withInterceptors([...]))`).
- **Lazy-Loaded Persona Routes:** `/login`, `/workspaces`, `/de/**`, `/ds/**`, `/qe/**`, `/sme/**`, protected by `authGuard` and `roleGuard(['DATA_ENGINEER', ...])`.
- **State Management:** Lightweight **Angular Signals + RxJS** inside feature-level facades/services (no NgRx boilerplate needed unless cross-screen offline caching grows complex). Preserve the SME `?supplier=` URL query-param context via `ActivatedRoute` + a shared `EntityContextService`.
- **HTTP Interceptors:** `AuthInterceptor` (JWT Bearer + refresh), `ErrorInterceptor` (toast notifications + structured backend error banner), `LoadingInterceptor`.
- **Async Job UX & Real-Time Strategy:**
  - **Polling (`interval(2000)` + `switchMap`):** Sufficient for Data Pipeline runs, Synthetic Generation, HPO sweeps, Scenario Simulation, and Quantum Execution Manager.
  - **Server-Sent Events (`EventSource`) or WebSockets:** Recommended specifically for **DS Training Monitor** (`GET /api/v1/runs/{id}/stream`) and **Execution Log Consoles** (DS/QE/DE), where per-epoch metrics and multi-line logs stream continuously.
- **UI States per Component:** Every page component must explicitly handle `loading` (skeleton/spinner), `empty` (no runs/alerts yet), `error` (backend/worker failure detail), and `jobProgress` (queued/running/step bar).
