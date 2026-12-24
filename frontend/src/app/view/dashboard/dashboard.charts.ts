import type { EChartsCoreOption } from 'echarts/core';

export interface ChartSeries {
  name: string;
  color: string;
  values: number[];
}

// Canvas cannot resolve CSS variables, so read the theme values up front
export function themeColor(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function baseOption(): EChartsCoreOption {
  return {
    backgroundColor: 'transparent',
    textStyle: { color: themeColor('--text-dim') },
    legend: { top: 0, textStyle: { color: themeColor('--text-dim') } }
  };
}

function tooltipStyle() {
  return {
    backgroundColor: themeColor('--bg-inset'),
    borderColor: themeColor('--line'),
    textStyle: { color: themeColor('--text') }
  };
}

/** Horizontal stacked bars, one row per category. Hour charts are labelled with the row total. */
export function stackedBarOption(
  categories: string[],
  series: ChartSeries[],
  unit: '%' | 'h'
): EChartsCoreOption {
  const totals = categories.map((_, i) => series.reduce((sum, s) => sum + s.values[i], 0));

  return {
    ...baseOption(),
    grid: { top: 52, left: 8, right: unit === 'h' ? 64 : 24, bottom: 8 },
    tooltip: {
      ...tooltipStyle(),
      confine: true,
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      valueFormatter: (value: number) => `${value.toFixed(1)}${unit}`
    },
    xAxis: {
      type: 'value',
      // At the top so the scale is visible before a tall chart is scrolled
      position: 'top',
      max: unit === '%' ? 100 : null,
      axisLabel: { formatter: `{value}${unit}` },
      splitLine: { lineStyle: { color: themeColor('--line-soft') } }
    },
    yAxis: {
      type: 'category',
      inverse: true,
      data: categories,
      axisLabel: { color: themeColor('--text-dim'), interval: 0 },
      axisLine: { lineStyle: { color: themeColor('--line') } }
    },
    series: series.map((s, index) => ({
      name: s.name,
      type: 'bar',
      stack: 'total',
      barMaxWidth: 16,
      itemStyle: { color: s.color },
      data: s.values,
      label: {
        show: unit === 'h' && index === series.length - 1,
        position: 'right',
        color: themeColor('--text'),
        formatter: ({ dataIndex }: { dataIndex: number }) => `${totals[dataIndex].toFixed(1)}h`
      }
    }))
  };
}

/** Slices are labelled with their share, or with their value when the unit is hours */
export function donutOption(
  slices: { name: string; value: number; color: string }[],
  unit: '%' | 'h'
): EChartsCoreOption {
  const hours = ({ value }: { value: number }) => `${value.toFixed(1)}h`;

  return {
    ...baseOption(),
    tooltip: {
      ...tooltipStyle(),
      trigger: 'item',
      formatter:
        unit === 'h'
          ? (slice: { name: string; value: number }) => `${slice.name}: ${hours(slice)}`
          : '{b}: {d}%'
    },
    series: [
      {
        type: 'pie',
        radius: ['45%', '70%'],
        center: ['50%', '56%'],
        label: { color: themeColor('--text'), formatter: unit === 'h' ? hours : '{d}%' },
        data: slices.map(({ name, value, color }) => ({ name, value, itemStyle: { color } }))
      }
    ]
  };
}
