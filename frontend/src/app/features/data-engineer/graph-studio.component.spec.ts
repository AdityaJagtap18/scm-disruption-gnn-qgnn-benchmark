import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { CsvPreviewDto } from '../../core/models/models';
import { GraphStudioComponent } from './graph-studio.component';

/**
 * Regression test for a real bug found via live browser verification:
 * nodeSummaryRows/edgesForSelectedNodeList were originally Angular
 * computed() signals reading plain (non-signal) component properties
 * (nodeSearch, selectedNodeId) bound via ngModel/click handlers. Because
 * computed() only recomputes when a *signal* dependency changes, typing
 * in the search box or clicking "Inspect" never actually updated what
 * was rendered -- the view silently showed stale, cached results. Fixed
 * by converting them to plain getters (always re-evaluated on change
 * detection). This test locks that fix in.
 */
describe('GraphStudioComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [GraphStudioComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function makePreview(rows: string[][]): CsvPreviewDto {
    return { columns: ['node_id', 'node_type'], rows, totalDataRows: rows.length, truncated: false };
  }

  it('filters nodeSummaryRows live as the search term (a plain property) changes', () => {
    const fixture = TestBed.createComponent(GraphStudioComponent);
    const component = fixture.componentInstance;
    component.nodesPreview.set(
      makePreview([
        ['supplier_1', 'supplier'],
        ['supplier_2', 'supplier'],
        ['region_1', 'region'],
      ]),
    );

    expect(component.nodeSummaryRows.length).toBe(3);

    component.nodeSearch = 'supplier_1';
    expect(component.nodeSummaryRows.length).toBe(1);
    expect(component.nodeSummaryRows[0].id).toBe('supplier_1');

    component.nodeSearch = '';
    expect(component.nodeSummaryRows.length).toBe(3);
  });

  it('updates edgesForSelectedNodeList live as selectedNodeId (a plain property) changes', () => {
    const fixture = TestBed.createComponent(GraphStudioComponent);
    const component = fixture.componentInstance;
    component.edgesPreview.set({
      columns: ['source_id', 'target_id', 'edge_type'],
      rows: [
        ['supplier_1', 'material_1', 'supplier_material'],
        ['supplier_2', 'material_1', 'supplier_material'],
      ],
      totalDataRows: 2,
      truncated: false,
    });

    expect(component.edgesForSelectedNodeList.length).toBe(0);

    component.selectNode('supplier_1');
    expect(component.edgesForSelectedNodeList.length).toBe(1);
    expect(component.edgesForSelectedNodeList[0].target).toBe('material_1');

    component.selectNode('material_1');
    expect(component.edgesForSelectedNodeList.length).toBe(2);
  });

  it('computes a real node-type breakdown from the nodes preview', () => {
    const fixture = TestBed.createComponent(GraphStudioComponent);
    const component = fixture.componentInstance;
    component.nodesPreview.set(
      makePreview([
        ['s1', 'supplier'],
        ['s2', 'supplier'],
        ['r1', 'region'],
      ]),
    );
    const breakdown = component.nodeTypeBreakdown();
    expect(breakdown).toEqual([
      { type: 'supplier', count: 2 },
      { type: 'region', count: 1 },
    ]);
  });
});
