import type { EChartsOption } from 'echarts';
import { baseChartOption, getChartPalette } from './chart-theme';

/**
 * Builder functions for the chart types used across the app. Each one
 * takes already-computed real values (counts, rates, series) and returns
 * a plain ECharts option — no data is invented here, callers pass in
 * their own real numbers.
 */

export interface RankedBarDatum {
  label: string;
  value: number;
}

/** Ranked horizontal bar chart: categories sorted desc, value + % label at bar end. */
export function rankedBarOption(data: RankedBarDatum[], opts: { valueSuffix?: string; highlightTop?: boolean } = {}): EChartsOption {
  const p = getChartPalette();
  const sorted = [...data].sort((a, b) => b.value - a.value);
  const total = sorted.reduce((s, d) => s + d.value, 0) || 1;
  const categories = sorted.map((d) => d.label).reverse();
  const values = sorted.map((d) => d.value).reverse();
  const maxVal = Math.max(...values, 1);
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 60, top: 10, bottom: 10, containLabel: true },
    xAxis: { type: 'value', max: Math.ceil(maxVal * 1.15), splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    yAxis: { type: 'category', data: categories, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: p.textPrimary, fontSize: 12 } },
    tooltip: {
      ...baseChartOption().tooltip,
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params: any) => {
        const p0 = Array.isArray(params) ? params[0] : params;
        const pct = ((p0.value / total) * 100).toFixed(1);
        return `${p0.name}<br/>${p0.value}${opts.valueSuffix ?? ''} (${pct}% of total)`;
      },
    },
    series: [
      {
        type: 'bar',
        data: values.map((v, i) => ({
          value: v,
          itemStyle: {
            color: opts.highlightTop && i === values.length - 1 ? p.primary : p.primaryLight,
            borderRadius: [0, 4, 4, 0],
          },
        })),
        barMaxWidth: 22,
        label: {
          show: true,
          position: 'right',
          color: p.textPrimary,
          fontSize: 12,
          formatter: (params: any) => {
            const pct = ((params.value / total) * 100).toFixed(0);
            return `${params.value}${opts.valueSuffix ?? ''}  (${pct}%)`;
          },
        },
      },
    ],
  };
}

export interface LinePoint {
  x: string | number;
  y: number;
}

/** Line/area chart for a trend over time or over an ordered index. */
export function lineChartOption(series: { name: string; data: LinePoint[]; color?: string; area?: boolean }[], opts: { yName?: string; xName?: string } = {}): EChartsOption {
  const p = getChartPalette();
  const categories = series[0]?.data.map((d) => String(d.x)) ?? [];
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 16, top: 28, bottom: 10, containLabel: true },
    legend: series.length > 1 ? { top: 0, textStyle: { color: p.textSecondary, fontSize: 11 } } : undefined,
    xAxis: { type: 'category', data: categories, name: opts.xName, nameTextStyle: { color: p.textTertiary }, axisLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary, fontSize: 11 } },
    yAxis: { type: 'value', name: opts.yName, nameTextStyle: { color: p.textTertiary }, splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    tooltip: { ...baseChartOption().tooltip, trigger: 'axis' },
    series: series.map((s, i) => ({
      name: s.name,
      type: 'line',
      data: s.data.map((d) => d.y),
      smooth: false,
      symbolSize: 5,
      showSymbol: s.data.length <= 40,
      lineStyle: { width: 2, color: s.color ?? p.categorical[i % p.categorical.length] },
      itemStyle: { color: s.color ?? p.categorical[i % p.categorical.length] },
      areaStyle: s.area ? { opacity: 0.08, color: s.color ?? p.categorical[i % p.categorical.length] } : undefined,
    })),
  };
}

