import React from 'react';
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Download,
  ExternalLink,
  Newspaper,
  PlusCircle,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Target,
} from 'lucide-react';
import { CandlestickChart } from '../components/CandlestickChart';
import { Sparkline } from '../components/Sparkline';
import type { AnalysisResponse } from '../types';

interface Props {
  data: AnalysisResponse;
  isDark: boolean;
  onLogPaperTrade: () => void;
  onAddWatchlist: () => void;
  inWatchlist: boolean;
  onNavigate: (tab: string) => void;
}

function fmtMarketCap(val: number | null, symbol: string): string {
  if (!val) return '—';
  if (val >= 1e12) return `${symbol}${(val / 1e12).toFixed(2)}T`;
  if (val >= 1e9) return `${symbol}${(val / 1e9).toFixed(2)}B`;
  if (val >= 1e6) return `${symbol}${(val / 1e6).toFixed(1)}M`;
  return `${symbol}${val.toLocaleString()}`;
}

export function OverviewView({ data, isDark, onLogPaperTrade, onAddWatchlist, inWatchlist, onNavigate }: Props) {
  const { meta, quote, forecast, regime, indicators, models, backtest, sentiment, chart, ai_analysis, macro_context } = data;
  const sym = meta.currency_symbol;
  const isUp = quote.change_1d_pct >= 0;
  const qpStrat = backtest.strategies[0];
  const bhStrat = backtest.strategies[backtest.strategies.length - 1];
  const ens = models.ensemble_metrics;

  const riskColor =
    ai_analysis.risk_score < 32
      ? 'var(--bull)'
      : ai_analysis.risk_score < 55
        ? 'var(--warn)'
        : 'var(--bear)';

  const signalColor =
    forecast.action_code === 'BUY_BIAS'
      ? 'var(--bull)'
      : forecast.action_code === 'RISK_OFF'
        ? 'var(--bear)'
        : forecast.action_code === 'WATCH_UP'
          ? 'var(--accent)'
          : 'var(--warn)';

  const conformalLabel = `{${forecast.conformal.prediction_set.join(', ')}}`;
  const isSingleton = forecast.conformal.set_size === 1;

  return (
    <div className="flex flex-col gap-5 animate-fade-in">
      {/* Hero Quote & Action Strip */}
      <section className="qp-card-static terminal-surface-accent p-5 flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div className="flex flex-col gap-1.5 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight">{meta.ticker}</h1>
            <span className="text-sm font-medium truncate" style={{ color: 'var(--ink-secondary)' }}>
              {meta.name}
            </span>
            <span className="qp-pill" style={{ background: 'var(--bg-elevated)', color: 'var(--ink-muted)' }}>
              {meta.market}
            </span>
            <span
              className="qp-pill"
              style={{
                color: regime.current.color,
                background: `color-mix(in srgb, ${regime.current.color} 14%, transparent)`,
              }}
            >
              {regime.current.short} ({Math.round(regime.current.confidence * 100)}%)
            </span>
            {data.cache_hit && (
              <span className="qp-pill" style={{ background: 'color-mix(in srgb, var(--accent) 14%, transparent)', color: 'var(--accent)' }}>
                Cached Prediction
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-baseline gap-4 mt-1 tabular-nums">
            <span className="text-3xl font-bold tracking-tight">
              {sym}
              {quote.price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </span>
            <span
              className="inline-flex items-center gap-1 text-sm font-semibold"
              style={{ color: isUp ? 'var(--bull)' : 'var(--bear)' }}
            >
              {isUp ? <ArrowUpRight className="w-4 h-4" /> : <ArrowDownRight className="w-4 h-4" />}
              {quote.change_1d_pct >= 0 ? '+' : ''}
              {quote.change_1d_pct.toFixed(2)}% (1D)
            </span>
            <span className="text-xs font-medium" style={{ color: quote.change_5d_pct >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
              {quote.change_5d_pct >= 0 ? '+' : ''}{quote.change_5d_pct.toFixed(2)}% 5D
            </span>
            <span className="text-xs font-medium" style={{ color: quote.change_21d_pct >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
              {quote.change_21d_pct >= 0 ? '+' : ''}{quote.change_21d_pct.toFixed(2)}% 1M
            </span>
            <span className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Data as of {quote.as_of} · Updated {data.last_updated?.slice(0, 16).replace('T', ' ')} UTC
            </span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <Sparkline data={quote.sparkline} width={104} height={34} positive={quote.change_21d_pct >= 0} />
          <button
            type="button"
            onClick={onAddWatchlist}
            className="px-3 py-2 rounded-lg text-xs font-semibold border transition-colors cursor-pointer"
            style={{
              background: inWatchlist ? 'color-mix(in srgb, var(--bull) 14%, transparent)' : 'var(--bg-elevated)',
              borderColor: inWatchlist ? 'var(--bull)' : 'var(--border-strong)',
              color: inWatchlist ? 'var(--bull)' : 'var(--ink-primary)',
            }}
          >
            {inWatchlist ? 'Saved in Watchlist' : '+ Watchlist'}
          </button>
          <button
            type="button"
            onClick={onLogPaperTrade}
            className="px-3 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            style={{ background: 'var(--accent)', color: '#ffffff' }}
          >
            <PlusCircle className="w-3.5 h-3.5" /> Paper Trade
          </button>
          {data.run_id && (
            <a
              href={`/api/v1/runs/${data.run_id}/tearsheet`}
              target="_blank"
              rel="noreferrer"
              className="px-3 py-2 rounded-lg text-xs font-semibold border flex items-center gap-1.5"
              style={{ borderColor: 'var(--border-strong)', color: 'var(--ink-primary)', background: 'var(--bg-elevated)' }}
            >
              <Download className="w-3.5 h-3.5" /> Report
            </a>
          )}
        </div>
      </section>

      {/* Plain-English AI Analysis + Transparent 0-100 Risk Score */}
      <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-8 qp-card-static p-5 flex flex-col gap-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold flex items-center gap-2">
                <Sparkles className="w-4 h-4" style={{ color: 'var(--accent)' }} />
                AI Market Summary — Plain-English Explanation
              </h2>
              <p className="text-xs mt-0.5" style={{ color: 'var(--ink-muted)' }}>
                Generated strictly from verified model outputs ({ai_analysis.generated_by}) — no invented prices or news
              </p>
            </div>
            <span className="qp-pill" style={{ background: 'var(--bg-elevated)', color: signalColor }}>
              {ai_analysis.outlook}
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs tabular-nums">
            {[
              { k: 'AI Outlook', v: ai_analysis.outlook, c: signalColor },
              { k: 'Upward / Downward', v: `${ai_analysis.up_probability_pct}% / ${ai_analysis.down_probability_pct}%`, c: 'var(--ink-primary)' },
              { k: 'Market Regime', v: ai_analysis.market_regime, c: regime.current.color },
              { k: 'Volatility', v: `${ai_analysis.volatility} (${ai_analysis.annualized_vol_pct}%)`, c: 'var(--ink-primary)' },
              { k: 'Prediction Horizon', v: ai_analysis.prediction_horizon, c: 'var(--ink-primary)' },
              { k: 'Confidence', v: ai_analysis.confidence, c: ai_analysis.confidence === 'High' ? 'var(--bull)' : ai_analysis.confidence === 'Moderate' ? 'var(--warn)' : 'var(--bear)' },
              { k: 'Conformal Set', v: conformalLabel, c: isSingleton ? 'var(--bull)' : 'var(--warn)' },
              { k: 'Model Consensus', v: `${forecast.votes_up}/${forecast.total_models} bullish`, c: 'var(--ink-primary)' },
            ].map((m) => (
              <div key={m.k} className="rounded-lg p-3 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                <div className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>{m.k}</div>
                <div className="font-semibold text-[13px] mt-0.5 truncate" style={{ color: m.c }}>{m.v}</div>
              </div>
            ))}
          </div>

          <p className="text-sm leading-relaxed" style={{ color: 'var(--ink-secondary)' }}>
            {ai_analysis.summary}
          </p>

          <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs" style={{ color: 'var(--ink-secondary)' }}>
            {ai_analysis.key_points.map((pt, i) => (
              <li key={i} className="rounded-lg p-2.5 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                {pt}
              </li>
            ))}
          </ul>
        </div>

        {/* Composite Risk Score Card (0-100) */}
        <div className="xl:col-span-4 qp-card-static p-5 flex flex-col justify-between gap-4">
          <div>
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold">Risk Score</h2>
              <span className="qp-pill" style={{ background: `color-mix(in srgb, ${riskColor} 14%, transparent)`, color: riskColor }}>
                {ai_analysis.risk_level} Risk
              </span>
            </div>
            <div className="flex items-baseline gap-1.5 mt-3 tabular-nums">
              <span className="text-4xl font-bold tracking-tight" style={{ color: riskColor }}>
                {ai_analysis.risk_score}
              </span>
              <span className="text-sm font-medium" style={{ color: 'var(--ink-muted)' }}>/ 100</span>
            </div>
            <div className="h-2.5 rounded-full overflow-hidden mt-3" style={{ background: 'var(--bg-elevated)' }}>
              <div className="h-full rounded-full transition-all duration-300" style={{ width: `${ai_analysis.risk_score}%`, background: riskColor }} />
            </div>
            <p className="text-xs mt-2" style={{ color: 'var(--ink-muted)' }}>
              Higher score indicates greater volatility, drawdown stress, bearish regime risk, or model disagreement.
            </p>
          </div>

          <div className="flex flex-col gap-2.5 text-xs tabular-nums">
            {ai_analysis.risk_components.map((c) => (
              <div key={c.label} className="flex flex-col gap-1">
                <div className="flex justify-between">
                  <span style={{ color: 'var(--ink-secondary)' }}>{c.label}</span>
                  <span className="font-semibold">{c.score.toFixed(1)} / {c.max}</span>
                </div>
                <div className="h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--bg-elevated)' }}>
                  <div
                    className="h-full rounded-full"
                    style={{ width: `${Math.round((c.score / c.max) * 100)}%`, background: 'var(--accent)' }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Main Grid: Candlestick Chart + AI Verdict / Conformal Panel */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-8 qp-card p-4 flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold">Interactive Price Action &amp; Conformal Signal Markers</h2>
              <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                TradingView Lightweight Charts · Out-of-sample high-conviction markers ({meta.horizon}D {meta.label_method.replace('_', '-')})
              </p>
            </div>
          </div>
          <CandlestickChart bars={chart.bars} markers={chart.markers} currencySymbol={sym} isDark={isDark} height={415} />
        </div>

        {/* AI Forecast & Conformal Set Card */}
        <div className="xl:col-span-4 flex flex-col gap-4">
          <div className="qp-card-static p-5 flex flex-col gap-4" style={{ borderColor: `color-mix(in srgb, ${signalColor} 45%, var(--border-subtle))` }}>
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider" style={{ color: 'var(--ink-muted)' }}>
                Live QuantPulse Forecast ({meta.horizon}D)
              </span>
              <span className="font-mono-num text-xs font-bold px-2 py-0.5 rounded-lg" style={{ background: 'var(--bg-elevated)', color: 'var(--ink-primary)' }}>
                Score {forecast.quantpulse_score}/100
              </span>
            </div>

            <div>
              <div className="text-xl font-extrabold tracking-tight" style={{ color: signalColor }}>
                {forecast.action_signal}
              </div>
              <div className="flex items-center gap-3 mt-2">
                <div className="flex-1">
                  <div className="flex justify-between text-xs mb-1">
                    <span style={{ color: 'var(--ink-secondary)' }}>Calibrated P(UP)</span>
                    <span className="font-mono-num font-bold">{(forecast.prob_up * 100).toFixed(1)}%</span>
                  </div>
                  <div className="h-2.5 rounded-full overflow-hidden" style={{ background: 'var(--bg-elevated)' }}>
                    <div
                      className="h-full rounded-full transition-all duration-300"
                      style={{ width: `${Math.round(forecast.prob_up * 100)}%`, background: signalColor }}
                    />
                  </div>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2.5 text-xs">
              <div className="rounded-xl p-3 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
                <div className="flex items-center gap-1" style={{ color: 'var(--ink-muted)' }}>
                  {isSingleton ? <ShieldCheck className="w-3.5 h-3.5" style={{ color: 'var(--bull)' }} /> : <ShieldAlert className="w-3.5 h-3.5" style={{ color: 'var(--warn)' }} />}
                  Conformal Set
                </div>
                <div className="font-mono-num text-sm font-bold mt-1">{conformalLabel}</div>
                <div className="text-[10px] mt-0.5" style={{ color: isSingleton ? 'var(--bull)' : 'var(--warn)' }}>
                  {isSingleton ? 'High-Certainty Singleton' : 'Abstain Guardrail Active'}
                </div>
              </div>

              <div className="rounded-xl p-3 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
                <div style={{ color: 'var(--ink-muted)' }}>Meta-Label Gate</div>
                <div className="font-mono-num text-sm font-bold mt-1">{(forecast.meta_conviction * 100).toFixed(1)}%</div>
                <div className="text-[10px] mt-0.5" style={{ color: 'var(--ink-secondary)' }}>
                  {forecast.votes_up}/{forecast.total_models} models bullish
                </div>
              </div>
            </div>

            {/* Triple-Barrier Trade Framing */}
            <div className="rounded-xl p-3.5 border flex flex-col gap-2" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
              <div className="flex items-center justify-between text-[11px] font-semibold">
                <span className="flex items-center gap-1.5" style={{ color: 'var(--ink-secondary)' }}>
                  <Target className="w-3.5 h-3.5" style={{ color: 'var(--accent)' }} />
                  Volatility-Scaled Barriers ({meta.pt_mult}σ / {meta.sl_mult}σ)
                </span>
                <span className="font-mono-num" style={{ color: 'var(--accent)' }}>
                  R:R {forecast.barrier_plan.risk_reward_ratio}:1
                </span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center text-xs font-mono-num">
                <div className="rounded-lg p-2" style={{ background: 'color-mix(in srgb, var(--bear) 12%, transparent)' }}>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>STOP</div>
                  <div className="font-bold" style={{ color: 'var(--bear)' }}>
                    {sym}{forecast.barrier_plan.stop_loss_price}
                  </div>
                  <div className="text-[10px]" style={{ color: 'var(--bear)' }}>-{forecast.barrier_plan.stop_loss_pct}%</div>
                </div>
                <div className="rounded-lg p-2" style={{ background: 'var(--bg-elevated)' }}>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>REF</div>
                  <div className="font-bold">{sym}{forecast.barrier_plan.entry_price}</div>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>{meta.horizon}D cap</div>
                </div>
                <div className="rounded-lg p-2" style={{ background: 'color-mix(in srgb, var(--bull) 12%, transparent)' }}>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>TARGET</div>
                  <div className="font-bold" style={{ color: 'var(--bull)' }}>
                    {sym}{forecast.barrier_plan.take_profit_price}
                  </div>
                  <div className="text-[10px]" style={{ color: 'var(--bull)' }}>+{forecast.barrier_plan.take_profit_pct}%</div>
                </div>
              </div>
            </div>

            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => onNavigate('models')}
                className="flex-1 py-2 rounded-lg text-xs font-semibold border cursor-pointer"
                style={{ borderColor: 'var(--border-strong)', background: 'var(--bg-elevated)' }}
              >
                Model &amp; SHAP Lab
              </button>
              <button
                type="button"
                onClick={() => onNavigate('backtest')}
                className="flex-1 py-2 rounded-lg text-xs font-semibold border cursor-pointer"
                style={{ borderColor: 'var(--border-strong)', background: 'var(--bg-elevated)' }}
              >
                Backtest Friction
              </button>
            </div>
          </div>

          {/* Macro & Cross-Asset Context */}
          {macro_context && (
            <div className="qp-card-static p-4 flex flex-col gap-2">
              <div className="text-xs font-semibold">Macro &amp; Sector Signals (Causal)</div>
              <div className="grid grid-cols-2 gap-2 text-xs tabular-nums">
                <div className="rounded-lg p-2.5 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>{macro_context.fx_name}</div>
                  <div className="font-semibold">{macro_context.fx_level ?? '—'} <span style={{ color: macro_context.fx_chg_5d_pct >= 0 ? 'var(--warn)' : 'var(--bull)' }}>({macro_context.fx_chg_5d_pct >= 0 ? '+' : ''}{macro_context.fx_chg_5d_pct}%)</span></div>
                </div>
                <div className="rounded-lg p-2.5 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>WTI Crude (5D)</div>
                  <div className="font-semibold">{macro_context.crude_level ? `$${macro_context.crude_level}` : '—'} <span style={{ color: 'var(--ink-secondary)' }}>({macro_context.crude_chg_5d_pct >= 0 ? '+' : ''}{macro_context.crude_chg_5d_pct}%)</span></div>
                </div>
                <div className="rounded-lg p-2.5 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>US 10Y Yield</div>
                  <div className="font-semibold">{macro_context.yield_10y_level ? `${macro_context.yield_10y_level}%` : '—'} <span style={{ color: 'var(--ink-secondary)' }}>({macro_context.yield_chg_5d_bps >= 0 ? '+' : ''}{macro_context.yield_chg_5d_bps} bps)</span></div>
                </div>
                <div className="rounded-lg p-2.5 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>vs {macro_context.sector_ticker} (5D)</div>
                  <div className="font-semibold" style={{ color: macro_context.sector_alpha_5d_pct >= 0 ? 'var(--bull)' : 'var(--bear)' }}>
                    {macro_context.sector_alpha_5d_pct >= 0 ? '+' : ''}{macro_context.sector_alpha_5d_pct}%
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Compact HMM Regime Probabilities */}
          <div className="qp-card-static p-4 flex flex-col gap-2.5">
            <div className="flex items-center justify-between text-xs font-semibold">
              <span>HMM Regime Probabilities (Causal)</span>
              <button
                type="button"
                onClick={() => onNavigate('diagnostics')}
                className="text-[11px] font-medium cursor-pointer"
                style={{ color: 'var(--accent)' }}
              >
                Matrix →
              </button>
            </div>
            {[
              { label: 'Bull / Low-Vol', p: regime.current.probabilities.bull, color: '#10b981' },
              { label: 'Sideways / Chop', p: regime.current.probabilities.sideways, color: '#f59e0b' },
              { label: 'Bear / High-Vol', p: regime.current.probabilities.bear, color: '#f43f5e' },
            ].map((r) => (
              <div key={r.label} className="flex items-center gap-2 text-xs">
                <span className="w-28 shrink-0" style={{ color: 'var(--ink-secondary)' }}>
                  {r.label}
                </span>
                <div className="flex-1 h-2 rounded-full overflow-hidden" style={{ background: 'var(--bg-elevated)' }}>
                  <div className="h-full rounded-full" style={{ width: `${Math.round(r.p * 100)}%`, background: r.color }} />
                </div>
                <span className="w-11 text-right font-mono-num font-semibold">{Math.round(r.p * 100)}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-6 gap-3">
        {[
          { k: 'OOS Ensemble AUC', v: ens.roc_auc.toFixed(3), sub: `Brier ${ens.brier_score.toFixed(3)} · ECE ${ens.ece.toFixed(3)}`, c: ens.roc_auc >= 0.53 ? 'var(--bull)' : 'var(--ink-primary)' },
          { k: 'QuantPulse Sharpe', v: qpStrat.sharpe.toFixed(2), sub: `vs B&H ${bhStrat.sharpe.toFixed(2)}`, c: qpStrat.sharpe >= bhStrat.sharpe ? 'var(--bull)' : 'var(--warn)' },
          { k: 'Deflated Sharpe (DSR)', v: qpStrat.dsr.toFixed(2), sub: `${backtest.params.n_trials_dsr} trials penalized`, c: qpStrat.dsr >= 0.7 ? 'var(--bull)' : 'var(--warn)' },
          { k: 'Max Drawdown', v: `${qpStrat.max_drawdown_pct.toFixed(1)}%`, sub: `B&H ${bhStrat.max_drawdown_pct.toFixed(1)}%`, c: Math.abs(qpStrat.max_drawdown_pct) < Math.abs(bhStrat.max_drawdown_pct) ? 'var(--bull)' : 'var(--bear)' },
          { k: 'Market Cap', v: fmtMarketCap(meta.market_cap, sym), sub: meta.pe_ratio ? `P/E ${meta.pe_ratio.toFixed(1)}x` : meta.sector },
          { k: 'ACI Singleton Acc', v: `${(data.conformal.singleton_accuracy * 100).toFixed(1)}%`, sub: `Cov ${(data.conformal.empirical_coverage * 100).toFixed(1)}% / Tgt ${(data.conformal.target_coverage * 100).toFixed(0)}%`, c: 'var(--accent)' },
        ].map((card) => (
          <div key={card.k} className="qp-card p-3.5">
            <div className="text-[10px] font-semibold uppercase tracking-wider" style={{ color: 'var(--ink-muted)' }}>
              {card.k}
            </div>
            <div className="text-xl font-extrabold font-mono-num mt-1" style={{ color: card.c }}>
              {card.v}
            </div>
            <div className="text-[11px] mt-0.5 truncate" style={{ color: 'var(--ink-secondary)' }}>
              {card.sub}
            </div>
          </div>
        ))}
      </div>

      {/* Live Indicators + News Sentiment */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-6 qp-card p-4">
          <h2 className="text-sm font-bold mb-3">Stationary Quantitative Factor Snapshot</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {indicators.map((ind) => {
              const bull = ['Bullish', 'Accumulation', 'Outperforming', 'Trending', 'Near Highs'].includes(ind.state);
              const bear = ['Bearish', 'Distribution', 'Lagging', 'Drawdown', 'Overbought', 'Elevated'].includes(ind.state);
              const clr = bull ? 'var(--bull)' : bear ? 'var(--bear)' : 'var(--ink-secondary)';
              return (
                <div key={ind.name} className="rounded-xl p-3 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
                  <div className="text-[10px] leading-tight" style={{ color: 'var(--ink-muted)' }}>
                    {ind.name}
                  </div>
                  <div className="font-mono-num text-base font-bold mt-1">
                    {ind.value}
                    {ind.unit}
                  </div>
                  <div className="text-[10px] font-semibold mt-0.5" style={{ color: clr }}>
                    {ind.state}
                  </div>
                </div>
              );
            })}
          </div>
          {meta.summary && (
            <p className="text-xs mt-4 leading-relaxed" style={{ color: 'var(--ink-secondary)' }}>
              {meta.summary}
            </p>
          )}
        </div>

        <div className="xl:col-span-6 qp-card p-4 flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold flex items-center gap-2">
              <Newspaper className="w-4 h-4" style={{ color: 'var(--accent)' }} />
              Live News Sentiment (Context Only)
            </h2>
            {sentiment && (
              <span
                className="qp-pill font-mono-num"
                style={{
                  color: sentiment.sentiment_label === 'Bullish' ? 'var(--bull)' : sentiment.sentiment_label === 'Bearish' ? 'var(--bear)' : 'var(--warn)',
                  background: 'var(--bg-elevated)',
                }}
              >
                {sentiment.sentiment_label} ({sentiment.aggregate_score >= 0 ? '+' : ''}{sentiment.aggregate_score.toFixed(2)})
              </span>
            )}
          </div>

          <div className="flex flex-col gap-2 max-h-64 overflow-y-auto pr-1">
            {sentiment && sentiment.articles.length > 0 ? (
              sentiment.articles.map((art, i) => (
                <a
                  key={i}
                  href={art.link || '#'}
                  target="_blank"
                  rel="noreferrer"
                  className="p-2.5 rounded-xl border flex items-start justify-between gap-3 transition-colors hover:opacity-95"
                  style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}
                >
                  <div className="min-w-0">
                    <div className="text-xs font-medium leading-snug line-clamp-2">{art.title}</div>
                    <div className="text-[10px] mt-1 flex items-center gap-2" style={{ color: 'var(--ink-muted)' }}>
                      <span>{art.publisher}</span>
                      {art.published && <span>· {art.published}</span>}
                      <ExternalLink className="w-2.5 h-2.5" />
                    </div>
                  </div>
                  <span
                    className="qp-pill shrink-0 font-mono-num text-[10px]"
                    style={{
                      color: art.label === 'Bullish' ? 'var(--bull)' : art.label === 'Bearish' ? 'var(--bear)' : 'var(--ink-secondary)',
                      background: 'var(--bg-elevated)',
                    }}
                  >
                    {art.score >= 0 ? '+' : ''}{art.score.toFixed(2)}
                  </span>
                </a>
              ))
            ) : (
              <p className="text-xs py-6 text-center" style={{ color: 'var(--ink-muted)' }}>
                No recent headlines returned for {meta.ticker}.
              </p>
            )}
          </div>

          <div className="text-[10px] flex items-center gap-1.5" style={{ color: 'var(--ink-muted)' }}>
            <AlertTriangle className="w-3 h-3 shrink-0" style={{ color: 'var(--warn)' }} />
            Excluded from historical training/backtests to eliminate look-ahead bias on non-point-in-time news feeds.
          </div>
        </div>
      </div>
    </div>
  );
}
