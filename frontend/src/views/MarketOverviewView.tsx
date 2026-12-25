import React, { useEffect, useState } from 'react';
import { ArrowDownRight, ArrowUpRight, CheckCircle2, Clock, RefreshCw } from 'lucide-react';
import { api } from '../api';
import { Sparkline } from '../components/Sparkline';
import { SortableTable, type ColumnDef } from '../components/SortableTable';
import type { MarketOverviewItem, PredictionAccuracyResponse } from '../types';

interface Props {
  onOpenTicker: (ticker: string) => void;
  onNavigate: (tab: string) => void;
}

const FEATURED_EQUITIES = [
  { ticker: 'RELIANCE.NS', name: 'Reliance Industries', sector: 'Energy & Retail', market: 'NSE' },
  { ticker: 'TCS.NS', name: 'Tata Consultancy Services', sector: 'IT Services', market: 'NSE' },
  { ticker: 'HDFCBANK.NS', name: 'HDFC Bank', sector: 'Banking', market: 'NSE' },
  { ticker: 'INFY.NS', name: 'Infosys Limited', sector: 'IT Services', market: 'NSE' },
  { ticker: 'ICICIBANK.NS', name: 'ICICI Bank', sector: 'Banking', market: 'NSE' },
  { ticker: 'TATAMOTORS.NS', name: 'Tata Motors', sector: 'Automobiles', market: 'NSE' },
  { ticker: 'NVDA', name: 'NVIDIA Corp.', sector: 'Semiconductors', market: 'NASDAQ' },
  { ticker: 'AAPL', name: 'Apple Inc.', sector: 'Technology', market: 'NASDAQ' },
  { ticker: 'MSFT', name: 'Microsoft Corp.', sector: 'Technology', market: 'NASDAQ' },
  { ticker: 'GOOGL', name: 'Alphabet Inc.', sector: 'Communication', market: 'NASDAQ' },
  { ticker: 'META', name: 'Meta Platforms', sector: 'Communication', market: 'NASDAQ' },
  { ticker: 'SPY', name: 'SPDR S&P 500 ETF', sector: 'Index ETF', market: 'NYSE' },
];