/** Histogram from already-bucketed counts (equal-width real bins). */
export function histogramOption(bucketLabels: string[], counts: number[], opts: { xName?: string } = {}): EChartsOption {
  const p = getChartPalette();
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 16, top: 14, bottom: 10, containLabel: true },
    xAxis: { type: 'category', data: bucketLabels, name: opts.xName, nameTextStyle: { color: p.textTertiary }, axisLabel: { color: p.textTertiary, fontSize: 10, interval: 0, rotate: bucketLabels.length > 8 ? 30 : 0 }, axisLine: { lineStyle: { color: p.gridLine } } },
    yAxis: { type: 'value', name: 'count', nameTextStyle: { color: p.textTertiary }, splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    tooltip: { ...baseChartOption().tooltip, trigger: 'axis', axisPointer: { type: 'shadow' } },
    series: [{ type: 'bar', data: counts, itemStyle: { color: p.primary, borderRadius: [3, 3, 0, 0] }, barCategoryGap: '10%' }],
  };
}

export interface DonutDatum {
  name: string;
  value: number;
  color?: string;
}

/** Donut chart for proportions of a small, fixed set of categories. */
export function donutOption(data: DonutDatum[]): EChartsOption {
  const p = getChartPalette();
  return {
    ...baseChartOption(),
    legend: { bottom: 0, textStyle: { color: p.textSecondary, fontSize: 11 } },
    tooltip: { ...baseChartOption().tooltip, trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    series: [
      {
        type: 'pie',
        radius: ['45%', '72%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: p.surface, borderWidth: 2 },
        label: { color: p.textPrimary, fontSize: 12, formatter: '{b}\n{d}%' },
        data: data.map((d, i) => ({ name: d.name, value: d.value, itemStyle: { color: d.color ?? p.categorical[i % p.categorical.length] } })),
      },
    ],
  };
}

/** Stacked horizontal bar for per-category status breakdowns (e.g. rule execution status). */
export function stackedBarOption(categories: string[], series: { name: string; data: number[]; color?: string }[]): EChartsOption {
  const p = getChartPalette();
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 16, top: 28, bottom: 10, containLabel: true },
    legend: { top: 0, textStyle: { color: p.textSecondary, fontSize: 11 } },
    xAxis: { type: 'value', splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    yAxis: { type: 'category', data: categories, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: p.textPrimary, fontSize: 12 } },
    tooltip: { ...baseChartOption().tooltip, trigger: 'axis', axisPointer: { type: 'shadow' } },
    series: series.map((s, i) => ({
      name: s.name,
      type: 'bar',
      stack: 'total',
      data: s.data,
      itemStyle: { color: s.color ?? p.categorical[i % p.categorical.length] },
      barMaxWidth: 20,
    })),
  };
}

/** Vertical grouped bar chart for comparing 2+ series across the same categories (e.g. test vs. validation per metric). */
export function groupedBarOption(categories: string[], series: { name: string; data: number[]; color?: string }[], opts: { yMax?: number; valueFormatter?: (v: number) => string } = {}): EChartsOption {
  const p = getChartPalette();
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 16, top: 28, bottom: 10, containLabel: true },
    legend: { top: 0, textStyle: { color: p.textSecondary, fontSize: 11 } },
    xAxis: { type: 'category', data: categories, axisLabel: { color: p.textPrimary, fontSize: 12 }, axisLine: { lineStyle: { color: p.gridLine } } },
    yAxis: { type: 'value', max: opts.yMax, splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    tooltip: {
      ...baseChartOption().tooltip,
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      valueFormatter: opts.valueFormatter as any,
    },
    series: series.map((s, i) => ({
      name: s.name,
      type: 'bar',
      data: s.data,
      itemStyle: { color: s.color ?? p.categorical[i % p.categorical.length], borderRadius: [3, 3, 0, 0] },
      barMaxWidth: 28,
      label: { show: true, position: 'top', color: p.textSecondary, fontSize: 10, formatter: (params: any) => (opts.valueFormatter ? opts.valueFormatter(params.value) : String(params.value)) },
    })),
  };
}

export interface ErrorBarGroupDatum {
  mean: number;
  std: number;
  n: number;
  min: number;
  max: number;
  ci95Low: number | null;
  ci95High: number | null;
}

