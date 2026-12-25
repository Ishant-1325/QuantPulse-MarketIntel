import React, { useEffect, useRef, useState } from 'react';
import {
  CandlestickSeries,
  ColorType,
  createChart,
  createSeriesMarkers,
  HistogramSeries,
  LineSeries,
  LineStyle,
  type IChartApi,
  type Time,
} from 'lightweight-charts';
import type { ChartBar } from '../types';

interface Props {
  bars: ChartBar[];
  markers: Array<{
    time: string;
    position: 'aboveBar' | 'belowBar';
    color: string;
    shape: 'arrowUp' | 'arrowDown';
    text: string;
  }>;
  currencySymbol: string;
  isDark: boolean;
  height?: number;
}

export function CandlestickChart({ bars, markers, currencySymbol, isDark, height = 430 }: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [showSma, setShowSma] = useState(true);
  const [showBb, setShowBb] = useState(false);
  const [showMarkers, setShowMarkers] = useState(true);
  const [showVolume, setShowVolume] = useState(true);
  const [hoverBar, setHoverBar] = useState<ChartBar | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || !bars.length) return;

    const bg = isDark ? '#111827' : '#ffffff';
    const text = isDark ? '#94a3b8' : '#475569';
    const grid = isDark ? 'rgba(31, 41, 55, 0.85)' : 'rgba(226, 232, 240, 0.85)';
    const border = isDark ? '#1f2937' : '#e2e8f0';

    const chart: IChartApi = createChart(el, {
      width: el.clientWidth,
      height,
      layout: {
        background: { type: ColorType.Solid, color: bg },
        textColor: text,
        fontFamily: 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
        fontSize: 11,
      },
      grid: {
        vertLines: { color: grid },
        horzLines: { color: grid },
      },
      crosshair: {
        vertLine: { color: isDark ? 'rgba(99, 102, 241, 0.45)' : 'rgba(79, 70, 229, 0.4)', labelBackgroundColor: isDark ? '#1e293b' : '#0f172a' },
        horzLine: { color: isDark ? 'rgba(99, 102, 241, 0.45)' : 'rgba(79, 70, 229, 0.4)', labelBackgroundColor: isDark ? '#1e293b' : '#0f172a' },
      },
      rightPriceScale: { borderColor: border },
      timeScale: { borderColor: border, timeVisible: false },
    });

    const barMap = new Map<string, ChartBar>();
    for (const b of bars) barMap.set(b.time, b);

    const candle = chart.addSeries(CandlestickSeries, {
      upColor: '#10b981',
      downColor: '#ef4444',
      borderVisible: false,
      wickUpColor: '#10b981',
      wickDownColor: '#ef4444',
    });
    candle.setData(bars.map((b) => ({ time: b.time as Time, open: b.open, high: b.high, low: b.low, close: b.close })));

    if (showVolume) {
      const vol = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: '' });
      vol.priceScale().applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
      vol.setData(
        bars.map((b) => ({
          time: b.time as Time,
          value: b.volume,
          color: b.close >= b.open ? 'rgba(16, 185, 129, 0.24)' : 'rgba(239, 68, 68, 0.24)',
        }))
      );
    }

    if (showSma) {
      const sma20 = chart.addSeries(LineSeries, { color: '#6366f1', lineWidth: 2, priceLineVisible: false, lastValueVisible: false });
      sma20.setData(bars.filter((b) => b.sma20 !== null).map((b) => ({ time: b.time as Time, value: b.sma20! })));

      const sma50 = chart.addSeries(LineSeries, {
        color: '#f59e0b',
        lineWidth: 2,
        lineStyle: LineStyle.Dashed,
        priceLineVisible: false,
        lastValueVisible: false,
      });
      sma50.setData(bars.filter((b) => b.sma50 !== null).map((b) => ({ time: b.time as Time, value: b.sma50! })));
    }

    if (showBb) {
      const upper = chart.addSeries(LineSeries, { color: 'rgba(129, 140, 248, 0.6)', lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
      const lower = chart.addSeries(LineSeries, { color: 'rgba(129, 140, 248, 0.6)', lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
      upper.setData(bars.filter((b) => b.bb_upper !== null).map((b) => ({ time: b.time as Time, value: b.bb_upper! })));
      lower.setData(bars.filter((b) => b.bb_lower !== null).map((b) => ({ time: b.time as Time, value: b.bb_lower! })));
    }

    if (showMarkers && markers.length > 0) {
      createSeriesMarkers(
        candle,
        markers.map((m) => ({ time: m.time as Time, position: m.position, color: m.color, shape: m.shape, text: m.text }))
      );
    }

    chart.subscribeCrosshairMove((param) => {
      if (!param.time) {
        setHoverBar(null);
        return;
      }
      setHoverBar(barMap.get(String(param.time)) ?? null);
    });

    chart.timeScale().fitContent();

    const ro = new ResizeObserver(() => {
      if (containerRef.current) chart.applyOptions({ width: containerRef.current.clientWidth });
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      chart.remove();
    };
  }, [bars, markers, isDark, height, showSma, showBb, showMarkers, showVolume]);

  const activeBar = hoverBar ?? bars[bars.length - 1];
  const regimeLabel = activeBar?.regime === 2 ? 'Bullish' : activeBar?.regime === 0 ? 'Bearish' : 'Sideways';
  const regimeColor = activeBar?.regime === 2 ? 'var(--bull)' : activeBar?.regime === 0 ? 'var(--bear)' : 'var(--warn)';

  return (
    <div className="flex flex-col gap-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2 px-0.5">
        <div className="flex flex-wrap items-center gap-3 text-xs tabular-nums">
          {activeBar && (
            <>
              <span style={{ color: 'var(--ink-muted)' }}>{activeBar.time}</span>
              <span><span style={{ color: 'var(--ink-muted)' }}>O </span>{currencySymbol}{activeBar.open.toFixed(2)}</span>
              <span><span style={{ color: 'var(--ink-muted)' }}>H </span>{currencySymbol}{activeBar.high.toFixed(2)}</span>
              <span><span style={{ color: 'var(--ink-muted)' }}>L </span>{currencySymbol}{activeBar.low.toFixed(2)}</span>
              <span className="font-semibold"><span style={{ color: 'var(--ink-muted)' }}>C </span>{currencySymbol}{activeBar.close.toFixed(2)}</span>
              <span className="qp-pill" style={{ color: regimeColor, background: `color-mix(in srgb, ${regimeColor} 14%, transparent)` }}>
                {regimeLabel}
              </span>
            </>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Chart overlays">
          {[
            { label: 'SMA 20/50', active: showSma, toggle: () => setShowSma((v) => !v) },
            { label: 'Bollinger', active: showBb, toggle: () => setShowBb((v) => !v) },
            { label: 'Volume', active: showVolume, toggle: () => setShowVolume((v) => !v) },
            { label: 'Signals', active: showMarkers, toggle: () => setShowMarkers((v) => !v) },
          ].map((btn) => (
            <button
              key={btn.label}
              type="button"
              onClick={btn.toggle}
              className="px-2.5 py-1 rounded-md text-[11px] font-medium border transition-colors cursor-pointer"
              style={{
                background: btn.active ? 'color-mix(in srgb, var(--accent) 16%, transparent)' : 'var(--bg-elevated)',
                borderColor: btn.active ? 'var(--accent)' : 'var(--border-subtle)',
                color: btn.active ? 'var(--accent)' : 'var(--ink-secondary)',
              }}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </div>

      <div ref={containerRef} className="w-full rounded-lg overflow-hidden border" style={{ borderColor: 'var(--border-subtle)' }} />
    </div>
  );
}
