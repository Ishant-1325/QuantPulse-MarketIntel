import React, { useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { RefreshCw, ShieldCheck, SlidersHorizontal } from 'lucide-react';
import { api } from '../api';
import { SortableTable, type ColumnDef } from '../components/SortableTable';
import type { AnalysisResponse, BacktestPayload, BacktestStrategy } from '../types';

interface Props {
  data: AnalysisResponse;
}

export function BacktestView({ data }: Props) {
  const sym = data.meta.currency_symbol;
  const [bt, setBt] = useState<BacktestPayload>(data.backtest);
  const [capital, setCapital] = useState(data.backtest.params.initial_capital);
  const [commBps, setCommBps] = useState(data.backtest.params.commission_bps);
  const [slipBps, setSlipBps] = useState(data.backtest.params.slippage_bps);
  const [entryThresh, setEntryThresh] = useState(data.backtest.params.entry_threshold);
  const [metaThresh, setMetaThresh] = useState(data.backtest.params.meta_threshold);
  const [useConformal, setUseConformal] = useState(data.backtest.params.use_conformal_filter);
  const [volSizing, setVolSizing] = useState(data.backtest.params.vol_target_sizing);
  const [replaying, setReplaying] = useState(false);

  // Sync if user runs a brand-new ticker analysis
  React.useEffect(() => {
    setBt(data.backtest);
    setCapital(data.backtest.params.initial_capital);
    setCommBps(data.backtest.params.commission_bps);
    setSlipBps(data.backtest.params.slippage_bps);
    setEntryThresh(data.backtest.params.entry_threshold);
    setMetaThresh(data.backtest.params.meta_threshold);
    setUseConformal(data.backtest.params.use_conformal_filter);
    setVolSizing(data.backtest.params.vol_target_sizing);
  }, [data.meta.ticker, data.meta.data_end, data.backtest]);

  const handleReplay = async () => {
    setReplaying(true);
    try {
      const updated = await api.replayBacktest({
        oos_replay: data.oos_replay,
        initial_capital: capital,
        commission_bps: commBps,
        slippage_bps: slipBps,
        tax_bps: data.backtest.params.tax_bps,
        entry_threshold: entryThresh,
        meta_threshold: metaThresh,
        use_conformal_filter: useConformal,
        vol_target_sizing: volSizing,
      });
      setBt(updated);
    } finally {
      setReplaying(false);
    }
  };

  const qp = bt.strategies[0];
  const mc = bt.monte_carlo;

  const stratCols: ColumnDef<BacktestStrategy>[] = [
    { key: 'name', label: 'Strategy', type: 'string', sortValue: (s) => s.name, render: (s) => <span className="font-semibold">{s.name}</span> },
    {
      key: 'total_return_pct',
      label: 'Total Ret',
      type: 'number',
      align: 'right',
      sortValue: (s) => s.total_return_pct,
      render: (s) => (
        <span className="font-mono-num font-bold" style={{ color: s.total_return_pct >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
          {s.total_return_pct >= 0 ? '+' : ''}{s.total_return_pct.toFixed(2)}%
        </span>
      ),
    },
    { key: 'cagr_pct', label: 'CAGR', type: 'number', align: 'right', sortValue: (s) => s.cagr_pct, render: (s) => <span className="font-mono-num">{s.cagr_pct.toFixed(2)}%</span> },
    { key: 'sharpe', label: 'Sharpe', type: 'number', align: 'right', sortValue: (s) => s.sharpe, render: (s) => <span className="font-mono-num font-semibold">{s.sharpe.toFixed(3)}</span> },
    { key: 'sortino', label: 'Sortino', type: 'number', align: 'right', sortValue: (s) => s.sortino, render: (s) => <span className="font-mono-num">{s.sortino.toFixed(3)}</span> },
    {
      key: 'max_drawdown_pct',
      label: 'Max DD',
      type: 'number',
      align: 'right',
      sortValue: (s) => s.max_drawdown_pct,
      render: (s) => <span className="font-mono-num" style={{ color: 'var(--bear)' }}>{s.max_drawdown_pct.toFixed(2)}%</span>,
    },
    { key: 'var_95_pct', label: 'VaR 95%', type: 'number', align: 'right', sortValue: (s) => s.var_95_pct, render: (s) => <span className="font-mono-num">{s.var_95_pct.toFixed(2)}%</span> },
    { key: 'exposure_pct', label: 'Exposure', type: 'number', align: 'right', sortValue: (s) => s.exposure_pct, render: (s) => <span className="font-mono-num">{s.exposure_pct.toFixed(1)}%</span> },
    {
      key: 'dsr',
      label: 'DSR',
      type: 'number',
      align: 'right',
      sortValue: (s) => s.dsr,
      render: (s) => (
        <span className="font-mono-num font-semibold" style={{ color: s.dsr >= 0.7 ? 'var(--bull)' : s.dsr >= 0.4 ? 'var(--warn)' : 'var(--bear)' }}>
          {s.dsr.toFixed(3)}
        </span>
      ),
    },
  ];

  const ledgerCols: ColumnDef<BacktestPayload['ledger'][number]>[] = [
    { key: 'id', label: '#', type: 'number', sortValue: (r) => r.id, render: (r) => <span className="font-mono-num" style={{ color: 'var(--ink-muted)' }}>{r.id}</span> },
    { key: 'entry_date', label: 'Entry', type: 'string', sortValue: (r) => r.entry_date, render: (r) => <span className="font-mono-num text-xs">{r.entry_date}</span> },
    { key: 'exit_date', label: 'Exit', type: 'string', sortValue: (r) => r.exit_date, render: (r) => <span className="font-mono-num text-xs">{r.exit_date}</span> },
    { key: 'holding_days', label: 'Days', type: 'number', align: 'right', sortValue: (r) => r.holding_days, render: (r) => <span className="font-mono-num">{r.holding_days}</span> },
    { key: 'size_pct', label: 'Size', type: 'number', align: 'right', sortValue: (r) => r.size_pct, render: (r) => <span className="font-mono-num">{r.size_pct}%</span> },
    { key: 'entry_price', label: 'Entry Px', type: 'number', align: 'right', sortValue: (r) => r.entry_price, render: (r) => <span className="font-mono-num">{sym}{r.entry_price.toFixed(2)}</span> },
    { key: 'exit_price', label: 'Exit Px', type: 'number', align: 'right', sortValue: (r) => r.exit_price, render: (r) => <span className="font-mono-num">{sym}{r.exit_price.toFixed(2)}</span> },
    {
      key: 'net_return_pct',
      label: 'Net Ret',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.net_return_pct,
      render: (r) => (
        <span className="font-mono-num font-bold" style={{ color: r.net_return_pct >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
          {r.net_return_pct >= 0 ? '+' : ''}{r.net_return_pct.toFixed(2)}%
        </span>
      ),
    },
    { key: 'cost_pct', label: 'Cost', type: 'number', align: 'right', sortValue: (r) => r.cost_pct, render: (r) => <span className="font-mono-num text-xs" style={{ color: 'var(--ink-muted)' }}>{r.cost_pct.toFixed(3)}%</span> },
    { key: 'regime', label: 'Regime', type: 'string', sortValue: (r) => r.regime, render: (r) => <span className="text-xs">{r.regime}</span> },
  ];

  return (
    <div className="flex flex-col gap-5">
      {/* Interactive Friction & Strategy Control Bar */}
      <section className="qp-card-static p-5 flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-lg font-bold flex items-center gap-2">
              <SlidersHorizontal className="w-4 h-4" style={{ color: 'var(--accent)' }} />
              Friction-Aware Event-Driven Backtest Lab
            </h1>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Adjust commission, slippage, thresholds, and ACI conformal filtering — instant zero-retrain replay on cached OOS signals
            </p>
          </div>
          <button
            type="button"
            onClick={handleReplay}
            disabled={replaying}
            className="px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 cursor-pointer disabled:opacity-60"
            style={{ background: 'var(--accent)', color: '#06111e' }}
          >
            <RefreshCw className={`w-3.5 h-3.5 ${replaying ? 'animate-spin' : ''}`} />
            {replaying ? 'Replaying…' : 'Replay Backtest'}
          </button>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-6 gap-4 text-xs">
          <label className="flex flex-col gap-1.5">
            <span className="flex justify-between" style={{ color: 'var(--ink-secondary)' }}>
              Commission <strong className="font-mono-num">{commBps} bps</strong>
            </span>
            <input type="range" className="qp-range" min={0} max={25} step={0.5} value={commBps} onChange={(e) => setCommBps(Number(e.target.value))} />
          </label>

          <label className="flex flex-col gap-1.5">
            <span className="flex justify-between" style={{ color: 'var(--ink-secondary)' }}>
              Slippage <strong className="font-mono-num">{slipBps} bps</strong>
            </span>
            <input type="range" className="qp-range" min={0} max={30} step={0.5} value={slipBps} onChange={(e) => setSlipBps(Number(e.target.value))} />
          </label>

          <label className="flex flex-col gap-1.5">
            <span className="flex justify-between" style={{ color: 'var(--ink-secondary)' }}>
              Entry P(UP) <strong className="font-mono-num">{(entryThresh * 100).toFixed(0)}%</strong>
            </span>
            <input type="range" className="qp-range" min={0.45} max={0.68} step={0.01} value={entryThresh} onChange={(e) => setEntryThresh(Number(e.target.value))} />
          </label>

          <label className="flex flex-col gap-1.5">
            <span className="flex justify-between" style={{ color: 'var(--ink-secondary)' }}>
              Meta Gate <strong className="font-mono-num">{(metaThresh * 100).toFixed(0)}%</strong>
            </span>
            <input type="range" className="qp-range" min={0.35} max={0.70} step={0.01} value={metaThresh} onChange={(e) => setMetaThresh(Number(e.target.value))} />
          </label>

          <label className="flex items-center gap-2 p-2.5 rounded-xl border cursor-pointer" style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-elevated)' }}>
            <input type="checkbox" checked={useConformal} onChange={(e) => setUseConformal(e.target.checked)} />
            <span className="font-medium">ACI Conformal Filter</span>
          </label>

          <label className="flex items-center gap-2 p-2.5 rounded-xl border cursor-pointer" style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-elevated)' }}>
            <input type="checkbox" checked={volSizing} onChange={(e) => setVolSizing(e.target.checked)} />
            <span className="font-medium">Vol-Target Sizing</span>
          </label>
        </div>
      </section>

      {/* Equity Curve + DSR Honesty Audit */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-8 qp-card p-4">
          <div className="flex items-center justify-between mb-2">
            <div>
              <h2 className="text-sm font-bold">Out-of-Sample Cumulative Equity Curves ({sym}{capital.toLocaleString()} base)</h2>
              <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                One-way friction: {bt.params.one_way_cost_bps} bps (comm + slippage + statutory tax)
              </p>
            </div>
          </div>
          <div className="h-[340px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={bt.curves} margin={{ top: 10, right: 16, left: 6, bottom: 0 }}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={40} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={['auto', 'auto']} />
                <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                <Line type="monotone" dataKey="quantpulse" name="QuantPulse (Meta+ACI)" stroke="#10b981" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="primary_ml" name="Primary ML (Raw)" stroke="#38bdf8" strokeWidth={1.6} dot={false} />
                <Line type="monotone" dataKey="sma_rule" name="SMA-20/50 Rule" stroke="#f59e0b" strokeWidth={1.4} strokeDasharray="4 3" dot={false} />
                <Line type="monotone" dataKey="buy_hold" name="Buy & Hold" stroke="#94a3b8" strokeWidth={1.6} dot={false} />
                <Line type="monotone" dataKey="benchmark" name={data.meta.benchmark_name} stroke="#a78bfa" strokeWidth={1.2} strokeDasharray="2 3" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Deflated Sharpe Ratio & Tail Risk Card */}
        <div className="xl:col-span-4 qp-card p-4 flex flex-col gap-3">
          <h2 className="text-sm font-bold flex items-center gap-2">
            <ShieldCheck className="w-4 h-4" style={{ color: 'var(--bull)' }} />
            Anti-Overfitting &amp; Tail-Risk Audit
          </h2>

          <div className="rounded-xl p-3.5 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
            <div className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--ink-muted)' }}>
              Deflated Sharpe Ratio (Bailey &amp; López de Prado)
            </div>
            <div className="flex items-baseline justify-between mt-1">
              <span className="text-3xl font-extrabold font-mono-num" style={{ color: qp.dsr >= 0.7 ? 'var(--bull)' : qp.dsr >= 0.4 ? 'var(--warn)' : 'var(--bear)' }}>
                {qp.dsr.toFixed(3)}
              </span>
              <span className="text-xs font-mono-num" style={{ color: 'var(--ink-secondary)' }}>
                PSR: {qp.psr.toFixed(3)}
              </span>
            </div>
            <p className="text-[11px] mt-1.5" style={{ color: 'var(--ink-muted)' }}>
              Haircut penalizes <strong>{bt.params.n_trials_dsr} independent model trials</strong> (expected max null SR = {qp.expected_max_sr}).
            </p>
          </div>

          <div className="grid grid-cols-2 gap-2.5 text-xs">
            {[
              { k: 'CVaR (95% ES)', v: `${qp.cvar_95_pct.toFixed(2)}%` },
              { k: 'Win Rate (Active)', v: `${qp.win_rate_pct.toFixed(1)}%` },
              { k: 'Profit Factor', v: `${qp.profit_factor.toFixed(2)}x` },
              { k: 'Alpha (Ann.)', v: `${qp.alpha_ann_pct >= 0 ? '+' : ''}${qp.alpha_ann_pct.toFixed(2)}%` },
              { k: 'Beta vs Index', v: `${qp.beta.toFixed(2)}x` },
              { k: 'Cost Paid', v: `${sym}${qp.total_cost_paid.toLocaleString()}` },
            ].map((m) => (
              <div key={m.k} className="rounded-lg p-2.5 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>{m.k}</div>
                <div className="font-mono-num font-bold text-sm mt-0.5">{m.v}</div>
              </div>
            ))}
          </div>

          <div className="text-[11px] rounded-lg p-2.5 border" style={{ borderColor: 'var(--border-subtle)', color: 'var(--ink-secondary)' }}>
            Turnover: <strong className="font-mono-num">{qp.turnover_x.toFixed(1)}x</strong> · Max DD Duration: <strong className="font-mono-num">{qp.max_dd_duration_days}</strong> trading days
          </div>
        </div>
      </div>

      {/* Drawdown Underwater & Monte Carlo Fan */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <div className="qp-card p-4">
          <h2 className="text-sm font-bold mb-1">Underwater Drawdown Profile (%)</h2>
          <p className="text-xs mb-2" style={{ color: 'var(--ink-muted)' }}>
            QuantPulse (emerald) vs Buy &amp; Hold (rose) peak-to-trough losses
          </p>
          <div className="h-[240px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={bt.curves}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={45} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                <Area type="monotone" dataKey="dd_buy_hold" name="Buy & Hold DD %" stroke="#f43f5e" fill="#f43f5e" fillOpacity={0.14} />
                <Area type="monotone" dataKey="dd_quantpulse" name="QuantPulse DD %" stroke="#10b981" fill="#10b981" fillOpacity={0.22} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="qp-card p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
            <div>
              <h2 className="text-sm font-bold">Monte Carlo Block-Bootstrap ({mc.n_simulations} Paths)</h2>
              <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                P5–P95 equity cone over {mc.horizon_days}D · Preserves volatility clustering
              </p>
            </div>
            <div className="flex gap-2 text-[11px] font-mono-num">
              <span className="qp-pill" style={{ background: 'color-mix(in srgb, var(--bull) 14%, transparent)', color: 'var(--bull)' }}>
                P(Profit) {mc.prob_profit_pct}%
              </span>
              <span className="qp-pill" style={{ background: 'color-mix(in srgb, var(--bear) 14%, transparent)', color: 'var(--bear)' }}>
                P(DD≥20%) {mc.prob_drawdown_20_pct}%
              </span>
            </div>
          </div>
          <div className="h-[240px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={mc.fan}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                <XAxis dataKey="day" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={['auto', 'auto']} />
                <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                <Area type="monotone" dataKey="p95" name="95th Pct" stroke="#38bdf8" fill="#38bdf8" fillOpacity={0.12} />
                <Area type="monotone" dataKey="p75" name="75th Pct" stroke="#10b981" fill="#10b981" fillOpacity={0.18} />
                <Line type="monotone" dataKey="p50" name="Median" stroke="#f8fafc" strokeWidth={2} dot={false} />
                <Area type="monotone" dataKey="p25" name="25th Pct" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.12} />
                <Line type="monotone" dataKey="p5" name="5th Pct" stroke="#f43f5e" strokeDasharray="3 3" dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Comparative Strategy Table */}
      <section className="qp-card p-4 flex flex-col gap-3">
        <h2 className="text-sm font-bold">Comparative Strategy Performance Summary</h2>
        <SortableTable caption="Strategy comparison table" rows={bt.strategies} columns={stratCols} rowKey={(s) => s.id} defaultSortKey="sharpe" />
      </section>

      {/* Trade-by-Trade Ledger */}
      <section className="qp-card p-4 flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold">QuantPulse Trade-by-Trade Ledger</h2>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Latest {bt.ledger.length} simulated trades with regime context &amp; exact transaction cost deductions
            </p>
          </div>
        </div>
        <SortableTable caption="Backtest trade ledger" rows={bt.ledger} columns={ledgerCols} rowKey={(r) => r.id} defaultSortKey="id" />
      </section>
    </div>
  );
}