/**
 * Grouped bar chart with std-dev error whiskers — the primary multi-seed
 * comparison view. Deliberately shows the spread (never just the mean):
 * each bar's tooltip carries mean/std/n/min/max/CI from the real per-seed
 * sample passed in, and a custom 'errorbar' series draws the
 * mean±std whisker on top of every bar.
 */
export function groupedBarWithErrorBarsOption(
  categories: string[],
  series: { name: string; data: (ErrorBarGroupDatum | null)[]; color?: string }[],
): EChartsOption {
  const p = getChartPalette();
  const colorFor = (i: number) => series[i].color ?? p.categorical[i % p.categorical.length];
  const groupCount = series.length;
  const barSeries = series.map((s, i) => ({
    name: s.name,
    type: 'bar' as const,
    data: s.data.map((d) => (d ? d.mean : null)),
    itemStyle: { color: colorFor(i), borderRadius: [3, 3, 0, 0] as [number, number, number, number] },
    barMaxWidth: 28,
  }));
  const errorSeries = series.map((s, i) => ({
    name: `${s.name} (std dev)`,
    type: 'custom' as const,
    renderItem: (params: any, api: any) => {
      const idx = params.dataIndex;
      const d = s.data[idx];
      if (!d || d.std === 0) return undefined as any;
      const categoryCenter = api.coord([idx, d.mean]);
      const barWidth = Math.max(6, api.size([1, 0])[0] / (groupCount + 1) - 4);
      const groupOffset = (i - (groupCount - 1) / 2) * (barWidth + 4);
      const x = categoryCenter[0] + groupOffset;
      const yTop = api.coord([idx, d.mean + d.std])[1];
      const yBottom = api.coord([idx, Math.max(0, d.mean - d.std)])[1];
      const whisker = barWidth * 0.5;
      return {
        type: 'group',
        children: [
          { type: 'line', shape: { x1: x, y1: yTop, x2: x, y2: yBottom }, style: { stroke: p.textPrimary, lineWidth: 1.5 } },
          { type: 'line', shape: { x1: x - whisker / 2, y1: yTop, x2: x + whisker / 2, y2: yTop }, style: { stroke: p.textPrimary, lineWidth: 1.5 } },
          { type: 'line', shape: { x1: x - whisker / 2, y1: yBottom, x2: x + whisker / 2, y2: yBottom }, style: { stroke: p.textPrimary, lineWidth: 1.5 } },
        ],
      };
    },
    data: s.data.map((d) => (d ? d.mean : null)),
    z: 10,
    silent: true,
  }));
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 16, top: 28, bottom: 10, containLabel: true },
    legend: { top: 0, data: series.map((s) => s.name), textStyle: { color: p.textSecondary, fontSize: 11 } },
    xAxis: { type: 'category', data: categories, axisLabel: { color: p.textPrimary, fontSize: 12 }, axisLine: { lineStyle: { color: p.gridLine } } },
    yAxis: { type: 'value', min: 0, max: 1, splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    tooltip: {
      ...baseChartOption().tooltip,
      trigger: 'item',
      formatter: (params: any) => {
        const d = series[params.seriesIndex]?.data[params.dataIndex];
        if (!d) return `${params.seriesName}<br/>no data`;
        const ci = d.ci95Low !== null && d.ci95High !== null ? `${d.ci95Low.toFixed(3)} – ${d.ci95High.toFixed(3)}` : 'n/a';
        return `${series[params.seriesIndex].name} · ${categories[params.dataIndex]}<br/>` +
          `mean ${d.mean.toFixed(3)} ± ${d.std.toFixed(3)} (n=${d.n})<br/>` +
          `min ${d.min.toFixed(3)} · max ${d.max.toFixed(3)}<br/>` +
          `95% CI: ${ci}`;
      },
    },
    series: [...barSeries, ...errorSeries],
  };
}

