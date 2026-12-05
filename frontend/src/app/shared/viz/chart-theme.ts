/**
 * Shared ECharts theme, read from the app's own design-system CSS custom
 * properties (src/assets/css/design-system.css) so charts always match the
 * rest of the UI instead of carrying a separate hardcoded palette.
 */
function cssVar(name: string, fallback: string): string {
  if (typeof document === 'undefined') return fallback;
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return value || fallback;
}

export interface ChartPalette {
  primary: string;
  primaryLight: string;
  secondary: string;
  success: string;
  warning: string;
  danger: string;
  neutral: string;
  textPrimary: string;
  textSecondary: string;
  textTertiary: string;
  gridLine: string;
  surface: string;
  fontFamily: string;
  /** Distinct hues for multi-category series, in order of preference. */
  categorical: string[];
}

let cached: ChartPalette | null = null;

export function getChartPalette(): ChartPalette {
  if (cached) return cached;
  cached = {
    primary: cssVar('--accent-500', '#2f71b0'),
    primaryLight: cssVar('--accent-300', '#85b2de'),
    secondary: '#0f9b8e',
    success: cssVar('--status-success-fg', '#1e7a46'),
    warning: cssVar('--status-warning-fg', '#93620b'),
    danger: cssVar('--status-danger-fg', '#ad2e26'),
    neutral: cssVar('--text-tertiary', '#9a9a9a'),
    textPrimary: cssVar('--text-primary', '#2b2b2b'),
    textSecondary: cssVar('--text-secondary', '#5a5a5a'),
    textTertiary: cssVar('--text-tertiary', '#9a9a9a'),
    gridLine: cssVar('--n-100', '#eceeef'),
    surface: cssVar('--surface-raised', '#ffffff'),
    fontFamily: cssVar('--font-sans', 'Inter, sans-serif'),
    categorical: [
      cssVar('--accent-500', '#2f71b0'),
      '#0f9b8e',
      cssVar('--status-warning-fg', '#93620b'),
      cssVar('--accent-700', '#1c4770'),
      '#5a8f6b',
      cssVar('--status-danger-fg', '#ad2e26'),
      '#6b6f8a',
      cssVar('--accent-300', '#85b2de'),
    ],
  };
  return cached;
}

/** Base option fragment every chart should start from (tooltip, text, grid). */
export function baseChartOption() {
  const p = getChartPalette();
  return {
    textStyle: { fontFamily: p.fontFamily, color: p.textPrimary },
    tooltip: {
      trigger: 'item' as const,
      backgroundColor: p.surface,
      borderColor: p.gridLine,
      borderWidth: 1,
      textStyle: { color: p.textPrimary, fontFamily: p.fontFamily, fontSize: 12 },
      extraCssText: 'box-shadow: 0 4px 16px rgba(0,0,0,0.08); border-radius: 6px;',
    },
  };
}
