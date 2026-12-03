import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';

interface DataSource {
  name: string;
  configFile: string;
  description: string;
  status: 'connected';
}

/**
 * Real implementation of "Data Sources" (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/data-sources.html).
 *
 * HONEST SCOPE: this platform has exactly one real data source — the
 * synthetic generator's own config templates
 * (backend/.../DatasetGenerationService.ALLOWED_CONFIG_NAMES, mirrored in
 * python-runtime's own allowlist). There is no external database,
 * warehouse, ERP, or API connector integrated anywhere. Rather than
 * invent fake "Connected" source cards for integrations that do not
 * exist, this page lists only the one real source and says plainly that
 * nothing else is connected.
 */
@Component({
  selector: 'app-data-sources',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './data-sources.component.html',
})
export class DataSourcesComponent {
  readonly sources: DataSource[] = [
    {
      name: 'Base scenario generator',
      configFile: 'base.yaml',
      description: 'Baseline synthetic supply-chain network generation config.',
      status: 'connected',
    },
    {
      name: 'Normal operations generator',
      configFile: 'normal.yaml',
      description: 'Steady-state operating conditions, no injected shocks.',
      status: 'connected',
    },
    {
      name: 'Black swan scenario generator',
      configFile: 'black_swan.yaml',
      description: 'Injects severe, low-probability disruption events for stress testing.',
      status: 'connected',
    },
  ];
}
