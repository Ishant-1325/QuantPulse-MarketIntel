import React, { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts';
import { Loader2, PieChart, Play } from 'lucide-react';
import { api } from '../api';
import type { PortfolioResponse } from '../types';

export function PortfolioView() {
  const [tickerText, setTickerText] = useState('TCS.NS, INFY.NS, HDFCBANK.NS, RELIANCE.NS, ITC.NS');
  const [period, setPeriod] = useState('2y');
  const [rf, setRf] = useState(4.0);
  const [data, setData] = useState<PortfolioResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleRun = async () => {
    setLoading(true);
    setError('');
    try {
      const tickers = tickerText
        .split(/[,\s]+/)
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean);
      const res = await api.runPortfolio({ tickers, period, risk_free_rate: rf / 100 });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Optimization failed');
    } finally {
      setLoading(false);
    }
  };

  React.useEffect(() => {
    handleRun();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const weightChartData =
    data?.tickers.map((sym) => {
      const obj: Record<string, string | number> = { ticker: sym };
      for (const a of data.allocations) obj[a.id] = a.weights[sym] ?? 0;
      return obj;
    }) ?? [];

  return (
    <div className="flex flex-col gap-5">
      <section className="qp-card-static p-5 flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-bold flex items-center gap-2">
              <PieChart className="w-5 h-5" style={{ color: 'var(--accent)' }} />
              Portfolio Optimization &amp; Correlation Lab
            </h1>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Markowitz Minimum-Variance, Max-Sharpe (Tangency), and Equal-Risk-Contribution (Risk Parity) via SLSQP
            </p>
          </div>
          <button
            type="button"
            onClick={handleRun}
            disabled={loading}
            className="px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-2 cursor-pointer disabled:opacity-60"
            style={{ background: 'var(--accent)', color: '#06111e' }}
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            Optimize Portfolio
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-12 gap-3 text-xs">
          <label className="md:col-span-7 flex flex-col gap-1">
            <span style={{ color: 'var(--ink-secondary)' }}>Basket Tickers (2–12 equities, comma-separated)</span>
            <input
              value={tickerText}
              onChange={(e) => setTickerText(e.target.value)}
              className="rounded-xl px-3 py-2 border font-mono-num text-xs outline-none"
              style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
            />
          </label>
          <label className="md:col-span-3 flex flex-col gap-1">
            <span style={{ color: 'var(--ink-secondary)' }}>Lookback Period</span>
            <select
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
              className="rounded-xl px-3 py-2 border text-xs"
              style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
            >
              <option value="1y">1 Year</option>
              <option value="2y">2 Years</option>
              <option value="3y">3 Years</option>
              <option value="5y">5 Years</option>
            </select>
          </label>
          <label className="md:col-span-2 flex flex-col gap-1">
            <span style={{ color: 'var(--ink-secondary)' }}>Risk-Free %</span>
            <input
              type="number"
              step={0.25}
              min={0}
              max={12}
              value={rf}
              onChange={(e) => setRf(Number(e.target.value))}
              className="rounded-xl px-3 py-2 border font-mono-num text-xs outline-none"
              style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
            />
          </label>
        </div>

        {error && (
          <div className="text-xs px-3 py-2 rounded-lg" style={{ background: 'color-mix(in srgb, var(--bear) 14%, transparent)', color: 'var(--bear)' }}>
            {error}
          </div>
        )}
      </section>

      {data && (
        <>
          <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
            {data.allocations.map((a) => (
              <div key={a.id} className="qp-card p-4">
                <div className="text-xs font-bold" style={{ color: a.id === 'max_sharpe' ? 'var(--bull)' : 'var(--accent)' }}>
                  {a.name}
                </div>
                <div className="font-mono-num text-2xl font-extrabold mt-1">SR {a.sharpe.toFixed(2)}</div>
                <div className="grid grid-cols-3 gap-1 mt-2 text-[11px] font-mono-num" style={{ color: 'var(--ink-secondary)' }}>
                  <div>Ret {a.ann_return_pct}%</div>
                  <div>Vol {a.ann_volatility_pct}%</div>
                  <div style={{ color: 'var(--bear)' }}>DD {a.max_drawdown_pct}%</div>
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <div className="xl:col-span-6 qp-card p-4">
              <h2 className="text-sm font-bold mb-1">Efficient Frontier Simulation (360 Dirichlet Portfolios)</h2>
              <p className="text-xs mb-2" style={{ color: 'var(--ink-muted)' }}>
                Annualized Volatility % (X) vs Return % (Y) · {data.trading_days} aligned trading days
              </p>
              <div className="h-[290px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart margin={{ top: 10, right: 16, bottom: 10, left: 0 }}>
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                    <XAxis type="number" dataKey="vol_pct" name="Vol %" unit="%" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                    <YAxis type="number" dataKey="ret_pct" name="Ret %" unit="%" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                    <ZAxis type="number" dataKey="sharpe" range={[22, 60]} name="Sharpe" />
                    <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                    <Scatter name="Feasible Cloud" data={data.frontier_cloud} fill="#38bdf8" fillOpacity={0.45} />
                    <Scatter
                      name="Optimal Strategies"
                      data={data.allocations.map((a) => ({ vol_pct: a.ann_volatility_pct, ret_pct: a.ann_return_pct, sharpe: a.sharpe }))}
                      fill="#10b981"
                    />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="xl:col-span-6 qp-card p-4">
              <h2 className="text-sm font-bold mb-1">Optimal Weight Allocations (%)</h2>
              <p className="text-xs mb-2" style={{ color: 'var(--ink-muted)' }}>
                Long-only constrained (∑w = 100%)
              </p>
              <div className="h-[290px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={weightChartData}>
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                    <XAxis dataKey="ticker" tick={{ fill: '#cbd5e1', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} unit="%" />
                    <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                    <Bar dataKey="max_sharpe" name="Max Sharpe" fill="#10b981" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="risk_parity" name="Risk Parity" fill="#38bdf8" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="min_var" name="Min Variance" fill="#a78bfa" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <div className="xl:col-span-5 qp-card p-4 overflow-x-auto">
              <h2 className="text-sm font-bold mb-3">Pairwise Return Correlation Matrix</h2>
              <table className="w-full text-[11px] font-mono-num border-collapse">
                <thead>
                  <tr>
                    <th className="p-1.5" />
                    {data.tickers.map((t) => (
                      <th key={t} className="p-1.5 font-semibold" style={{ color: 'var(--ink-muted)' }}>
                        {t.replace('.NS', '')}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.correlation_matrix.map((row, i) => (
                    <tr key={i}>
                      <th className="p-1.5 text-left font-semibold" style={{ color: 'var(--ink-muted)' }}>
                        {data.tickers[i].replace('.NS', '')}
                      </th>
                      {row.map((val, j) => {
                        const alpha = Math.min(Math.abs(val) * 0.72 + 0.08, 0.85);
                        const bg = val >= 0 ? `rgba(16, 185, 129, ${alpha})` : `rgba(244, 63, 94, ${alpha})`;
                        return (
                          <td
                            key={j}
                            className="p-2 text-center font-bold border"
                            style={{ background: bg, borderColor: 'var(--bg-surface)', color: Math.abs(val) > 0.45 ? '#06111e' : 'var(--ink-primary)' }}
                          >
                            {val.toFixed(2)}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="xl:col-span-7 qp-card p-4">
              <h2 className="text-sm font-bold mb-1">Normalized Portfolio Equity Comparison (Base = 100)</h2>
              <p className="text-xs mb-2" style={{ color: 'var(--ink-muted)' }}>
                Historical in-sample comparison across allocation schemes
              </p>
              <div className="h-[250px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.curves}>
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={40} />
                    <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={['auto', 'auto']} />
                    <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                    <Line type="monotone" dataKey="max_sharpe" name="Max Sharpe" stroke="#10b981" strokeWidth={2.2} dot={false} />
                    <Line type="monotone" dataKey="risk_parity" name="Risk Parity" stroke="#38bdf8" strokeWidth={1.8} dot={false} />
                    <Line type="monotone" dataKey="min_var" name="Min Variance" stroke="#a78bfa" strokeWidth={1.6} dot={false} />
                    <Line type="monotone" dataKey="equal_weight" name="Equal Weight" stroke="#94a3b8" strokeDasharray="4 3" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
