import {
  Component, ChangeDetectionStrategy, DestroyRef, ElementRef, afterNextRender, effect, inject, input, signal
} from '@angular/core';
import * as echarts from 'echarts/core';
import { BarChart, PieChart } from 'echarts/charts';
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';

echarts.use([BarChart, PieChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer]);

@Component({
  selector: 'app-chart',
  standalone: true,
  template: '',
  styles: ':host { display: block; width: 100%; height: 100%; }',
  changeDetection: ChangeDetectionStrategy.Eager,
  host: { '[style.min-height.px]': 'minHeight()' }
})
export class ChartComponent {
  option = input.required<echarts.EChartsCoreOption>();
  /** The chart fills its container, growing past it (so the container scrolls) below this height */
  minHeight = input(160);

  private chart = signal<echarts.ECharts | undefined>(undefined);

  constructor() {
    const element: HTMLElement = inject(ElementRef).nativeElement;
    const destroyRef = inject(DestroyRef);

    afterNextRender(() => {
      const chart = echarts.init(element);
      const observer = new ResizeObserver(() => chart.resize());
      observer.observe(element);
      destroyRef.onDestroy(() => {
        observer.disconnect();
        chart.dispose();
      });
      this.chart.set(chart);
    });

    // Replacing series (rather than the whole option) keeps legend toggles across refreshes
    effect(() => this.chart()?.setOption(this.option(), { replaceMerge: ['series'] }));
  }
}
