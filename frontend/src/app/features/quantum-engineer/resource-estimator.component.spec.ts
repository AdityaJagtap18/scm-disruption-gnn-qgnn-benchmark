import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { CircuitMetricsDto, QuantumHistoricalRunDto } from '../../core/models/models';
import { ResourceEstimatorComponent } from './resource-estimator.component';

describe('ResourceEstimatorComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ResourceEstimatorComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function makeResult(nQubits: number): CircuitMetricsDto {
    return {
      encoding_type: 'angle',
      ansatz: 'strongly_entangling',
      n_layers: 2,
      measured: {
        n_qubits: nQubits,
        total_gate_count: 10,
        single_qubit_gate_count: 5,
        two_qubit_gate_count: 5,
        unclassified_gate_count: 0,
        circuit_depth: 5,
        parameterized_gate_count: 5,
        measurement_count: nQubits,
        gate_types: {},
        encoding_circuit_depth: 1,
        state_preparation_gate_count: nQubits,
        state_prep_decomposition_available: true,
        circuit_construction_and_introspection_time_seconds: 0.001,
        circuit_execution_time_seconds_per_call: 0.001,
      },
      estimated: { estimated_statevector_memory_bytes: 2 ** nQubits * 16, note: '' },
      variational_circuit_depth: 4,
    };
  }

  function makeRun(runId: string, qubits: number): QuantumHistoricalRunDto {
    return { run_id: runId, qubits, encoding: 'angle', total_trainable_parameters: 89 };
  }

  it('picks the real historical run with the closest qubit count, not just the first one', () => {
    const fixture = TestBed.createComponent(ResourceEstimatorComponent);
    const component = fixture.componentInstance;
    component.historicalRuns.set([makeRun('far', 20), makeRun('close', 7), makeRun('exact', 6)]);
    component.result.set(makeResult(6));

    expect(component.nearestHistoricalRun?.run_id).toBe('exact');
  });

  it('returns null when there are no historical runs with a qubit count', () => {
    const fixture = TestBed.createComponent(ResourceEstimatorComponent);
    const component = fixture.componentInstance;
    component.historicalRuns.set([]);
    component.result.set(makeResult(6));

    expect(component.nearestHistoricalRun).toBeNull();
  });

  it('formats byte counts into real human-readable units', () => {
    const fixture = TestBed.createComponent(ResourceEstimatorComponent);
    const component = fixture.componentInstance;

    expect(component.formatBytes(512)).toBe('512 B');
    expect(component.formatBytes(1024)).toBe('1.0 KB');
    expect(component.formatBytes(2 ** 20)).toBe('1.00 MB');
  });
});
