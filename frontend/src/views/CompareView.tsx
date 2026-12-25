import React, { useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { GitCompare, Loader2, Play } from 'lucide-react';
import { api } from '../api';
import type { CompareStockItem } from '../types';

interface Props {
  onOpenTicker: (ticker: string) => void;
}

const LINE_COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444'];

export function CompareView({ onOpenTicker }: Props) {
  const [input, setInput] = useState('TCS.NS, INFY.NS, RELIANCE.NS');
  const [period, setPeriod] = useState('3y');
  const [items, setItems] = useState<CompareStockItem[]>([]);
  const [chart, setChart] = useState<Array<Record<string, string | number>>>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const runCompare = async () => {
    setLoading(true);
    setError('');
    try {
      const syms = input.split(/[,\s]+/).map((s) => s.trim().toUpperCase()).filter(Boolean).slice(0, 4);
      const res = await api.compareStocks(syms, period, 5);
      setItems(res.items);
      setChart(res.normalized_chart);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Comparison failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-5 animate-fade-in">
      <section className="qp-card-static p-5 flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-bold flex items-center gap-2">
              <GitCompare className="w-5 h-5" style={{ color: 'var(--accent)' }} />
              Side-by-Side Stock Comparison
            </h1>
            <p className="text-xs mt-0.5" style={{ color: 'var(--ink-muted)' }}>
              Compare 2 to 4 NSE or US stocks across outlook, risk score, regime, volatility, Sharpe ratio &amp; 1Y performance
            </p>
          </div>
          <button
            type="button"
            onClick={runCompare}
            disabled={loading}
            className="px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 cursor-pointer disabled:opacity-60"
            style={{ background: 'var(--accent)', color: '#ffffff' }}
          >
            {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            {loading ? 'Comparing…' : 'Compare Stocks'}
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="e.g., TCS.NS, INFY.NS, RELIANCE.NS, NVDA"
            className="md:col-span-9 rounded-lg px-3 py-2 border text-sm outline-none"
            style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
          />
          <select
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            className="md:col-span-3 rounded-lg px-3 py-2 border text-sm"
            style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
          >
            <option value="2y">2Y Training Window</option>
            <option value="3y">3Y Training Window</option>
            <option value="5y">5Y Training Window</option>
          </select>
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          {[
            { label: 'India IT Trio', val: 'TCS.NS, INFY.NS, WIPRO.NS' },
            { label: 'India Banks', val: 'HDFCBANK.NS, ICICIBANK.NS, SBIN.NS' },
            { label: 'US Big Tech', val: 'AAPL, MSFT, NVDA, GOOGL' },
          ].map((p) => (
            <button
              key={p.label}
              type="button"
              onClick={() => setInput(p.val)}
              className="px-2.5 py-1 rounded-md border cursor-pointer"
              style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-elevated)', color: 'var(--ink-secondary)' }}
            >
              {p.label}
            </button>
          ))}
        </div>

        {error && (
          <div className="text-xs px-3 py-2 rounded-lg" style={{ background: 'color-mix(in srgb, var(--bear) 12%, transparent)', color: 'var(--bear)' }}>
            {error}
          </div>
        )}
      </section>

      {items.length > 0 && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {items.map((item, idx) => (
              <div key={item.ticker} className="qp-card p-4 flex flex-col gap-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full" style={{ background: LINE_COLORS[idx % LINE_COLORS.length] }} />
                      <span className="font-bold text-base">{item.ticker}</span>
                    </div>
                    <div className="text-xs truncate max-w-[200px]" style={{ color: 'var(--ink-muted)' }}>{item.name}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => onOpenTicker(item.ticker)}
                    className="text-xs font-medium cursor-pointer"
                    style={{ color: 'var(--accent)' }}
                  >
                    Open →
                  </button>
                </div>

                <div className="flex items-baseline justify-between">
                  <span className="text-xl font-bold tabular-nums">{item.currency_symbol}{item.price.toFixed(2)}</span>
                  <span className="text-xs font-semibold tabular-nums" style={{ color: item.change_1d_pct >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
                    {item.change_1d_pct >= 0 ? '+' : ''}{item.change_1d_pct.toFixed(2)}% 1D
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs tabular-nums">
                  {[
                    { k: 'AI Outlook', v: item.outlook },
                    { k: 'P(UP) 5D', v: `${(item.prob_up * 100).toFixed(1)}%` },
                    { k: 'Risk Score', v: `${item.risk_score}/100 (${item.risk_level})` },
                    { k: 'Regime', v: item.regime_name },
                    { k: 'Volatility', v: `${item.ann_vol_pct.toFixed(1)}%` },
                    { k: 'OOS Sharpe', v: item.sharpe.toFixed(2) },
                    { k: 'Max DD', v: `${item.max_drawdown_pct.toFixed(1)}%` },
                    { k: 'Brier ↓', v: item.brier_score.toFixed(3) },
                  ].map((m) => (
                    <div key={m.k} className="rounded-lg p-2 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                      <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>{m.k}</div>
                      <div className="font-semibold mt-0.5 truncate">{m.v}</div>
                    </div>
                  ))}
                </div>

                <p className="text-xs leading-relaxed" style={{ color: 'var(--ink-secondary)' }}>
                  {item.summary}
                </p>
              </div>
            ))}
          </div>

          {chart.length > 0 && (
            <section className="qp-card p-5">
              <h2 className="text-sm font-bold mb-1">Normalized 1-Year Price Performance (Base = 100)</h2>
              <p className="text-xs mb-3" style={{ color: 'var(--ink-muted)' }}>
                Aligned trading days rebased to 100 for direct relative strength comparison
              </p>
              <div className="h-[320px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chart}>
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={40} />
                    <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={['auto', 'auto']} />
                    <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    {items.map((it, idx) => (
                      <Line key={it.ticker} type="monotone" dataKey={it.ticker} stroke={LINE_COLORS[idx % LINE_COLORS.length]} strokeWidth={2.2} dot={false} />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
