import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';

export const routes: Routes = [
  { path: 'login', loadComponent: () => import('./features/login/login.component').then((m) => m.LoginComponent) },
  {
    path: 'data-engineer',
    canActivate: [authGuard],
    loadComponent: () => import('./features/shell/shell.component').then((m) => m.ShellComponent),
    children: [
      {
        path: '',
        loadComponent: () =>
          import('./features/data-engineer/overview.component').then((m) => m.DataEngineerOverviewComponent),
      },
      {
        path: 'generator',
        loadComponent: () =>
          import('./features/data-engineer/dataset-generator.component').then((m) => m.DatasetGeneratorComponent),
      },
      {
        path: 'catalog',
        loadComponent: () =>
          import('./features/data-engineer/dataset-catalog.component').then((m) => m.DatasetCatalogComponent),
      },
      {
        path: 'sources',
        loadComponent: () =>
          import('./features/data-engineer/data-sources.component').then((m) => m.DataSourcesComponent),
      },
      {
        path: 'explorer',
        loadComponent: () =>
          import('./features/data-engineer/dataset-explorer.component').then((m) => m.DatasetExplorerComponent),
      },
      {
        path: 'features',
        loadComponent: () =>
          import('./features/data-engineer/feature-engineering.component').then((m) => m.FeatureEngineeringComponent),
      },
      {
        path: 'monitoring',
        loadComponent: () =>
          import('./features/data-engineer/data-monitoring.component').then((m) => m.DataMonitoringComponent),
      },
      {
        path: 'pipelines',
        loadComponent: () =>
          import('./features/data-engineer/pipeline-builder.component').then((m) => m.PipelineBuilderComponent),
      },
      {
        path: 'graph',
        loadComponent: () =>
          import('./features/data-engineer/graph-studio.component').then((m) => m.GraphStudioComponent),
      },
      {
        path: 'rules',
        loadComponent: () =>
          import('./features/data-engineer/rule-registry.component').then((m) => m.RuleRegistryComponent),
      },
    ],
  },
  {
    path: 'data-scientist',
    canActivate: [authGuard],
    loadComponent: () => import('./features/shell/shell.component').then((m) => m.ShellComponent),
    children: [
      {
        path: '',
        loadComponent: () =>
          import('./features/data-scientist/train-model.component').then((m) => m.TrainModelComponent),
      },
      {
        path: 'monitor',
        loadComponent: () =>
          import('./features/data-scientist/training-monitor.component').then((m) => m.TrainingMonitorComponent),
      },
      {
        path: 'registry',
        loadComponent: () =>
          import('./features/data-scientist/model-registry.component').then((m) => m.ModelRegistryComponent),
      },
      {
        path: 'dataset-selection',
        loadComponent: () =>
          import('./features/data-scientist/dataset-selection.component').then((m) => m.DatasetSelectionComponent),
      },
      {
        path: 'experiments',
        loadComponent: () =>
          import('./features/data-scientist/experiment-manager.component').then((m) => m.ExperimentManagerComponent),
      },
      {
        path: 'evaluation',
        loadComponent: () =>
          import('./features/data-scientist/evaluation-studio.component').then((m) => m.EvaluationStudioComponent),
      },
      {
        path: 'comparison',
        loadComponent: () =>
          import('./features/data-scientist/model-comparison.component').then((m) => m.ModelComparisonComponent),
      },
      {
        path: 'statistics',
        loadComponent: () =>
          import('./features/data-scientist/statistical-analysis.component').then((m) => m.StatisticalAnalysisComponent),
      },
      {
        path: 'hyperparameters',
        loadComponent: () =>
          import('./features/data-scientist/hyperparameter-optimization.component').then(
            (m) => m.HyperparameterOptimizationComponent,
          ),
      },
      {
        path: 'architecture',
        loadComponent: () =>
          import('./features/data-scientist/architecture-visualization.component').then(
            (m) => m.ArchitectureVisualizationComponent,
          ),
      },
      {
        path: 'explainability',
        loadComponent: () =>
          import('./features/data-scientist/explainability.component').then((m) => m.ExplainabilityComponent),
      },
    ],
  },
  {
    path: 'quantum-engineer',
    canActivate: [authGuard],
    loadComponent: () => import('./features/shell/shell.component').then((m) => m.ShellComponent),
    children: [
      {
        path: '',
        loadComponent: () =>
          import('./features/quantum-engineer/overview.component').then((m) => m.QuantumOverviewComponent),
      },
      {
        path: 'circuit-designer',
        loadComponent: () =>
          import('./features/quantum-engineer/circuit-designer.component').then((m) => m.CircuitDesignerComponent),
      },
      {
        path: 'circuit-optimization',
        loadComponent: () =>
          import('./features/quantum-engineer/circuit-optimization.component').then(
            (m) => m.CircuitOptimizationComponent,
          ),
      },
      {
        path: 'embeddings',
        loadComponent: () =>
          import('./features/quantum-engineer/embedding-studio.component').then((m) => m.EmbeddingStudioComponent),
      },
      {
        path: 'execution',
        loadComponent: () =>
          import('./features/quantum-engineer/execution-manager.component').then((m) => m.ExecutionManagerComponent),
      },
      {
        path: 'comparison',
        loadComponent: () =>
          import('./features/quantum-engineer/experiment-comparison.component').then(
            (m) => m.ExperimentComparisonComponent,
          ),
      },
      {
        path: 'frameworks',
        loadComponent: () =>
          import('./features/quantum-engineer/framework-backend-manager.component').then(
            (m) => m.FrameworkBackendManagerComponent,
          ),
      },
      {
        path: 'metrics',
        loadComponent: () =>
          import('./features/quantum-engineer/metrics-dashboard.component').then((m) => m.MetricsDashboardComponent),
      },
      {
        path: 'noise',
        loadComponent: () =>
          import('./features/quantum-engineer/noise-analysis.component').then((m) => m.NoiseAnalysisComponent),
      },
      {
        path: 'resource-estimator',
        loadComponent: () =>
          import('./features/quantum-engineer/resource-estimator.component').then(
            (m) => m.ResourceEstimatorComponent,
          ),
      },
      {
        path: 'ansatz-explorer',
        loadComponent: () =>
          import('./features/quantum-engineer/ansatz-explorer.component').then(
            (m) => m.AnsatzExplorerComponent,
          ),
      },
      {
        path: 'seed-study',
        loadComponent: () =>
          import('./features/quantum-engineer/seed-study.component').then((m) => m.SeedStudyComponent),
      },
      {
        path: 'multi-seed-comparison',
        loadComponent: () =>
          import('./features/quantum-engineer/multi-seed-comparison.component').then((m) => m.MultiSeedComparisonComponent),
      },
    ],
  },
  {
    path: 'supply-chain-sme',
    canActivate: [authGuard],
    loadComponent: () => import('./features/shell/shell.component').then((m) => m.ShellComponent),
    children: [
      {
        path: '',
        loadComponent: () =>
          import('./features/supply-chain-sme/control-tower.component').then((m) => m.ControlTowerComponent),
      },
      {
        path: 'suppliers',
        loadComponent: () =>
          import('./features/supply-chain-sme/supplier-intelligence.component').then((m) => m.SupplierIntelligenceComponent),
      },
      {
        path: 'network',
        loadComponent: () =>
          import('./features/supply-chain-sme/network-explorer.component').then((m) => m.NetworkExplorerComponent),
      },
      {
        path: 'inventory',
        loadComponent: () =>
          import('./features/supply-chain-sme/inventory-intelligence.component').then((m) => m.InventoryIntelligenceComponent),
      },
      {
        path: 'plants',
        loadComponent: () =>
          import('./features/supply-chain-sme/plants-logistics.component').then((m) => m.PlantsLogisticsComponent),
      },
      {
        path: 'procurement',
        loadComponent: () =>
          import('./features/supply-chain-sme/procurement-intelligence.component').then((m) => m.ProcurementIntelligenceComponent),
      },
      {
        path: 'risk-propagation',
        loadComponent: () =>
          import('./features/supply-chain-sme/risk-propagation.component').then((m) => m.RiskPropagationComponent),
      },
      {
        path: 'historical-analytics',
        loadComponent: () =>
          import('./features/supply-chain-sme/historical-analytics.component').then((m) => m.HistoricalAnalyticsComponent),
      },
      {
        path: 'scenarios',
        loadComponent: () =>
          import('./features/supply-chain-sme/scenario-simulation.component').then((m) => m.ScenarioSimulationComponent),
      },
      {
        path: 'actions',
        loadComponent: () =>
          import('./features/supply-chain-sme/action-center.component').then((m) => m.ActionCenterComponent),
      },
    ],
  },
  { path: '', pathMatch: 'full', redirectTo: 'login' },
  { path: '**', redirectTo: 'login' },
];
