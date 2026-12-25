import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { BookOpen, Check, ExternalLink, FlaskConical, Sparkles } from 'lucide-react';
import { api } from '../api';
import type { BenchmarkResponse, PlanItem } from '../types';

interface Props {
  plans: PlanItem[];
  onOpenAuth: () => void;
}

export function ResearchPlansView({ plans, onOpenAuth }: Props) {
  const [bench, setBench] = useState<BenchmarkResponse | null>(null);

  useEffect(() => {
    api.getBenchmarks().then(setBench).catch(() => {});
  }, []);

  const agg = bench?.aggregate;

  return (
    <div className="flex flex-col gap-5">
      {/* Architecture & Scientific Methodology */}
      <section className="qp-card-static p-6 flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <span className="qp-pill mb-2" style={{ background: 'color-mix(in srgb, var(--accent) 16%, transparent)', color: 'var(--accent)' }}>
              <FlaskConical className="w-3 h-3" /> Final Project Capstone &amp; Commercial SaaS Blueprint
            </span>
            <h1 className="text-xl font-extrabold tracking-tight">Empirical Research Benchmark &amp; Product Packaging</h1>
            <p className="text-xs mt-1 max-w-3xl" style={{ color: 'var(--ink-secondary)' }}>
              Upgraded from a 171-line single-model Streamlit prototype into a decoupled, leakage-audited quantitative ML platform
              combining López de Prado&apos;s <em>Advances in Financial Machine Learning</em>, Adaptive Conformal Inference (Gibbs &amp; Candès 2021),
              causal Hidden Markov Regimes, TreeSHAP explainability, and realistic transaction-cost modeling.
            </p>
          </div>
          <a
            href="/docs"
            target="_blank"
            rel="noreferrer"
            className="px-3.5 py-2 rounded-xl text-xs font-semibold border flex items-center gap-1.5"
            style={{ borderColor: 'var(--border-strong)', background: 'var(--bg-elevated)' }}
          >
            OpenAPI Swagger Docs <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </section>

      {/* Live Multi-Stock Ablation Benchmark */}
      <section className="qp-card p-5 flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold flex items-center gap-2">
              <BookOpen className="w-4 h-4" style={{ color: 'var(--accent)' }} />
              Live Multi-Stock Ablation Study (V1 Legacy → V2 Stationary → V3 Ensemble → V4 Meta+ACI)
            </h2>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              {bench?.methodology ?? '5-Year Daily OHLCV · 5-Fold Purged & Embargoed Walk-Forward CV'}
            </p>
          </div>
        </div>

        {agg && bench?.tickers?.length ? (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
              <div className="rounded-xl p-3.5 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
                <div style={{ color: 'var(--ink-muted)' }}>Mean Brier Score (↓ Better)</div>
                <div className="font-mono-num text-lg font-bold mt-1">
                  {agg.v1_legacy_brier.toFixed(3)} → <span style={{ color: 'var(--bull)' }}>{agg.v3_ensemble_brier.toFixed(3)}</span>
                </div>
              </div>
              <div className="rounded-xl p-3.5 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
                <div style={{ color: 'var(--ink-muted)' }}>Mean ROC-AUC (↑ Better)</div>
                <div className="font-mono-num text-lg font-bold mt-1">
                  {agg.v1_legacy_auc.toFixed(3)} → <span style={{ color: 'var(--accent)' }}>{agg.v3_ensemble_auc.toFixed(3)}</span>
                </div>
              </div>
              <div className="rounded-xl p-3.5 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
                <div style={{ color: 'var(--ink-muted)' }}>Avg Max DD Reduction</div>
                <div className="font-mono-num text-lg font-bold mt-1" style={{ color: 'var(--bull)' }}>
                  -{agg.dd_reduction_pct.toFixed(1)} pp
                </div>
                <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>
                  {agg.v4_qp_max_dd.toFixed(1)}% vs B&amp;H {agg.bh_max_dd.toFixed(1)}%
                </div>
              </div>
              <div className="rounded-xl p-3.5 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
                <div style={{ color: 'var(--ink-muted)' }}>Mean ACI Coverage</div>
                <div className="font-mono-num text-lg font-bold mt-1" style={{ color: 'var(--violet)' }}>
                  {(agg.v4_coverage * 100).toFixed(1)}%
                </div>
                <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>
                  Singleton Acc: {(agg.v4_singleton_acc * 100).toFixed(1)}%
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
              <div className="h-[270px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={bench.tickers}>
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                    <XAxis dataKey="ticker" interval={0} angle={-22} textAnchor="end" height={48} tick={{ fill: '#cbd5e1', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={[0.35, 0.75]} />
                    <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <ReferenceLine y={0.5} stroke="#f59e0b" strokeDasharray="4 4" />
                    <Bar dataKey="v1_legacy_auc" name="V1 Legacy RF" fill="#64748b" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="v2_stationary_auc" name="V2 Stationary RF" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="v3_ensemble_auc" name="V3 Cal. Ensemble" fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="h-[270px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={bench.tickers}>
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                    <XAxis dataKey="ticker" interval={0} angle={-22} textAnchor="end" height={48} tick={{ fill: '#cbd5e1', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={[0.18, 0.37]} />
                    <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <ReferenceLine y={0.25} stroke="#f43f5e" strokeDasharray="4 4" />
                    <Bar dataKey="v1_legacy_brier" name="V1 Brier (↓ Better)" fill="#f43f5e" fillOpacity={0.75} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="v3_ensemble_brier" name="V3 Brier (↓ Better)" fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </>
        ) : (
          <p className="text-xs py-6 text-center" style={{ color: 'var(--ink-muted)' }}>
            Benchmark results are still generating or unavailable. Run <code className="font-mono-num">python scripts/run_benchmark.py</code>.
          </p>
        )}
      </section>

      {/* Core Scientific Pillars */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {[
          {
            title: '1. Fractional Differentiation (FFD)',
            ref: 'López de Prado, AFML Ch. 5',
            body: 'Applies binomial fractional weights (1−B)^d to find the minimum d* passing Augmented Dickey-Fuller stationarity (p < 0.05) while preserving long-memory autocorrelation lost by integer log-returns.',
          },
          {
            title: '2. Triple-Barrier & Meta-Labeling',
            ref: 'López de Prado, AFML Ch. 3',
            body: 'Replaces noisy fixed-day close targets with Yang-Zhang volatility-scaled take-profit, stop-loss, and vertical timeout barriers. A secondary Meta-Model filters false positives via ensemble entropy and regime context.',
          },
          {
            title: '3. Causal 3-State Gaussian HMM',
            ref: 'Baum-Welch EM + Forward Filtering',
            body: 'Pure NumPy/SciPy HMM fitted strictly on the initial training slice and forward-filtered causally to classify Bull/Low-Vol, Sideways/Chop, and Bear/High-Vol regimes with zero look-ahead bias.',
          },
          {
            title: '4. Purged & Embargoed Walk-Forward CV',
            ref: 'López de Prado, AFML Ch. 7',
            body: 'Eliminates serial-correlation and overlapping-horizon leakage by asserting t1[train] < test_start and applying an embargo buffer. Enforced automatically by our pytest perturbation suite.',
          },
          {
            title: '5. Adaptive Conformal Inference (ACI)',
            ref: 'Gibbs & Candès, NeurIPS 2021',
            body: 'Updates miscoverage rate α_t online under distribution shift to return prediction sets {UP}, {DOWN}, or {UP, DOWN} (ABSTAIN) so traders sit out ambiguous high-noise market regimes.',
          },
          {
            title: '6. Deflated Sharpe Ratio (DSR)',
            ref: 'Bailey & López de Prado, 2014',
            body: 'Deflates out-of-sample Sharpe ratios against skewness, kurtosis, track-record length, and the total number of model trials tested — guarding transparently against backtest overfitting.',
          },
        ].map((card) => (
          <div key={card.title} className="qp-card p-4 flex flex-col gap-1.5">
            <div className="text-sm font-bold">{card.title}</div>
            <div className="text-[10px] font-mono-num uppercase tracking-wider" style={{ color: 'var(--accent)' }}>
              {card.ref}
            </div>
            <p className="text-xs leading-relaxed mt-1" style={{ color: 'var(--ink-secondary)' }}>
              {card.body}
            </p>
          </div>
        ))}
      </div>

      {/* Honest Research Beta Notice (Paid plans intentionally removed until licensed data) */}
      <section className="qp-card-static p-5 flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold flex items-center gap-2">
              <Sparkles className="w-4 h-4" style={{ color: 'var(--accent)' }} />
              Free Research Beta — Commercial Subscriptions Intentionally Disabled
            </h2>
            <p className="text-xs mt-1 max-w-3xl" style={{ color: 'var(--ink-secondary)' }}>
              Market data is sourced from Yahoo Finance (<code>yfinance</code>), which is intended for personal and educational use. Paid tiers and automated trading signals are intentionally kept inactive until commercial data licensing and legal review are completed.
            </p>
          </div>
          <button
            type="button"
            onClick={onOpenAuth}
            className="px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer border"
            style={{ background: 'var(--bg-elevated)', color: 'var(--ink-primary)', borderColor: 'var(--border-strong)' }}
          >
            Account &amp; API Keys
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          {[
            { k: 'Data Sources (Causal)', v: 'OHLCV, NIFTY 50, Sensex, S&P 500, VIX, USD/INR, DXY, Crude, US 10Y, Sector Indices' },
            { k: 'Research Targets (Not Guarantees)', v: 'ROC-AUC > 0.55 · Brier < 0.25 · Optimize abstention vs. coverage · Beat benchmark Sharpe' },
            { k: 'Next Alpha Research Items', v: 'Licensed point-in-time quarterly earnings, FII/DII flows, and corporate announcement events' },
          ].map((item) => (
            <div key={item.k} className="rounded-lg p-3.5 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
              <div className="font-semibold mb-1" style={{ color: 'var(--ink-primary)' }}>{item.k}</div>
              <div style={{ color: 'var(--ink-secondary)' }}>{item.v}</div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
