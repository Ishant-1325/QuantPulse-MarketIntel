import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  BarChart2,
  CheckCircle2,
  Moon,
  ShieldCheck,
  Sun,
} from 'lucide-react';
import { api } from '../api';
import type { BenchmarkResponse } from '../types';

interface Props {
  isDark: boolean;
  onToggleTheme: () => void;
  onEnterDashboard: (targetTab: string, ticker?: string) => void;
}

export function LandingView({ isDark, onToggleTheme, onEnterDashboard }: Props) {
  const [bench, setBench] = useState<BenchmarkResponse | null>(null);

  useEffect(() => {
    api.getBenchmarks().then(setBench).catch(() => {});
  }, []);

  const agg = bench?.aggregate;

  return (
    <div className="min-h-screen flex flex-col" style={{ background: 'var(--bg-canvas)', color: 'var(--ink-primary)' }}>
      {/* Clean Top Nav */}
      <header
        className="sticky top-0 z-20 border-b backdrop-blur-md"
        style={{
          background: 'color-mix(in srgb, var(--bg-canvas) 88%, transparent)',
          borderColor: 'var(--border-subtle)',
        }}
      >
        <div className="max-w-6xl mx-auto px-5 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div
              className="w-8 h-8 rounded-lg flex items-center justify-center font-bold text-xs"
              style={{ background: 'var(--accent)', color: '#ffffff' }}
            >
              QP
            </div>
            <span className="font-bold text-base tracking-tight">QuantPulse</span>
            <span className="qp-pill text-[11px]" style={{ background: 'var(--bg-elevated)', color: 'var(--ink-muted)' }}>
              Free Research Beta
            </span>
          </div>

          <div className="flex items-center gap-2.5">
            <a href="#how-it-works" className="hidden sm:inline text-xs font-medium px-2.5 py-1.5" style={{ color: 'var(--ink-secondary)' }}>
              How It Works
            </a>
            <button
              type="button"
              onClick={() => onEnterDashboard('models')}
              className="hidden sm:inline text-xs font-medium px-2.5 py-1.5 cursor-pointer"
              style={{ color: 'var(--ink-secondary)' }}
            >
              Model Performance
            </button>
            <button
              type="button"
              onClick={onToggleTheme}
              aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
              className="p-2 rounded-lg border cursor-pointer"
              style={{ background: 'var(--bg-surface)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
            >
              {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <button
              type="button"
              onClick={() => onEnterDashboard('overview')}
              className="px-3.5 py-2 rounded-lg text-xs font-semibold cursor-pointer"
              style={{ background: 'var(--accent)', color: '#ffffff' }}
            >
              Open Dashboard
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1">
        <section className="max-w-6xl mx-auto px-5 pt-16 pb-14 lg:pt-22 lg:pb-18 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 flex flex-col gap-5 animate-fade-in">
            <div className="inline-flex items-center gap-2 w-fit px-3 py-1 rounded-full border text-xs font-medium" style={{ background: 'var(--bg-surface)', borderColor: 'var(--border-subtle)', color: 'var(--ink-secondary)' }}>
              <ShieldCheck className="w-3.5 h-3.5" style={{ color: 'var(--bull)' }} />
              48+ NSE &amp; US equities · Zero-leakage walk-forward validation
            </div>

            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-[1.08]">
              QuantPulse
              <span className="block mt-2 text-2xl sm:text-3xl font-semibold" style={{ color: 'var(--ink-secondary)' }}>
                Understand market trends. Measure uncertainty. Explore risk.
              </span>
            </h1>

            <p className="text-[15px] leading-relaxed max-w-xl" style={{ color: 'var(--ink-muted)' }}>
              An open quantitative research terminal that turns complex machine learning signals, market regimes, and volatility estimators into clear probabilities, plain-English summaries, and honest risk metrics — without pretending to predict the future with certainty.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <button
                type="button"
                onClick={() => onEnterDashboard('overview')}
                className="px-5 py-2.5 rounded-lg text-sm font-semibold flex items-center gap-2 cursor-pointer"
                style={{ background: 'var(--accent)', color: '#ffffff' }}
              >
                Explore Dashboard <ArrowRight className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => onEnterDashboard('analysis', 'RELIANCE.NS')}
                className="px-5 py-2.5 rounded-lg text-sm font-semibold border cursor-pointer"
                style={{ background: 'var(--bg-surface)', borderColor: 'var(--border-strong)', color: 'var(--ink-primary)' }}
              >
                Try Free Demo
              </button>
              <button
                type="button"
                onClick={() => onEnterDashboard('models')}
                className="px-4 py-2.5 rounded-lg text-sm font-medium cursor-pointer"
                style={{ color: 'var(--ink-secondary)' }}
              >
                View Model Performance
              </button>
              <a
                href="#how-it-works"
                className="px-3 py-2.5 rounded-lg text-sm font-medium"
                style={{ color: 'var(--ink-muted)' }}
              >
                How It Works
              </a>
            </div>
          </div>

          {/* Honest Illustrative Preview Card */}
          <div className="lg:col-span-5">
            <div className="qp-card-static p-5 flex flex-col gap-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-xs font-medium" style={{ color: 'var(--ink-muted)' }}>
                    Illustrative Dashboard Preview
                  </div>
                  <div className="text-base font-bold mt-0.5">Reliance Industries · RELIANCE.NS</div>
                </div>
                <span className="qp-pill" style={{ background: 'color-mix(in srgb, var(--bull) 14%, transparent)', color: 'var(--bull)' }}>
                  Moderately bullish
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2.5 text-xs">
                {[
                  { k: 'Upward Probability', v: '64%', c: 'var(--bull)' },
                  { k: 'Downward Probability', v: '36%', c: 'var(--bear)' },
                  { k: 'Risk Score', v: '42 / 100', c: 'var(--warn)' },
                  { k: 'Market Regime', v: 'Bullish', c: 'var(--bull)' },
                  { k: 'Volatility', v: 'Moderate', c: 'var(--ink-primary)' },
                  { k: 'Prediction Horizon', v: '5 trading days', c: 'var(--ink-primary)' },
                ].map((m) => (
                  <div key={m.k} className="rounded-lg p-3 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                    <div className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>{m.k}</div>
                    <div className="text-sm font-semibold tabular-nums mt-0.5" style={{ color: m.c }}>{m.v}</div>
                  </div>
                ))}
              </div>

              <div className="rounded-lg p-3.5 border text-xs leading-relaxed" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-secondary)' }}>
                <div className="font-semibold mb-1" style={{ color: 'var(--ink-primary)' }}>
                  Grounded AI Summary
                </div>
                Example output generated strictly from verified model probabilities, regime state, volume ratios, and volatility — never invented prices or news.
              </div>
            </div>
          </div>
        </section>

        {/* Verified Benchmark Honesty Strip */}
        <section className="border-y" style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-surface)' }}>
          <div className="max-w-6xl mx-auto px-5 py-8 grid grid-cols-2 md:grid-cols-4 gap-6">
            <div>
              <div className="text-xs font-medium" style={{ color: 'var(--ink-muted)' }}>Calibration Error (Brier ↓)</div>
              <div className="text-2xl font-bold tabular-nums mt-1">
                {agg ? `${agg.v1_legacy_brier.toFixed(3)} → ${agg.v3_ensemble_brier.toFixed(3)}` : '0.330 → 0.264'}
              </div>
              <div className="text-xs mt-0.5" style={{ color: 'var(--bull)' }}>-19.8% vs untuned baseline</div>
            </div>
            <div>
              <div className="text-xs font-medium" style={{ color: 'var(--ink-muted)' }}>Avg Max Drawdown (↓)</div>
              <div className="text-2xl font-bold tabular-nums mt-1">
                {agg ? `${agg.v4_qp_max_dd.toFixed(1)}% vs ${agg.bh_max_dd.toFixed(1)}%` : '-10.1% vs -36.9%'}
              </div>
              <div className="text-xs mt-0.5" style={{ color: 'var(--bull)' }}>Lower downside vs Buy &amp; Hold</div>
            </div>
            <div>
              <div className="text-xs font-medium" style={{ color: 'var(--ink-muted)' }}>Conformal Coverage</div>
              <div className="text-2xl font-bold tabular-nums mt-1">
                {agg ? `${(agg.v4_coverage * 100).toFixed(1)}%` : '74.5%'}
              </div>
              <div className="text-xs mt-0.5" style={{ color: 'var(--ink-muted)' }}>Target 75% (abstains in noise)</div>
            </div>
            <div>
              <div className="text-xs font-medium" style={{ color: 'var(--ink-muted)' }}>Honest 5D ROC-AUC</div>
              <div className="text-2xl font-bold tabular-nums mt-1">
                {agg ? agg.v3_ensemble_auc.toFixed(3) : '0.487'}
              </div>
              <div className="text-xs mt-0.5" style={{ color: 'var(--warn)' }}>No leaked accuracy claims</div>
            </div>
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="max-w-6xl mx-auto px-5 py-16">
          <div className="max-w-2xl mb-10">
            <h2 className="text-2xl font-bold tracking-tight">How QuantPulse Works</h2>
            <p className="text-sm mt-2" style={{ color: 'var(--ink-muted)' }}>
              Built for transparency from raw market ingestion to plain-English explanations.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {[
              {
                step: '01',
                title: 'Multi-Source Causal Data',
                body: 'Aligns adjusted OHLCV equity prices with NIFTY 50, Sensex, S&P 500, India/CBOE VIX, USD/INR or DXY, crude oil, 10Y Treasury yields, and sector indices — strictly forward-filled to block look-ahead bias.',
              },
              {
                step: '02',
                title: 'Uncertainty-Aware ML Stack',
                body: 'Trains 5 model families using purged walk-forward splits, triple-barrier volatility targets, causal Hidden Markov regimes, and Adaptive Conformal Inference to abstain when signals are ambiguous.',
              },
              {
                step: '03',
                title: 'Plain-English & Risk Context',
                body: 'Translates SHAP values, volatility, drawdowns, and calibration scores into a clear 0–100 Risk Score, structured Market Summary, stock comparisons, and friction-aware backtests.',
              },
            ].map((item) => (
              <div key={item.step} className="qp-card-static p-5 flex flex-col gap-2.5">
                <span className="text-xs font-bold tabular-nums" style={{ color: 'var(--accent)' }}>
                  Step {item.step}
                </span>
                <h3 className="text-base font-bold">{item.title}</h3>
                <p className="text-sm leading-relaxed" style={{ color: 'var(--ink-muted)' }}>
                  {item.body}
                </p>
              </div>
            ))}
          </div>

          <div className="mt-10 qp-card-static p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex flex-col gap-1">
              <div className="font-bold text-base flex items-center gap-2">
                <BarChart2 className="w-4 h-4" style={{ color: 'var(--accent)' }} />
                Ready to explore 48+ Indian &amp; US equities?
              </div>
              <div className="text-xs flex flex-wrap gap-x-4 gap-y-1" style={{ color: 'var(--ink-muted)' }}>
                <span className="flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" style={{ color: 'var(--bull)' }} /> No login required</span>
                <span className="flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" style={{ color: 'var(--bull)' }} /> Pre-computed prediction cache</span>
                <span className="flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" style={{ color: 'var(--bull)' }} /> Zero paid plans during Research Beta</span>
              </div>
            </div>
            <button
              type="button"
              onClick={() => onEnterDashboard('overview')}
              className="px-5 py-2.5 rounded-lg text-sm font-semibold shrink-0 cursor-pointer"
              style={{ background: 'var(--accent)', color: '#ffffff' }}
            >
              Launch Terminal
            </button>
          </div>
        </section>
      </main>

      {/* Transparent Legal & Attribution Footer */}
      <footer className="border-t py-6 px-5" style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-surface)' }}>
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs" style={{ color: 'var(--ink-muted)' }}>
          <div>
            <strong style={{ color: 'var(--ink-primary)' }}>Risk Disclosure:</strong> QuantPulse provides educational quantitative research analytics only — NOT investment advice or guaranteed returns. Market data via Yahoo Finance (<code>yfinance</code>) for personal/educational use; paid subscriptions are disabled pending commercial data licensing.
          </div>
          <div className="flex items-center gap-4 shrink-0">
            <button type="button" onClick={() => onEnterDashboard('settings')} className="cursor-pointer hover:underline">
              Privacy &amp; Terms
            </button>
            <button type="button" onClick={() => onEnterDashboard('settings')} className="cursor-pointer hover:underline">
              Model Limitations
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}
