import React, { useEffect, useState } from 'react';
import { Bell, Briefcase, CheckCircle2, Clock, Download, Plus, Trash2 } from 'lucide-react';
import { api } from '../api';
import { SortableTable, type ColumnDef } from '../components/SortableTable';
import type { AlertItem, AnalysisResponse, PaperTradeItem, RunHistoryItem } from '../types';

interface Props {
  activeData: AnalysisResponse | null;
  onLoadRun: (runId: number) => void;
}

export function JournalView({ activeData, onLoadRun }: Props) {
  const [trades, setTrades] = useState<PaperTradeItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [runs, setRuns] = useState<RunHistoryItem[]>([]);
  const [newTicker, setNewTicker] = useState(activeData?.meta.ticker ?? 'TCS.NS');
  const [newThresh, setNewThresh] = useState(0.60);
  const [msg, setMsg] = useState('');

  const refresh = async () => {
    const [tr, al, ru] = await Promise.all([api.getPaperTrades(), api.getAlerts(), api.getRuns()]);
    setTrades(tr.trades);
    setAlerts(al.alerts);
    setRuns(ru.runs);
  };

  useEffect(() => {
    refresh().catch(() => {});
  }, [activeData?.run_id]);

  const openTrades = trades.filter((t) => t.status === 'OPEN');
  const totalUnrealized = trades.reduce((acc, t) => acc + t.unrealized_pnl, 0);

  const handleClose = async (t: PaperTradeItem) => {
    await api.closePaperTrade(t.id, t.current_price);
    setMsg(`Closed ${t.ticker} @ ${t.current_price}`);
    await refresh();
  };

  const handleAddAlert = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.createAlert(newTicker, 'PROB_UP_ABOVE', newThresh);
    setMsg(`Alert added for ${newTicker.toUpperCase()} ≥ ${Math.round(newThresh * 100)}%`);
    await refresh();
  };

  const handleDelAlert = async (id: number) => {
    await api.deleteAlert(id);
    await refresh();
  };

  const tradeCols: ColumnDef<PaperTradeItem>[] = [
    { key: 'ticker', label: 'Ticker', type: 'string', sortValue: (r) => r.ticker, render: (r) => <span className="font-mono-num font-bold">{r.ticker}</span> },
    { key: 'status', label: 'Status', type: 'string', sortValue: (r) => r.status, render: (r) => <span className="qp-pill text-[10px]" style={{ background: r.status === 'OPEN' ? 'color-mix(in srgb, var(--accent) 16%, transparent)' : 'var(--bg-elevated)', color: r.status === 'OPEN' ? 'var(--accent)' : 'var(--ink-muted)' }}>{r.status}</span> },
    { key: 'quantity', label: 'Qty', type: 'number', align: 'right', sortValue: (r) => r.quantity, render: (r) => <span className="font-mono-num">{r.quantity}</span> },
    { key: 'entry_price', label: 'Entry', type: 'number', align: 'right', sortValue: (r) => r.entry_price, render: (r) => <span className="font-mono-num">{r.entry_price.toFixed(2)}</span> },
    { key: 'current_price', label: 'Mark / Exit', type: 'number', align: 'right', sortValue: (r) => r.current_price, render: (r) => <span className="font-mono-num">{r.current_price.toFixed(2)}</span> },
    {
      key: 'return_pct',
      label: 'Return',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.return_pct,
      render: (r) => (
        <span className="font-mono-num font-bold" style={{ color: r.return_pct >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
          {r.return_pct >= 0 ? '+' : ''}{r.return_pct.toFixed(2)}%
        </span>
      ),
    },
    {
      key: 'unrealized_pnl',
      label: 'P&L',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.unrealized_pnl,
      render: (r) => (
        <span className="font-mono-num font-semibold" style={{ color: r.unrealized_pnl >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
          {r.unrealized_pnl >= 0 ? '+' : ''}{r.unrealized_pnl.toFixed(2)}
        </span>
      ),
    },
    {
      key: 'action',
      label: 'Action',
      sortable: false,
      align: 'right',
      render: (r) =>
        r.status === 'OPEN' ? (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              handleClose(r);
            }}
            className="px-2.5 py-1 rounded-lg text-[11px] font-semibold border cursor-pointer"
            style={{ borderColor: 'var(--border-strong)', background: 'var(--bg-elevated)' }}
          >
            Close
          </button>
        ) : (
          <span className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>Settled</span>
        ),
    },
  ];

  const runCols: ColumnDef<RunHistoryItem>[] = [
    { key: 'ticker', label: 'Ticker', type: 'string', sortValue: (r) => r.ticker, render: (r) => <span className="font-mono-num font-bold">{r.ticker}</span> },
    { key: 'created_at', label: 'Timestamp', type: 'string', sortValue: (r) => r.created_at, render: (r) => <span className="font-mono-num text-[11px]" style={{ color: 'var(--ink-muted)' }}>{r.created_at.replace('T', ' ')}</span> },
    { key: 'horizon', label: 'Setup', type: 'number', sortValue: (r) => r.horizon, render: (r) => <span className="text-xs">{r.period} · {r.horizon}D · {r.label_method.replace('_', '-')}</span> },
    { key: 'prob_up', label: 'P(UP)', type: 'number', align: 'right', sortValue: (r) => r.prob_up, render: (r) => <span className="font-mono-num font-semibold">{(r.prob_up * 100).toFixed(1)}%</span> },
    { key: 'conformal_verdict', label: 'ACI', type: 'string', sortValue: (r) => r.conformal_verdict, render: (r) => <span className="qp-pill text-[10px]" style={{ background: 'var(--bg-elevated)' }}>{r.conformal_verdict}</span> },
    { key: 'roc_auc', label: 'AUC', type: 'number', align: 'right', sortValue: (r) => r.roc_auc, render: (r) => <span className="font-mono-num">{r.roc_auc.toFixed(3)}</span> },
    { key: 'sharpe', label: 'Sharpe', type: 'number', align: 'right', sortValue: (r) => r.sharpe, render: (r) => <span className="font-mono-num">{r.sharpe.toFixed(2)}</span> },
    { key: 'quantpulse_score', label: 'Score', type: 'number', align: 'right', sortValue: (r) => r.quantpulse_score, render: (r) => <span className="font-mono-num font-bold">{r.quantpulse_score}</span> },
    {
      key: 'export',
      label: 'Tear Sheet',
      sortable: false,
      align: 'right',
      render: (r) => (
        <a
          href={`/api/v1/runs/${r.id}/tearsheet`}
          target="_blank"
          rel="noreferrer"
          onClick={(e) => e.stopPropagation()}
          className="inline-flex items-center gap-1 text-xs font-semibold"
          style={{ color: 'var(--accent)' }}
        >
          <Download className="w-3.5 h-3.5" /> HTML
        </a>
      ),
    },
  ];

  return (
    <div className="flex flex-col gap-5">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="qp-card p-4">
          <div className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--ink-muted)' }}>Open Paper Positions</div>
          <div className="text-2xl font-extrabold font-mono-num mt-1">{openTrades.length}</div>
        </div>
        <div className="qp-card p-4">
          <div className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--ink-muted)' }}>Cumulative Mark-to-Market P&amp;L</div>
          <div className="text-2xl font-extrabold font-mono-num mt-1" style={{ color: totalUnrealized >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
            {totalUnrealized >= 0 ? '+' : ''}{totalUnrealized.toFixed(2)}
          </div>
        </div>
        <div className="qp-card p-4">
          <div className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--ink-muted)' }}>Active Signal Alerts</div>
          <div className="text-2xl font-extrabold font-mono-num mt-1">{alerts.length}</div>
        </div>
      </div>

      {msg && (
        <div className="px-4 py-2 rounded-xl text-xs flex items-center gap-2 border" style={{ background: 'color-mix(in srgb, var(--bull) 12%, transparent)', borderColor: 'var(--bull)', color: 'var(--bull)' }}>
          <CheckCircle2 className="w-4 h-4" /> {msg}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <section className="xl:col-span-8 qp-card p-4 flex flex-col gap-3">
          <h2 className="text-sm font-bold flex items-center gap-2">
            <Briefcase className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            Paper Trading Journal
          </h2>
          <SortableTable
            caption="Paper trading positions"
            rows={trades}
            columns={tradeCols}
            rowKey={(r) => r.id}
            emptyText="No paper trades yet. Open the Terminal view and click 'Paper Trade' to log a simulated position from live AI signals."
          />
        </section>

        <section className="xl:col-span-4 qp-card p-4 flex flex-col gap-3">
          <h2 className="text-sm font-bold flex items-center gap-2">
            <Bell className="w-4 h-4" style={{ color: 'var(--warn)' }} />
            Conviction Signal Alerts
          </h2>
          <form onSubmit={handleAddAlert} className="flex flex-col gap-2">
            <div className="flex gap-2">
              <input
                value={newTicker}
                onChange={(e) => setNewTicker(e.target.value)}
                placeholder="Ticker"
                className="flex-1 rounded-lg px-3 py-2 border font-mono-num text-xs outline-none"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              />
              <input
                type="number"
                step={0.01}
                min={0.5}
                max={0.95}
                value={newThresh}
                onChange={(e) => setNewThresh(Number(e.target.value))}
                className="w-20 rounded-lg px-2 py-2 border font-mono-num text-xs outline-none"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              />
              <button type="submit" aria-label="Add alert" className="px-3 py-2 rounded-lg cursor-pointer" style={{ background: 'var(--accent)', color: '#06111e' }}>
                <Plus className="w-4 h-4" />
              </button>
            </div>
          </form>

          <div className="flex flex-col gap-2 max-h-60 overflow-y-auto">
            {alerts.map((a) => (
              <div
                key={a.id}
                className="flex items-center justify-between p-2.5 rounded-xl border text-xs"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}
              >
                <div>
                  <span className="font-mono-num font-bold mr-2">{a.ticker}</span>
                  <span style={{ color: 'var(--ink-secondary)' }}>P(UP) ≥ {(a.threshold * 100).toFixed(0)}%</span>
                </div>
                <button type="button" onClick={() => handleDelAlert(a.id)} aria-label="Delete alert" className="p-1 cursor-pointer" style={{ color: 'var(--bear)' }}>
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="qp-card p-4 flex flex-col gap-3">
        <div>
          <h2 className="text-sm font-bold flex items-center gap-2">
            <Clock className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            Saved Analysis Run History
          </h2>
          <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
            Persisted in SQLite — click any historical run to reload its full charts &amp; SHAP analysis instantly
          </p>
        </div>
        <SortableTable
          caption="Saved analysis runs"
          rows={runs}
          columns={runCols}
          rowKey={(r) => r.id}
          onRowClick={(r) => onLoadRun(r.id)}
          emptyText="No runs saved yet."
        />
      </section>
    </div>
  );
}
