import { CommonModule } from '@angular/common';
import { Component, Input } from '@angular/core';
import { NgxEchartsDirective } from 'ngx-echarts';
import type { EChartsOption } from 'echarts';

/**
 * Shared chart-card layout used by every analytics chart in the app:
 * consistent title/subtitle, a fixed-height ECharts canvas, and empty
 * state so no page has to hand-roll its own "no data" branch.
 */
@Component({
  selector: 'app-chart-card',
  standalone: true,
  imports: [CommonModule, NgxEchartsDirective],
  template: `
    <div class="panel" style="margin:0;">
      <div class="panel-header">
        <div>
          <div class="section-title">{{ title }}</div>
          @if (subtitle) {
            <div class="text-xs text-tertiary" style="margin-top:2px;">{{ subtitle }}</div>
          }
        </div>
      </div>
      <div class="panel-body">
        @if (isEmpty) {
          <p class="text-sm text-tertiary" style="padding:var(--space-4) 0;">{{ emptyMessage }}</p>
        } @else {
          <div echarts [options]="options" [style.height.px]="height"></div>
        }
      </div>
    </div>
  `,
})
export class ChartCardComponent {
  @Input({ required: true }) title!: string;
  @Input() subtitle?: string;
  @Input({ required: true }) options!: EChartsOption;
  @Input() height = 280;
  @Input() isEmpty = false;
  @Input() emptyMessage = 'No data available yet.';
}