/** Heatmap for a confusion matrix or a correlation matrix — real, proportional cell intensity. */
export function heatmapOption(xLabels: string[], yLabels: string[], cells: { x: number; y: number; value: number }[], opts: { valueFormatter?: (v: number) => string; min?: number; max?: number } = {}): EChartsOption {
  const p = getChartPalette();
  const values = cells.map((c) => c.value);
  const max = opts.max ?? Math.max(...values, 1);
  const min = opts.min ?? Math.min(...values, 0);
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 10, top: 10, bottom: 40, containLabel: true },
    xAxis: { type: 'category', data: xLabels, axisLabel: { color: p.textPrimary, fontSize: 11 }, splitArea: { show: true } },
    yAxis: { type: 'category', data: yLabels, axisLabel: { color: p.textPrimary, fontSize: 11 }, splitArea: { show: true } },
    visualMap: { min, max, show: false, inRange: { color: ['#ffffff', p.primary] } },
    tooltip: {
      ...baseChartOption().tooltip,
      trigger: 'item' as const,
      formatter: (params: any) => `${yLabels[params.data[1]]} / ${xLabels[params.data[0]]}: ${opts.valueFormatter ? opts.valueFormatter(params.data[2]) : params.data[2]}`,
    },
    series: [
      {
        type: 'heatmap',
        data: cells.map((c) => [c.x, c.y, c.value]),
        label: { show: true, color: p.textPrimary, fontSize: 13, fontWeight: 600, formatter: (params: any) => (opts.valueFormatter ? opts.valueFormatter(params.data[2]) : String(params.data[2])) },
        itemStyle: { borderColor: p.surface, borderWidth: 2 },
      },
    ],
  };
}

export interface ScatterPoint {
  x: number;
  y: number;
  label?: string;
}

/** Scatter plot, optionally with a y=x reference line (actual vs predicted / hyperparameter vs metric). */
export function scatterOption(points: ScatterPoint[], opts: { xName?: string; yName?: string; referenceLine?: boolean; xMax?: number; yMax?: number } = {}): EChartsOption {
  const p = getChartPalette();
  const xMax = opts.xMax ?? Math.max(...points.map((pt) => pt.x), 1);
  const yMax = opts.yMax ?? Math.max(...points.map((pt) => pt.y), 1);
  const series: any[] = [
    {
      type: 'scatter',
      data: points.map((pt) => [pt.x, pt.y, pt.label ?? '']),
      symbolSize: 9,
      itemStyle: { color: p.primary, opacity: 0.75 },
      tooltip: { formatter: (params: any) => `${params.data[2] ? params.data[2] + '<br/>' : ''}x: ${params.data[0]}, y: ${params.data[1]}` },
    },
  ];
  if (opts.referenceLine) {
    const refMax = Math.max(xMax, yMax);
    series.push({
      type: 'line',
      data: [
        [0, 0],
        [refMax, refMax],
      ],
      showSymbol: false,
      lineStyle: { type: 'dashed', color: p.textTertiary, width: 1 },
      tooltip: { show: false },
      silent: true,
    });
  }
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 16, top: 14, bottom: 10, containLabel: true },
    xAxis: { type: 'value', name: opts.xName, nameTextStyle: { color: p.textTertiary }, max: xMax, splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    yAxis: { type: 'value', name: opts.yName, nameTextStyle: { color: p.textTertiary }, max: yMax, splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    series,
  };
}

