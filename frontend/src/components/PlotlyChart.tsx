import { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';

interface PlotlyChartProps {
  data: Record<string, unknown>[];
  layout: Record<string, unknown>;
  height?: number;
  onPointClick?: (point: Record<string, unknown>) => void;
}

/**
 * Wrapper de Plotly con ResizeObserver y tipografía nítida (sin transformaciones CSS
 * que pixelen el texto SVG en pantallas Windows con escalado DPI 125%/150%).
 */
export function PlotlyChart({ data, layout, height = 280, onPointClick }: PlotlyChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const mergedLayout = {
      autosize: true,
      paper_bgcolor: 'rgba(0,0,0,0)',
      plot_bgcolor: 'rgba(0,0,0,0)',
      font: {
        family: "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
        color: '#334155',
        size: 12.5,
      },
      hoverlabel: {
        bgcolor: '#0f172a',
        bordercolor: '#0f172a',
        font: { family: "'Inter', sans-serif", color: '#ffffff', size: 12 },
      },
      margin: { t: 16, r: 16, b: 44, l: 52 },
      ...layout,
    };

    Plotly.react(el, data as never, mergedLayout as never, {
      displayModeBar: false,
      responsive: true,
    });

    const clickHandler = (ev: { points?: Record<string, unknown>[] }) => {
      if (onPointClick && ev.points && ev.points.length > 0) {
        onPointClick(ev.points[0]);
      }
    };

    const plotlyEl = el as unknown as {
      on?: (event: string, cb: (ev: { points?: Record<string, unknown>[] }) => void) => void;
      removeAllListeners?: (event: string) => void;
    };

    if (onPointClick && plotlyEl.on) {
      plotlyEl.removeAllListeners?.('plotly_click');
      plotlyEl.on('plotly_click', clickHandler);
    }

    const observer = new ResizeObserver(() => {
      if (el.clientWidth > 0) {
        Plotly.react(el, data as never, mergedLayout as never, {
          displayModeBar: false,
          responsive: true,
        });
      }
    });
    observer.observe(el);

    return () => {
      observer.disconnect();
      plotlyEl.removeAllListeners?.('plotly_click');
    };
  }, [data, layout, onPointClick]);

  return (
    <div
      ref={containerRef}
      className="plotly-sharp"
      style={{ width: '100%', height: `${height}px` }}
    />
  );
}
