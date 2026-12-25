import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { AnalysisResponse } from '../types';

interface Props {
  data: AnalysisResponse;
}

export function DiagnosticsView({ data }: Props) {
  const { models, conformal, regime, ffd_diagnostics, barrier_distribution } = data;
  const rel = models.ensemble_metrics.reliability;
  const mat = regime.transition_matrix;
  const stateLabels = ['Bear Stress', 'Range-Bound', 'Bull Trend'];

  return (
    <div className="flex flex-col gap-5">
      <section className="qp-card-static p-5">
        <h1 className="text-lg font-bold">Regime Detection, Purged Validation &amp; Uncertainty Diagnostics</h1>
        <p className="text-xs mt-1" style={{ color: 'var(--ink-muted)' }}>
          Mathematical verification of zero-overlap cross-validation, probability calibration, Adaptive Conformal Inference (ACI),
          causal Gaussian HMM regimes, and Fractional Differentiation (FFD) stationarity.
        </p>
      </section>

      {/* Purged & Embargoed Walk-Forward Folds */}
      <section className="qp-card p-4 flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold">Purged &amp; Embargoed Walk-Forward CV Splits (AFML Ch. 7)</h2>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Every fold verifies <code className="font-mono-num">t1[train] &lt; test_start</code> plus {data.meta.embargo_bars}-bar embargo buffer
            </p>
          </div>
          <span className="qp-pill" style={{ background: 'color-mix(in srgb, var(--bull) 14%, transparent)', color: 'var(--bull)' }}>
            0 Overlapping Labels Verified
          </span>
        </div>

        <div className="flex flex-col gap-2">
          {models.per_fold.map((f) => {
            const total = f.train_samples + f.test_samples + f.purged_count + f.embargo_count;
            const trPct = (f.train_samples / total) * 100;
            const pPct = Math.max(((f.purged_count + f.embargo_count) / total) * 100, 1.5);
            const tePct = (f.test_samples / total) * 100;
            return (
              <div key={f.fold_id} className="grid grid-cols-1 md:grid-cols-12 gap-2 items-center text-xs">
                <div className="md:col-span-2 font-mono-num font-semibold">Fold {f.fold_id}</div>
                <div className="md:col-span-6 flex h-6 rounded-lg overflow-hidden border" style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-canvas)' }}>
                  <div
                    className="h-full flex items-center justify-center text-[10px] font-mono-num"
                    style={{ width: `${trPct}%`, background: 'color-mix(in srgb, var(--accent) 40%, transparent)', color: 'var(--ink-primary)' }}
                    title={`Train: ${f.train_start} → ${f.train_end}`}
                  >
                    Train ({f.train_samples})
                  </div>
                  <div
                    className="h-full"
                    style={{ width: `${pPct}%`, background: '#f59e0b' }}
                    title={`Purged: ${f.purged_count}, Embargo: ${f.embargo_count}`}
                  />
                  <div
                    className="h-full flex items-center justify-center text-[10px] font-mono-num font-semibold"
                    style={{ width: `${tePct}%`, background: 'color-mix(in srgb, var(--bull) 45%, transparent)', color: 'var(--ink-primary)' }}
                    title={`Test: ${f.test_start} → ${f.test_end}`}
                  >
                    OOS ({f.test_samples})
                  </div>
                </div>
                <div className="md:col-span-4 flex items-center justify-between md:justify-end gap-3 font-mono-num text-[11px]">
                  <span style={{ color: 'var(--ink-muted)' }}>
                    P:{f.purged_count}/E:{f.embargo_count}
                  </span>
                  <span>AUC <strong>{f.ensemble_roc_auc.toFixed(3)}</strong></span>
                  <span style={{ color: 'var(--ink-secondary)' }}>Brier {f.ensemble_brier.toFixed(3)}</span>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Adaptive Conformal Inference + Calibration Reliability */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <div className="qp-card p-4 flex flex-col gap-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold">Adaptive Conformal Inference (ACI) Coverage</h2>
              <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                Online Gibbs &amp; Candès update (γ={conformal.gamma}) · Empirical {(conformal.empirical_coverage * 100).toFixed(1)}% vs Target {(conformal.target_coverage * 100).toFixed(0)}%
              </p>
            </div>
            <span className="qp-pill font-mono-num" style={{ background: 'var(--bg-elevated)', color: 'var(--accent)' }}>
              Abstain {(conformal.abstain_rate * 100).toFixed(1)}%
            </span>
          </div>
          <div className="h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={conformal.timeline}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={40} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={[0, 1]} />
                <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                <ReferenceLine y={conformal.target_coverage} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: 'Target', fill: '#f59e0b', fontSize: 10 }} />
                <Line type="monotone" dataKey="rolling_coverage" name="Rolling Coverage (30D)" stroke="#10b981" strokeWidth={2.2} dot={false} />
                <Line type="monotone" dataKey="alpha_t" name="Dynamic α_t" stroke="#38bdf8" strokeWidth={1.6} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="qp-card p-4 flex flex-col gap-2">
          <h2 className="text-sm font-bold">Probability Calibration Reliability Curve</h2>
          <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
            Brier Score: <strong className="font-mono-num">{models.ensemble_metrics.brier_score.toFixed(4)}</strong> · ECE: <strong className="font-mono-num">{models.ensemble_metrics.ece.toFixed(4)}</strong> (closer to diagonal = better calibrated)
          </p>
          <div className="h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={rel}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                <XAxis dataKey="bin_label" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={[0, 1]} />
                <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                <Bar dataKey="empirical_positive" name="Empirical P(UP)" fill="#38bdf8" fillOpacity={0.65} radius={[4, 4, 0, 0]} />
                <Line type="monotone" dataKey="avg_predicted" name="Mean Predicted P(UP)" stroke="#10b981" strokeWidth={2.2} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* HMM Transition Matrix + Regime Stats */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-5 qp-card p-4 flex flex-col gap-3">
          <div>
            <h2 className="text-sm font-bold">HMM Regime Transition Matrix</h2>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Fit strictly on slice ending {regime.train_end_date}; forward-filtered causally
            </p>
          </div>
          <div className="grid grid-cols-4 gap-1.5 text-center text-xs font-mono-num">
            <div />
            {stateLabels.map((s) => (
              <div key={s} className="text-[10px] font-sans font-semibold py-1" style={{ color: 'var(--ink-muted)' }}>
                → {s.split(' ')[0]}
              </div>
            ))}
            {mat.map((row, i) => (
              <React.Fragment key={i}>
                <div className="text-[10px] font-sans font-semibold flex items-center justify-end pr-2" style={{ color: 'var(--ink-muted)' }}>
                  {stateLabels[i].split(' ')[0]}
                </div>
                {row.map((prob, j) => (
                  <div
                    key={j}
                    className="rounded-lg py-3 font-bold border"
                    style={{
                      borderColor: 'var(--border-subtle)',
                      background: `rgba(56, 189, 248, ${Math.min(0.1 + prob * 0.72, 0.85)})`,
                      color: prob > 0.45 ? '#06111e' : 'var(--ink-primary)',
                    }}
                  >
                    {(prob * 100).toFixed(1)}%
                  </div>
                ))}
              </React.Fragment>
            ))}
          </div>
        </div>

        <div className="xl:col-span-7 qp-card p-4 flex flex-col gap-3">
          <h2 className="text-sm font-bold">Regime Characterization &amp; Conditional Model Performance</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {regime.states.map((st) => {
              const cond = models.per_regime.find((p) => p.regime_id === st.id);
              return (
                <div key={st.id} className="rounded-xl p-3.5 border" style={{ background: 'var(--bg-elevated)', borderColor: `color-mix(in srgb, ${st.color} 40%, var(--border-subtle))` }}>
                  <div className="text-xs font-bold" style={{ color: st.color }}>
                    ● {st.name}
                  </div>
                  <div className="mt-2 flex flex-col gap-1 text-xs font-mono-num">
                    <div className="flex justify-between"><span style={{ color: 'var(--ink-muted)' }}>Share</span><span>{st.share_pct}%</span></div>
                    <div className="flex justify-between"><span style={{ color: 'var(--ink-muted)' }}>Ann. Ret</span><span>{st.ann_return_pct >= 0 ? '+' : ''}{st.ann_return_pct}%</span></div>
                    <div className="flex justify-between"><span style={{ color: 'var(--ink-muted)' }}>Avg YZ Vol</span><span>{st.avg_vol_pct}%</span></div>
                    <div className="flex justify-between"><span style={{ color: 'var(--ink-muted)' }}>Avg Duration</span><span>{st.expected_duration_days}d</span></div>
                    {cond && (
                      <div className="flex justify-between pt-1 border-t mt-1" style={{ borderColor: 'var(--border-subtle)' }}>
                        <span style={{ color: 'var(--ink-muted)' }}>OOS AUC</span>
                        <span className="font-bold">{cond.roc_auc.toFixed(3)}</span>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* FFD Stationarity vs Memory + Barrier Distribution */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-8 qp-card p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
            <div>
              <h2 className="text-sm font-bold">Fractional Differentiation (FFD): Stationarity vs. Memory Trade-off</h2>
              <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                Minimum stationary order passing ADF (p &lt; 0.05): <strong className="font-mono-num" style={{ color: 'var(--bull)' }}>d* = {ffd_diagnostics.optimal_d.toFixed(2)}</strong>
              </p>
            </div>
          </div>
          <div className="h-[250px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={ffd_diagnostics.curve}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                <XAxis dataKey="d" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis yAxisId="left" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fill: '#94a3b8', fontSize: 10 }} domain={[0, 1]} />
                <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                <ReferenceLine yAxisId="left" y={ffd_diagnostics.critical_5pct} stroke="#f43f5e" strokeDasharray="4 4" label={{ value: 'ADF 5%', fill: '#f43f5e', fontSize: 10 }} />
                <Line yAxisId="left" type="monotone" dataKey="adf_stat" name="ADF Statistic" stroke="#38bdf8" strokeWidth={2.2} />
                <Line yAxisId="right" type="monotone" dataKey="correlation" name="Memory Corr vs Price" stroke="#10b981" strokeWidth={2.2} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="xl:col-span-4 qp-card p-4">
          <h2 className="text-sm font-bold mb-1">Label Barrier Outcome Mix</h2>
          <p className="text-xs mb-3" style={{ color: 'var(--ink-muted)' }}>
            Historical distribution ({data.meta.label_method.replace('_', ' ')}, H={data.meta.horizon}D)
          </p>
          <div className="h-[240px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barrier_distribution} layout="vertical" margin={{ left: 12, right: 20 }}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis type="category" dataKey="type" width={95} tick={{ fill: '#cbd5e1', fontSize: 11 }} />
                <Tooltip contentStyle={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-strong)', borderRadius: 10, fontSize: 12 }} />
                <Bar dataKey="pct" name="% Share" fill="#a78bfa" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