/** ROC / Precision-Recall style curve: a line from real (x, y) points plus a diagonal/no-skill reference. */
export function curveWithReferenceOption(points: LinePoint[], opts: { xName: string; yName: string; referenceDiagonal?: boolean; referenceY?: number }): EChartsOption {
  const p = getChartPalette();
  const series: any[] = [
    {
      name: 'Model',
      type: 'line',
      data: points.map((pt) => [pt.x, pt.y]),
      showSymbol: false,
      lineStyle: { width: 2.5, color: p.primary },
      areaStyle: { opacity: 0.06, color: p.primary },
    },
  ];
  if (opts.referenceDiagonal) {
    series.push({ name: 'No-skill baseline', type: 'line', data: [[0, 0], [1, 1]], showSymbol: false, lineStyle: { type: 'dashed', color: p.textTertiary, width: 1 } });
  } else if (opts.referenceY !== undefined) {
    series.push({ name: 'No-skill baseline', type: 'line', data: [[0, opts.referenceY], [1, opts.referenceY]], showSymbol: false, lineStyle: { type: 'dashed', color: p.textTertiary, width: 1 } });
  }
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 16, top: 28, bottom: 10, containLabel: true },
    legend: { top: 0, textStyle: { color: p.textSecondary, fontSize: 11 } },
    xAxis: { type: 'value', name: opts.xName, min: 0, max: 1, nameTextStyle: { color: p.textTertiary }, splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    yAxis: { type: 'value', name: opts.yName, min: 0, max: 1, nameTextStyle: { color: p.textTertiary }, splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    tooltip: { ...baseChartOption().tooltip, trigger: 'axis' },
    series,
  };
}

/** Lollipop / ranked bar for leaderboard-style rankings (e.g. model comparison, feature importance). */
export function lollipopOption(data: RankedBarDatum[], opts: { valueFormatter?: (v: number) => string } = {}): EChartsOption {
  const p = getChartPalette();
  const sorted = [...data].sort((a, b) => b.value - a.value);
  const categories = sorted.map((d) => d.label).reverse();
  const values = sorted.map((d) => d.value).reverse();
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 60, top: 10, bottom: 10, containLabel: true },
    xAxis: { type: 'value', splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    yAxis: { type: 'category', data: categories, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: p.textPrimary, fontSize: 12 } },
    tooltip: { ...baseChartOption().tooltip, trigger: 'axis', axisPointer: { type: 'shadow' } },
    series: [
      { type: 'bar', data: values, barWidth: 2, itemStyle: { color: p.gridLine }, silent: true, tooltip: { show: false }, z: 1 },
      {
        type: 'scatter',
        data: values,
        symbolSize: 14,
        itemStyle: { color: p.primary },
        label: { show: true, position: 'right', color: p.textPrimary, fontSize: 12, formatter: (params: any) => (opts.valueFormatter ? opts.valueFormatter(params.value) : String(params.value)) },
        z: 2,
      },
    ],
  };
}

/** Real [min, q1, median, q3, max] from a raw sample, via linear-interpolated quantiles. */
export function computeBoxplotStats(values: number[]): [number, number, number, number, number] {
  const sorted = [...values].sort((a, b) => a - b);
  const quantile = (q: number): number => {
    const pos = (sorted.length - 1) * q;
    const base = Math.floor(pos);
    const rest = pos - base;
    return sorted[base + 1] !== undefined ? sorted[base] + rest * (sorted[base + 1] - sorted[base]) : sorted[base];
  };
  return [sorted[0], quantile(0.25), quantile(0.5), quantile(0.75), sorted[sorted.length - 1]];
}

/** Box plot for a statistical (min/q1/median/q3/max) comparison across real columns/groups. */
export function boxplotOption(categories: string[], boxData: [number, number, number, number, number][]): EChartsOption {
  const p = getChartPalette();
  const longLabels = categories.some((c) => c.length > 14);
  return {
    ...baseChartOption(),
    grid: { left: 10, right: 16, top: 14, bottom: longLabels ? 70 : 10, containLabel: true },
    xAxis: {
      type: 'category',
      data: categories,
      axisLabel: { color: p.textPrimary, fontSize: 11, interval: 0, rotate: longLabels ? 20 : 0, width: longLabels ? 110 : undefined, overflow: longLabels ? ('truncate' as const) : undefined },
      axisLine: { lineStyle: { color: p.gridLine } },
    },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: p.gridLine } }, axisLabel: { color: p.textTertiary } },
    tooltip: { ...baseChartOption().tooltip, trigger: 'item' },
    series: [{ type: 'boxplot', data: boxData, itemStyle: { color: p.primaryLight, borderColor: p.primary } }],
  };
}
