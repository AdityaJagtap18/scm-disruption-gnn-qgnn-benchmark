import { CommonModule } from '@angular/common';
import { Component, computed, signal } from '@angular/core';
import { NavigationStart, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';

interface NavItem {
  label: string;
  path: string;
  icon: string;
}

const NAV_BY_ROLE: Record<string, NavItem[]> = {
  DATA_ENGINEER: [
    { label: 'Overview', path: '/data-engineer', icon: 'layout-dashboard' },
    { label: 'Synthetic Generator', path: '/data-engineer/generator', icon: 'wand-sparkles' },
    { label: 'Dataset Catalog', path: '/data-engineer/catalog', icon: 'library' },
    { label: 'Data Sources', path: '/data-engineer/sources', icon: 'plug' },
    { label: 'Dataset Explorer', path: '/data-engineer/explorer', icon: 'search' },
    { label: 'Feature Engineering', path: '/data-engineer/features', icon: 'sliders-horizontal' },
    { label: 'Data Monitoring', path: '/data-engineer/monitoring', icon: 'activity' },
    { label: 'Pipeline Builder', path: '/data-engineer/pipelines', icon: 'workflow' },
    { label: 'Graph Studio', path: '/data-engineer/graph', icon: 'share-2' },
    { label: 'Rule Registry', path: '/data-engineer/rules', icon: 'book-open-check' },
  ],
  DATA_SCIENTIST: [
    { label: 'Dataset Selection', path: '/data-scientist/dataset-selection', icon: 'database' },
    { label: 'Architecture Studio', path: '/data-scientist', icon: 'flask-conical' },
    { label: 'Experiment Manager', path: '/data-scientist/experiments', icon: 'list-checks' },
    { label: 'Training Monitor', path: '/data-scientist/monitor', icon: 'activity' },
    { label: 'Evaluation Studio', path: '/data-scientist/evaluation', icon: 'gauge' },
    { label: 'Model Comparison', path: '/data-scientist/comparison', icon: 'git-compare' },
    { label: 'Statistical Analysis', path: '/data-scientist/statistics', icon: 'bar-chart-3' },
    { label: 'Hyperparameter Config', path: '/data-scientist/hyperparameters', icon: 'sliders-horizontal' },
    { label: 'Architecture Visualization', path: '/data-scientist/architecture', icon: 'network' },
    { label: 'Explainability', path: '/data-scientist/explainability', icon: 'eye' },
    { label: 'Model Registry', path: '/data-scientist/registry', icon: 'layers' },
  ],
  QUANTUM_ENGINEER: [
    { label: 'Overview', path: '/quantum-engineer', icon: 'layout-dashboard' },
    { label: 'Circuit Designer', path: '/quantum-engineer/circuit-designer', icon: 'cpu' },
    { label: 'Circuit Optimization', path: '/quantum-engineer/circuit-optimization', icon: 'wand-sparkles' },
    { label: 'Ansatz Explorer', path: '/quantum-engineer/ansatz-explorer', icon: 'git-branch' },
    { label: 'Embedding Studio', path: '/quantum-engineer/embeddings', icon: 'scatter-chart' },
    { label: 'Execution Manager', path: '/quantum-engineer/execution', icon: 'list-checks' },
    { label: 'Experiment Comparison', path: '/quantum-engineer/comparison', icon: 'git-compare' },
    { label: 'Seed Study', path: '/quantum-engineer/seed-study', icon: 'flask-conical' },
    { label: 'Multi-Seed Comparison', path: '/quantum-engineer/multi-seed-comparison', icon: 'git-compare' },
    { label: 'Frameworks & Backends', path: '/quantum-engineer/frameworks', icon: 'plug' },
    { label: 'Metrics Dashboard', path: '/quantum-engineer/metrics', icon: 'bar-chart-3' },
    { label: 'Noise Analysis', path: '/quantum-engineer/noise', icon: 'alert-circle' },
    { label: 'Resource Estimator', path: '/quantum-engineer/resource-estimator', icon: 'gauge' },
  ],
  SUPPLY_CHAIN_SME: [
    { label: 'Control Tower', path: '/supply-chain-sme', icon: 'layout-dashboard' },
    { label: 'Supplier Intelligence', path: '/supply-chain-sme/suppliers', icon: 'users' },
    { label: 'Network Explorer', path: '/supply-chain-sme/network', icon: 'share-2' },
    { label: 'Inventory Intelligence', path: '/supply-chain-sme/inventory', icon: 'package' },
    { label: 'Plants & Logistics', path: '/supply-chain-sme/plants', icon: 'factory' },
    { label: 'Procurement Intelligence', path: '/supply-chain-sme/procurement', icon: 'shopping-cart' },
    { label: 'Risk Propagation', path: '/supply-chain-sme/risk-propagation', icon: 'alert-circle' },
    { label: 'Historical Analytics', path: '/supply-chain-sme/historical-analytics', icon: 'bar-chart-3' },
    { label: 'Scenario Simulation', path: '/supply-chain-sme/scenarios', icon: 'flask-conical' },
    { label: 'Action Center', path: '/supply-chain-sme/actions', icon: 'list-checks' },
  ],
};

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './shell.component.html',
})
export class ShellComponent {
  readonly navItems = computed(() => NAV_BY_ROLE[this.auth.currentUser()?.role ?? ''] ?? []);
  /** Mobile-only: the sidebar is off-canvas below 900px (see layouts.css
   * .shell-sidebar media query) and needs this toggle to ever be reachable. */
  readonly sidebarOpen = signal(false);

  constructor(public auth: AuthService, private router: Router) {
    this.router.events.subscribe((e) => {
      if (e instanceof NavigationStart) this.sidebarOpen.set(false);
    });
  }

  toggleSidebar(): void {
    this.sidebarOpen.update((v) => !v);
  }

  logout(): void {
    this.auth.logout();
    this.router.navigateByUrl('/login');
  }
}