export function MarketOverviewView({ onOpenTicker, onNavigate }: Props) {
  const [pulse, setPulse] = useState<MarketOverviewItem[]>([]);
  const [updatedAt, setUpdatedAt] = useState('');
  const [acc, setAcc] = useState<PredictionAccuracyResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [mv, ac] = await Promise.all([api.getMarketOverview(), api.getPredictionAccuracy()]);
      setPulse(mv.items);
      setUpdatedAt(mv.updated_at);
      setAcc(ac);
    } catch {
      // handled gracefully by empty states
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const recCols: ColumnDef<PredictionAccuracyResponse['records'][number]>[] = [
    { key: 'ticker', label: 'Ticker', type: 'string', sortValue: (r) => r.ticker, render: (r) => <span className="font-semibold tabular-nums">{r.ticker}</span> },
    { key: 'base_date', label: 'Forecast Date', type: 'string', sortValue: (r) => r.base_date, render: (r) => <span className="text-xs tabular-nums" style={{ color: 'var(--ink-secondary)' }}>{r.base_date}</span> },
    { key: 'target_date', label: 'Target Date', type: 'string', sortValue: (r) => r.target_date, render: (r) => <span className="text-xs tabular-nums" style={{ color: 'var(--ink-muted)' }}>{r.target_date}</span> },
    { key: 'prob_up', label: 'P(UP)', type: 'number', align: 'right', sortValue: (r) => r.prob_up, render: (r) => <span className="font-semibold tabular-nums">{(r.prob_up * 100).toFixed(1)}%</span> },
    { key: 'risk_score', label: 'Risk', type: 'number', align: 'right', sortValue: (r) => r.risk_score, render: (r) => <span className="tabular-nums">{r.risk_score}/100</span> },
    {
      key: 'predicted_dir',
      label: 'Call',
      type: 'string',
      sortValue: (r) => r.predicted_dir,
      render: (r) => (
        <span
          className="qp-pill text-[11px]"
          style={{
            color: r.conformal_verdict === 'ABSTAIN' ? 'var(--warn)' : r.predicted_dir === 'UP' ? 'var(--bull)' : 'var(--bear)',
            background: 'var(--bg-elevated)',
          }}
        >
          {r.conformal_verdict === 'ABSTAIN' ? 'Uncertain' : r.predicted_dir}
        </span>
      ),
    },
    {
      key: 'status',
      label: 'Outcome',
      type: 'string',
      sortValue: (r) => r.status,
      render: (r) =>
        r.status === 'EVALUATED' ? (
          <span className="inline-flex items-center gap-1 text-xs font-semibold" style={{ color: r.is_correct ? 'var(--bull)' : 'var(--bear)' }}>
            <CheckCircle2 className="w-3.5 h-3.5" />
            {r.actual_dir} ({r.actual_return_pct !== undefined && r.actual_return_pct >= 0 ? '+' : ''}{r.actual_return_pct?.toFixed(2)}%)
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 text-xs" style={{ color: 'var(--ink-muted)' }}>
            <Clock className="w-3.5 h-3.5" /> Pending
          </span>
        ),
    },
  ];

  return (
    <div className="flex flex-col gap-5 animate-fade-in">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Market Overview</h1>
          <p className="text-xs mt-0.5" style={{ color: 'var(--ink-muted)' }}>
            Global indices, macro risk indicators, featured equities &amp; live prediction tracking
            {updatedAt ? ` · Last updated ${updatedAt.replace('T', ' ')} UTC` : ''}
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={loading}
          className="px-3 py-1.5 rounded-lg border text-xs font-medium flex items-center gap-1.5 cursor-pointer disabled:opacity-60"
          style={{ background: 'var(--bg-surface)', borderColor: 'var(--border-subtle)' }}
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Pulse
        </button>
      </section>

      {/* Macro & Index Pulse Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {loading && pulse.length === 0
          ? Array.from({ length: 8 }).map((_, i) => (
              <div key={i} className="qp-card-static p-4 h-24 animate-pulse-soft" style={{ background: 'var(--bg-surface)' }} />
            ))
          : pulse.map((item) => {
              const up = item.change_pct >= 0;
              return (
                <button
                  key={item.ticker}
                  type="button"
                  onClick={() => onOpenTicker(item.ticker)}
                  className="qp-card-static p-4 text-left flex flex-col justify-between gap-2 cursor-pointer transition-colors"
                  onMouseEnter={(e) => (e.currentTarget.style.borderColor = 'var(--border-strong)')}
                  onMouseLeave={(e) => (e.currentTarget.style.borderColor = 'var(--border-subtle)')}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="text-xs font-medium" style={{ color: 'var(--ink-muted)' }}>{item.label}</div>
                      <div className="text-lg font-bold tabular-nums mt-0.5">
                        {item.unit === '₹' || item.unit === '$' ? item.unit : ''}
                        {item.price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                        {item.unit === '%' ? '%' : ''}
                      </div>
                    </div>
                    <Sparkline data={item.sparkline} width={64} height={24} positive={up} />
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="inline-flex items-center gap-0.5 font-semibold tabular-nums" style={{ color: up ? 'var(--bull)' : 'var(--bear)' }}>
                      {up ? <ArrowUpRight className="w-3.5 h-3.5" /> : <ArrowDownRight className="w-3.5 h-3.5" />}
                      {up ? '+' : ''}{item.change_pct.toFixed(2)}%
                    </span>
                    <span className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>{item.as_of}</span>
                  </div>
                </button>
              );
            })}
      </div>

      {/* Featured Stocks Grid */}
      <section className="qp-card p-5 flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold">Quick Stock Analysis (48+ Equities Supported)</h2>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Click any stock to open interactive candlestick charts, Risk Score &amp; plain-English AI Summary
            </p>
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => onNavigate('compare')}
              className="px-3 py-1.5 rounded-lg border text-xs font-medium cursor-pointer"
              style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-elevated)' }}
            >
              Compare Stocks
            </button>
            <button
              type="button"
              onClick={() => onNavigate('watchlist')}
              className="px-3 py-1.5 rounded-lg border text-xs font-medium cursor-pointer"
              style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-elevated)' }}
            >
              Open Screener
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {FEATURED_EQUITIES.map((eq) => (
            <button
              key={eq.ticker}
              type="button"
              onClick={() => onOpenTicker(eq.ticker)}
              className="p-3 rounded-lg border text-left flex items-center justify-between gap-2 cursor-pointer transition-colors"
              style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}
              onMouseEnter={(e) => (e.currentTarget.style.borderColor = 'var(--accent)')}
              onMouseLeave={(e) => (e.currentTarget.style.borderColor = 'var(--border-subtle)')}
            >
              <div className="min-w-0">
                <div className="font-semibold text-sm truncate">{eq.ticker}</div>
                <div className="text-xs truncate" style={{ color: 'var(--ink-muted)' }}>{eq.name}</div>
              </div>
              <span className="qp-pill text-[10px] shrink-0" style={{ background: 'var(--bg-elevated)', color: 'var(--ink-secondary)' }}>
                {eq.market}
              </span>
            </button>
          ))}
        </div>
      </section>

      {/* Prediction History & Live Accuracy Tracker */}
      <section className="qp-card p-5 flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold">Prediction History &amp; Live Accuracy Tracker</h2>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Every analyzed stock is logged and scored automatically once its forecast horizon elapses
            </p>
          </div>
          {acc && (
            <div className="flex flex-wrap gap-2 text-xs tabular-nums">
              <span className="qp-pill" style={{ background: 'var(--bg-elevated)' }}>
                Logged: {acc.total_logged}
              </span>
              <span className="qp-pill" style={{ background: 'var(--bg-elevated)' }}>
                Evaluated: {acc.evaluated_count}
              </span>
              {acc.hit_rate_pct !== null && (
                <span className="qp-pill" style={{ background: 'color-mix(in srgb, var(--accent) 16%, transparent)', color: 'var(--accent)' }}>
                  Hit Rate: {acc.hit_rate_pct.toFixed(1)}%
                </span>
              )}
              {acc.live_brier_score !== null && (
                <span className="qp-pill" style={{ background: 'var(--bg-elevated)' }}>
                  Live Brier: {acc.live_brier_score.toFixed(3)}
                </span>
              )}
            </div>
          )}
        </div>

        <SortableTable
          caption="Logged prediction history and outcomes"
          rows={acc?.records ?? []}
          columns={recCols}
          rowKey={(r) => r.id}
          onRowClick={(r) => onOpenTicker(r.ticker)}
          emptyText="Run your first stock analysis to start tracking live predictions and realized accuracy over time."
        />
      </section>
    </div>
  );
}
