import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { SortableTable, type ColumnDef } from '../components/SortableTable';
import type { AnalysisResponse, ModelRow } from '../types';

interface Props {
  data: AnalysisResponse;
}

const GROUP_COLORS = ['#38bdf8', '#10b981', '#a78bfa', '#f59e0b', '#f43f5e', '#64748b'];

export function SignalsXaiView({ data }: Props) {
  const { models, xai, forecast } = data;
  const legacy = models.legacy_comparison;

  const modelCols: ColumnDef<ModelRow>[] = [
    {
      key: 'name',
      label: 'Model',
      type: 'string',
      sortValue: (r) => r.name,
      render: (r) => (
        <div className="flex flex-col">
          <span className="font-semibold flex items-center gap-1.5">
            {r.name}
            {r.id === 'ensemble' && (
              <span className="qp-pill text-[9px] px-1.5 py-0.5" style={{ background: 'color-mix(in srgb, var(--accent) 18%, transparent)', color: 'var(--accent)' }}>
                ACTIVE
              </span>
            )}
          </span>
          <span className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>
            {r.family}
          </span>
        </div>
      ),
    },
    {
      key: 'roc_auc',
      label: 'ROC-AUC',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.roc_auc,
      render: (r) => (
        <span className="font-mono-num font-semibold" style={{ color: r.roc_auc >= 0.54 ? 'var(--bull)' : r.roc_auc < 0.5 ? 'var(--bear)' : 'var(--ink-primary)' }}>
          {r.roc_auc.toFixed(4)}
        </span>
      ),
    },
    {
      key: 'balanced_accuracy',
      label: 'Bal. Acc',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.balanced_accuracy,
      render: (r) => <span className="font-mono-num">{(r.balanced_accuracy * 100).toFixed(1)}%</span>,
    },
    {
      key: 'f1',
      label: 'F1',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.f1,
      render: (r) => <span className="font-mono-num">{r.f1.toFixed(3)}</span>,
    },
    {
      key: 'mcc',
      label: 'MCC',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.mcc,
      render: (r) => <span className="font-mono-num">{r.mcc.toFixed(3)}</span>,
    },
    {
      key: 'brier_score',
      label: 'Brier ↓',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.brier_score,
      render: (r) => (
        <span className="font-mono-num" style={{ color: r.brier_score < 0.245 ? 'var(--bull)' : 'var(--ink-secondary)' }}>
          {r.brier_score.toFixed(4)}
        </span>
      ),
    },
    {
      key: 'ece',
      label: 'ECE ↓',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.ece,
      render: (r) => <span className="font-mono-num">{r.ece.toFixed(4)}</span>,
    },
    {
      key: 'log_loss',
      label: 'Log-Loss',
      type: 'number',
      align: 'right',
      sortValue: (r) => r.log_loss,
      render: (r) => <span className="font-mono-num">{r.log_loss.toFixed(3)}</span>,
    },
  ];

  const cm = models.ensemble_metrics.confusion_matrix;

  return (
    <div className="flex flex-col gap-5">
      {/* Live Ensemble Vote Strip */}
      <section className="qp-card-static p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h1 className="text-lg font-bold">Model Zoo Consensus &amp; Explainable AI (XAI)</h1>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Comparing diverse model families on identical Purged Walk-Forward out-of-sample folds · SHAP source: {models.shap_model_name}
            </p>
          </div>
          <span
            className="qp-pill font-mono-num"
            style={{
              background: 'color-mix(in srgb, var(--accent) 14%, transparent)',
              color: 'var(--accent)',
            }}
          >
            Ensemble vs RF ΔAUC: {legacy.auc_delta >= 0 ? '+' : ''}{legacy.auc_delta.toFixed(4)}
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {Object.entries(forecast.model_votes).map(([modelId, p]) => {
            const w = forecast.ensemble_weights[modelId] ?? 0;
            const bullish = p >= 0.5;
            return (
              <div key={modelId} className="rounded-xl p-3.5 border" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
                <div className="flex items-center justify-between text-xs font-semibold">
                  <span className="capitalize">{modelId.replace('_', ' ')}</span>
                  <span className="font-mono-num text-[10px]" style={{ color: 'var(--ink-muted)' }}>
                    w={(w * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="font-mono-num text-xl font-extrabold mt-1" style={{ color: bullish ? 'var(--bull)' : 'var(--bear)' }}>
                  {(p * 100).toFixed(1)}%
                </div>
                <div className="h-1.5 rounded-full overflow-hidden mt-2" style={{ background: 'var(--bg-canvas)' }}>
                  <div className="h-full rounded-full" style={{ width: `${Math.round(p * 100)}%`, background: bullish ? '#10b981' : '#f43f5e' }} />
                </div>
                <div className="text-[10px] mt-1 font-medium" style={{ color: 'var(--ink-secondary)' }}>
                  Vote: {bullish ? 'BULLISH (UP)' : 'BEARISH / FLAT'}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Model Leaderboard Table */}
      <section className="qp-card p-4 flex flex-col gap-3">
        <div>
          <h2 className="text-sm font-bold">Purged Walk-Forward Model Zoo Leaderboard</h2>
          <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
            Evaluated on {models.ensemble_metrics.samples} strictly out-of-sample bars · Click headers to sort
          </p>
        </div>
        <SortableTable
          caption="Model Zoo Performance Leaderboard"
          rows={models.leaderboard}
          columns={modelCols}
          rowKey={(r) => r.id}
          defaultSortKey="roc_auc"
          defaultSortDir="descending"
        />
      </section>

      {/* SHAP Waterfall & Global Importance */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-7 qp-card p-4 flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold">Local Prediction Attribution ({xai.method})</h2>
              <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                Top factors pushing today&apos;s {data.meta.ticker} forecast BULLISH (emerald) vs BEARISH (rose)
              </p>
            </div>
            <span className="font-mono-num text-xs" style={{ color: 'var(--ink-secondary)' }}>
              Base {(xai.base_value * 100).toFixed(1)}%
            </span>
          </div>
          <div className="h-[360px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={xai.local_waterfall} layout="vertical" margin={{ top: 8, right: 24, left: 10, bottom: 8 }}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis type="category" dataKey="label" width={190} tick={{ fill: '#cbd5e1', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: 'var(--bg-elevated)',
                    border: '1px solid var(--border-strong)',
                    borderRadius: 10,
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="contribution" radius={[4, 4, 4, 4]}>
                  {xai.local_waterfall.map((entry, idx) => (
                    <Cell key={idx} fill={entry.contribution >= 0 ? '#10b981' : '#f43f5e'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="xl:col-span-5 flex flex-col gap-5">
          {/* Domain Group Attribution */}
          <div className="qp-card p-4 flex flex-col gap-3">
            <h2 className="text-sm font-bold">Factor Domain Share (% of Total |SHAP|)</h2>
            <div className="flex flex-col gap-2.5">
              {xai.group_shares.map((g, i) => (
                <div key={g.group} className="flex flex-col gap-1">
                  <div className="flex justify-between text-xs">
                    <span className="font-medium">{g.group}</span>
                    <span className="font-mono-num" style={{ color: 'var(--ink-secondary)' }}>
                      {g.share_pct.toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-2.5 rounded-full overflow-hidden" style={{ background: 'var(--bg-elevated)' }}>
                    <div className="h-full rounded-full" style={{ width: `${Math.min(g.share_pct, 100)}%`, background: GROUP_COLORS[i % GROUP_COLORS.length] }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Ensemble Confusion Matrix */}
          <div className="qp-card p-4">
            <h2 className="text-sm font-bold mb-1">Out-of-Sample Confusion Matrix</h2>
            <p className="text-xs mb-3" style={{ color: 'var(--ink-muted)' }}>
              Calibrated Ensemble (threshold 0.50) · {models.ensemble_metrics.samples} bars
            </p>
            <div className="grid grid-cols-3 gap-2 text-center text-xs">
              <div />
              <div className="font-semibold py-1" style={{ color: 'var(--ink-muted)' }}>Pred DOWN</div>
              <div className="font-semibold py-1" style={{ color: 'var(--ink-muted)' }}>Pred UP</div>

              <div className="font-semibold flex items-center justify-end pr-2" style={{ color: 'var(--ink-muted)' }}>Actual DOWN</div>
              <div className="rounded-xl p-3 font-mono-num font-bold text-lg" style={{ background: 'color-mix(in srgb, var(--bull) 14%, transparent)', color: 'var(--bull)' }}>
                {cm[0]?.[0] ?? 0}
                <div className="text-[10px] font-sans font-normal opacity-80">TN</div>
              </div>
              <div className="rounded-xl p-3 font-mono-num font-bold text-lg" style={{ background: 'color-mix(in srgb, var(--bear) 12%, transparent)', color: 'var(--bear)' }}>
                {cm[0]?.[1] ?? 0}
                <div className="text-[10px] font-sans font-normal opacity-80">FP</div>
              </div>

              <div className="font-semibold flex items-center justify-end pr-2" style={{ color: 'var(--ink-muted)' }}>Actual UP</div>
              <div className="rounded-xl p-3 font-mono-num font-bold text-lg" style={{ background: 'color-mix(in srgb, var(--warn) 12%, transparent)', color: 'var(--warn)' }}>
                {cm[1]?.[0] ?? 0}
                <div className="text-[10px] font-sans font-normal opacity-80">FN</div>
              </div>
              <div className="rounded-xl p-3 font-mono-num font-bold text-lg" style={{ background: 'color-mix(in srgb, var(--bull) 20%, transparent)', color: 'var(--bull)' }}>
                {cm[1]?.[1] ?? 0}
                <div className="text-[10px] font-sans font-normal opacity-80">TP</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Global Feature Importance */}
      <section className="qp-card p-4">
        <h2 className="text-sm font-bold mb-1">Global Feature Importance (Mean |SHAP| Across OOS Window)</h2>
        <p className="text-xs mb-3" style={{ color: 'var(--ink-muted)' }}>
          Top 18 stationary features ranked by predictive influence (no raw prices used)
        </p>
        <div className="h-[320px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={xai.global_importance} margin={{ top: 8, right: 16, left: 0, bottom: 68 }}>
              <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="label" angle={-35} textAnchor="end" interval={0} tick={{ fill: '#94a3b8', fontSize: 10 }} height={78} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  background: 'var(--bg-elevated)',
                  border: '1px solid var(--border-strong)',
                  borderRadius: 10,
                  fontSize: 12,
                }}
              />
              <Bar dataKey="share_pct" name="Share %" fill="#38bdf8" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>
    </div>
  );
}
