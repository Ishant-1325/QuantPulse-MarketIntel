import React, { useState } from 'react';
import { Loader2, Radar, Search } from 'lucide-react';
import { api } from '../api';
import { SortableTable, type ColumnDef } from '../components/SortableTable';
import { Sparkline } from '../components/Sparkline';
import type { ScreenerRow } from '../types';

interface Props {
  onOpenTicker: (ticker: string) => void;
}

export function ScreenerView({ onOpenTicker }: Props) {
  const [universe, setUniverse] = useState('nifty_leaders');
  const [custom, setCustom] = useState('');
  const [horizon, setHorizon] = useState(5);
  const [rows, setRows] = useState<ScreenerRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [hasScanned, setHasScanned] = useState(false);

  const runScan = async (univ = universe) => {
    setLoading(true);
    setError('');
    try {
      const customList =
        univ === 'custom'
          ? custom
              .split(/[,\s]+/)
              .map((s) => s.trim().toUpperCase())
              .filter(Boolean)
          : undefined;
      const res = await api.runScreener({
        universe: univ === 'custom' ? undefined : univ,
        tickers: customList,
        period: '3y',
        horizon,
      });
      setRows(res.rows);
      setHasScanned(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Scan failed');
    } finally {
      setLoading(false);
    }
  };

  const cols: ColumnDef<ScreenerRow>[] = [
    {
      key: 'ticker',
      label: 'Ticker',
      type: 'string',
      sortValue: (r) => r.ticker,
      render: (r) => (
        <div>
          <div className="font-mono-num font-bold">{r.ticker}</div>
          <div className="text-[11px] truncate max-w-[160px]" style={{ color: 'var(--ink-muted)' }}>
            {r.name}
          </div>
        </div>
      ),
    },
    {
      key: 'sparkline',
      label: '30D Trend',
      sortable: false,
      render: (r) => <Sparkline data={r.sparkline} width={78} height={24} positive={r.change_21d_pct >= 0} />,
    },
    {
      key: 'price',
      label: 'Price',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.price,
      render: (r) => <span className="font-mono-num font-semibold">{r.currency_symbol}{r.price.toFixed(2)}</span>,
    },
    {
      key: 'change_1d_pct',
      label: '1D %',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.change_1d_pct,
      render: (r) => (
        <span className="font-mono-num font-semibold" style={{ color: r.change_1d_pct >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
          {r.change_1d_pct >= 0 ? '+' : ''}{r.change_1d_pct.toFixed(2)}%
        </span>
      ),
    },
    {
      key: 'quantpulse_score',
      label: 'QP Score',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.quantpulse_score,
      render: (r) => (
        <div className="flex items-center justify-end gap-2">
          <div className="w-12 h-2 rounded-full overflow-hidden hidden sm:block" style={{ background: 'var(--bg-elevated)' }}>
            <div
              className="h-full rounded-full"
              style={{
                width: `${r.quantpulse_score}%`,
                background: r.quantpulse_score >= 62 ? '#10b981' : r.quantpulse_score <= 40 ? '#f43f5e' : '#f59e0b',
              }}
            />
          </div>
          <span className="font-mono-num font-bold">{r.quantpulse_score}</span>
        </div>
      ),
    },
    {
      key: 'prob_up',
      label: 'P(UP)',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.prob_up,
      render: (r) => (
        <span className="font-mono-num font-semibold" style={{ color: r.prob_up >= 0.54 ? 'var(--bull)' : r.prob_up <= 0.46 ? 'var(--bear)' : 'var(--ink-primary)' }}>
          {(r.prob_up * 100).toFixed(1)}%
        </span>
      ),
    },
    {
      key: 'conformal_verdict',
      label: 'ACI Set',
      type: 'string',
      sortValue: (r) => r.conformal_verdict,
      render: (r) => (
        <span
          className="qp-pill text-[10px]"
          style={{
            color: r.conformal_verdict === 'UP' ? 'var(--bull)' : r.conformal_verdict === 'DOWN' ? 'var(--bear)' : 'var(--warn)',
            background: 'var(--bg-elevated)',
          }}
        >
          {r.conformal_verdict}
        </span>
      ),
    },
    {
      key: 'regime_name',
      label: 'Regime',
      type: 'string',
      sortValue: (r) => r.regime_name,
      render: (r) => (
        <span className="text-xs font-semibold whitespace-nowrap" style={{ color: r.regime_color }}>
          ● {r.regime_name}
        </span>
      ),
    },
    {
      key: 'roc_auc',
      label: 'OOS AUC',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.roc_auc,
      render: (r) => <span className="font-mono-num">{r.roc_auc.toFixed(3)}</span>,
    },
    {
      key: 'oos_sharpe',
      label: 'Sharpe',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.oos_sharpe,
      render: (r) => <span className="font-mono-num font-semibold">{r.oos_sharpe.toFixed(2)}</span>,
    },
    {
      key: 'yz_vol_pct',
      label: 'YZ Vol',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.yz_vol_pct,
      render: (r) => <span className="font-mono-num">{r.yz_vol_pct.toFixed(1)}%</span>,
    },
  ];

  return (
    <div className="flex flex-col gap-5">
      <section className="qp-card-static p-5 flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-bold flex items-center gap-2">
              <Radar className="w-5 h-5" style={{ color: 'var(--accent)' }} />
              Multi-Asset Quantitative Opportunity Screener
            </h1>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Batch purged walk-forward scans across NSE NIFTY Leaders, US Mega-Cap Tech, your Watchlist, or custom tickers
            </p>
          </div>
          <button
            type="button"
            onClick={() => runScan()}
            disabled={loading}
            className="px-4 py-2.5 rounded-xl text-xs font-semibold flex items-center gap-2 cursor-pointer disabled:opacity-60"
            style={{ background: 'var(--accent)', color: '#06111e' }}
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
            {loading ? 'Scanning Universe…' : 'Run Live Scan'}
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: 'nifty_leaders', label: 'NSE NIFTY Leaders' },
            { id: 'us_megacap', label: 'US Mega-Cap Tech' },
            { id: 'watchlist', label: 'My Watchlist' },
            { id: 'custom', label: 'Custom List' },
          ].map((u) => (
            <button
              key={u.id}
              type="button"
              onClick={() => setUniverse(u.id)}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer"
              style={{
                background: universe === u.id ? 'color-mix(in srgb, var(--accent) 16%, transparent)' : 'var(--bg-elevated)',
                borderColor: universe === u.id ? 'var(--accent)' : 'var(--border-subtle)',
                color: universe === u.id ? 'var(--accent)' : 'var(--ink-secondary)',
              }}
            >
              {u.label}
            </button>
          ))}

          <label className="ml-auto flex items-center gap-2 text-xs" style={{ color: 'var(--ink-secondary)' }}>
            Horizon:
            <select
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
              className="rounded-lg px-2.5 py-1.5 border text-xs"
              style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
            >
              <option value={1}>1D</option>
              <option value={5}>5D</option>
              <option value={10}>10D</option>
              <option value={21}>21D</option>
            </select>
          </label>
        </div>

        {universe === 'custom' && (
          <input
            value={custom}
            onChange={(e) => setCustom(e.target.value)}
            placeholder="Comma-separated tickers: TCS.NS, INFY.NS, SBIN.NS, NVDA, AAPL"
            className="rounded-xl px-3.5 py-2.5 text-sm border outline-none font-mono-num"
            style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
          />
        )}

        {error && (
          <div className="text-xs px-3 py-2 rounded-lg" style={{ background: 'color-mix(in srgb, var(--bear) 14%, transparent)', color: 'var(--bear)' }}>
            {error}
          </div>
        )}
      </section>

      <section className="qp-card p-4 flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold">Ranked Opportunity Table {rows.length > 0 ? `(${rows.length} equities)` : ''}</h2>
          <span className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>
            Click any row to open full analysis in Terminal
          </span>
        </div>
        <SortableTable
          caption="Screener ranked equities"
          rows={rows}
          columns={cols}
          rowKey={(r) => r.ticker}
          defaultSortKey="quantpulse_score"
          onRowClick={(r) => onOpenTicker(r.ticker)}
          emptyText={
            loading
              ? 'Training walk-forward models across selected universe (typically 15–30 seconds)…'
              : hasScanned
                ? 'No tickers returned valid data.'
                : 'Select a universe above and click "Run Live Scan" to rank stocks by QuantPulse Score.'
          }
        />
      </section>
    </div>
  );
}
